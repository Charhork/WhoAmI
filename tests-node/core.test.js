import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import http from 'node:http';
import { execFileSync, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { inventory, search } from '../cli/search.js';
import { migrate } from '../cli/migrate.js';
import { isPrivatePath } from '../system/tools/check-staged-privacy.js';
import { demo } from '../cli/demo.js';

let extension;
try {
  extension = { ...await import('../extensions/pi/archive-tools.js'), ...await import('../extensions/pi/session.js') };
} catch (error) {
  if (error.code !== 'ERR_MODULE_NOT_FOUND' || !/typebox|@earendil-works\/pi-coding-agent/.test(error.message)) throw error;
}

async function fixture(t) {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-node-test-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, 'system/rules'), { recursive: true });
  await fs.writeFile(path.join(root, 'AGENTS.md'), '使用规则');
  await fs.writeFile(path.join(root, 'system/rules/first-run.md'), '首次建档规则');
  return root;
}
async function put(root, name, text) {
  const file = path.join(root, name); await fs.mkdir(path.dirname(file), { recursive: true }); await fs.writeFile(file, text);
}

test('本地检索保留路径与行号，默认排除敏感和演示目录', async t => {
  const root = await fixture(t);
  await put(root, 'data/60-wiki/self/current.md', '# 标题\n喜欢乌龙茶\n');
  await put(root, 'data/20-health/private.md', '乌龙茶');
  await put(root, 'data/00-inbox/demo/fake.md', '乌龙茶');
  const found = await search(root, ['乌龙茶']);
  assert.deepEqual(found.results.map(x => [x.path, x.line]), [['data/60-wiki/self/current.md', 2]]);
  assert.equal((await search(root, ['乌龙茶'], { includeSensitive: true, includeDemo: true })).results.length, 3);
  assert.ok(!(await inventory(root)).entries.some(x => x.path.includes('private.md')));
});

test('档案工具拒绝越界、敏感内容和历史改写；远程读取需同意', { skip: !extension }, async t => {
  const { makeTools, resolvePath } = extension;
  const root = await fixture(t);
  await put(root, 'data/10-journal/notes/a.md', '历史');
  await assert.rejects(resolvePath(root, '../elsewhere', { write: true }));
  await assert.rejects(resolvePath(root, 'data/20-health/private.md'));
  const tools = makeTools({ root, access: { sensitive: false, demo: false }, isRemote: true, consent: async () => false });
  const read = tools.find(x => x.name === 'whoami_read');
  const write = tools.find(x => x.name === 'whoami_write');
  await assert.rejects(read.execute('', { path: 'data/10-journal/notes/a.md' }), /未允许/);
  await assert.rejects(write.execute('', { path: 'data/10-journal/notes/a.md', mode: 'replace', content: '覆盖', reason: 'test' }), /只能追加/);
  assert.equal(await fs.readFile(path.join(root, 'data/10-journal/notes/a.md'), 'utf8'), '历史');
});

test('演示模式不能读取真实档案或写入真实画像', { skip: !extension }, async t => {
  const root = await fixture(t);
  await put(root, 'data/60-wiki/self/current.md', '真实记录');
  await put(root, 'data/00-inbox/demo/sample.md', '示例记录');
  const tools = extension.makeTools({ root, access: { sensitive: false, demo: true }, isRemote: false, consent: async () => true });
  const get = name => tools.find(item => item.name === name);
  await assert.rejects(get('whoami_read').execute('', { path: 'data/60-wiki/self/current.md' }), /演示模式/);
  await assert.rejects(get('whoami_write').execute('', { path: 'data/60-wiki/self/current.md', mode: 'replace', content: '虚构', reason: '演示' }), /演示模式/);
  const entries = JSON.parse((await get('whoami_inventory').execute('', {})).content[0].text).entries;
  assert.ok(entries.some(item => item.path.endsWith('sample.md')));
  assert.ok(!entries.some(item => item.path.endsWith('current.md')));
  await get('whoami_write').execute('', { path: 'data/60-wiki/self/DEMO-profile.md', mode: 'create', content: '虚构', reason: '演示' });
  assert.equal(await fs.readFile(path.join(root, 'data/60-wiki/self/current.md'), 'utf8'), '真实记录');
});

test('首次创建和追加状态或画像时必须得到用户确认', { skip: !extension }, async t => {
  const root = await fixture(t);
  const tools = extension.makeTools({ root, access: { sensitive: false, demo: false }, isRemote: false, consent: async () => false });
  const write = tools.find(item => item.name === 'whoami_write');
  for (const [name, mode] of [['data/35-plans/values.md', 'create'], ['data/60-wiki/self/current.md', 'append']]) {
    await assert.rejects(write.execute('', { path: name, mode, content: '待确认的候选', reason: '建档' }), /未确认/);
    await assert.rejects(fs.stat(path.join(root, name)), { code: 'ENOENT' });
  }
});

