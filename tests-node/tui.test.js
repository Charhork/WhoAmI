import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import http from 'node:http';

let runTui;
try { ({ runTui } = await import('../extensions/pi/tui.js')); }
catch (error) { if (error.code !== 'ERR_MODULE_NOT_FOUND' || !/@earendil-works|typebox/.test(error.message)) throw error; }

class FakeTerminal {
  columns = 80; rows = 24; kittyProtocolActive = false; output = ''; input;
  start(input) { this.input = input; }
  stop() {}
  write(text) { this.output += text; }
  moveBy() {} hideCursor() {} showCursor() {} clearLine() {} clearFromCursor() {} clearScreen() {} setTitle() {} setProgress() {} setProgramStatus() {}
  async drainInput() {}
  send(text) { this.input(text); }
}

async function until(condition) {
  const deadline = Date.now() + 5000;
  while (!condition()) {
    if (Date.now() > deadline) throw new Error('等待终端状态超时');
    await new Promise(resolve => setTimeout(resolve, 20));
  }
}

test('TUI 拒绝发送后不会调用远程模型，可继续对话并正常退出', { skip: !runTui }, async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-tui-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, 'system/rules'), { recursive: true });
  await fs.writeFile(path.join(root, 'AGENTS.md'), '规则');
  await fs.writeFile(path.join(root, 'system/rules/first-run.md'), '规则');
  const requests = [];
  const server = http.createServer(async (req, res) => {
    let body = ''; for await (const chunk of req) body += chunk;
    requests.push(JSON.parse(body));
    res.writeHead(200, { 'Content-Type': 'text/event-stream' });
    const response = { id: 'test', object: 'chat.completion.chunk', model: 'fake', choices: [{ index: 0, delta: { role: 'assistant', content: '测试回答' }, finish_reason: 'stop' }] };
    res.end(`data: ${JSON.stringify(response)}\n\ndata: [DONE]\n\n`);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const endpoint = `http://127.0.0.1:${server.address().port}/v1/chat/completions`;
  const terminal = new FakeTerminal();
  const running = runTui({ root, terminal, config: { endpoint, baseUrl: endpoint.slice(0, -'/chat/completions'.length), modelId: 'fake', key: '', isRemote: true } });
  await until(() => terminal.input);
  terminal.send('第一条'); terminal.send('\r');
  await until(() => terminal.output.includes('允许？'));
  terminal.send('\r');
  await until(() => terminal.output.includes('已拒绝'));
  assert.equal(requests.length, 0);
  terminal.send('第二条'); terminal.send('\n'); terminal.send('补充'); terminal.send('\r');
  await until(() => (terminal.output.match(/允许？/g) || []).length >= 2);
  terminal.send('y'); terminal.send('\r');
  await until(() => terminal.output.includes('测试回答'));
  assert.equal(requests.length, 1);
  assert.ok(JSON.stringify(requests[0].messages).includes('第二条\\n补充'));
  terminal.send('第三条'); terminal.send('\r');
  await until(() => requests.length === 2);
  terminal.send('/quit'); terminal.send('\r');
  await running;
});

test('TUI 会话授权后按需读取档案，不显示原始 JSON', { skip: !runTui }, async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-tui-approval-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, 'system/rules'), { recursive: true });
  await fs.mkdir(path.join(root, 'data/60-wiki/self'), { recursive: true });
  await fs.writeFile(path.join(root, 'AGENTS.md'), '规则');
  await fs.writeFile(path.join(root, 'system/rules/first-run.md'), '规则');
  await fs.writeFile(path.join(root, 'data/60-wiki/self/current.md'), ['首行私密测试', ...Array.from({ length: 70 }, (_, i) => `记录 ${i}`)].join('\n'));
  const requests = [];
  const server = http.createServer(async (req, res) => {
    let body = ''; for await (const chunk of req) body += chunk;
    requests.push(JSON.parse(body));
    res.writeHead(200, { 'Content-Type': 'text/event-stream' });
    const emit = delta => res.write(`data: ${JSON.stringify({ id: 'test', object: 'chat.completion.chunk', model: 'fake', choices: [{ index: 0, ...delta }] })}\n\n`);
    if (requests.length === 1) {
      emit({ delta: { role: 'assistant', tool_calls: [{ index: 0, id: 'call_1', type: 'function', function: { name: 'whoami_read', arguments: JSON.stringify({ path: 'data/60-wiki/self/current.md' }) } }] }, finish_reason: null });
      emit({ delta: {}, finish_reason: 'tool_calls' });
    } else emit({ delta: { role: 'assistant', content: '读取已完成' }, finish_reason: 'stop' });
    res.end('data: [DONE]\n\n');
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const endpoint = `http://127.0.0.1:${server.address().port}/v1/chat/completions`, terminal = new FakeTerminal();
  const running = runTui({ root, terminal, config: { endpoint, baseUrl: endpoint.slice(0, -'/chat/completions'.length), modelId: 'fake', key: '', isRemote: true } });
  await until(() => terminal.input);
  terminal.send('读档案'); terminal.send('\r');
  await until(() => terminal.output.includes('允许？'));
  terminal.send('y'); terminal.send('\r');
  await until(() => terminal.output.includes('读取已完成'));
  assert.equal(requests.length, 2);
  assert.ok(JSON.stringify(requests).includes('首行私密测试'));
  assert.ok(!terminal.output.includes('首行私密测试'));
  terminal.send('/quit'); terminal.send('\r'); await running;
});

