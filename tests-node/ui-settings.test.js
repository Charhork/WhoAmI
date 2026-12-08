import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { getProjectName, setProjectName, setEmbeddingSettings, hasChatPermission, setChatPermission } from '../cli/ui-settings.js';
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

test('持久聊天授权按接口和模型隔离，可撤销且不授权其他模型', async t => {
  const root = await fixture(t);
  const one = { endpoint: 'https://example.invalid/v1/chat/completions', modelId: 'one' };
  const two = { ...one, modelId: 'two' }, other = { ...one, endpoint: 'https://other.invalid/v1/chat/completions' };
  assert.equal(await hasChatPermission(root, one), false);
  await setChatPermission(root, one, true);
  assert.equal(await hasChatPermission(root, one), true);
  assert.equal(await hasChatPermission(root, two), false);
  assert.equal(await hasChatPermission(root, other), false);
  await setChatPermission(root, two, true);
  await setChatPermission(root, one, false);
  assert.equal(await hasChatPermission(root, one), false);
  assert.equal(await hasChatPermission(root, two), true);
  assert.equal(isPrivatePath('system/.cli-auth.json'), true);
});

test('损坏的授权文件不能被当作允许或自动覆盖', async t => {
  const root = await fixture(t), system = path.join(root, 'system'); await fs.mkdir(system);
  const file = path.join(system, '.cli-auth.json'); await fs.writeFile(file, '{invalid');
  const config = { endpoint: 'https://example.invalid/v1/chat/completions', modelId: 'm' };
  await assert.rejects(hasChatPermission(root, config), /配置文件格式无效/);
  await assert.rejects(setChatPermission(root, config, true), /配置文件格式无效/);
  assert.equal(await fs.readFile(file, 'utf8'), '{invalid');
});
