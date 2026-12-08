import fs from 'node:fs/promises';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { inventory } from './search.js';

const hash = text => createHash('sha256').update(text).digest('hex');
const asciiJson = value => JSON.stringify(value).replace(/[\u007f-\uffff]/g, c => `\\u${c.charCodeAt(0).toString(16).padStart(4, '0')}`);

export function parseEmbeddingConfig(cfg, env = process.env, localSecret = null) {
  if (!cfg || typeof cfg !== 'object' || Array.isArray(cfg)) throw new Error('语义检索配置格式无效');
  if (cfg.provider !== 'openai-compatible') throw new Error('Node 语义检索目前支持 OpenAI 兼容 embedding 接口；本地模型可通过本机兼容服务连接。');
  if (['api_key', 'token', 'secret'].some(key => Object.hasOwn(cfg, key))) throw new Error('密钥不能写在 embedding 配置文件中');
  if (typeof cfg.model !== 'string' || !cfg.model.trim()) throw new Error('请配置 embedding 模型名称');
  let endpoint;
  try { endpoint = new URL(cfg.endpoint); } catch { throw new Error('embedding 接口地址无效'); }
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(endpoint.hostname);
  if (endpoint.username || endpoint.password || endpoint.search || endpoint.hash ||
      !(endpoint.protocol === 'https:' || (local && endpoint.protocol === 'http:'))) throw new Error('远程接口必须使用 HTTPS，本机允许 HTTP，且不能包含凭据或参数');
  const name = cfg.api_key_env ?? '';
  if (typeof name !== 'string' || (name && !/^[A-Za-z_][A-Za-z0-9_]*$/.test(name))) throw new Error('密钥环境变量名称无效');
  const key = (name && env[name]) || (localSecret?.endpoint === endpoint.toString() && typeof localSecret.key === 'string' ? localSecret.key : '') || '';
  const batchSize = cfg.batch_size ?? 16, maxChars = cfg.max_chunk_chars ?? 1200, minScore = cfg.min_score ?? 0, revision = cfg.revision ?? '1';
  if (!Number.isInteger(batchSize) || batchSize < 1 || batchSize > 64 || !Number.isInteger(maxChars) || maxChars < 100 || maxChars > 8000 ||
      typeof minScore !== 'number' || !Number.isFinite(minScore) || minScore < -1 || minScore > 1 || typeof revision !== 'string') throw new Error('embedding 配置参数无效');
  // Preserve the Python cache namespace, including its ASCII JSON encoding.
  const namespace = hash(asciiJson([cfg.provider, cfg.endpoint, cfg.model, revision, 'document-v2']));
  return { endpoint: endpoint.toString(), model: cfg.model, key, keyEnv: name, remote: !local, batchSize, maxChars, minScore, namespace };
}

export async function loadEmbeddingConfig(root, env = process.env) {
  let cfg, secret = null;
  try { cfg = JSON.parse(await fs.readFile(path.join(root, 'system/embedding.json'), 'utf8')); }
  catch { throw new Error('无法读取语义检索配置 system/embedding.json'); }
  const file = path.join(root, 'system/embedding-secret.json');
  try {
    const stat = await fs.lstat(file);
    if (!stat.isFile() || stat.isSymbolicLink()) throw new Error('embedding 密钥文件必须是普通文件');
    secret = JSON.parse(await fs.readFile(file, 'utf8'));
    if (!secret || typeof secret !== 'object' || Array.isArray(secret)) throw new Error('embedding 密钥文件无效');
  } catch (error) { if (error.code !== 'ENOENT') throw new Error('无法读取本机 embedding 密钥'); }
  return parseEmbeddingConfig(cfg, env, secret);
}

