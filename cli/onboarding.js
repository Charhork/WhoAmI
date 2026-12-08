import fs from 'node:fs/promises';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline/promises';
import { Writable } from 'node:stream';
import { randomUUID } from 'node:crypto';

async function exists(file) {
  try { await fs.access(file); return true; }
  catch (error) { if (error.code === 'ENOENT') return false; throw error; }
}

function runNpm(npmCli, args, root) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [npmCli, ...args], { cwd: root, stdio: 'inherit', windowsHide: true });
    child.once('error', reject);
    child.once('exit', code => code === 0 ? resolve() : reject(new Error('依赖安装失败，请检查网络或 npm 配置。')));
  });
}

export async function ensureDependencies(root, { npmCli = process.env.npm_execpath, install = runNpm, output = process.stdout } = {}) {
  const missingCore = !await exists(path.join(root, 'node_modules/yauzl/package.json')) || !await exists(path.join(root, 'node_modules/yazl/package.json'));
  const missingPi = !await exists(path.join(root, 'extensions/pi/node_modules/@earendil-works/pi-coding-agent/package.json')) ||
    !await exists(path.join(root, 'extensions/pi/node_modules/@earendil-works/pi-tui/package.json')) ||
    !await exists(path.join(root, 'extensions/pi/node_modules/typebox/package.json'));
  if (!missingCore && !missingPi) return;
  if (!npmCli || !await exists(npmCli)) throw new Error('首次启动请在项目目录运行 npm start，自动安装所需依赖。');
  output.write('首次启动正在安装所需依赖，Pi 安装后约占 120 MB 磁盘空间。\n');
  const args = ['install', '--ignore-scripts', '--no-audit', '--no-fund'];
  if (missingCore) await install(npmCli, args, root);
  if (missingPi) await install(npmCli, [...args, '--prefix', 'extensions/pi'], root);
}

export function terminalQuestions(input = process.stdin, output = process.stdout) {
  let muted = false;
  const target = new Writable({ write(chunk, encoding, done) { if (!muted) output.write(chunk, encoding); done(); } });
  const rl = createInterface({ input, output: target, terminal: true });
  return {
    async ask(question, { secret = false } = {}) {
      if (!secret) return (await rl.question(question)).trim();
      output.write(question); muted = true;
      try { return (await rl.question('')).trim(); }
      finally { muted = false; output.write('\n'); }
    },
    close() { rl.close(); }
  };
}

async function safeSystem(root) {
  const system = path.join(root, 'system');
  try { if ((await fs.lstat(system)).isSymbolicLink()) throw new Error('系统目录不能是符号链接'); }
  catch (error) { if (error.code !== 'ENOENT') throw error; await fs.mkdir(system, { recursive: true }); }
  return system;
}

async function replaceUnchanged(system, file, previous, content) {
  const temp = path.join(system, `.chat-${randomUUID()}.tmp`);
  try {
    await fs.writeFile(temp, content, { flag: 'wx', mode: 0o600 });
    const current = await fs.lstat(file);
    if (!current.isFile() || current.isSymbolicLink() || await fs.readFile(file, 'utf8') !== previous)
      throw new Error('配置在设置期间发生变化，请重新启动。');
    await fs.rename(temp, file);
  } finally { await fs.rm(temp, { force: true }); }
}

export async function configureFirstRun(root, { ask, validate, env = process.env, output = process.stdout, edit = false }) {
  const system = await safeSystem(root), configFile = path.join(system, 'chat-model.json'), secretFile = path.join(system, 'chat-secret.json');
  let config = {}, original;
  try {
    const stat = await fs.lstat(configFile);
    if (!stat.isFile() || stat.isSymbolicLink()) throw new Error('聊天模型配置必须是普通文件');
    original = await fs.readFile(configFile, 'utf8');
    config = JSON.parse(original);
  } catch (error) { if (error.code !== 'ENOENT') throw error; }
  if (!config || typeof config !== 'object' || Array.isArray(config)) throw new Error('聊天模型配置无效');
  output.write(`${edit ? '模型设置' : '首次使用'}：填写兼容 OpenAI Chat Completions 的模型信息。配置保存在本机。\n`);
  if (edit && (env.WHOAMI_CHAT_ENDPOINT || env.WHOAMI_CHAT_MODEL || env.WHOAMI_CHAT_API_KEY))
    output.write('当前环境变量会优先于本机配置。\n');
  let endpoint = (edit ? config.endpoint || env.WHOAMI_CHAT_ENDPOINT : env.WHOAMI_CHAT_ENDPOINT || config.endpoint) || '';
  let model = (edit ? config.model || env.WHOAMI_CHAT_MODEL : env.WHOAMI_CHAT_MODEL || config.model) || '';
  if (edit || !endpoint) endpoint = await ask(`接口地址（完整 /chat/completions 地址${endpoint ? '，留空保留当前值' : ''}）：`) || endpoint;
  if (edit || !model) model = await ask(`模型名称${model ? '（留空保留当前值）' : ''}：`) || model;
  await validate(root, { ...env, WHOAMI_CHAT_ENDPOINT: endpoint, WHOAMI_CHAT_MODEL: model });
  let key = '';
  const hasSecret = await exists(secretFile);
  const hasEnvKey = !!env.WHOAMI_CHAT_API_KEY || !!(config.api_key_env && env[config.api_key_env]);
  if (edit || (!hasEnvKey && !hasSecret)) key = await ask(`API 密钥（输入不显示，回车${hasSecret ? '保留已有密钥' : '跳过'}；明文保存在本机）：`, { secret: true });
  if (hasSecret && !hasEnvKey && !edit) output.write('检测到已有本机密钥文件，将保留原文件。\n');
  if (hasSecret && !key && !hasEnvKey) {
    const saved = JSON.parse(await fs.readFile(secretFile, 'utf8'));
    if (saved.endpoint !== new URL(endpoint).toString()) output.write('已有密钥属于其他接口，不会用于当前接口。\n');
  }
  const next = { ...config, endpoint, model };
  if (!await exists(configFile)) await fs.writeFile(configFile, `${JSON.stringify(next, null, 2)}\n`, { flag: 'wx', mode: 0o600 });
  else await replaceUnchanged(system, configFile, original, `${JSON.stringify(next, null, 2)}\n`);
  if (key) {
    const normalizedEndpoint = new URL(endpoint).toString();
    const contents = `${JSON.stringify({ endpoint: normalizedEndpoint, key }, null, 2)}\n`;
    if (!hasSecret) await fs.writeFile(secretFile, contents, { flag: 'wx', mode: 0o600 });
    else {
      const secretStat = await fs.lstat(secretFile);
      if (!secretStat.isFile() || secretStat.isSymbolicLink()) throw new Error('密钥文件必须是普通文件');
      const previous = await fs.readFile(secretFile, 'utf8');
      await replaceUnchanged(system, secretFile, previous, contents);
    }
  }
  return validate(root, env);
}
