import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import { execFileSync } from 'node:child_process';
import { updateProject } from '../cli/update.js';
let makeTools;
try { ({ makeTools } = await import('../extensions/pi/archive-tools.js')); }
catch (error) { if (error.code !== 'ERR_MODULE_NOT_FOUND') throw error; }

function git(cwd, ...args) {
  return execFileSync('git', args, { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'],
    env: { ...process.env, GIT_TERMINAL_PROMPT: '0', GIT_CONFIG_NOSYSTEM: '1' } }).trim();
}

async function put(root, name, content) {
  const file = path.join(root, name);
  await fs.mkdir(path.dirname(file), { recursive: true });
  await fs.writeFile(file, content);
}

async function fixture(t) {
  const tmp = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-update-test-'));
  t.after(() => fs.rm(tmp, { recursive: true, force: true }));
  const remote = path.join(tmp, 'remote.git'), publisher = path.join(tmp, 'publisher'), user = path.join(tmp, 'user');
  await fs.mkdir(publisher);
  git(tmp, 'init', '--bare', remote);
  git(publisher, 'init', '-b', 'main');
  git(publisher, 'config', 'user.name', 'Test'); git(publisher, 'config', 'user.email', 'test@example.invalid');
  await put(publisher, 'README.md', 'old');
  await put(publisher, 'data/60-wiki/self/current.md', 'empty template');
  await put(publisher, '.gitignore', 'data/private/\nsystem/chat-secret.json\n');
  git(publisher, 'add', '.'); git(publisher, 'commit', '-m', 'initial');
  git(publisher, 'remote', 'add', 'origin', remote); git(publisher, 'push', '-u', 'origin', 'main');
  git(tmp, 'clone', '-b', 'main', remote, user);
  return { tmp, publisher, user };
}

async function publish(root, message = 'update') {
  git(root, 'add', '.'); git(root, 'commit', '-m', message); git(root, 'push');
}

test('安全快进并完整备份被忽略的个人文件', async t => {
  const { publisher, user } = await fixture(t);
  await put(user, 'data/private/note.md', 'private content');
  await put(user, 'system/chat-secret.json', 'secret');
  await put(publisher, 'README.md', 'new'); await publish(publisher);
  const result = await updateProject(user);
  assert.equal(result.status, 'updated');
  assert.equal(await fs.readFile(path.join(user, 'README.md'), 'utf8'), 'new');
  assert.equal(await fs.readFile(path.join(user, 'data/private/note.md'), 'utf8'), 'private content');
  assert.equal(await fs.readFile(path.join(result.backupPath, 'data/private/note.md'), 'utf8'), 'private content');
  assert.equal(await fs.readFile(path.join(result.backupPath, 'system/chat-secret.json'), 'utf8'), 'secret');
  assert.equal(git(result.backupPath, 'rev-parse', 'HEAD'), result.head);
  assert.equal(git(user, 'rev-parse', 'HEAD'), result.target);
  assert.equal((await updateProject(user)).status, 'current');
});

test('已跟踪的个人档案与上游冲突时保留原件并停止', async t => {
  const { publisher, user } = await fixture(t);
  const file = 'data/60-wiki/self/current.md';
  await put(user, file, 'personal'); await put(publisher, file, 'new template'); await publish(publisher);
  const head = git(user, 'rev-parse', 'HEAD');
  const result = await updateProject(user);
  assert.equal(result.status, 'conflict'); assert.deepEqual(result.conflicts, [file]);
  assert.equal(await fs.readFile(path.join(user, file), 'utf8'), 'personal');
  assert.equal(git(user, 'rev-parse', 'HEAD'), head);
});

test('上游新增文件与被忽略的本地文件冲突时停止', async t => {
  const { publisher, user } = await fixture(t);
  await put(user, 'data/private/note.md', 'personal');
  await put(publisher, 'data/private/note.md', 'public');
  git(publisher, 'add', '-f', 'data/private/note.md'); git(publisher, 'commit', '-m', 'add'); git(publisher, 'push');
  const result = await updateProject(user);
  assert.equal(result.status, 'conflict');
  assert.equal(await fs.readFile(path.join(user, 'data/private/note.md'), 'utf8'), 'personal');
});

test('需要新迁移说明的更新不会被误报为已完成', async t => {
  const { publisher, user } = await fixture(t);
  await put(publisher, 'docs/migrations/v2.md', 'migration'); await publish(publisher);
  const head = git(user, 'rev-parse', 'HEAD');
  const result = await updateProject(user);
  assert.equal(result.status, 'migration_required'); assert.equal(git(user, 'rev-parse', 'HEAD'), head);
});

test('上游改动档案模板时等待迁移而不是直接快进', async t => {
  const { publisher, user } = await fixture(t);
  await put(publisher, 'data/60-wiki/self/current.md', 'changed template'); await publish(publisher);
  const head = git(user, 'rev-parse', 'HEAD');
  assert.equal((await updateProject(user)).status, 'migration_required');
  assert.equal(git(user, 'rev-parse', 'HEAD'), head);
  assert.equal(await fs.readFile(path.join(user, 'data/60-wiki/self/current.md'), 'utf8'), 'empty template');
});

test('已有中断的 Git 操作时不执行更新', async t => {
  const { publisher, user } = await fixture(t);
  await put(publisher, 'README.md', 'new'); await publish(publisher);
  const head = git(user, 'rev-parse', 'HEAD');
  await put(user, '.git/MERGE_HEAD', head);
  assert.equal((await updateProject(user)).status, 'in_progress');
  assert.equal(git(user, 'rev-parse', 'HEAD'), head);
  assert.equal(await fs.readFile(path.join(user, 'README.md'), 'utf8'), 'old');
});

test('Pi 更新工具不向远程模型泄露未经允许的冲突路径', { skip: !makeTools }, async t => {
  const { publisher, user } = await fixture(t);
  const file = 'data/60-wiki/self/current.md';
  await put(user, file, 'personal'); await put(publisher, file, 'new template'); await publish(publisher);
  const tools = makeTools({ root: user, access: { demo: false }, isRemote: true, consent: async () => false });
  const update = tools.find(tool => tool.name === 'whoami_update');
  const result = JSON.parse((await update.execute('', {})).content[0].text);
  assert.equal(result.status, 'conflict'); assert.equal(result.conflicts, undefined);
  assert.equal(await fs.readFile(path.join(user, file), 'utf8'), 'personal');
});

test('备份失败时不会修改工作区或推进提交', async t => {
  const { publisher, user } = await fixture(t);
  await put(publisher, 'README.md', 'new'); await publish(publisher);
  const head = git(user, 'rev-parse', 'HEAD');
  await assert.rejects(updateProject(user, { makeBackup: async () => { throw new Error('备份失败'); } }), /备份失败/);
  assert.equal(git(user, 'rev-parse', 'HEAD'), head);
  assert.equal(await fs.readFile(path.join(user, 'README.md'), 'utf8'), 'old');
});
