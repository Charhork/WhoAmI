import fs from 'node:fs/promises';
import path from 'node:path';
import { constants } from 'node:fs';

const names = ['chatgpt-sample.zip', 'claude-sample.zip', 'doubao-sample.md'];

export async function demo(root, { clean = false } = {}) {
  const source = path.join(root, 'samples'), target = path.join(root, 'data', '00-inbox', 'demo');
  for (const candidate of [path.join(root, 'data'), path.join(root, 'data', '00-inbox'), target]) {
    try { if ((await fs.lstat(candidate)).isSymbolicLink()) throw new Error('演示目录不能包含符号链接'); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
  }
  const entries = [];
  for (const name of names) {
    const from = path.join(source, name), to = path.join(target, `demo-${name}`);
    const expected = await fs.readFile(from);
    try {
      const stat = await fs.lstat(to);
      if (!stat.isFile() || stat.isSymbolicLink() || !(await fs.readFile(to)).equals(expected)) throw new Error(`演示文件已修改，保留原文件：${to}`);
      entries.push({ from, to, exists: true, expected });
    } catch (error) {
      if (error.code === 'ENOENT') entries.push({ from, to, exists: false, expected });
      else throw error;
    }
  }
  let count = 0;
  if (clean) {
    for (const entry of entries.filter(item => item.exists)) {
      if (!(await fs.readFile(entry.to)).equals(entry.expected) || (await fs.lstat(entry.to)).isSymbolicLink()) throw new Error('演示文件已变化，停止清理');
      await fs.unlink(entry.to); count++;
    }
  } else {
    await fs.mkdir(target, { recursive: true });
    for (const entry of entries.filter(item => !item.exists)) {
      try { await fs.copyFile(entry.from, entry.to, constants.COPYFILE_EXCL); count++; }
      catch (error) { if (error.code !== 'EEXIST') throw error; throw new Error(`目标已存在，保留原文件：${entry.to}`); }
    }
  }
  return { count };
}
