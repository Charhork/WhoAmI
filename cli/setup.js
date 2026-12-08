import fs from 'node:fs/promises';
import path from 'node:path';

const directories = ['data/00-inbox/chats', 'data/00-inbox/demo', 'data/10-journal/notes', 'data/10-journal/reviews',
  'data/20-health/symptoms', 'data/20-health/checkups', 'data/20-health/visits', 'data/30-life/people',
  'data/30-life/identity', 'data/30-life/devices', 'data/30-life/finance', 'data/35-plans', 'data/40-projects',
  'data/45-learning', 'data/50-knowledge', 'data/55-media', 'data/60-wiki/self', 'data/60-wiki/playbooks',
  'data/60-wiki/answers', 'data/90-archive/imported-chats', 'system/rules', 'system/tools', 'system/logs'];

export async function setup(root, { check = false } = {}) {
  const missing = [];
  for (const rel of directories) {
    let current = root;
    for (const component of rel.split('/')) {
      current = path.join(current, component);
      try { if ((await fs.lstat(current)).isSymbolicLink()) throw new Error(`目录不能是符号链接：${rel}`); }
      catch (error) { if (error.code !== 'ENOENT') throw error; }
    }
    try { if (!(await fs.stat(current)).isDirectory()) throw new Error(`路径不是目录：${rel}`); }
    catch (error) {
      if (error.code !== 'ENOENT') throw error;
      missing.push(rel);
      if (!check) await fs.mkdir(current, { recursive: true });
    }
  }
  const legacy = [];
  for (const name of ['00-inbox', '10-journal', '20-health', '30-life', '35-plans', '40-projects', '45-learning', '50-knowledge', '55-media', '60-wiki', '90-archive', '99-meta']) {
    try { if ((await fs.lstat(path.join(root, name))).isDirectory()) legacy.push(name); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
  }
  return { missing, legacy };
}
