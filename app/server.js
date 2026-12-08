#!/usr/bin/env node
'use strict';

// 本机设置页；无 npm 依赖，不自动启动浏览器或模型。
const http = require('node:http');
const fs = require('node:fs');
const fsp = require('node:fs/promises');
const path = require('node:path');
const crypto = require('node:crypto');
const { execFile, spawn } = require('node:child_process');
const chat = require('./chat');

const ROOT = path.resolve(__dirname, '..');
const CONFIG = path.join(ROOT, 'system', 'embedding.json');
const PUBLIC = path.join(__dirname, 'public');
const TOKEN = crypto.randomBytes(32).toString('hex');
const SECRET_FIELDS = ['api_key', 'token', 'secret'];
const KEYS = ['provider', 'model', 'endpoint', 'api_key_env', 'device', 'revision', 'batch_size', 'max_chunk_chars', 'min_score'];
const DEFAULTS = { provider: 'openai-compatible', model: '', endpoint: '', api_key_env: 'WHOAMI_EMBEDDING_API_KEY', device: 'cpu', revision: '1', batch_size: 16, max_chunk_chars: 1200, min_score: 0.0 };

function send(res, status, body, type = 'application/json; charset=utf-8') {
  res.writeHead(status, { 'Content-Type': type, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
    'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'",
    'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY' });
  res.end(typeof body === 'string' ? body : JSON.stringify(body));
}

function fail(status, message) { return Object.assign(new Error(message), { status }); }
function version(text) { return crypto.createHash('sha256').update(text).digest('hex'); }

async function readConfig() {
  let content;
  try {
    const stat = await fsp.lstat(CONFIG);
    if (!stat.isFile() || stat.isSymbolicLink()) throw fail(400, '配置文件必须是普通文件。');
    content = await fsp.readFile(CONFIG, 'utf8');
  } catch (e) {
    if (e.code === 'ENOENT') return { raw: {}, current: null };
    throw e;
  }
  let raw;
  try { raw = JSON.parse(content); } catch { throw fail(400, '配置文件不是有效的 JSON，请先手动检查。'); }
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw fail(400, '配置文件格式无效，请先手动检查。');
  if (SECRET_FIELDS.some(key => Object.prototype.hasOwnProperty.call(raw, key))) throw fail(400, '配置文件包含密钥字段，请移除并改用环境变量。');
  return { raw, current: version(content) };
}

function validate(input) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) throw fail(400, '提交内容无效。');
  const v = {};
  for (const key of KEYS) v[key] = input[key];
  if (!['openai-compatible', 'sentence-transformers'].includes(v.provider)) throw fail(400, '请选择有效的模型类型。');
  if (typeof v.model !== 'string' || !v.model.trim() || v.model.length > 4096) throw fail(400, '请填写模型名或本地目录。');
  if (typeof v.revision !== 'string' || v.revision.length > 200) throw fail(400, '版本标记无效。');
  if (!Number.isInteger(v.batch_size) || v.batch_size < 1 || v.batch_size > 64) throw fail(400, '批量大小应为 1–64。');
  if (!Number.isInteger(v.max_chunk_chars) || v.max_chunk_chars < 100 || v.max_chunk_chars > 8000) throw fail(400, '段落长度应为 100–8000。');
  if (typeof v.min_score !== 'number' || !Number.isFinite(v.min_score) || v.min_score < -1 || v.min_score > 1) throw fail(400, '相似度阈值应为 -1 到 1。');
  if (v.provider === 'openai-compatible') {
    let url;
    try { url = new URL(v.endpoint); } catch { throw fail(400, '请填写完整的接口地址。'); }
    if (url.username || url.password || url.search || url.hash || !url.hostname ||
        (url.protocol !== 'https:' && !(url.protocol === 'http:' && ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname))))
      throw fail(400, '远程接口须使用 HTTPS；地址不能包含密钥、查询参数或片段。');
    if (typeof v.api_key_env !== 'string' || (v.api_key_env && !/^[A-Za-z_][A-Za-z0-9_]*$/.test(v.api_key_env)))
      throw fail(400, '请填写环境变量名称，不要在这里填写密钥。');
    delete v.device;
  } else {
    if (typeof v.device !== 'string' || !/^(cpu|mps|cuda(?::\d+)?)$/.test(v.device)) throw fail(400, '请选择有效的计算设备。');
    delete v.endpoint;
    delete v.api_key_env;
  }
  return v;
}

function bodyJson(req) {
  return new Promise((resolve, reject) => {
    let parts = [], size = 0;
    req.on('data', chunk => {
      size += chunk.length;
      if (size > 16384) { reject(fail(413, '请求过大。')); req.destroy(); return; }
      parts.push(chunk);
    });
    req.on('end', () => { try { resolve(JSON.parse(Buffer.concat(parts).toString('utf8'))); } catch { reject(fail(400, '请求格式无效。')); } });
    req.on('error', reject);
  });
}

function pythonExecutable() {
  if (process.env.WHOAMI_PYTHON) return process.env.WHOAMI_PYTHON;
  const venv = process.platform === 'win32' ? path.join(ROOT, '.venv', 'Scripts', 'python.exe') : path.join(ROOT, '.venv', 'bin', 'python');
  if (fs.existsSync(venv)) return venv;
  const portable = path.join(ROOT, 'runtime', 'python', 'python.exe');
  if (process.platform === 'win32' && fs.existsSync(portable)) return portable;
  return process.platform === 'win32' ? 'python' : 'python3';
}

