#!/usr/bin/env node
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import readline from 'node:readline/promises';
import { stdin, stdout } from 'node:process';
import { inventory, search } from '../cli/search.js';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const help = `WhoAmI · 个人档案助手

  whoami                  交互式对话（可选 Pi 扩展）
  whoami --save           保存对话到本机
  whoami --resume         继续最近的本机对话
  whoami setup [--check]  初始化或检查目录
  whoami search <关键词>  本地搜索
  whoami files            查看档案目录
  whoami check            检查档案链接和编码
  whoami dedupe           查找重复候选
  whoami demo [--clean]   准备或清理演示数据
  whoami scan             查看本机会话来源
  whoami ingest <codex|claude-code|opencode> [--all|--limit 数量] [--dry-run]
  whoami import <chatgpt|claude> <导出文件> [--dry-run]
  whoami archive <渠道> <原文件>
  whoami migrate [--apply] 预览或复制旧版档案
  whoami backup create <项目外 ZIP> | verify <ZIP> | restore <ZIP> <新目录>
  whoami semantic status  查看索引状态
  whoami semantic index [--allow-remote] [--rebuild]  建立或更新索引
  whoami semantic search <问题> [--allow-remote]    使用已建索引检索
  whoami semantic clear   清除全部模型的向量缓存
  whoami --help           查看帮助

远程索引会发送新增或变更的档案段落；远程语义检索会发送问题。
对话命令：/demo、/normal、/sensitive 问题、/semantic 问题。
聊天模型：设置 WHOAMI_CHAT_ENDPOINT、WHOAMI_CHAT_MODEL、WHOAMI_CHAT_API_KEY，
或使用已有的 system/chat-model.json 配置。远程模型需确认发送内容。`;

