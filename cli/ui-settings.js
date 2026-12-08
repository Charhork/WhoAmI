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