test('TUI 恢复会话时显示本地历史上下文', { skip: !runTui }, async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-tui-resume-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, 'system/rules'), { recursive: true });
  await fs.writeFile(path.join(root, 'AGENTS.md'), '规则');
  await fs.writeFile(path.join(root, 'system/rules/first-run.md'), '规则');
  const server = http.createServer((req, res) => {
    res.writeHead(200, { 'Content-Type': 'text/event-stream' });
    const response = { id: 'test', object: 'chat.completion.chunk', model: 'fake', choices: [{ index: 0, delta: { role: 'assistant', content: '之前的回答' }, finish_reason: 'stop' }] };
    res.end(`data: ${JSON.stringify(response)}\n\ndata: [DONE]\n\n`);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const endpoint = `http://127.0.0.1:${server.address().port}/v1/chat/completions`;
  const config = { endpoint, baseUrl: endpoint.slice(0, -'/chat/completions'.length), modelId: 'fake', key: '', isRemote: false };
  const first = new FakeTerminal(), started = runTui({ root, terminal: first, config, persistence: 'save' });
  await until(() => first.input); first.send('之前的问题'); first.send('\r');
  await until(() => first.output.includes('之前的回答'));
  first.send('/quit'); first.send('\r'); await started;
  const second = new FakeTerminal(), resumed = runTui({ root, terminal: second, config, persistence: 'resume' });
  await until(() => second.output.includes('之前的问题') && second.output.includes('之前的回答'));
  second.send('/quit'); second.send('\r'); await resumed;
});

test('斜杠显示命令，/model 切换模型并保留对话且隐藏密钥', { skip: !runTui }, async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-tui-model-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, 'system/rules'), { recursive: true });
  await fs.writeFile(path.join(root, 'AGENTS.md'), '规则');
  await fs.writeFile(path.join(root, 'system/rules/first-run.md'), '规则');
  const requests = [];
  const server = http.createServer(async (req, res) => {
    let body = ''; for await (const chunk of req) body += chunk;
    requests.push(JSON.parse(body));
    res.writeHead(200, { 'Content-Type': 'text/event-stream' });
    const response = { id: 'test', object: 'chat.completion.chunk', model: 'fake', choices: [{ index: 0, delta: { role: 'assistant', content: `回答${requests.length}` }, finish_reason: 'stop' }] };
    res.end(`data: ${JSON.stringify(response)}\n\ndata: [DONE]\n\n`);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const endpoint = `http://127.0.0.1:${server.address().port}/v1/chat/completions`;
  await fs.writeFile(path.join(root, 'system/chat-model.json'), JSON.stringify({ endpoint, model: 'fake' }));
  const config = { endpoint, baseUrl: endpoint.slice(0, -'/chat/completions'.length), modelId: 'fake', key: '', isRemote: false };
  const terminal = new FakeTerminal(), running = runTui({ root, terminal, config });
  await until(() => terminal.input);
  terminal.send('第一条'); terminal.send('\r'); await until(() => terminal.output.includes('回答1'));
  terminal.send('/'); await until(() => terminal.output.includes('/model'));
  terminal.send('model'); terminal.send('\r');
  await until(() => terminal.output.includes('接口地址'));
  terminal.send('\r'); await until(() => terminal.output.includes('模型名称'));
  terminal.send('new-model'); terminal.send('\r'); await until(() => terminal.output.includes('API 密钥'));
  terminal.send('hidden-token');
  await until(() => terminal.output.includes('************'));
  terminal.send('\r'); await until(() => terminal.output.includes('模型已更新'));
  assert.ok(!terminal.output.includes('hidden-token'));
  terminal.send('第二条'); terminal.send('\r'); await until(() => requests.length === 2);
  assert.equal(requests[1].model, 'new-model');
  assert.ok(JSON.stringify(requests[1].messages).includes('第一条'));
  terminal.send('/quit'); terminal.send('\r'); await running;
});

