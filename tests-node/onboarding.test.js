import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { PassThrough, Writable } from 'node:stream';
import { configureFirstRun, ensureDependencies, terminalQuestions } from '../cli/onboarding.js';

async function fixture(t) {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-onboarding-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  return root;
}
function output() { let text = ''; return { stream: { write(value) { text += value; } }, read: () => text }; }

test('首次启动只安装缺失的依赖', async t => {
  const root = await fixture(t), npmCli = path.join(root, 'npm.js'), calls = [];
  await fs.writeFile(npmCli, '');
  await ensureDependencies(root, { npmCli, install: async (...args) => calls.push(args), output: output().stream });
  assert.equal(calls.length, 2);
  assert.deepEqual(calls[1][1].slice(-2), ['--prefix', 'extensions/pi']);
  assert.ok(calls.every(call => call[1].includes('--ignore-scripts')));
});

test('首次设置验证后保存模型和密钥，不输出密钥', async t => {
  const root = await fixture(t), printed = output();
  const answers = ['https://example.invalid/v1/chat/completions', 'model', 'private-secret'];
  const asked = [];
  const validate = async (_root, env) => ({ endpoint: env.WHOAMI_CHAT_ENDPOINT, modelId: env.WHOAMI_CHAT_MODEL });
  await configureFirstRun(root, { ask: async (label, opts) => { asked.push(opts); return answers.shift(); }, validate, env: {}, output: printed.stream });
  const config = JSON.parse(await fs.readFile(path.join(root, 'system/chat-model.json')));
  const secret = JSON.parse(await fs.readFile(path.join(root, 'system/chat-secret.json')));
  assert.equal(config.model, 'model'); assert.equal(secret.key, 'private-secret');
  assert.equal(secret.endpoint, config.endpoint); assert.deepEqual(asked[2], { secret: true });
  assert.ok(!printed.read().includes('private-secret'));
});

test('补全已有配置时保留自定义字段和已有密钥', async t => {
  const root = await fixture(t), system = path.join(root, 'system'); await fs.mkdir(system);
  await fs.writeFile(path.join(system, 'chat-model.json'), JSON.stringify({ model: 'existing', custom: 123 }));
  const originalSecret = JSON.stringify({ endpoint: 'http://localhost/v1/chat/completions', key: 'unchanged' });
  await fs.writeFile(path.join(system, 'chat-secret.json'), originalSecret);
  const questions = [];
  const validate = async () => ({});
  await configureFirstRun(root, { ask: async label => { questions.push(label); return 'http://localhost/v1/chat/completions'; }, validate, env: {}, output: output().stream });
  const config = JSON.parse(await fs.readFile(path.join(system, 'chat-model.json')));
  assert.equal(config.model, 'existing'); assert.equal(config.custom, 123);
  assert.equal(await fs.readFile(path.join(system, 'chat-secret.json'), 'utf8'), originalSecret);
  assert.equal(questions.length, 1);
});

test('修改模型时保留未修改的配置，支持替换密钥', async t => {
  const root = await fixture(t), system = path.join(root, 'system'); await fs.mkdir(system);
  const endpoint = 'https://example.invalid/v1/chat/completions';
  await fs.writeFile(path.join(system, 'chat-model.json'), JSON.stringify({ endpoint, model: 'old', custom: 123 }));
  await fs.writeFile(path.join(system, 'chat-secret.json'), JSON.stringify({ endpoint, key: 'old-secret' }));
  const answers = ['', 'new-model', 'new-secret'];
  await configureFirstRun(root, { ask: async () => answers.shift(), validate: async () => ({}), env: {}, output: output().stream, edit: true });
  const config = JSON.parse(await fs.readFile(path.join(system, 'chat-model.json')));
  const secret = JSON.parse(await fs.readFile(path.join(system, 'chat-secret.json')));
  assert.equal(config.endpoint, endpoint); assert.equal(config.model, 'new-model'); assert.equal(config.custom, 123);
  assert.equal(secret.key, 'new-secret');
});

test('模型地址无效时不保存配置或密钥', async t => {
  const root = await fixture(t), values = ['invalid', 'model'];
  await assert.rejects(configureFirstRun(root, { ask: async () => values.shift(), validate: async () => { throw new Error('地址无效'); }, env: {}, output: output().stream }), /地址无效/);
  await assert.rejects(fs.stat(path.join(root, 'system/chat-model.json')), { code: 'ENOENT' });
  await assert.rejects(fs.stat(path.join(root, 'system/chat-secret.json')), { code: 'ENOENT' });
});

test('终端密钥输入不显示在输出中', async () => {
  const input = new PassThrough(); input.isTTY = true; input.setRawMode = () => {};
  let shown = '';
  const out = new Writable({ write(chunk, _, done) { shown += chunk.toString(); done(); } });
  out.isTTY = true; out.columns = 80;
  const questions = terminalQuestions(input, out);
  const pending = questions.ask('密钥：', { secret: true });
  input.write('hidden-secret\r');
  assert.equal(await pending, 'hidden-secret'); questions.close();
  assert.ok(shown.includes('密钥：')); assert.ok(!shown.includes('hidden-secret'));
});
