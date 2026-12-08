import test from 'node:test';
import assert from 'node:assert/strict';
import { getExportGuide, openExportGuide } from '../cli/export-guide.js';

test('导出入口只允许内置的官方平台', async () => {
  let called;
  const guide = await openExportGuide('chatgpt', { launch: async (...args) => { called = args; } });
  assert.equal(guide.opened, true);
  assert.equal(guide.url, 'https://chatgpt.com/');
  assert.ok(called[1].includes(guide.url));
  assert.match(guide.instructions, /数据控制/);
  assert.throws(() => getExportGuide('__proto__'), /暂不支持/);
});

test('浏览器启动失败时仍返回可手动打开的入口', async () => {
  const guide = await openExportGuide('claude', { launch: async () => { throw new Error('not available'); } });
  assert.equal(guide.opened, false);
  assert.equal(guide.url, 'https://claude.ai/');
  assert.match(guide.instructions, /隐私/);
});
