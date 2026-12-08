#!/usr/bin/env node
// 检查暂存路径，不读取个人档案内容。用户可主动启用 .githooks。
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const folders = ['00-inbox', '10-journal', '20-health', '30-life', '35-plans', '40-projects',
  '45-learning', '50-knowledge', '55-media', '60-wiki', '90-archive'];
const files = new Set(['INDEX.md', 'system/config.json', 'system/embedding.json', 'system/embedding-secret.json', 'system/chat-model.json',
  'system/chat-secret.json', 'system/.cli-auth.json', 'system/local-import-state.json', '99-meta/config.json', '99-meta/embedding.json', '99-meta/chat-model.json',
  '99-meta/chat-secret.json', 'system/tools/chatexport/state.json', 'system/tools/chatexport/core/watch-state.json',
  'system/tools/doubao/state.json', '99-meta/tools/chatexport/state.json',
  '99-meta/tools/chatexport/core/watch-state.json', '99-meta/tools/doubao/state.json']);

export function isPrivatePath(name) {
  return files.has(name) || folders.some(folder => name.startsWith(`${folder}/`) || name.startsWith(`data/${folder}/`)) ||
    ['system/tools/.browser/', '99-meta/tools/.browser/', 'system/pi-sessions/', 'system/cache/'].some(prefix => name.startsWith(prefix));
}

export function check() {
  if (process.env.WHOAMI_ALLOW_PERSONAL_STAGED === '1') {
    console.log('已按 WHOAMI_ALLOW_PERSONAL_STAGED=1 跳过个人数据检查，请人工审阅暂存内容。');
    return 0;
  }
  const output = execFileSync('git', ['diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z']);
  const flagged = output.toString('utf8').split('\0').filter(Boolean).filter(isPrivatePath);
  if (!flagged.length) return 0;
  console.error('提交已停止：暂存区含可能是个人数据的文件，请检查：');
  for (const name of flagged) console.error(`  ${name}`);
  console.error('如确认仅为空模板等可公开内容，可设置 WHOAMI_ALLOW_PERSONAL_STAGED=1 后提交。');
  return 1;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { process.exitCode = check(); }
  catch { console.error('无法检查 Git 暂存区，已停止提交。'); process.exitCode = 1; }
}
