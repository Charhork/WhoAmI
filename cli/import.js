import fs from 'node:fs/promises';
import path from 'node:path';
import { withZip, readEntry } from './zip.js';

function next(zip) {
  return new Promise((resolve, reject) => {
    const cleanup = () => { zip.off('entry', onEntry); zip.off('end', onEnd); zip.off('error', onError); };
    const onEntry = item => { cleanup(); resolve(item); }, onEnd = () => { cleanup(); resolve(null); }, onError = err => { cleanup(); reject(err); };
    zip.once('entry', onEntry); zip.once('end', onEnd); zip.once('error', onError); zip.readEntry();
  });
}

async function readExport(source) {
  const stat = await fs.stat(source);
  if (stat.isDirectory()) return JSON.parse(await fs.readFile(path.join(source, 'conversations.json'), 'utf8'));
  if (!source.toLowerCase().endsWith('.zip')) return JSON.parse(await fs.readFile(source, 'utf8'));
  return withZip(source, async zip => {
    let data;
    for (let entry; (entry = await next(zip));) {
      if (!/(^|\/)conversations\.json$/.test(entry.fileName)) continue;
      if (data) throw new Error('导出包包含多个 conversations.json，请先确认来源');
      data = await readEntry(zip, entry);
    }
    if (!data) throw new Error('导出包中没有 conversations.json');
    return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(data));
  });
}

const timestamp = value => {
  if (value === null || value === undefined || value === '') return null;
  const number = Number(value);
  if (!Number.isFinite(number)) return null;
  const seconds = Math.floor(number), micros = Math.round((number - seconds) * 1000000);
  const date = new Date(seconds * 1000 + Math.floor(micros / 1000000) * 1000);
  if (!Number.isFinite(date.getTime())) return null;
  const prefix = date.toISOString().slice(0, 19), fraction = micros % 1000000;
  return `${prefix}${fraction ? `.${String(fraction).padStart(6, '0')}` : ''}+00:00`;
};

function chatgpt(conversation) {
  const id = conversation.id || conversation.conversation_id || conversation.title || 'unknown';
  const title = conversation.title || id, mapping = conversation.mapping || {}, chain = [];
  if (conversation.current_node && Object.keys(mapping).length) {
    let node = conversation.current_node; const seen = new Set();
    while (node) {
      if (seen.has(node)) throw new Error(`ChatGPT 会话 ${id} 的当前分支存在循环`);
      seen.add(node); const item = mapping[node];
      if (!item) throw new Error(`ChatGPT 会话 ${id} 的当前分支缺少节点`);
      chain.push([node, item]); node = item.parent;
    }
    chain.reverse();
  } else chain.push(...Object.entries(mapping).sort((a, b) => (a[1]?.message?.create_time || 0) - (b[1]?.message?.create_time || 0)));
  const messages = [];
  for (const [index, [node, item]] of chain.entries()) {
    const message = item?.message, role = message?.author?.role?.toLowerCase();
    if (!['user', 'assistant'].includes(role)) continue;
    const parts = Array.isArray(message.content?.parts) ? message.content.parts : [];
    const omitted = parts.filter(part => typeof part !== 'string').length;
    const text = parts.filter(part => typeof part === 'string').join('\n').trim() || (omitted ? '[非文本内容未提取，请查看原始导出]' : '');
    if (text) messages.push({ id: message.id ?? null, role, text, ts: timestamp(message.create_time),
      locator: node ? { kind: 'mapping_node', value: node } : { kind: 'branch_position', value: index }, sourceTimestamp: message.create_time ?? null, omitted });
  }
  return { id: String(id), title: String(title), messages };
}