export async function collectChunks(root, maxChars) {
  const { entries, errors } = await inventory(root);
  const chunks = [];
  for (const entry of entries) {
    if (entry.kind !== 'file' || !/\.(md|txt)$/i.test(entry.path)) continue;
    const file = path.join(root, ...entry.path.split('/'));
    try {
      const before = await fs.stat(file, { bigint: true });
      const text = new TextDecoder('utf-8', { fatal: true }).decode(await fs.readFile(file));
      const after = await fs.stat(file, { bigint: true });
      if (before.size !== after.size || before.mtimeNs !== after.mtimeNs) throw new Error('读取期间文件发生变化');
      let heading = '', buffer = [], start = 0, column = 0;
      const flush = () => {
        if (!buffer.length) return;
        const content = buffer.join('\n');
        const input = `${heading}\n${content}`.trim();
        chunks.push({ path: entry.path, line: start, column, heading, text: content, digest: hash(input), input,
          size: after.size, mtimeNs: after.mtimeNs });
        buffer = [];
      };
      for (const [i, line] of text.split(/\r?\n/).entries()) {
        if (line.includes('<!-- whoami-message:')) continue;
        if (!line.trim()) { flush(); continue; }
        if (/^#{1,6}\s/.test(line)) { flush(); heading = line; continue; }
        const chars = Array.from(line);
        for (let offset = 0; offset < chars.length; offset += maxChars) {
          const piece = chars.slice(offset, offset + maxChars).join('');
          if (buffer.length && buffer.reduce((sum, item) => sum + Array.from(item).length, 0) + Array.from(piece).length + buffer.length > maxChars) flush();
          if (!buffer.length) { start = i + 1; column = offset; }
          buffer.push(piece);
          if (offset + maxChars < chars.length) flush();
        }
      }
      flush();
    } catch (error) { errors.push({ path: entry.path, error: error.code || error.message || '读取失败' }); }
  }
  return { chunks, errors };
}

async function cachePath(root) {
  const directory = path.join(root, 'system', 'cache'), file = path.join(directory, 'embedding.sqlite3');
  for (const candidate of [path.join(root, 'system'), directory, file]) {
    try { if ((await fs.lstat(candidate)).isSymbolicLink()) throw new Error('向量缓存路径不能包含符号链接'); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
  }
  return { directory, file };
}

async function database(root, create = false, writable = false) {
  const { directory, file } = await cachePath(root);
  if (!create) {
    try { await fs.access(file); } catch (error) { if (error.code === 'ENOENT') return null; throw error; }
  } else {
    await fs.mkdir(directory, { recursive: true, mode: 0o700 });
    try { const handle = await fs.open(file, 'wx', 0o600); await handle.close(); }
    catch (error) { if (error.code !== 'EEXIST') throw error; }
  }
  const { DatabaseSync } = await import('node:sqlite');
  const db = new DatabaseSync(file, { readOnly: !create && !writable });
  if (create) db.exec('CREATE TABLE IF NOT EXISTS vectors (namespace TEXT NOT NULL, digest TEXT NOT NULL, vector TEXT NOT NULL, PRIMARY KEY(namespace,digest)); CREATE TABLE IF NOT EXISTS index_runs (namespace TEXT PRIMARY KEY, updated_at TEXT NOT NULL);');
  return db;
}

export async function clearCache(root) {
  const db = await database(root, false, true);
  if (!db) return { removed: 0 };
  try {
    db.exec('PRAGMA secure_delete = ON');
    if (!db.prepare("SELECT 1 FROM sqlite_master WHERE type='table' AND name='vectors'").get()) throw new Error('缓存数据库缺少向量表，未做修改');
    const removed = Number(db.prepare('SELECT COUNT(*) AS count FROM vectors').get().count);
    db.exec('BEGIN IMMEDIATE');
    try {
      db.exec('DELETE FROM vectors');
      if (db.prepare("SELECT 1 FROM sqlite_master WHERE type='table' AND name='index_runs'").get()) db.exec('DELETE FROM index_runs');
      db.exec('COMMIT');
    } catch (error) { db.exec('ROLLBACK'); throw error; }
    return { removed };
  } finally { db.close(); }
}

function cachedVectors(db, namespace) {
  if (!db) return new Map();
  const table = db.prepare("SELECT 1 FROM sqlite_master WHERE type='table' AND name='vectors'").get();
  if (!table) return new Map();
  return new Map(db.prepare('SELECT digest, vector FROM vectors WHERE namespace = ?').all(namespace).map(row => [row.digest, JSON.parse(row.vector)]));
}

async function vectors(config, inputs, allowRemote) {
  if (config.remote && !allowRemote) throw new Error('远程 embedding 会发送内容；请确认后使用 --allow-remote');
  if (config.keyEnv && !config.key) throw new Error(`环境变量 ${config.keyEnv} 未设置`);
  const headers = { 'Content-Type': 'application/json' };
  if (config.key) headers.Authorization = `Bearer ${config.key}`;
  let response;
  try { response = await fetch(config.endpoint, { method: 'POST', headers, redirect: 'error', signal: AbortSignal.timeout(60000), body: JSON.stringify({ model: config.model, input: inputs }) }); }
  catch { throw new Error('embedding 请求失败，请检查接口；不允许重定向'); }
  if (!response.ok) throw new Error(`embedding 接口返回 HTTP ${response.status}`);
  let data;
  try { data = (await response.json()).data; } catch { throw new Error('embedding 响应格式无效'); }
  if (!Array.isArray(data) || data.length !== inputs.length) throw new Error('embedding 向量数量不一致');
  const result = Array(inputs.length).fill(null);
  for (const item of data) {
    if (!Number.isInteger(item.index) || item.index < 0 || item.index >= inputs.length || result[item.index] || !Array.isArray(item.embedding) || !item.embedding.length || item.embedding.length > 65536 ||
      item.embedding.some(x => typeof x !== 'number' || !Number.isFinite(x))) throw new Error('embedding 向量无效');
    result[item.index] = item.embedding;
  }
  if (result.some(v => !v || v.length !== result[0].length)) throw new Error('embedding 向量维度不一致');
  return result;
}

export async function indexStatus(root, config) {
  const { chunks, errors } = await collectChunks(root, config.maxChars);
  const texts = new Map(chunks.map(item => [item.digest, item.input]));
  const db = await database(root);
  let cached;
  try { cached = cachedVectors(db, config.namespace); } finally { db?.close(); }
  const missing = [...texts.keys()].filter(key => !cached.has(key));
  return { total: texts.size, indexed: texts.size - missing.length, pending: missing.length, errors, texts, cached,
    snapshot: hash(JSON.stringify([...texts.keys()].sort())), pendingSnapshot: hash(JSON.stringify(missing.sort())) };
}

export async function buildIndex(root, config, { allowRemote = false, rebuild = false, expectedSnapshot } = {}) {
  const status = await indexStatus(root, config);
  if (status.errors.length) throw new Error('部分档案读取失败，未更新索引');
  if (expectedSnapshot && (rebuild ? status.snapshot : status.pendingSnapshot) !== expectedSnapshot) throw new Error('档案或索引已变化，请重新查看状态并确认');
  const pending = [...status.texts].filter(([digest]) => rebuild || !status.cached.has(digest));
  const answers = [];
  for (let i = 0; i < pending.length; i += config.batchSize) answers.push(...await vectors(config, pending.slice(i, i + config.batchSize).map(([, text]) => text), allowRemote));
  if (answers.some(v => v.length !== answers[0].length)) throw new Error('不同批次的向量维度不一致');
  if (!rebuild && answers.length && [...status.cached.values()].some(v => !Array.isArray(v) || v.length !== answers[0].length))
    throw new Error('缓存向量维度与当前模型不一致，请更换 revision 后重建');
  const after = await indexStatus(root, config);
  if (after.errors.length || [...after.texts.keys()].sort().join() !== [...status.texts.keys()].sort().join()) throw new Error('建索引期间档案发生变化，请重试');
  const db = await database(root, true);
  try {
    db.exec('BEGIN IMMEDIATE');
    try {
      if (rebuild) db.prepare('DELETE FROM vectors WHERE namespace = ?').run(config.namespace);
      const insert = db.prepare('INSERT OR REPLACE INTO vectors(namespace,digest,vector) VALUES(?,?,?)');
      for (let i = 0; i < pending.length; i++) insert.run(config.namespace, pending[i][0], JSON.stringify(answers[i]));
      db.prepare('INSERT OR REPLACE INTO index_runs(namespace,updated_at) VALUES(?,?)').run(config.namespace, new Date().toISOString());
      db.exec('COMMIT');
    } catch (error) { db.exec('ROLLBACK'); throw error; }
  } finally { db.close(); }
  return { processed: pending.length };
}

export async function semanticSearch(root, config, question, { allowRemote = false, limit = 20 } = {}) {
  if (typeof question !== 'string' || !question.trim()) throw new Error('请输入查询内容');
  const { chunks, errors } = await collectChunks(root, config.maxChars);
  const db = await database(root);
  let cached;
  try { cached = cachedVectors(db, config.namespace); } finally { db?.close(); }
  if (!chunks.some(item => cached.has(item.digest))) return { results: [], errors, notice: '没有可用索引，请先建立索引。' };
  const query = (await vectors(config, [question], allowRemote))[0];
  const norm = vector => Math.hypot(...vector);
  const qnorm = norm(query);
  const results = [];
  for (const item of chunks) {
    const vector = cached.get(item.digest);
    if (!vector) continue;
    if (!Array.isArray(vector) || vector.length !== query.length || vector.some(x => typeof x !== 'number' || !Number.isFinite(x))) throw new Error('缓存向量无效或维度不一致，请更换 revision 后重建');
    const vnorm = norm(vector);
    if (!Number.isFinite(vnorm) || !Number.isFinite(qnorm)) throw new Error('向量数值超出可计算范围');
    const similarity = qnorm && vnorm ? vector.reduce((sum, v, i) => sum + (v / vnorm) * (query[i] / qnorm), 0) : 0;
    if (similarity < config.minScore) continue;
    let stat;
    try { stat = await fs.stat(path.join(root, ...item.path.split('/')), { bigint: true }); } catch { errors.push({ path: item.path, error: '检索期间文件已变化' }); continue; }
    if (stat.size !== item.size || stat.mtimeNs !== item.mtimeNs) { errors.push({ path: item.path, error: '检索期间文件已变化' }); continue; }
    results.push({ path: item.path, line: item.line, column: item.column, heading: item.heading, text: item.text, similarity });
  }
  results.sort((a, b) => b.similarity - a.similarity || a.path.localeCompare(b.path) || a.line - b.line || a.column - b.column);
  return { results: results.slice(0, limit), errors };
}
