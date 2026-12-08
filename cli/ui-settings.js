import fs from 'node:fs/promises';
import path from 'node:path';
import { randomUUID } from 'node:crypto';
import { parseEmbeddingConfig } from './semantic.js';

async function systemDirectory(root) {
  const directory = path.join(root, 'system');
  try {
    const stat = await fs.lstat(directory);
    if (!stat.isDirectory() || stat.isSymbolicLink()) throw new Error('系统目录必须是普通目录');
  } catch (error) { if (error.code !== 'ENOENT') throw error; await fs.mkdir(directory, { recursive: true }); }
  return directory;
}

async function readJson(file) {
  try {
    const stat = await fs.lstat(file);
    if (!stat.isFile() || stat.isSymbolicLink()) throw new Error('配置必须是普通文件');
    const original = await fs.readFile(file, 'utf8');
    let value;
    try { value = JSON.parse(original); } catch { throw new Error('配置文件格式无效'); }
    if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('配置格式无效');
    return { value, original };
  } catch (error) { if (error.code === 'ENOENT') return { value: {}, original: null }; throw error; }
}

async function saveJson(directory, name, previous, value) {
  const file = path.join(directory, name), body = `${JSON.stringify(value, null, 2)}\n`;
  if (previous === null) { await fs.writeFile(file, body, { encoding: 'utf8', flag: 'wx', mode: 0o600 }); return; }
  const temp = path.join(directory, `.chat-${randomUUID()}.tmp`);
  try {
    await fs.writeFile(temp, body, { encoding: 'utf8', flag: 'wx', mode: 0o600 });
    const current = await fs.lstat(file);
    if (!current.isFile() || current.isSymbolicLink() || await fs.readFile(file, 'utf8') !== previous) throw new Error('设置已变化，请重新操作');
    await fs.rename(temp, file);
  } finally { await fs.rm(temp, { force: true }); }
}

export async function getProjectName(root) {
  const directory = await systemDirectory(root), { value } = await readJson(path.join(directory, 'config.json'));
  const name = value.project_name;
  return typeof name === 'string' && name.trim() && Array.from(name.trim()).length <= 40 && !/[\x00-\x1f\x7f-\x9f]/.test(name) ? name.trim() : 'WhoAmI';
}

export async function setProjectName(root, name) {
  if (typeof name !== 'string' || !name.trim() || Array.from(name.trim()).length > 40 || /[\x00-\x1f\x7f-\x9f]/.test(name))
    throw new Error('名称须为 1 到 40 个字符，且不能包含控制字符');
  const directory = await systemDirectory(root), { value, original } = await readJson(path.join(directory, 'config.json'));
  value.project_name = name.trim();
  await saveJson(directory, 'config.json', original, value);
  return value.project_name;
}

async function readPermissions(root) {
  const directory = await systemDirectory(root), state = await readJson(path.join(directory, '.cli-auth.json'));
  if (state.original !== null && (state.value.version !== 1 || !Array.isArray(state.value.chat) ||
      state.value.chat.some(item => !item || typeof item !== 'object' || Array.isArray(item) ||
        typeof item.endpoint !== 'string' || typeof item.model !== 'string'))) throw new Error('权限设置格式无效，请检查本机权限文件');
  return { directory, ...state, entries: state.original === null ? [] : state.value.chat };
}

export async function hasChatPermission(root, { endpoint, modelId }) {
  const state = await readPermissions(root);
  return state.entries.some(item => item.endpoint === endpoint && item.model === modelId);
}

export async function setChatPermission(root, { endpoint, modelId }, allowed) {
  if (typeof endpoint !== 'string' || !endpoint || typeof modelId !== 'string' || !modelId.trim() || typeof allowed !== 'boolean')
    throw new Error('模型权限设置无效');
  const state = await readPermissions(root);
  const entries = state.entries.filter(item => item.endpoint !== endpoint || item.model !== modelId);
  if (allowed) entries.push({ endpoint, model: modelId });
  if (!allowed && state.original === null) return;
  await saveJson(state.directory, '.cli-auth.json', state.original, { ...state.value, version: 1, chat: entries });
}

export async function getEmbeddingSettings(root) {
  const directory = await systemDirectory(root);
  const { value, original } = await readJson(path.join(directory, 'embedding.json'));
  return { value, exists: original !== null };
}

export async function setEmbeddingSettings(root, { endpoint, model, key = '' }) {
  const directory = await systemDirectory(root);
  const config = await readJson(path.join(directory, 'embedding.json'));
  const secret = await readJson(path.join(directory, 'embedding-secret.json'));
  const next = { ...config.value, provider: 'openai-compatible', endpoint: endpoint.trim(), model: model.trim() };
  const parsed = parseEmbeddingConfig(next, {});
  if (typeof key !== 'string' || /[\r\n\0]/.test(key)) throw new Error('密钥格式无效');
  await saveJson(directory, 'embedding.json', config.original, next);
  if (key) {
    try { await saveJson(directory, 'embedding-secret.json', secret.original, { endpoint: parsed.endpoint, key }); }
    catch { throw new Error('配置已保存，但密钥保存失败；请重新设置密钥'); }
  }
  return { endpoint: parsed.endpoint, model: parsed.model, remote: parsed.remote,
    keyEnv: parsed.keyEnv, otherStoredKey: !key && !!secret.value.key && secret.value.endpoint !== parsed.endpoint };
}
