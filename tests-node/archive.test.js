import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { archiveOriginal } from '../cli/archive.js';

test('归档保留原件，重复内容复用，不同内容另存', async t => {
  const temp = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-archive-'));
  t.after(() => fs.rm(temp, { recursive: true, force: true }));
  const source = path.join(temp, 'conversation.json'), root = path.join(temp, 'project');
  await fs.mkdir(root); await fs.writeFile(source, '第一版');
  const date = new Date(2026, 0, 2), first = await archiveOriginal(root, 'chatgpt', source, date);
  assert.equal(await archiveOriginal(root, 'chatgpt', source, date), first);
  await fs.writeFile(source, '第二版');
  const second = await archiveOriginal(root, 'chatgpt', source, date);
  assert.notEqual(first, second);
  assert.equal(await fs.readFile(first, 'utf8'), '第一版');
  assert.equal(await fs.readFile(second, 'utf8'), '第二版');
  assert.equal(await fs.readFile(source, 'utf8'), '第二版');
  await assert.rejects(archiveOriginal(root, '../invalid', source), /渠道/);
});
