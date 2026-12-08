import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { checkStructure } from '../cli/check.js';

test('结构检查报告断链和未引用候选，排除敏感目录', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-check-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  for (const [name, content] of [['data/60-wiki/answers/a.md', '# 页面\n[[缺失]]\n'], ['data/20-health/private.md', '[[私人]]']]) {
    const file = path.join(root, name); await fs.mkdir(path.dirname(file), { recursive: true }); await fs.writeFile(file, content);
  }
  const result = await checkStructure(root);
  assert.deepEqual(result.broken.map(item => item.target), ['缺失']);
  assert.ok(result.orphans.includes('data/60-wiki/answers/a.md'));
  assert.ok(!result.broken.some(item => item.target === '私人'));
});
