import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { createHash, randomBytes } from 'node:crypto';

const hash = input => createHash('sha256').update(input).digest('hex');
const json = value => JSON.stringify(value).replace(/[\u007f-\uffff]/g, c => `\\u${c.charCodeAt(0).toString(16).padStart(4, '0')}`).replaceAll('-->', '--\\u003e');
const sources = home => ({ codex: path.join(home, '.codex', 'sessions'), 'claude-code': path.join(home, '.claude', 'projects'),
  opencode: path.join(home, '.local', 'share', 'opencode', 'opencode.db') });

async function checkSource(home, target) {
  const relative = path.relative(home, target);
  if (path.isAbsolute(relative) || relative === '..' || relative.startsWith(`..${path.sep}`)) throw new Error('来源不在用户目录内');
  let current = home;
  for (const part of relative.split(path.sep)) {
    current = path.join(current, part);
    try { if ((await fs.lstat(current)).isSymbolicLink()) throw new Error('本机会话来源不能包含符号链接'); }
    catch (error) { if (error.code === 'ENOENT') return false; throw error; }
  }
  return true;
}

async function walk(directory, out) {
  let items;
  try {
    if ((await fs.lstat(directory)).isSymbolicLink()) throw new Error('本机会话目录不能是符号链接');
    items = await fs.readdir(directory, { withFileTypes: true });
  }
  catch (error) { if (error.code === 'ENOENT') return; throw error; }
  for (const item of items) {
    if (item.isSymbolicLink() || item.name === 'subagents') continue;
    const full = path.join(directory, item.name);
    if (item.isDirectory()) await walk(full, out);
    else if (item.isFile() && item.name.endsWith('.jsonl')) out.push({ path: full, stat: await fs.stat(full) });
  }
}

export async function scanLocal(home = os.homedir(), only = null) {
  const base = sources(home), found = { codex: [], 'claude-code': [], opencode: [] };
  if ((!only || only === 'codex') && await checkSource(home, base.codex)) await walk(base.codex, found.codex);
  if ((!only || only === 'claude-code') && await checkSource(home, base['claude-code'])) await walk(base['claude-code'], found['claude-code']);
  if (!only || only === 'opencode') try {
    if (await checkSource(home, base.opencode)) {
      const { DatabaseSync } = await import('node:sqlite');
      const db = new DatabaseSync(base.opencode, { readOnly: true });
      try { found.opencode = db.prepare('SELECT id, title, directory, time_updated FROM session_v2 ORDER BY time_updated DESC').all(); }
      finally { db.close(); }
    }
  } catch (error) { if (error.code !== 'ENOENT') throw error; }
  for (const name of ['codex', 'claude-code']) found[name].sort((a, b) => b.stat.mtimeMs - a.stat.mtimeMs);
  return found;
}

function messagesFromJsonl(channel, bytes, from) {
  const messages = []; let offset = from;
  while (offset < bytes.length) {
    const newline = bytes.indexOf(10, offset), end = newline < 0 ? bytes.length : newline;
    const start = offset;
    let line;
    try { line = new TextDecoder('utf-8', { fatal: true }).decode(bytes.subarray(start, end)).trim(); }
    catch { if (newline < 0) break; throw new Error(`本机会话第 ${start} 字节处编码无效，未更新进度`); }
    if (!line) { offset = newline < 0 ? end : end + 1; continue; }
    let record;
    try { record = JSON.parse(line); }
    catch { if (newline < 0) break; throw new Error(`本机会话第 ${start} 字节处记录无效，未更新进度`); }
    offset = newline < 0 ? end : end + 1;
    let role, text, id;
    if (channel === 'codex') {
      const payload = record.payload || {};
      if (record.type !== 'response_item' || payload.type !== 'message' || !['user', 'assistant'].includes(payload.role)) continue;
      role = payload.role; id = payload.id || null;
      text = (Array.isArray(payload.content) ? payload.content : []).filter(item => ['input_text', 'output_text'].includes(item.type)).map(item => item.text || '').join('\n').trim();
    } else {
      if (!['user', 'assistant'].includes(record.type)) continue;
      role = record.type; id = record.uuid || null;
      const content = record.message?.content;
      text = typeof content === 'string' ? content.trim() : (Array.isArray(content) ? content.filter(item => item?.type === 'text').map(item => item.text || '').join('').trim() : '');
    }
    if (!text || /^<(environment_context|recommended_plugins)>/.test(text)) continue;
    messages.push({ id, role, text, ts: record.timestamp || null, locator: { kind: 'byte_offset', value: start } });
  }
  return { messages, offset };
}

