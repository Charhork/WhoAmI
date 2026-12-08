import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import { createHash } from 'node:crypto';
import { promisify } from 'node:util';
import { execFile } from 'node:child_process';

const run = promisify(execFile);
const hooks = process.platform === 'win32' ? 'NUL' : '/dev/null';

async function git(root, args, { allowFailure = false } = {}) {
  try {
    const { stdout } = await run('git', ['-c', `core.hooksPath=${hooks}`, '-c', 'protocol.ext.allow=never', ...args], {
      cwd: root, encoding: 'utf8', maxBuffer: 16 * 1024 * 1024,
      env: { ...process.env, GIT_TERMINAL_PROMPT: '0', GIT_OPTIONAL_LOCKS: '0' },
      timeout: 120000, windowsHide: true
    });
    return { ok: true, stdout };
  } catch (err) {
    if (allowFailure && Number.isInteger(err.code)) return { ok: false, stdout: err.stdout || '' };
    throw new Error('Git 操作失败：请检查 Git、仓库和网络配置；个人资料未通过此工具上传。');
  }
}

async function digest(file) {
  const { createReadStream } = await import('node:fs');
  const hash = createHash('sha256');
  for await (const chunk of createReadStream(file)) hash.update(chunk);
  return hash.digest('hex');
}

async function verifyCopy(source, target, root) {
  const before = await fs.lstat(source), copy = await fs.lstat(target);
  if (before.isSymbolicLink()) {
    const link = await fs.readlink(source);
    const resolved = path.resolve(path.dirname(source), link);
    const relative = path.relative(root, resolved);
    if (path.isAbsolute(link) || relative === '..' || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative))
      throw new Error('备份包含指向项目外的符号链接，不能自动更新');
    if (!copy.isSymbolicLink() || link !== await fs.readlink(target)) throw new Error('备份符号链接校验失败');
  } else if (before.isDirectory()) {
    if (!copy.isDirectory()) throw new Error('备份目录校验失败');
    const entries = (await fs.readdir(source)).sort(), saved = (await fs.readdir(target)).sort();
    if (JSON.stringify(entries) !== JSON.stringify(saved)) throw new Error('备份目录发生变化');
    for (const name of entries) await verifyCopy(path.join(source, name), path.join(target, name), root);
  } else if (before.isFile()) {
    if (!copy.isFile() || before.size !== copy.size || await digest(source) !== await digest(target)) throw new Error('备份文件校验失败');
    const after = await fs.lstat(source);
    if (before.size !== after.size || before.mtimeMs !== after.mtimeMs) throw new Error('备份期间源文件发生变化');
  } else throw new Error('备份包含不支持的文件类型');
}

async function backup(root) {
  const parent = path.dirname(root), name = `${path.basename(root)}.whoami-backup-`;
  const target = await fs.mkdtemp(path.join(parent, name));
  await fs.cp(root, target, { recursive: true, dereference: false, verbatimSymlinks: true, errorOnExist: true, force: false });
  await verifyCopy(root, target, root);
  return target;
}

async function conflicts(root, head, target) {
  const changes = (await git(root, ['diff', '--name-only', '-z', '--no-renames', head, target, '--'])).stdout.split('\0').filter(Boolean);
  const tracked = new Set((await git(root, ['ls-files', '-z'])).stdout.split('\0').filter(Boolean));
  const dirty = new Set((await git(root, ['diff', '--name-only', '-z', '--no-renames', 'HEAD', '--'])).stdout.split('\0').filter(Boolean));
  const result = [];
  for (const name of changes) {
    if (dirty.has(name)) { result.push(name); continue; }
    let current = root;
    const parts = name.split('/');
    for (let i = 0; i < parts.length; i++) {
      current = path.join(current, parts[i]);
      try {
        const stat = await fs.lstat(current);
        if (stat.isSymbolicLink() || (i < parts.length - 1 && !stat.isDirectory()) ||
          (i === parts.length - 1 && !tracked.has(name))) { result.push(name); break; }
      } catch (err) { if (err.code !== 'ENOENT') throw err; break; }
    }
  }
  return { changes, conflicts: [...new Set(result)] };
}