function claude(conversation) {
  const id = conversation.uuid || conversation.id || conversation.name || 'unknown', title = conversation.name || id, messages = [];
  for (const [index, message] of (conversation.chat_messages || []).entries()) {
    const sender = (message.sender || '').toLowerCase();
    if (!['human', 'user', 'assistant'].includes(sender)) throw new Error(`Claude 会话 ${id} 的第 ${index} 条消息角色未知`);
    const parts = Array.isArray(message.content) ? message.content : [], attachments = Array.isArray(message.attachments) ? message.attachments : [];
    const omitted = parts.filter(item => item && typeof item === 'object' && item.type !== 'text').length + attachments.length;
    const extracted = typeof message.text === 'string' && message.text.trim() ? message.text : parts.filter(x => x?.type === 'text' && typeof x.text === 'string').map(x => x.text).join('\n');
    const text = extracted.trim() || (omitted ? '[非文本内容未提取，请查看原始导出]' : '');
    if (text) messages.push({ id: message.uuid ?? null, role: sender === 'assistant' ? 'assistant' : 'user', text,
      ts: message.created_at || null, locator: { kind: 'array_index', value: index }, sourceTimestamp: message.created_at ?? null, omitted });
  }
  return { id: String(id), title: String(title), messages };
}

function safeName(input, length) {
  const output = String(input).replace(/[\\/:*?"<>|\s]+/g, '-').slice(0, length).replace(/[. ]+$/g, '');
  return !output || /^(con|prn|aux|nul|com[1-9]|lpt[1-9])$/i.test(output) ? 'untitled' : output;
}

function render(platform, source, session) {
  const head = [`# ${session.title}`, '', `- 渠道: ${platform}`, `- 会话ID: ${session.id}`, '- 格式: whoami-markdown-v1',
    `- 来源: ${path.basename(source)}`, `- 消息数: ${session.messages.length}`, '', '---', ''];
  const body = session.messages.map(message => {
    const meta = { v: 1, source_message_id: message.id, locator: message.locator, source_timestamp: message.sourceTimestamp, omitted_nontext_parts: message.omitted };
    const metadata = JSON.stringify(meta).replace(/[\u007f-\uffff]/g, c => `\\u${c.charCodeAt(0).toString(16).padStart(4, '0')}`).replaceAll('-->', '--\\u003e');
    return `### ${message.role === 'user' ? '用户' : '助手'}${message.ts ? ` (${message.ts})` : ''}\n\n<!-- whoami-message: ${metadata} -->\n\n${message.text}\n`;
  });
  return `${head.join('\n')}\n${body.join('\n')}`;
}

export async function importOfficial(root, platform, source, { dryRun = false, confirm } = {}) {
  if (!['chatgpt', 'claude'].includes(platform)) throw new Error('仅支持 chatgpt 或 claude 官方导出');
  const content = await readExport(source);
  if (!Array.isArray(content)) throw new Error('导出文件不是会话列表');
  const sessions = content.map(platform === 'chatgpt' ? chatgpt : claude).filter(item => item.messages.length);
  const preview = { sessions: sessions.length, messages: sessions.reduce((sum, item) => sum + item.messages.length, 0), created: 0 };
  if (dryRun) return preview;
  if (confirm && !await confirm(preview)) throw new Error('用户未确认导入');
  const rel = ['data', '00-inbox', 'chats', 'official', platform];
  let directory = root;
  for (const component of rel) {
    directory = path.join(directory, component);
    try { if ((await fs.lstat(directory)).isSymbolicLink()) throw new Error('导入目录不能包含符号链接'); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
  }
  await fs.mkdir(directory, { recursive: true });
  let created = 0;
  for (const session of sessions) {
    const content = render(platform, source, session), stem = `${safeName(session.id, 40)}-${safeName(session.title, 50)}`;
    for (let i = 1; i < 100000; i++) {
      const file = path.join(directory, `${stem}${i === 1 ? '' : `-${i}`}.md`);
      try { await fs.writeFile(file, content, { encoding: 'utf8', flag: 'wx', mode: 0o600 }); created++; break; }
      catch (error) {
        if (error.code !== 'EEXIST') throw error;
        if ((await fs.lstat(file)).isSymbolicLink()) throw new Error('导入目标不能是符号链接');
        if (await fs.readFile(file, 'utf8') === content) break;
        if (i === 99999) throw new Error('无法创建不重复的导入文件');
      }
    }
  }
  return { sessions: sessions.length, messages: sessions.reduce((sum, item) => sum + item.messages.length, 0), created };
}
