import fs from 'node:fs/promises';
import { createReadStream, createWriteStream } from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { Transform } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import yazl from 'yazl';
import { withZip, readEntry, safeZipName } from './zip.js';

const names = ['00-inbox', '10-journal', '20-health', '30-life', '35-plans', '40-projects', '45-learning', '50-knowledge', '55-media', '60-wiki', '90-archive'];
const dirs = [...names.map(name => `data/${name}`), ...names, 'system/rules', 'system/templates', 'system/logs', 'system/reports',
  'system/pi-sessions', '99-meta/rules', '99-meta/templates', '99-meta/logs', '99-meta/reports', '.agents/skills'];
const files = ['INDEX.md', 'AGENTS.md', 'system/config.json', 'system/embedding.json', 'system/tools/chatexport/state.json',
  'system/local-import-state.json',
  'system/tools/chatexport/core/watch-state.json', 'system/tools/doubao/state.json', '99-meta/config.json', '99-meta/embedding.json',
  '99-meta/tools/chatexport/state.json', '99-meta/tools/chatexport/core/watch-state.json', '99-meta/tools/doubao/state.json'];
const manifestName = 'whoami-backup-manifest.json';
const permitted = name => files.includes(name) || dirs.some(prefix => name.startsWith(`${prefix}/`));

async function rejectSymlink(root, rel) {
  let current = root;
  for (const part of rel.split('/')) {
    current = path.join(current, part);
    try { if ((await fs.lstat(current)).isSymbolicLink()) throw new Error(`备份路径不能包含符号链接：${rel}`); }
    catch (error) { if (error.code === 'ENOENT') return false; throw error; }
  }
  return true;
}

async function sourceFiles(root) {
  const result = [];
  async function walk(rel) {
    if (!await rejectSymlink(root, rel)) return;
    for (const entry of (await fs.readdir(path.join(root, ...rel.split('/')), { withFileTypes: true })).sort((a, b) => a.name.localeCompare(b.name))) {
      const child = `${rel}/${entry.name}`;
      if (entry.isSymbolicLink()) throw new Error(`备份路径不能包含符号链接：${child}`);
      if (entry.isDirectory()) await walk(child);
      else if (entry.isFile()) result.push(child);
      else throw new Error(`不支持的文件类型：${child}`);
    }
  }
  for (const dir of dirs) await walk(dir);
  for (const file of files) if (await rejectSymlink(root, file)) {
    const stat = await fs.stat(path.join(root, ...file.split('/')));
    if (stat.isFile()) result.push(file);
  }
  return result;
}

export async function createBackup(root, target) {
  const realRoot = await fs.realpath(root);
  const destination = path.resolve(target);
  const realDestination = path.join(await fs.realpath(path.dirname(destination)), path.basename(destination));
  const relative = path.relative(realRoot, realDestination);
  if (!relative || (!relative.startsWith(`..${path.sep}`) && relative !== '..' && !path.isAbsolute(relative))) throw new Error('请将备份保存到项目目录之外');
  const sources = await sourceFiles(root), hashes = {};
  const handle = await fs.open(destination, 'wx', 0o600);
  const output = createWriteStream(destination, { fd: handle.fd, autoClose: false });
  const zip = new yazl.ZipFile();
  const completion = pipeline(zip.outputStream, output);
  completion.catch(() => {}); // The output can fail while an input stream is still being read.
  try {
    for (const rel of sources) {
      await rejectSymlink(root, rel);
      const full = path.join(root, ...rel.split('/'));
      const before = await fs.stat(full, { bigint: true });
      const digest = createHash('sha256');
      const hashing = new Transform({ transform(chunk, encoding, callback) { digest.update(chunk); callback(null, chunk); } });
      zip.addReadStream(hashing, rel, { size: Number(before.size) });
      await pipeline(createReadStream(full), hashing);
      const after = await fs.stat(full, { bigint: true });
      if (before.size !== after.size || before.mtimeNs !== after.mtimeNs) throw new Error(`备份期间文件发生变化：${rel}`);
      hashes[rel] = digest.digest('hex');
    }
    zip.addBuffer(Buffer.from(JSON.stringify({ version: 1, files: hashes })), manifestName);
    zip.end();
    await completion;
    await handle.close();
    return { count: sources.length };
  } catch (error) {
    zip.outputStream.destroy(); output.destroy();
    await completion.catch(() => {});
    await handle.close().catch(() => {});
    await fs.unlink(destination).catch(() => {});
    throw error;
  }
}

function nextEntry(zip) {
  return new Promise((resolve, reject) => {
    const cleanup = () => { zip.off('entry', onEntry); zip.off('end', onEnd); zip.off('error', onError); };
    const onEntry = entry => { cleanup(); resolve(entry); }, onEnd = () => { cleanup(); resolve(null); }, onError = error => { cleanup(); reject(error); };
    zip.once('entry', onEntry); zip.once('end', onEnd); zip.once('error', onError); zip.readEntry();
  });
}

async function inspectZip(file) {
  return withZip(file, async zip => {
    const observed = new Map(), seen = new Set(); let manifest;
    for (let entry; (entry = await nextEntry(zip));) {
      const name = entry.fileName;
      if (!safeZipName(name) || (!permitted(name) && name !== manifestName) || seen.has(name.toLowerCase()) ||
          /\/$/.test(name) || ((entry.externalFileAttributes >>> 16) & 0o170000) === 0o120000) throw new Error(`备份包含不安全或重复路径：${name}`);
      seen.add(name.toLowerCase());
      if (name === manifestName) {
        try { manifest = JSON.parse((await readEntry(zip, entry, 16 * 1024 * 1024)).toString('utf8')); }
        catch { throw new Error('备份清单无效'); }
      } else {
        const stream = await zip.openReadStreamPromise(entry), digest = createHash('sha256');
        for await (const chunk of stream) digest.update(chunk);
        observed.set(name, digest.digest('hex'));
      }
    }
    if (manifest?.version !== 1 || !manifest.files || typeof manifest.files !== 'object' || Array.isArray(manifest.files) || Object.keys(manifest.files).length !== observed.size)
      throw new Error('备份清单与内容不一致');
    for (const [name, digest] of observed) if (manifest.files[name] !== digest) throw new Error(`备份校验失败：${name}`);
    return observed;
  });
}

export async function verifyBackup(file) { return [...(await inspectZip(file)).keys()].sort(); }

export async function restoreBackup(file, destination) {
  const hashes = await inspectZip(file);
  const target = path.resolve(destination);
  await fs.mkdir(target, { mode: 0o700 });
  let count = 0;
  await withZip(file, async zip => {
    for (let entry; (entry = await nextEntry(zip));) {
      const name = entry.fileName;
      if (name === manifestName) continue;
      if (!hashes.has(name) || !safeZipName(name)) throw new Error('备份内容已变化，恢复未完成');
      const targetFile = path.join(target, ...name.split('/'));
      await fs.mkdir(path.dirname(targetFile), { recursive: true, mode: 0o700 });
      const handle = await fs.open(targetFile, 'wx', 0o600), digest = createHash('sha256');
      const hashing = new Transform({ transform(chunk, encoding, callback) { digest.update(chunk); callback(null, chunk); } });
      try {
        await pipeline(await zip.openReadStreamPromise(entry), hashing, createWriteStream(targetFile, { fd: handle.fd, autoClose: false }));
      } finally { await handle.close(); }
      if (digest.digest('hex') !== hashes.get(name)) throw new Error(`恢复时校验失败：${name}`);
      hashes.delete(name); count++;
    }
  });
  if (hashes.size) throw new Error('备份内容已变化，恢复未完成');
  return { count };
}
