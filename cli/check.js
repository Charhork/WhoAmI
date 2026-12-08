import fs from 'node:fs/promises';
import path from 'node:path';
import { inventory } from './search.js';

export async function checkStructure(root, { includeSensitive = false, includeDemo = false } = {}) {
  const listed = await inventory(root, { includeSensitive, includeDemo });
  const docs = new Map(), errors = [...listed.errors];
  for (const entry of listed.entries) {
    if (entry.kind !== 'file' || !entry.path.toLowerCase().endsWith('.md')) continue;
    try {
      const bytes = await fs.readFile(path.join(root, ...entry.path.split('/')));
      const text = new TextDecoder('utf8', { fatal: true }).decode(bytes);
      if (text.includes('\ufffd') && !entry.path.startsWith('data/00-inbox/') && !entry.path.startsWith('data/90-archive/'))
        errors.push({ path: entry.path, error: '包含乱码替换字符' });
      docs.set(entry.path, text);
    } catch (error) { errors.push({ path: entry.path, error: error.code || '不是有效 UTF-8' }); }
  }
  const byStem = new Map(), references = new Set(), broken = [], ambiguous = [];
  for (const name of docs.keys()) {
    const stem = path.posix.basename(name, '.md');
    const files = byStem.get(stem) || []; files.push(name); byStem.set(stem, files);
  }
  for (const [name, text] of docs) {
    const plain = text.replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]*`/g, '');
    for (const match of plain.matchAll(/\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]/g)) {
      const target = match[1].trim(); if (!target || target.includes('...')) continue;
      const stem = path.posix.basename(target.replace(/\.md$/i, ''));
      const candidates = byStem.get(stem) || [];
      if (!candidates.length) broken.push({ path: name, target });
      else if (candidates.length > 1) ambiguous.push({ path: name, target, candidates });
      else references.add(candidates[0]);
    }
  }
  const orphans = [...docs.keys()].filter(name => name.startsWith('data/') && !references.has(name) &&
    !['data/00-inbox/', 'data/10-journal/', 'data/90-archive/'].some(prefix => name.startsWith(prefix)) &&
    path.posix.basename(name).toLowerCase() !== 'readme.md');
  return { documents: docs.size, broken, ambiguous, orphans, errors };
}