function testConfig(provider) {
  const args = [path.join(ROOT, 'system', 'tools', 'embedding.py'), 'test'];
  if (provider === 'openai-compatible') args.push('--allow-remote');
  return new Promise((resolve, reject) => {
    execFile(pythonExecutable(), args, { cwd: ROOT, timeout: 120000, maxBuffer: 65536,
      env: { ...process.env, PYTHONUTF8: '1' }, windowsHide: true }, (error, stdout, stderr) => {
      if (error) return reject(fail(400, stderr.trim().slice(0, 300) || '测试无法运行，请检查 Python 和依赖。'));
      try { const result = JSON.parse(stdout); if (!result.ok || !Number.isInteger(result.dimensions)) throw new Error(); resolve(result); }
      catch { reject(fail(500, '测试返回格式异常。')); }
    });
  });
}

let saveQueue = Promise.resolve();
function saveConfig(data) {
  const operation = saveQueue.then(async () => {
    const values = validate(data.config);
    const { raw, current } = await readConfig();
    if (data.version !== current) throw fail(409, '配置已被其他程序修改，请刷新后再保存。');
    const merged = { ...raw, ...values };
    for (const key of KEYS) if (!(key in values)) delete merged[key];
    const text = JSON.stringify(merged, null, 2) + '\n';
    const tmp = path.join(path.dirname(CONFIG), `.embedding-${crypto.randomBytes(12).toString('hex')}.tmp`);
    try { await fsp.writeFile(tmp, text, { flag: 'wx', mode: 0o600 }); await fsp.rename(tmp, CONFIG); }
    finally { try { await fsp.unlink(tmp); } catch (e) { if (e.code !== 'ENOENT') throw e; } }
    return { ok: true, version: version(text) };
  });
  saveQueue = operation.catch(() => {});
  return operation;
}

const server = http.createServer(async (req, res) => {
  try {
    const port = server.address().port;
    const expectedHost = `127.0.0.1:${port}`;
    if (req.headers.host !== expectedHost) throw fail(403, '无效的本机地址。');
    const pathname = new URL(req.url, `http://${expectedHost}`).pathname;
    if (req.method === 'GET' && ['/', '/app.js', '/style.css'].includes(pathname)) {
      const names = { '/': 'index.html', '/app.js': 'app.js', '/style.css': 'style.css' };
      const types = { '/': 'text/html; charset=utf-8', '/app.js': 'application/javascript; charset=utf-8', '/style.css': 'text/css; charset=utf-8' };
      return send(res, 200, await fsp.readFile(path.join(PUBLIC, names[pathname]), 'utf8'), types[pathname]);
    }
    const supplied = String(req.headers['x-whoami-token'] || '');
    const left = Buffer.from(supplied), right = Buffer.from(TOKEN);
    if (left.length !== right.length || !crypto.timingSafeEqual(left, right)) throw fail(403, '会话无效，请使用终端显示的地址重新打开。');
    if (req.method === 'POST' && req.headers.origin !== `http://${expectedHost}`) throw fail(403, '无效的请求来源。');
    if (pathname.startsWith('/api/chat/')) {
      const result = await chat.route(req, pathname, { root: ROOT, python: pythonExecutable(), bodyJson, fail });
      return send(res, 200, result);
    }
    if (req.method === 'GET' && pathname === '/api/config') {
      const { raw, current } = await readConfig();
      const visible = { ...DEFAULTS };
      for (const key of KEYS) if (Object.prototype.hasOwnProperty.call(raw, key)) visible[key] = raw[key];
      return send(res, 200, { config: visible, version: current, saved: current !== null,
        keyAvailable: !!(visible.api_key_env && process.env[visible.api_key_env]) });
    }
    if (req.method === 'POST' && pathname === '/api/config') {
      const data = await bodyJson(req);
      return send(res, 200, await saveConfig(data));
    }
    if (req.method === 'POST' && pathname === '/api/test') {
      const data = await bodyJson(req);
      const { raw, current } = await readConfig();
      if (current === null || data.version !== current) throw fail(409, '请先保存当前配置，再测试。');
      const values = validate({ ...DEFAULTS, ...raw });
      return send(res, 200, await testConfig(values.provider));
    }
    throw fail(404, '未找到。');
  } catch (e) {
    if (!res.headersSent) send(res, e.status || 500, { error: e.status ? e.message : '本地服务出错，请检查终端和文件权限。' });
  }
});

const requestedPort = process.env.WHOAMI_UI_PORT || '0';
if (!/^\d+$/.test(requestedPort) || Number(requestedPort) > 65535) throw new Error('WHOAMI_UI_PORT 必须是 0–65535 的数字');
server.listen(Number(requestedPort), '127.0.0.1', () => {
  const url = `http://127.0.0.1:${server.address().port}/#${TOKEN}`;
  console.log(`WhoAmI 设置页：${url}`);
  console.log('只在本机运行；关闭终端或按 Ctrl+C 可停止。请勿分享此地址。');
  if (process.argv.includes('--open')) {
    const command = process.platform === 'win32' ? 'cmd.exe' : process.platform === 'darwin' ? 'open' : 'xdg-open';
    const args = process.platform === 'win32' ? ['/c', 'start', '', url] : [url];
    const opener = spawn(command, args, { stdio: 'ignore', windowsHide: true });
    opener.on('error', () => console.log('无法自动打开浏览器，请手动打开上面的地址。'));
  }
});