test('模型接口重定向不会把对话发送到新地址', { skip: !extension }, async t => {
  const root = await fixture(t); let forwarded = false;
  const destination = http.createServer((req, res) => { forwarded = true; res.end(); });
  await new Promise(resolve => destination.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => destination.close(resolve)));
  const redirect = http.createServer((req, res) => { res.writeHead(307, { Location: `http://127.0.0.1:${destination.address().port}/other` }); res.end(); });
  await new Promise(resolve => redirect.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => redirect.close(resolve)));
  const session = await extension.createSession({ root, consent: async () => true, access: { sensitive: false, demo: false },
    config: { baseUrl: `http://127.0.0.1:${redirect.address().port}/v1`, modelId: 'fake', key: 'fake', isRemote: false } });
  try {
    await session.prompt('私人测试内容');
    assert.equal(session.messages.at(-1).stopReason, 'error');
    assert.equal(forwarded, false);
  } finally { session.dispose(); }
});

test('提交前检查覆盖已跟踪的个人模板及会话文件', () => {
  assert.equal(isPrivatePath('data/60-wiki/self/current.md'), true);
  assert.equal(isPrivatePath('data/20-health/profile.md'), true);
  assert.equal(isPrivatePath('INDEX.md'), true);
  assert.equal(isPrivatePath('system/pi-sessions/example.jsonl'), true);
  assert.equal(isPrivatePath('extensions/pi/session.js'), false);
});

test('提交前检查实际阻止暂存个人档案', async t => {
  const root = await fixture(t);
  execFileSync('git', ['init', '-q', root]);
  await put(root, 'data/60-wiki/self/current.md', '临时测试内容');
  execFileSync('git', ['add', 'data/60-wiki/self/current.md'], { cwd: root });
  const script = fileURLToPath(new URL('../system/tools/check-staged-privacy.js', import.meta.url));
  const env = { ...process.env }; delete env.WHOAMI_ALLOW_PERSONAL_STAGED;
  const result = spawnSync(process.execPath, [script], { cwd: root, encoding: 'utf8', env });
  assert.equal(result.status, 1);
  assert.match(result.stderr, /提交已停止/);
  assert.doesNotMatch(result.stderr, /临时测试内容/);
});

