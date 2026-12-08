import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

test('Windows 启动文件从项目目录启动 npm 并返回退出状态', { skip: process.platform !== 'win32' }, async t => {
  const tmp = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-launcher-'));
  t.after(() => fs.rm(tmp, { recursive: true, force: true }));
  await fs.writeFile(path.join(tmp, 'npm.cmd'), '@echo off\r\necho LAUNCH_OK\r\nexit /b 0\r\n');
  const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
  const result = spawnSync(process.env.ComSpec || 'cmd.exe', ['/d', '/c', path.join(root, 'whoami.cmd')], {
    cwd: tmp, encoding: 'utf8', env: { ...process.env, PATH: `${tmp}${path.delimiter}${process.env.PATH}` }
  });
  assert.equal(result.status, 0, result.stderr + result.stdout);
  assert.match(result.stdout, /LAUNCH_OK/);
});
