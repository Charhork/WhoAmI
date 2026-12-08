import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { setup } from '../cli/setup.js';

test('初始化检查只读，初始化补齐目录并保留已有数据', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-setup-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  await fs.mkdir(path.join(root, '10-journal'));
  const preview = await setup(root, { check: true });
  assert.ok(preview.missing.length > 0); assert.deepEqual(preview.legacy, ['10-journal']);
  await assert.rejects(fs.stat(path.join(root, 'data')), { code: 'ENOENT' });
  const result = await setup(root); assert.ok(result.missing.length > 0);
  assert.ok((await fs.stat(path.join(root, 'data/00-inbox/chats'))).isDirectory());
  assert.ok((await fs.stat(path.join(root, '10-journal'))).isDirectory());
  assert.equal((await setup(root, { check: true })).missing.length, 0);
});