function render(channel, id, title, source, messages) {
  const head = [`# ${title}`, '', `- 渠道: ${channel}`, `- 会话ID: ${id}`, '- 格式: whoami-markdown-v1', `- 来源: ${source}`, `- 消息数: ${messages.length}`, '', '---', ''];
  return `${head.join('\n')}\n${messages.map(item => {
    const meta = { v: 1, source_message_id: item.id, locator: item.locator, source_timestamp: item.ts, omitted_nontext_parts: null };
    return `### ${item.role === 'user' ? '用户' : '助手'}${item.ts ? ` (${item.ts})` : ''}\n\n<!-- whoami-message: ${json(meta)} -->\n\n${item.text}\n`;
  }).join('\n')}`;
}

async function readState(file) {
  try {
    const value = JSON.parse(await fs.readFile(file, 'utf8'));
    if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error();
    return value;
  } catch (error) { if (error.code === 'ENOENT') return {}; throw new Error(`无法读取导入状态 ${file}，请检查或恢复备份`); }
}

async function saveState(file, state) {
  const tmp = `${file}.${randomBytes(8).toString('hex')}.tmp`;
  try { await fs.writeFile(tmp, JSON.stringify(state, null, 2), { flag: 'wx', mode: 0o600 }); await fs.rename(tmp, file); }
  finally { await fs.unlink(tmp).catch(error => { if (error.code !== 'ENOENT') throw error; }); }
}

async function safeDirectory(root, parts) {
  let current = root;
  for (const part of parts) {
    current = path.join(current, part);
    try { if ((await fs.lstat(current)).isSymbolicLink()) throw new Error('导入路径不能包含符号链接'); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
  }
  await fs.mkdir(current, { recursive: true, mode: 0o700 });
  return current;
}

async function saveMessages(root, channel, id, title, source, messages) {
  const content = render(channel, id, title, source, messages);
  const directory = await safeDirectory(root, ['data', '00-inbox', 'chats', 'local', channel]);
  const safeId = id.replace(/[^A-Za-z0-9_-]/g, '-').slice(0, 50) || 'session';
  const file = path.join(directory, `${safeId}-${hash(content).slice(0, 16)}.md`);
  try { await fs.writeFile(file, content, { encoding: 'utf8', flag: 'wx', mode: 0o600 }); }
  catch (error) {
    if (error.code !== 'EEXIST') throw error;
    if ((await fs.lstat(file)).isSymbolicLink() || await fs.readFile(file, 'utf8') !== content) throw new Error('导入目标已存在，未覆盖');
  }
  return path.relative(root, file).split(path.sep).join('/');
}

export async function ingestLocal(root, channel, { home = os.homedir(), limit = 20, dryRun = false } = {}) {
  if (!['codex', 'claude-code', 'opencode'].includes(channel)) throw new Error('未知本机会话来源');
  if (!Number.isInteger(limit) || limit < 0) throw new Error('会话数量无效');
  const found = await scanLocal(home, channel), refs = limit ? found[channel].slice(0, limit) : found[channel];
  const system = path.join(root, 'system'), stateFile = path.join(system, 'local-import-state.json'), legacyFile = path.join(system, 'tools', 'chatexport', 'state.json');
  const state = await readState(stateFile), legacy = await readState(legacyFile);
  let lock;
  if (!dryRun) {
    await safeDirectory(root, ['system']);
    try { lock = await fs.open(`${stateFile}.lock`, 'wx', 0o600); } catch (error) { if (error.code === 'EEXIST') throw new Error('本机会话导入正在运行，请稍后重试'); throw error; }
  }
  const stats = { sessions: refs.length, imported: 0, skipped: 0, messages: 0 };
  try {
    // Reload after locking so two processes never write stale progress.
    const current = dryRun ? state : await readState(stateFile);
    current[channel] ||= {};
    if (typeof current[channel] !== 'object' || Array.isArray(current[channel])) throw new Error('导入进度格式无效，请检查状态文件');
    let db;
    if (channel === 'opencode' && refs.length) {
      const { DatabaseSync } = await import('node:sqlite');
      db = new DatabaseSync(sources(home).opencode, { readOnly: true });
    }
    try {
      for (const ref of refs) {
        let id, title, source, messages, cursor, fingerprint;
        if (channel === 'opencode') {
          id = String(ref.id); title = String(ref.title || ref.id); source = sources(home).opencode;
          const previous = current[channel][id] || legacy[channel]?.[id] || {};
          const rows = db.prepare('SELECT id, type, time_created, data FROM session_message WHERE session_id=? ORDER BY seq').all(id);
          messages = rows.map(row => {
            let data; try { data = JSON.parse(row.data); } catch { throw new Error(`OpenCode 会话 ${id} 消息无法解析`); }
            if (!data || typeof data !== 'object' || Array.isArray(data)) throw new Error(`OpenCode 会话 ${id} 消息格式无效`);
            const text = row.type === 'user' ? (data.text || '') : row.type === 'assistant' ? (data.content || []).filter(item => item.type === 'text').map(item => item.text || '').join('\n') : '';
            return { id: row.id, role: row.type, text: text.trim(), ts: row.time_created == null ? null : String(row.time_created), locator: { kind: 'message_id', value: row.id } };
          }).filter(item => ['user', 'assistant'].includes(item.role) && item.text);
          const last = previous.cursor?.kind === 'message-id' ? previous.cursor.value : previous.last_id;
          const index = last ? messages.findIndex(item => item.id === last) : -1;
          cursor = { kind: 'message-id', value: messages.at(-1)?.id || last || null };
          if (index >= 0) messages = messages.slice(index + 1);
        } else {
          source = ref.path;
          const before = await fs.stat(source, { bigint: true }), bytes = await fs.readFile(source), after = await fs.stat(source, { bigint: true });
          if (before.size !== after.size || before.mtimeNs !== after.mtimeNs) throw new Error('本机会话读取期间发生变化，请重试');
          const firstLine = bytes.subarray(0, Math.max(0, bytes.indexOf(10))).toString('utf8');
          let meta = {}; try { meta = JSON.parse(firstLine); } catch { /* full parsing below reports invalid records */ }
          id = String(channel === 'codex' && meta.type === 'session_meta' ? (meta.payload?.id || path.basename(source, '.jsonl')) : path.basename(source, '.jsonl'));
          title = channel === 'codex' && meta.payload?.cwd ? path.basename(meta.payload.cwd.replaceAll('\\', '/')) : id;
          const previous = current[channel][id] || legacy[channel]?.[id] || {};
          let offset = Number(previous.cursor?.kind === 'offset' ? previous.cursor.value : previous.offset || 0);
          if (!Number.isInteger(offset) || offset < 0 || offset > bytes.length || (previous.prefix && previous.prefix !== hash(bytes.subarray(0, offset)))) offset = 0;
          const result = messagesFromJsonl(channel, bytes, offset); messages = result.messages;
          cursor = { kind: 'offset', value: result.offset }; fingerprint = hash(bytes.subarray(0, result.offset));
        }
        if (!messages.length) stats.skipped++; else { stats.imported++; stats.messages += messages.length; }
        if (dryRun) continue;
        const file = messages.length ? await saveMessages(root, channel, id, title, source, messages) : current[channel][id]?.file;
        current[channel][id] = { file, cursor, ...(fingerprint ? { prefix: fingerprint } : {}) };
        await saveState(stateFile, current);
      }
    } finally { db?.close(); }
  } finally {
    if (lock) { await lock.close(); await fs.unlink(`${stateFile}.lock`); }
  }
  return stats;
}
