import fs from 'node:fs/promises';
import path from 'node:path';

export const SCOPES = ['data/60-wiki', 'data/35-plans', 'data/30-life', 'data/20-health',
  'data/40-projects', 'data/45-learning', 'data/55-media', 'data/10-journal',
  'data/50-knowledge', 'data/00-inbox', 'data/90-archive'];
const sensitive = ['data/20-health', 'data/30-life/identity'];
const inside = (name, parent) => name === parent || name.startsWith(`${parent}/`);
export function isSensitive(name) { return sensitive.some(p => inside(name.toLowerCase(), p)); }
export function isDemo(name) {
  const s = name.toLowerCase();
  return inside(s, 'data/00-inbox/demo') || s === 'data/60-wiki/self/demo-profile.md';
}

export async function inventory(root, { includeSensitive = false, includeDemo = false, scopes = ['INDEX.md', ...SCOPES] } = {}) {
  const entries = [], errors = [];
  async function walk(rel) {
    if ((!includeSensitive && isSensitive(rel)) || (!includeDemo && isDemo(rel))) return;
    const full = path.join(root, ...rel.split('/'));
    try {
      const stat = await fs.lstat(full);
      if (stat.isSymbolicLink()) return;
      if (stat.isDirectory()) {
        entries.push({ path: rel, kind: 'directory' });
        for (const child of (await fs.readdir(full)).sort()) await walk(`${rel}/${child}`);
      } else if (stat.isFile() && !['.gitkeep', '.DS_Store'].includes(path.basename(rel))) {
        entries.push({ path: rel, kind: 'file', bytes: stat.size });
      }
    } catch (err) {
      if (err.code !== 'ENOENT') errors.push({ path: rel, error: err.code || '读取失败' });
    }
  }
  for (const rel of scopes) {
    if (typeof rel !== 'string' || path.isAbsolute(rel) || rel.split('/').includes('..') ||
        !['INDEX.md', ...SCOPES].some(p => inside(rel, p))) throw new Error('无效的检索范围');
    let ancestor = root;
    let blocked = false;
    for (const component of rel.split('/').slice(0, -1)) {
      ancestor = path.join(ancestor, component);
      try { if ((await fs.lstat(ancestor)).isSymbolicLink()) { blocked = true; break; } }
      catch (err) { if (err.code === 'ENOENT') { blocked = true; break; } throw err; }
    }
    if (!blocked) await walk(rel);
  }
  return { entries, errors };
}

export async function search(root, terms, options = {}) {
  if (!Array.isArray(terms) || !terms.length || terms.some(x => typeof x !== 'string' || !x.trim()))
    throw new Error('至少需要一个非空关键词');
  const limit = options.limit ?? 20;
  if (!Number.isInteger(limit) || limit < 1 || limit > 200) throw new Error('结果数量应为 1–200');
  const { entries, errors } = await inventory(root, options);
  const needles = terms.map(x => x.toLocaleLowerCase());
  const results = [];
  for (const entry of entries) {
    if (entry.kind !== 'file' || !/\.(md|txt)$/i.test(entry.path)) continue;
    let text;
    try { text = new TextDecoder('utf-8', { fatal: true }).decode(await fs.readFile(path.join(root, ...entry.path.split('/')))); }
    catch (e) { errors.push({ path: entry.path, error: e.code || '读取失败' }); continue; }
    const lines = text.split(/\r?\n/);
    if (options.source && !(entry.path + '\n' + lines.slice(0, 15).join('\n')).toLocaleLowerCase().includes(options.source.toLocaleLowerCase())) continue;
    let heading = '';
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      if (/^#{1,6}\s/.test(line)) heading = line;
      if (line.includes('<!-- whoami-message:')) continue;
      if (!needles.every(term => line.toLocaleLowerCase().includes(term))) continue;
      const context = `${entry.path}\n${heading}\n${line}`;
      if (options.date && !context.includes(options.date)) continue;
      const dates = context.match(/\b\d{4}-\d{2}-\d{2}\b/g) || [];
      if ((options.since || options.until) && !dates.some(d => (!options.since || d >= options.since) && (!options.until || d <= options.until))) continue;
      results.push({ path: entry.path, line: i + 1, heading, text: line, matched_dates: dates });
      if (results.length >= limit) return { results, errors, limit_reached: true };
    }
  }
  return { results, errors, limit_reached: false };
}
