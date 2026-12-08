import fs from 'node:fs/promises';
import path from 'node:path';
import { inventory } from './search.js';

const grams = (text, n) => {
  const chars = Array.from(text), set = new Set();
  for (let i = 0; i + n <= chars.length; i++) set.add(chars.slice(i, i + n).join(''));
  return set;
};
const clean = text => text.replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]*`/g, '').replace(/\[\[([^\]|]+)(\|[^\]]+)?\]\]/g, '$1').replace(/[#>*_\-|\s]/g, '');
const title = text => text.replace(/^\d{4}-\d{2}-\d{2}-/, '').replace(/[（(].*?[）)]/g, '').toLowerCase().replace(/[^\p{L}\p{N}_]/gu, '');
const jaccard = (a, b) => {
  let intersection = 0;
  for (const item of a) if (b.has(item)) intersection++;
  return intersection / (a.size + b.size - intersection || 1);
};

export async function findDuplicates(root) {
  const scopes = ['data/45-learning', 'data/55-media', 'data/60-wiki'];
  const inventoryResult = await inventory(root, { scopes });
  const docs = [], errors = [...inventoryResult.errors];
  for (const entry of inventoryResult.entries) {
    if (entry.kind !== 'file' || !entry.path.toLowerCase().endsWith('.md')) continue;
    try {
      const data = new TextDecoder('utf8', { fatal: true }).decode(await fs.readFile(path.join(root, ...entry.path.split('/'))));
      const heading = data.split(/\r?\n/).find(line => line.startsWith('# '))?.slice(2).trim() || path.basename(entry.path, '.md');
      const body = clean(data), length = Array.from(body).length;
      if (length >= 200) docs.push({ path: entry.path, title: heading, length, body: grams(body, 5), name: grams(title(heading), 2) });
    } catch (error) { errors.push({ path: entry.path, error: error.code || '读取失败' }); }
  }
  const pairs = [];
  for (let i = 0; i < docs.length; i++) for (let j = i + 1; j < docs.length; j++) {
    const a = docs[i], b = docs[j], content = jaccard(a.body, b.body), names = jaccard(a.name, b.name);
    if (content >= 0.5 || (names >= 0.7 && content >= 0.15)) pairs.push({ first: a.path, second: b.path, content, title: names,
      suggested: a.length >= b.length ? a.path : b.path });
  }
  pairs.sort((a, b) => Math.max(b.content, b.title) - Math.max(a.content, a.title) || a.first.localeCompare(b.first));
  return { documents: docs.length, pairs, errors };
}
