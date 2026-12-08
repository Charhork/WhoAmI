import fs from 'node:fs/promises';
import path from 'node:path';
import { constants } from 'node:fs';

const archives = ['00-inbox', '10-journal', '20-health', '30-life', '35-plans', '40-projects',
  '45-learning', '50-knowledge', '55-media', '60-wiki', '90-archive'];
const systemFiles = ['config.json', 'embedding.json', 'chat-model.json', 'chat-secret.json',
  'tools/chatexport/state.json', 'tools/chatexport/core/watch-state.json', 'tools/doubao/state.json'];

async function checkPath(root, relative) {
  let current = root;
  for (const component of relative.split('/')) {
    current = path.join(current, component);
    try {
      if ((await fs.lstat(current)).isSymbolicLink()) throw new Error(`迁移路径不能包含符号链接：${relative}`);
    } catch (err) { if (err.code === 'ENOENT') return; throw err; }
  }
}

export async function migrate(root, { apply = false } = {}) {
  const copies = [], conflicts = [];
  async function consider(source, target) {
    await checkPath(root, source); await checkPath(root, target);
    const sourcePath = path.join(root, ...source.split('/'));
    const targetPath = path.join(root, ...target.split('/'));
    try {
      const targetStat = await fs.stat(targetPath);
      if (!targetStat.isFile() || !(await fs.readFile(sourcePath)).equals(await fs.readFile(targetPath))) conflicts.push({ source, target });
    } catch (err) {
      if (err.code === 'ENOENT') copies.push({ source, target });
      else throw err;
    }
  }
  async function walk(source, target) {
    await checkPath(root, source);
    let entries;
    try { entries = await fs.readdir(path.join(root, ...source.split('/')), { withFileTypes: true }); }
    catch (err) { if (err.code === 'ENOENT') return; throw err; }
    for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name))) {
      const from = `${source}/${entry.name}`, to = `${target}/${entry.name}`;
      if (entry.isSymbolicLink()) throw new Error(`迁移路径不能包含符号链接：${from}`);
      if (entry.isDirectory()) await walk(from, to);
      else if (entry.isFile()) await consider(from, to);
      else throw new Error(`不支持的文件类型：${from}`);
    }
  }
  for (const name of archives) await walk(name, `data/${name}`);
  for (const name of ['logs', 'reports']) await walk(`99-meta/${name}`, `system/${name}`);
  for (const name of systemFiles) {
    const source = `99-meta/${name}`;
    await checkPath(root, source);
    try {
      if ((await fs.stat(path.join(root, ...source.split('/')))).isFile()) await consider(source, `system/${name}`);
    } catch (err) { if (err.code !== 'ENOENT') throw err; }
  }
  if (!apply) return { copies, conflicts };
  const copied = [];
  for (const item of copies) {
    await checkPath(root, item.source); await checkPath(root, item.target);
    const target = path.join(root, ...item.target.split('/'));
    await fs.mkdir(path.dirname(target), { recursive: true });
    try {
      await fs.copyFile(path.join(root, ...item.source.split('/')), target, constants.COPYFILE_EXCL);
      copied.push(item);
    } catch (err) { if (err.code === 'EEXIST') conflicts.push(item); else throw err; }
  }
  return { copies: copied, conflicts };
}
