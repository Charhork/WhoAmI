import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { getProjectName, setProjectName, setEmbeddingSettings } from '../cli/ui-settings.js';
import { loadEmbeddingConfig } from '../cli/semantic.js';
import { isPrivatePath } from '../system/tools/check-staged-privacy.js';

async function fixture(t) {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-ui-settings-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  return root;
}

test('项目显示名称可持久化并保留其他设置', async t => {
  const root = await fixture(t);
  assert.equal(await getProjectName(root), 'WhoAmI');
  await fs.writeFile(path.join(root, 'system/config.json'), JSON.stringify({ other: 123 }));
  assert.equal(await setProjectName(root, '我的档案'), '我的档案');
  assert.equal(await getProjectName(root), '我的档案');
  assert.equal(JSON.parse(await fs.readFile(path.join(root, 'system/config.json'))).other, 123);
  await assert.rejects(setProjectName(root, 'bad\x1b[2J'), /控制字符/);
  assert.equal(await getProjectName(root), '我的档案');
});

test('embedding 密钥按接口隔离，环境变量优先', async t => {
  const root = await fixture(t), endpoint = 'https://example.invalid/v1/embeddings';
  await setEmbeddingSettings(root, { endpoint, model: 'model', key: 'private-key' });
  const config = JSON.parse(await fs.readFile(path.join(root, 'system/embedding.json')));
  assert.equal(config.api_key, undefined);
  assert.equal((await loadEmbeddingConfig(root, {})).key, 'private-key');
  config.api_key_env = 'TEST_EMBEDDING_KEY';
  await fs.writeFile(path.join(root, 'system/embedding.json'), JSON.stringify(config));
  assert.equal((await loadEmbeddingConfig(root, { TEST_EMBEDDING_KEY: 'env-key' })).key, 'env-key');
  config.endpoint = 'https://other.invalid/v1/embeddings';
  await fs.writeFile(path.join(root, 'system/embedding.json'), JSON.stringify(config));
  assert.equal((await loadEmbeddingConfig(root, {})).key, '');
  assert.equal(isPrivatePath('system/embedding-secret.json'), true);
});

test('无效的 embedding 配置不会写入密钥或配置', async t => {
  const root = await fixture(t);
  await assert.rejects(setEmbeddingSettings(root, { endpoint: 'http://remote.invalid/v1/embeddings', model: 'm', key: 'secret' }), /HTTPS/);
  await assert.rejects(fs.stat(path.join(root, 'system/embedding.json')), { code: 'ENOENT' });
  await assert.rejects(fs.stat(path.join(root, 'system/embedding-secret.json')), { code: 'ENOENT' });
});
