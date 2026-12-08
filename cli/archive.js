import fs from 'node:fs/promises';
import { createReadStream, constants } from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';

async function digest(file) {
  const hash = createHash('sha256');
  for await (const chunk of createReadStream(file)) hash.update(chunk);
  return hash.digest('hex');
}

export async function archiveOriginal(root, channel, source, date = new Date()) {
  if (!/^[A-Za-z0-9][A-Za-z0-9_-]*$/.test(channel)) throw new Error('渠道只能包含字母、数字、连字符和下划线');
  const original = path.resolve(source);
  if (!(await fs.stat(original)).isFile()) throw new Error('原件不是文件');
  const originalHash = await digest(original);
  const day = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
  let directory = root;
  for (const part of ['data', '90-archive', 'imported-chats', `${channel}-${day}`]) {
    directory = path.join(directory, part);
    try { if ((await fs.lstat(directory)).isSymbolicLink()) throw new Error('归档路径不能包含符号链接'); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
  }
  await fs.mkdir(directory, { recursive: true });
  const name = path.basename(original), ext = path.extname(name), stem = name.slice(0, name.length - ext.length);
  for (let i = 1; i < 100000; i++) {
    const target = path.join(directory, i === 1 ? name : `${stem}-${i}${ext}`);
    try { await fs.copyFile(original, target, constants.COPYFILE_EXCL); }
    catch (error) {
      if (error.code !== 'EEXIST') throw error;
      const stat = await fs.lstat(target);
      if (stat.isFile() && !stat.isSymbolicLink() && await digest(target) === originalHash) return target;
      continue;
    }
    if (await digest(target) !== originalHash || await digest(original) !== originalHash) {
      await fs.unlink(target);
      throw new Error('复制期间原件发生变化，未保留不完整副本');
    }
    return target;
  }
  throw new Error('无法为原件创建不重复的归档副本');
}
