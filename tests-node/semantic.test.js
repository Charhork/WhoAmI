import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import http from 'node:http';
import { buildIndex, clearCache, collectChunks, indexStatus, loadEmbeddingConfig, semanticSearch } from '../cli/semantic.js';

test('语义索引增量复用、检索深层档案并保留长行分段位置', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-semantic-test-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  const requests = []; let rejectRequest = false;
  const server = http.createServer(async (req, res) => {
    let body = ''; for await (const part of req) body += part;
    const data = JSON.parse(body); requests.push(data.input);
    if (rejectRequest) { res.writeHead(500); res.end(); return; }
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ data: data.input.map((value, index) => ({ index, embedding: value.includes('目标') ? [1, 0] : [0, 1] })) }));
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const file = path.join(root, 'data/90-archive/old.md');
  await fs.mkdir(path.dirname(file), { recursive: true });
  await fs.writeFile(file, `${'甲'.repeat(620)}目标内容\n`);
  await fs.mkdir(path.join(root, 'system'), { recursive: true });
  await fs.writeFile(path.join(root, 'system/embedding.json'), JSON.stringify({ provider: 'openai-compatible',
    endpoint: `http://127.0.0.1:${server.address().port}/v1/embeddings`, model: 'fake', max_chunk_chars: 100, min_score: 0.5 }));
  const config = await loadEmbeddingConfig(root);
  let status = await indexStatus(root, config);
  assert.equal((await collectChunks(root, config.maxChars)).chunks.length, 7);
  // Identical chunks share a content hash.
  assert.equal(status.pending, 2);
  assert.equal((await buildIndex(root, config)).processed, 2);
  assert.equal(requests.length, 1);
  assert.equal((await buildIndex(root, config)).processed, 0);
  assert.equal(requests.length, 1);
  const result = await semanticSearch(root, config, '目标');
  assert.equal(result.results.length, 1);
  assert.equal(result.results[0].path, 'data/90-archive/old.md');
  assert.equal(result.results[0].line, 1);
  assert.equal(result.results[0].column, 600);
  assert.match(result.results[0].text, /目标内容/);
  await fs.appendFile(file, '\n新段落\n');
  status = await indexStatus(root, config);
  assert.equal(status.pending, 1);
  await buildIndex(root, config);
  assert.equal(requests.at(-1).length, 1);
  assert.equal(requests.at(-1)[0], '新段落');
  const beforeRebuild = await indexStatus(root, config);
  rejectRequest = true;
  await assert.rejects(buildIndex(root, config, { rebuild: true }), /HTTP 500/);
  assert.equal((await indexStatus(root, config)).indexed, beforeRebuild.indexed);
  assert.equal((await clearCache(root)).removed, beforeRebuild.indexed);
  assert.equal((await indexStatus(root, config)).indexed, 0);
  assert.match(await fs.readFile(file, 'utf8'), /目标内容/);
});

test('语义索引默认排除敏感与演示内容且拒绝未经确认的远程调用', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-semantic-private-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  for (const name of ['data/20-health/private.md', 'data/00-inbox/demo/demo.md', 'data/60-wiki/self/current.md']) {
    const file = path.join(root, name); await fs.mkdir(path.dirname(file), { recursive: true }); await fs.writeFile(file, '独特内容');
  }
  const { chunks } = await collectChunks(root, 100);
  assert.deepEqual(chunks.map(item => item.path), ['data/60-wiki/self/current.md']);
  const config = { endpoint: 'https://example.invalid/v1/embeddings', model: 'fake', key: '', remote: true,
    batchSize: 16, maxChars: 100, minScore: 0, namespace: 'test' };
  await assert.rejects(buildIndex(root, config), /allow-remote/);
  await assert.rejects(fs.stat(path.join(root, 'system/cache/embedding.sqlite3')), { code: 'ENOENT' });
});