test('导入引导在用户选择平台后打开对应入口', { skip: !runTui }, async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-tui-import-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, 'system/rules'), { recursive: true });
  await fs.writeFile(path.join(root, 'AGENTS.md'), '规则');
  await fs.writeFile(path.join(root, 'system/rules/first-run.md'), '规则');
  const calls = [], terminal = new FakeTerminal();
  const config = { endpoint: 'http://localhost/v1/chat/completions', baseUrl: 'http://localhost/v1', modelId: 'fake', key: '', isRemote: false };
  const running = runTui({ root, terminal, config, openExport: async platform => {
    calls.push(platform); return { opened: true, url: 'https://chatgpt.com/', instructions: '下载 ZIP 后放入收集箱。' };
  } });
  await until(() => terminal.input); terminal.send('/import'); terminal.send('\r');
  await until(() => terminal.output.includes('导入对话')); assert.deepEqual(calls, []);
  terminal.send('/import chatgpt'); terminal.send('\r');
  await until(() => terminal.output.includes('下载 ZIP 后放入收集箱'));
  assert.deepEqual(calls, ['chatgpt']);
  terminal.send('/quit'); terminal.send('\r'); await running;
});

test('界面可修改显示名称并配置、增量更新本地 embedding 索引', { skip: !runTui }, async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-tui-settings-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, 'system/rules'), { recursive: true });
  await fs.mkdir(path.join(root, 'data/60-wiki/self'), { recursive: true });
  await fs.writeFile(path.join(root, 'AGENTS.md'), '规则');
  await fs.writeFile(path.join(root, 'system/rules/first-run.md'), '规则');
  await fs.writeFile(path.join(root, 'data/60-wiki/self/current.md'), '一条记录');
  const requests = [];
  const server = http.createServer(async (req, res) => {
    let body = ''; for await (const chunk of req) body += chunk;
    const payload = JSON.parse(body); requests.push({ payload, auth: req.headers.authorization });
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ data: payload.input.map((_, index) => ({ index, embedding: [1, 2] })) }));
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const terminal = new FakeTerminal(), endpoint = `http://127.0.0.1:${server.address().port}/v1/embeddings`;
  const config = { endpoint: 'http://localhost/v1/chat/completions', baseUrl: 'http://localhost/v1', modelId: 'fake', key: '', isRemote: false };
  const running = runTui({ root, terminal, config });
  await until(() => terminal.input); terminal.send('/name'); terminal.send('\r');
  await until(() => terminal.output.includes('项目名称'));
  terminal.send('我的档案'); terminal.send('\r'); await until(() => terminal.output.includes('名称已更新'));
  assert.equal(JSON.parse(await fs.readFile(path.join(root, 'system/config.json'))).project_name, '我的档案');
  terminal.send('/embedding'); terminal.send('\r'); await until(() => terminal.output.includes('Embedding 接口地址'));
  terminal.send(endpoint); terminal.send('\r'); await until(() => terminal.output.includes('Embedding 模型名称'));
  terminal.send('fake-embedding'); terminal.send('\r'); await until(() => terminal.output.includes('API 密钥'));
  terminal.send('embedding-secret'); await until(() => terminal.output.includes('****************'));
  terminal.send('\r'); await until(() => terminal.output.includes('语义检索设置已保存'));
  assert.ok(!terminal.output.includes('embedding-secret')); assert.equal(requests.length, 0);
  terminal.send('/embedding'); terminal.send('\r'); await until(() => terminal.output.includes('语义检索：1 设置'));
  terminal.send('2'); terminal.send('\r'); await until(() => terminal.output.includes('索引已更新：1 个片段'));
  assert.equal(requests.length, 1); assert.equal(requests[0].auth, 'Bearer embedding-secret');
  const beforeMenu = terminal.output.length;
  terminal.send('/embedding'); terminal.send('\r');
  await until(() => terminal.output.slice(beforeMenu).includes('语义检索：1 设置'));
  terminal.send('2'); terminal.send('\r'); await until(() => terminal.output.includes('索引已是最新'));
  assert.equal(requests.length, 1);
  const beforeRebuild = terminal.output.length;
  terminal.send('/embedding'); terminal.send('\r');
  await until(() => terminal.output.slice(beforeRebuild).includes('语义检索：1 设置'));
  terminal.send('4'); terminal.send('\r'); await until(() => requests.length === 2);
  await new Promise(resolve => setTimeout(resolve, 100));
  terminal.send('/quit'); terminal.send('\r'); await running;
});

