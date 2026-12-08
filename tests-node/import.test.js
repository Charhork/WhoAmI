import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { importOfficial } from '../cli/import.js';

test('官方导出预览不写入，导入只保留当前分支且重复导入不覆盖', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-import-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  const source = path.join(root, 'export.json');
  await fs.writeFile(source, JSON.stringify([{ id: 's1', title: '聊天', current_node: 'b', mapping: {
    a: { parent: null, message: { id: 'a', author: { role: 'user' }, content: { parts: ['问题'] } } },
    b: { parent: 'a', message: { id: 'b', author: { role: 'assistant' }, content: { parts: ['回答'] } } },
    other: { parent: 'a', message: { author: { role: 'assistant' }, content: { parts: ['其他分支'] } } }
  } }]));
  const preview = await importOfficial(root, 'chatgpt', source, { dryRun: true });
  assert.equal(preview.messages, 2);
  await assert.rejects(fs.stat(path.join(root, 'data')), { code: 'ENOENT' });
  assert.equal((await importOfficial(root, 'chatgpt', source)).created, 1);
  assert.equal((await importOfficial(root, 'chatgpt', source)).created, 0);
  const out = await fs.readFile(path.join(root, 'data/00-inbox/chats/official/chatgpt/s1-聊天.md'), 'utf8');
  assert.match(out, /问题/); assert.match(out, /回答/); assert.match(out, /whoami-message/); assert.doesNotMatch(out, /其他分支/);
});

test('Claude 官方导出保留消息角色，未知角色拒绝写入', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-import-claude-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  const source = path.join(root, 'claude.json');
  await fs.writeFile(source, JSON.stringify([{ uuid: 'c1', name: '标题', chat_messages: [{ sender: 'human', text: '提问' }, { sender: 'other', text: '未知' }] }]));
  await assert.rejects(importOfficial(root, 'claude', source), /角色未知/);
  await assert.rejects(fs.stat(path.join(root, 'data')), { code: 'ENOENT' });
  await fs.writeFile(source, JSON.stringify([{ uuid: 'c1', name: '标题', chat_messages: [{ sender: 'human', text: '提问' }, { sender: 'assistant', text: '回答' }] }]));
  assert.equal((await importOfficial(root, 'claude', source)).messages, 2);
});

test('导入确认针对已解析的内容，确认期间源文件变化不会替换内容', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-import-confirm-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  const source = path.join(root, 'claude.json');
  const payload = text => JSON.stringify([{ uuid: 'c1', name: '标题', chat_messages: [{ sender: 'human', text }] }]);
  await fs.writeFile(source, payload('批准的内容'));
  await assert.rejects(importOfficial(root, 'claude', source, { confirm: async () => false }), /未确认/);
  await assert.rejects(fs.stat(path.join(root, 'data')), { code: 'ENOENT' });
  await importOfficial(root, 'claude', source, { confirm: async () => { await fs.writeFile(source, payload('变化后的内容')); return true; } });
  const out = await fs.readFile(path.join(root, 'data/00-inbox/chats/official/claude/c1-标题.md'), 'utf8');
  assert.match(out, /批准的内容/); assert.doesNotMatch(out, /变化后的内容/);
});