test('Pi 可按需保存和恢复本机对话，并加载项目工作流', { skip: !extension }, async t => {
  const root = await fixture(t);
  await put(root, '.agents/skills/workflow/SKILL.md', '---\nname: workflow\ndescription: 测试工作流\n---\n请按规则整理');
  const server = http.createServer(async (req, res) => {
    let data = ''; for await (const chunk of req) data += chunk;
    res.writeHead(200, { 'Content-Type': 'text/event-stream' });
    const response = { id: 'test', object: 'chat.completion.chunk', model: 'fake', choices: [{ index: 0, delta: { role: 'assistant', content: '收到' }, finish_reason: 'stop' }] };
    res.end(`data: ${JSON.stringify(response)}\n\ndata: [DONE]\n\n`);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const config = { baseUrl: `http://127.0.0.1:${server.address().port}/v1`, modelId: 'fake', key: 'fake', isRemote: false };
  const opts = { root, config, access: { sensitive: false, demo: false }, consent: async () => true };
  const session = await extension.createSession({ ...opts, persistence: 'save' });
  try {
    assert.match(session.systemPrompt, /测试工作流/);
    await session.prompt('保存测试会话');
  } finally { session.dispose(); }
  const resumed = await extension.createSession({ ...opts, persistence: 'resume' });
  try { assert.ok(resumed.messages.some(message => message.role === 'user' && JSON.stringify(message).includes('保存测试会话'))); }
  finally { resumed.dispose(); }
});

test('无需密钥的本机模型可以使用，且不会发送占位密钥', { skip: !extension }, async t => {
  const root = await fixture(t); let authorization;
  const server = http.createServer((req, res) => {
    authorization = req.headers.authorization;
    res.writeHead(200, { 'Content-Type': 'text/event-stream' });
    const response = { id: 'test', object: 'chat.completion.chunk', model: 'fake', choices: [{ index: 0, delta: { role: 'assistant', content: '收到' }, finish_reason: 'stop' }] };
    res.end(`data: ${JSON.stringify(response)}\n\ndata: [DONE]\n\n`);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const session = await extension.createSession({ root, consent: async () => true, access: { sensitive: false, demo: false },
    config: { baseUrl: `http://127.0.0.1:${server.address().port}/v1`, modelId: 'fake', key: '', isRemote: false } });
  try {
    await session.prompt('你好'); assert.equal(session.getLastAssistantText(), '收到'); assert.equal(authorization, undefined);
    await assert.rejects(fs.stat(path.join(root, 'system/.cli-auth.json')), { code: 'ENOENT' });
  }
  finally { session.dispose(); }
});

test('旧档案迁移默认预览，执行时保留原件和冲突文件', async t => {
  const root = await fixture(t);
  await put(root, '10-journal/notes/a.md', '旧记录');
  await put(root, '30-life/conflict.md', '旧内容');
  await put(root, 'data/30-life/conflict.md', '现有内容');
  const preview = await migrate(root);
  assert.equal(preview.copies.length, 1);
  assert.equal(preview.conflicts.length, 1);
  await assert.rejects(fs.stat(path.join(root, 'data/10-journal/notes/a.md')), { code: 'ENOENT' });
  const applied = await migrate(root, { apply: true });
  assert.equal(applied.copies.length, 1);
  assert.equal(applied.conflicts.length, 1);
  assert.equal(await fs.readFile(path.join(root, '10-journal/notes/a.md'), 'utf8'), '旧记录');
  assert.equal(await fs.readFile(path.join(root, 'data/10-journal/notes/a.md'), 'utf8'), '旧记录');
  assert.equal(await fs.readFile(path.join(root, 'data/30-life/conflict.md'), 'utf8'), '现有内容');
});

test('演示数据重复准备不覆盖，清理时保留用户修改的文件', async t => {
  const root = await fixture(t);
  for (const name of ['chatgpt-sample.zip', 'claude-sample.zip', 'doubao-sample.md']) await put(root, `samples/${name}`, `示例-${name}`);
  assert.equal((await demo(root)).count, 3);
  assert.equal((await demo(root)).count, 0);
  const edited = path.join(root, 'data/00-inbox/demo/demo-doubao-sample.md');
  await fs.writeFile(edited, '用户改过');
  await assert.rejects(demo(root, { clean: true }), /已修改/);
  assert.equal(await fs.readFile(edited, 'utf8'), '用户改过');
  await fs.writeFile(edited, '示例-doubao-sample.md');
  assert.equal((await demo(root, { clean: true })).count, 3);
});

test('会话调用受限档案工具并完成一轮模型对话', { skip: !extension }, async t => {
  const { createSession, loadChatConfig } = extension;
  const root = await fixture(t);
  await put(root, 'data/60-wiki/self/current.md', '偏好：乌龙茶\n');
  const requests = [];
  const server = http.createServer(async (req, res) => {
    let data = ''; for await (const chunk of req) data += chunk;
    const body = JSON.parse(data); requests.push(body);
    res.writeHead(200, { 'Content-Type': 'text/event-stream' });
    const emit = delta => res.write(`data: ${JSON.stringify({ id: 'test', object: 'chat.completion.chunk', model: 'fake', choices: [{ index: 0, ...delta }] })}\n\n`);
    if (requests.length === 1) {
      emit({ delta: { role: 'assistant', tool_calls: [{ index: 0, id: 'call_1', type: 'function', function: { name: 'whoami_read', arguments: JSON.stringify({ path: 'data/60-wiki/self/current.md' }) } }] }, finish_reason: null });
      emit({ delta: {}, finish_reason: 'tool_calls' });
    } else {
      emit({ delta: { role: 'assistant', content: '你喜欢乌龙茶。' }, finish_reason: null });
      emit({ delta: {}, finish_reason: 'stop' });
    }
    res.end('data: [DONE]\n\n');
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const config = await loadChatConfig(root, { WHOAMI_CHAT_ENDPOINT: `http://127.0.0.1:${server.address().port}/v1/chat/completions`, WHOAMI_CHAT_MODEL: 'fake', WHOAMI_CHAT_API_KEY: 'fake' });
  const session = await createSession({ root, config, access: { sensitive: false, demo: false }, consent: async () => false });
  try {
    assert.deepEqual(session.getActiveToolNames().sort(), ['whoami_archive_original', 'whoami_check', 'whoami_dedupe', 'whoami_demo_setup', 'whoami_import_local', 'whoami_import_official', 'whoami_inventory', 'whoami_open_export', 'whoami_read', 'whoami_search', 'whoami_semantic_search', 'whoami_update', 'whoami_write']);
    await session.prompt('我喜欢什么？');
    assert.match(session.getLastAssistantText(), /乌龙茶/);
    assert.equal(requests.length, 2);
    assert.ok(requests[1].messages.some(message => message.role === 'tool' && JSON.stringify(message).includes('乌龙茶')));
  } finally { session.dispose(); }
});