async function main() {
  if (args.includes('--help') || args.includes('-h')) { console.log(help); return; }
  if (args[0] === 'setup') {
    if (args.length > 2 || (args[1] && args[1] !== '--check')) throw new Error('用法：whoami setup [--check]');
    const { setup } = await import('../cli/setup.js');
    const check = args[1] === '--check', result = await setup(root, { check });
    console.log(`${check ? '缺少' : '已补齐'} ${result.missing.length} 个目录。`);
    if (result.legacy.length) console.log('发现旧版档案，请先备份并运行 whoami migrate 预览迁移。');
    return;
  }
  if (args[0] === 'check') {
    if (args.slice(1).some(option => !['--include-sensitive', '--include-demo'].includes(option))) throw new Error('未知检查参数');
    const { checkStructure } = await import('../cli/check.js');
    const result = await checkStructure(root, { includeSensitive: args.includes('--include-sensitive'), includeDemo: args.includes('--include-demo') });
    console.log(`检查 ${result.documents} 篇；断链 ${result.broken.length}；重名链接 ${result.ambiguous.length}；未被 Wiki 链接引用 ${result.orphans.length}；读取失败 ${result.errors.length}。`);
    for (const item of result.broken) console.log(`断链：${item.path} -> ${item.target}`);
    for (const item of result.ambiguous) console.log(`重名：${item.path} -> ${item.target}（${item.candidates.join('、')}）`);
    for (const name of result.orphans) console.log(`候选：${name}`);
    if (result.errors.length) process.exitCode = 1;
    return;
  }
  if (args[0] === 'dedupe' && args.length === 1) {
    const { findDuplicates } = await import('../cli/dedupe.js');
    const result = await findDuplicates(root);
    console.log(`扫描 ${result.documents} 篇，发现 ${result.pairs.length} 对候选；需要人工核对。`);
    for (const pair of result.pairs) console.log(`${pair.first} ↔ ${pair.second}  内容 ${pair.content.toFixed(2)}，标题 ${pair.title.toFixed(2)}`);
    if (result.errors.length) { console.error(`读取失败：${result.errors.length} 个文件`); process.exitCode = 1; }
    return;
  }
  if (args[0] === 'archive') {
    if (args.length !== 3) throw new Error('用法：whoami archive <渠道> <原文件>');
    const { archiveOriginal } = await import('../cli/archive.js');
    console.log(`已归档：${await archiveOriginal(root, args[1], args[2])}`);
    return;
  }
  if (args[0] === 'scan' && args.length === 1) {
    const { scanLocal } = await import('../cli/local-import.js');
    const found = await scanLocal();
    for (const [name, sessions] of Object.entries(found)) console.log(`${name}: ${sessions.length} 个会话`);
    return;
  }
  if (args[0] === 'ingest') {
    const channel = args[1], options = args.slice(2);
    const allowed = ['--all', '--dry-run', '--limit'];
    if (options.some((option, index) => !allowed.includes(option) && options[index - 1] !== '--limit') ||
        (options.includes('--all') && options.includes('--limit')) || options.filter(option => option === '--limit').length > 1)
      throw new Error('用法：whoami ingest <codex|claude-code|opencode> [--all|--limit 数量] [--dry-run]');
    const position = options.indexOf('--limit'), limit = options.includes('--all') ? 0 : position >= 0 ? Number(options[position + 1]) : 20;
    if (!Number.isInteger(limit) || limit < 0 || (position >= 0 && limit === 0)) throw new Error('会话数量必须为正整数');
    const { ingestLocal } = await import('../cli/local-import.js');
    const result = await ingestLocal(root, channel, { limit, dryRun: options.includes('--dry-run') });
    console.log(`${options.includes('--dry-run') ? '预览' : '处理'} ${result.sessions} 个会话，${result.imported} 个有新消息（${result.messages} 条），跳过 ${result.skipped} 个。`);
    return;
  }
  if (args[0] === 'import') {
    if (args.length < 3 || args.length > 4 || (args[3] && args[3] !== '--dry-run')) throw new Error('用法：whoami import <chatgpt|claude> <导出文件> [--dry-run]');
    const { importOfficial } = await import('../cli/import.js');
    const dryRun = args[3] === '--dry-run', result = await importOfficial(root, args[1], args[2], { dryRun });
    console.log(dryRun ? `预览：${result.sessions} 个会话、${result.messages} 条消息；未写入文件。` : `导入 ${result.sessions} 个会话，创建 ${result.created} 个文件。`);
    return;
  }
  if (args[0] === 'demo') {
    if (args.length > 2 || (args[1] && args[1] !== '--clean')) throw new Error('用法：whoami demo [--clean]');
    const { demo } = await import('../cli/demo.js');
    const clean = args.includes('--clean'), result = await demo(root, { clean });
    console.log(clean ? `已清理 ${result.count} 个未修改的示例文件。` : '示例已放入演示目录，使用 /demo 进入演示模式。');
    return;
  }
  if (args[0] === 'backup') {
    const { createBackup, verifyBackup, restoreBackup } = await import('../cli/backup.js');
    if (args[1] === 'create' && args.length === 3) console.log(`已备份 ${(await createBackup(root, args[2])).count} 个文件。`);
    else if (args[1] === 'verify' && args.length === 3) {
      const names = await verifyBackup(args[2]); console.log(`校验通过：${names.length} 个文件`);
      for (const name of names) console.log(name);
    } else if (args[1] === 'restore' && args.length === 4) console.log(`已恢复 ${(await restoreBackup(args[2], args[3])).count} 个文件。`);
    else throw new Error('用法：whoami backup create <项目外 ZIP> | verify <ZIP> | restore <ZIP> <新目录>');
    return;
  }
  if (args[0] === 'semantic') {
    const { loadEmbeddingConfig, indexStatus, buildIndex, semanticSearch, clearCache } = await import('../cli/semantic.js');
    const action = args[1];
    if (action === 'clear' && args.length === 2) {
      console.log(`已清除 ${(await clearCache(root)).removed} 条缓存向量。`);
      return;
    }
    const config = await loadEmbeddingConfig(root);
    if (action === 'status' && args.length === 2) {
      const status = await indexStatus(root, config);
      console.log(`段落 ${status.total}；已索引 ${status.indexed}；待更新 ${status.pending}；读取失败 ${status.errors.length}`);
      if (status.errors.length) process.exitCode = 1;
      return;
    }
    if (action === 'index') {
      if (args.slice(2).some(x => !['--allow-remote', '--rebuild'].includes(x))) throw new Error('未知索引参数');
      const status = await indexStatus(root, config), rebuild = args.includes('--rebuild');
      console.log(`${config.remote ? '远程' : '本机'} embedding（${config.endpoint}）：准备处理 ${rebuild ? status.total : status.pending} 个段落。`);
      const result = await buildIndex(root, config, { allowRemote: args.includes('--allow-remote'), rebuild, expectedSnapshot: rebuild ? status.snapshot : status.pendingSnapshot });
      console.log(`索引已更新：${result.processed} 个段落。`);
      return;
    }
    if (action === 'search') {
      if (args.slice(2).some(x => x.startsWith('--') && x !== '--allow-remote')) throw new Error('未知检索参数');
      const question = args.slice(2).filter(x => x !== '--allow-remote').join(' ').trim();
      const result = await semanticSearch(root, config, question, { allowRemote: args.includes('--allow-remote') });
      for (const item of result.results) console.log(`${item.path}:${item.line}:${item.column + 1}  ${item.text}\n`);
      if (result.notice) console.log(result.notice);
      if (result.errors.length) { console.error(`读取失败：${result.errors.length} 个文件`); process.exitCode = 1; }
      return;
    }
    throw new Error('未知语义检索命令，请运行 whoami --help');
  }
  if (args[0] === 'migrate') {
    if (args.slice(1).some(x => x !== '--apply')) throw new Error('未知迁移参数');
    const { migrate } = await import('../cli/migrate.js');
    const apply = args.includes('--apply');
    const result = await migrate(root, { apply });
    console.log(`${apply ? '已复制' : '可复制'} ${result.copies.length} 个文件；冲突 ${result.conflicts.length} 个。旧文件均保留。`);
    for (const item of result.conflicts) console.log(`冲突（未覆盖）：${item.source} -> ${item.target}`);
    if (result.conflicts.length) process.exitCode = 1;
    return;
  }
  if (args[0] === 'search') {
    if (args.slice(1).some(x => x.startsWith('--') && !['--include-sensitive', '--include-demo'].includes(x))) throw new Error('未知搜索参数');
    const terms = args.slice(1).filter(x => !x.startsWith('--'));
    const result = await search(root, terms, { includeSensitive: args.includes('--include-sensitive'), includeDemo: args.includes('--include-demo') });
    for (const item of result.results) console.log(`${item.path}:${item.line}  ${item.text}`);
    if (result.errors.length) { console.error(`读取失败：${result.errors.length} 个文件`); process.exitCode = 1; }
    return;
  }
  if (args[0] === 'files') {
    if (args.slice(1).some(x => !['--include-sensitive', '--include-demo'].includes(x))) throw new Error('未知目录参数');
    const result = await inventory(root, { includeSensitive: args.includes('--include-sensitive'), includeDemo: args.includes('--include-demo') });
    for (const entry of result.entries) console.log(entry.path);
    if (result.errors.length) { console.error(`读取失败：${result.errors.length} 个文件`); process.exitCode = 1; }
    return;
  }
  if (args.length > 1 || (args.length && !['--save', '--resume'].includes(args[0]))) throw new Error('未知命令，请运行 whoami --help');
  if (!stdin.isTTY || !stdout.isTTY) throw new Error('交互式对话需要终端。请在终端运行 whoami。');
  let sessionModule;
  try { sessionModule = await import('../extensions/pi/session.js'); }
  catch (error) {
    if (error.code === 'ERR_MODULE_NOT_FOUND' && error.message.includes('@earendil-works/pi-coding-agent'))
      throw new Error('Pi 对话扩展尚未安装。需要时运行 npm install --prefix extensions/pi；也可以直接用 Codex 等助手打开档案。');
    throw error;
  }
  const { createSession, loadChatConfig } = sessionModule;
  const config = await loadChatConfig(root);
  const rl = readline.createInterface({ input: stdin, output: stdout });
  const access = { sensitive: false, demo: false, semantic: false };
  const persistence = args[0] === '--save' ? 'save' : args[0] === '--resume' ? 'resume' : 'memory';
  const consent = async prompt => /^y(?:es)?$/i.test((await rl.question(`\n${prompt} [y/N] `)).trim());
  let session;
  try {
    const resetSession = async (mode = 'memory') => {
      session?.dispose();
      session = await createSession({ root, consent, config, access, persistence: mode });
      session.subscribe(event => {
        if (event.type === 'message_update' && event.assistantMessageEvent.type === 'text_delta') stdout.write(event.assistantMessageEvent.delta);
        if (event.type === 'tool_execution_start') stdout.write(`\n[${event.toolName}]\n`);
      });
    };
    await resetSession(persistence);
    console.log('WhoAmI · /demo 演示 · /normal 返回 · /sensitive 问题 · /semantic 问题 · /quit 退出');
    while (true) {
      let question = (await rl.question('\n你 > ')).trim();
      if (!question) continue;
      if (['/quit', '/exit'].includes(question)) break;
      if (question === '/demo' || question === '/normal') {
        access.demo = question === '/demo'; access.sensitive = false;
        await resetSession(access.demo || persistence === 'memory' ? 'memory' : 'save');
        console.log(access.demo ? '已进入演示模式，仅使用演示数据。' : '已退出演示模式，开始新对话。');
        continue;
      }
      if (!access.demo && /(?:进入|体验|使用|开始|按).{0,8}(?:演示|demo)/i.test(question)) {
        access.demo = true; await resetSession();
        console.log('已进入演示模式，仅使用演示数据；输入 /normal 返回。');
      }
      const explicitSensitive = question.startsWith('/sensitive ');
      if (explicitSensitive) question = question.slice('/sensitive '.length).trim();
      access.semantic = !access.demo && question.startsWith('/semantic ');
      if (access.semantic) question = question.slice('/semantic '.length).trim();
      if (!question) continue;
      access.sensitive = !access.demo && (explicitSensitive || /健康|身体|症状|就医|病|药|体检|过敏|血压|血糖|血脂|心率|睡眠|疫苗|治疗|诊断|化验|身份证|护照|证件|身份信息/.test(question));
      if (config.isRemote && !await consent(`将本次问题及对话上下文发送到 ${config.endpoint}。继续？`)) continue;
      try {
        await session.prompt(access.semantic ? `请使用 whoami_semantic_search 检索，再回查原文。问题：${question}` : question);
        const last = session.messages.at(-1);
        if (last?.role === 'assistant' && last.stopReason === 'error') console.error(`\n模型请求失败：${last.errorMessage || '请检查接口和模型配置'}`);
      } catch (error) { console.error(`\n模型请求失败：${error.message || '请检查接口和模型配置'}`); }
      stdout.write('\n');
    }
  } finally { session?.dispose(); rl.close(); }
}

main().catch(error => { console.error(error.message || '运行失败'); process.exitCode = 1; });
