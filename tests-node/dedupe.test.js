import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { findDuplicates } from '../cli/dedupe.js';

test('重复检查只报告候选，不改写原始文件', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-dedupe-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  const folder = path.join(root, 'data/60-wiki/answers'); await fs.mkdir(folder, { recursive: true });
  const content = `# 测试主题\n${'持续学习与复习帮助理解知识。'.repeat(20)}`;
  await fs.writeFile(path.join(folder, 'one.md'), content); await fs.writeFile(path.join(folder, 'two.md'), content);
  const result = await findDuplicates(root);
  assert.equal(result.documents, 2); assert.equal(result.pairs.length, 1);
  assert.equal(await fs.readFile(path.join(folder, 'one.md'), 'utf8'), content);
  await assert.rejects(fs.stat(path.join(root, 'system')), { code: 'ENOENT' });
});