// Only fast-forward a normal checkout. Never stage, commit, stash or push user data.
export async function updateProject(root, { makeBackup = backup } = {}) {
  root = await fs.realpath(root);
  const dotGit = await fs.lstat(path.join(root, '.git'));
  if (!dotGit.isDirectory() || dotGit.isSymbolicLink()) throw new Error('更新工具仅支持 .git 为目录的项目副本；请使用支持 Git 的其他 Agent 更新。');
  for (const name of ['MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply', 'index.lock']) {
    try { await fs.lstat(path.join(root, '.git', name)); return { status: 'in_progress', message: '已有 Git 操作未完成，未执行更新。' }; }
    catch (err) { if (err.code !== 'ENOENT') throw err; }
  }
  const top = (await git(root, ['rev-parse', '--show-toplevel'])).stdout.trim();
  if (await fs.realpath(top) !== root) throw new Error('项目目录不是 Git 仓库根目录');
  const branch = (await git(root, ['symbolic-ref', '--quiet', '--short', 'HEAD'], { allowFailure: true }));
  if (!branch.ok) throw new Error('当前没有活动分支，不能自动更新');
  const remote = await git(root, ['rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{upstream}'], { allowFailure: true });
  if (!remote.ok) throw new Error('当前分支没有上游，请先配置 Git 上游');
  await git(root, ['fetch', '--no-tags', '--no-recurse-submodules']);
  const head = (await git(root, ['rev-parse', 'HEAD'])).stdout.trim();
  const target = (await git(root, ['rev-parse', '@{upstream}'])).stdout.trim();
  if (head === target) return { status: 'current', head, target, message: 'Git 代码已是最新；档案迁移状态未由此工具检查。' };
  if (!(await git(root, ['merge-base', '--is-ancestor', head, target], { allowFailure: true })).ok)
    return { status: 'diverged', head, target, message: '本地分支不能快进，需使用其他支持 Git 的 Agent 检查。' };
  let inspection = await conflicts(root, head, target);
  if (inspection.conflicts.length) return { status: 'conflict', head, target, conflicts: inspection.conflicts };
  // A changed migration recipe may require arbitrary transformations that this tool cannot perform.
  if (inspection.changes.some(name => name.startsWith('docs/migrations/') || name.startsWith('system/templates/') || name.startsWith('data/') || name === 'INDEX.md'))
    return { status: 'migration_required', head, target, message: '更新涉及档案模板或迁移说明，请使用支持 Git 的 Agent 按说明更新。' };
  const backupPath = await makeBackup(root);
  if ((await git(root, ['rev-parse', 'HEAD'])).stdout.trim() !== head ||
      (await git(root, ['rev-parse', '@{upstream}'])).stdout.trim() !== target)
    return { status: 'changed', head, target, backupPath, message: '备份期间版本发生变化，未执行更新。' };
  inspection = await conflicts(root, head, target);
  if (inspection.conflicts.length) return { status: 'conflict', head, target, backupPath, conflicts: inspection.conflicts };
  const merged = await git(root, ['merge', '--ff-only', '--no-edit', target], { allowFailure: true });
  if (!merged.ok) return { status: 'failed', head, target, backupPath, message: 'Git 未能完成快进，请检查工作区；备份已保留。' };
  const after = (await git(root, ['rev-parse', 'HEAD'])).stdout.trim();
  if (after !== target) return { status: 'failed', head, target, backupPath, message: '更新后版本校验失败，请检查备份。' };
  const dependenciesChanged = inspection.changes.some(name => ['package.json', 'package-lock.json', 'extensions/pi/package.json', 'extensions/pi/package-lock.json'].includes(name));
  return { status: 'updated', head, target, backupPath, restart: true, dependenciesChanged };
}