test('远程 embedding 建索引未获同意时不发送档案', { skip: !runTui }, async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-tui-embedding-remote-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, 'system/rules'), { recursive: true });
  await fs.mkdir(path.join(root, 'data/60-wiki/self'), { recursive: true });
  await fs.writeFile(path.join(root, 'AGENTS.md'), '规则');
  await fs.writeFile(path.join(root, 'system/rules/first-run.md'), '规则');
  await fs.writeFile(path.join(root, 'data/60-wiki/self/current.md'), '私人片段');
  await fs.writeFile(path.join(root, 'system/embedding.json'), JSON.stringify({ provider: 'openai-compatible', endpoint: 'https://example.invalid/v1/embeddings', model: 'fake' }));
  const config = { endpoint: 'http://localhost/v1/chat/completions', baseUrl: 'http://localhost/v1', modelId: 'fake', key: '', isRemote: false };
  const terminal = new FakeTerminal(), running = runTui({ root, terminal, config });
  await until(() => terminal.input); terminal.send('/embedding'); terminal.send('\r');
  await until(() => terminal.output.includes('语义检索：1 设置')); terminal.send('2'); terminal.send('\r');
  await until(() => terminal.output.includes('允许？')); terminal.send('\r');
  await until(() => terminal.output.includes('已拒绝'));
  await assert.rejects(fs.stat(path.join(root, 'system/cache/embedding.sqlite3')), { code: 'ENOENT' });
  terminal.send('/quit'); terminal.send('\r'); await running;
});

test('切换模型后，远程发送需要重新获得会话授权', { skip: !runTui }, async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-tui-model-consent-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, 'system/rules'), { recursive: true });
  await fs.writeFile(path.join(root, 'AGENTS.md'), '规则');
  await fs.writeFile(path.join(root, 'system/rules/first-run.md'), '规则');
  let requests = 0;
  const server = http.createServer((req, res) => {
    requests++;
    res.writeHead(200, { 'Content-Type': 'text/event-stream' });
    const response = { id: 'test', object: 'chat.completion.chunk', model: 'fake', choices: [{ index: 0, delta: { role: 'assistant', content: '本次回答' }, finish_reason: 'stop' }] };
    res.end(`data: ${JSON.stringify(response)}\n\ndata: [DONE]\n\n`);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const endpoint = `http://127.0.0.1:${server.address().port}/v1/chat/completions`;
  await fs.writeFile(path.join(root, 'system/chat-model.json'), JSON.stringify({ endpoint, model: 'fake' }));
  const config = { endpoint, baseUrl: endpoint.slice(0, -'/chat/completions'.length), modelId: 'fake', key: '', isRemote: true };
  const terminal = new FakeTerminal(), running = runTui({ root, terminal, config });
  await until(() => terminal.input); terminal.send('第一条'); terminal.send('\r');
  await until(() => terminal.output.includes('允许？')); terminal.send('y'); terminal.send('\r');
  await until(() => terminal.output.includes('本次回答')); assert.equal(requests, 1);
  terminal.send('/model'); terminal.send('\r'); await until(() => terminal.output.includes('接口地址'));
  terminal.send('https://example.invalid/v1/chat/completions'); terminal.send('\r');
  await until(() => terminal.output.includes('模型名称')); terminal.send('other-model'); terminal.send('\r');
  await until(() => terminal.output.includes('API 密钥')); terminal.send('\r');
  await until(() => terminal.output.includes('模型已更新'));
  terminal.send('第二条'); terminal.send('\r');
  await until(() => terminal.output.includes('example.invalid/v1/chat/completions。允许？'));
  terminal.send('\r'); await until(() => terminal.output.includes('已拒绝'));
  assert.equal(requests, 1);
  terminal.send('/quit'); terminal.send('\r'); await running;
});

test('TUI 显示模型请求失败信息并允许继续输入', { skip: !runTui }, async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-tui-error-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, 'system/rules'), { recursive: true });
  await fs.writeFile(path.join(root, 'AGENTS.md'), '规则');
  await fs.writeFile(path.join(root, 'system/rules/first-run.md'), '规则');
  const server = http.createServer((req, res) => {
    res.writeHead(401, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: { message: '测试密钥无效' } }));
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const endpoint = `http://127.0.0.1:${server.address().port}/v1/chat/completions`, terminal = new FakeTerminal();
  const running = runTui({ root, terminal, config: { endpoint, baseUrl: endpoint.slice(0, -'/chat/completions'.length), modelId: 'fake', key: 'invalid', isRemote: false } });
  await until(() => terminal.input); terminal.send('测试'); terminal.send('\r');
  await until(() => terminal.output.includes('模型请求失败'));
  terminal.send('/quit'); terminal.send('\r'); await running;
});
