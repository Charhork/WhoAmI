import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { createBackup, verifyBackup, restoreBackup } from '../cli/backup.js';

test('备份、验证和恢复保留档案并排除密钥；不覆盖已有目录', async t => {
  const workspace = await fs.mkdtemp(path.join(os.tmpdir(), 'whoami-backup-'));
  t.after(() => fs.rm(workspace, { recursive: true, force: true }));
  const root = path.join(workspace, 'project'), archive = path.join(workspace, 'backup.zip'), restored = path.join(workspace, 'restored');
  await fs.mkdir(path.join(root, 'data/10-journal'), { recursive: true });
  await fs.mkdir(path.join(root, 'system'), { recursive: true });
  await fs.writeFile(path.join(root, 'data/10-journal/note.md'), '原始记录');
  await fs.writeFile(path.join(root, 'system/chat-secret.json'), '不应备份');
  await fs.writeFile(path.join(root, 'system/embedding-secret.json'), '不应备份');
  await fs.writeFile(path.join(root, 'system/.cli-auth.json'), '不应备份');
  await assert.rejects(createBackup(root, path.join(root, 'backup.zip')), /项目目录之外/);
  assert.equal((await createBackup(root, archive)).count, 1);
  assert.deepEqual(await verifyBackup(archive), ['data/10-journal/note.md']);
  assert.equal((await restoreBackup(archive, restored)).count, 1);
  assert.equal(await fs.readFile(path.join(restored, 'data/10-journal/note.md'), 'utf8'), '原始记录');
  await assert.rejects(fs.stat(path.join(restored, 'system/chat-secret.json')), { code: 'ENOENT' });
  await assert.rejects(fs.stat(path.join(restored, 'system/embedding-secret.json')), { code: 'ENOENT' });
  await assert.rejects(fs.stat(path.join(restored, 'system/.cli-auth.json')), { code: 'ENOENT' });
  await assert.rejects(restoreBackup(archive, restored), { code: 'EEXIST' });
  await assert.rejects(createBackup(root, archive), { code: 'EEXIST' });
});
