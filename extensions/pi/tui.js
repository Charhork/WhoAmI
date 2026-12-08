import { Container, Editor, Input, Markdown, ProcessTerminal, ScrollView, Text, TuiAltScreen, VStack,
  matchesKey, stripTerminalSequences } from '@earendil-works/pi-tui';
import { createSession, loadChatConfig } from './session.js';
import { configureFirstRun } from '../../cli/onboarding.js';
import { openExportGuide } from '../../cli/export-guide.js';

const color = (code, value) => `\x1b[${code}m${value}\x1b[0m`;
const green = value => color('32', value), dim = value => color('2', value), bold = value => color('1', value);
const safe = value => stripTerminalSequences(String(value ?? '')).replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]/g, '');
const editorTheme = { borderColor: green, selectList: { selectedPrefix: green, selectedText: green, description: dim, scrollInfo: dim, noMatch: dim } };
const markdownTheme = { heading: bold, link: green, linkUrl: dim, code: green, codeBlock: x => x, codeBlockBorder: dim,
  quote: x => x, quoteBorder: dim, hr: dim, listBullet: green, bold, italic: x => x, strikethrough: x => x, underline: x => x };
const toolNames = { whoami_read: '读取档案', whoami_search: '搜索档案', whoami_semantic_search: '语义检索', whoami_inventory: '查看目录',
  whoami_write: '写入档案', whoami_check: '检查档案', whoami_dedupe: '查找重复', whoami_demo_setup: '准备演示',
  whoami_import_local: '导入本机会话', whoami_import_official: '导入官方对话', whoami_archive_original: '归档原件', whoami_update: '更新项目',
  whoami_open_export: '打开导出入口' };
const commands = [
  { value: '/model', description: '设置模型' }, { value: '/help', description: '查看命令' },
  { value: '/import', description: '导入历史对话' },
  { value: '/demo', description: '进入演示' }, { value: '/normal', description: '返回个人档案' },
  { value: '/sensitive', description: '查询健康或身份资料' }, { value: '/semantic', description: '语义检索' },
  { value: '/quit', description: '退出' }
];

class HiddenInput extends Input {
  render(width) { return [` ${'*'.repeat(Math.min([...this.getValue()].length, Math.max(0, width - 2)))}`]; }
}

export async function runTui({ root, config, persistence = 'memory', terminal = new ProcessTerminal(), openExport = openExportGuide }) {
  const access = { sensitive: false, demo: false, semantic: false, remoteAllowed: false };
  const tui = new TuiAltScreen(terminal, false, undefined, { mouse: true });
  const transcript = new Container(), scroll = new ScrollView(transcript, { follow: 'end', primary: true, scrollbar: 'auto' });
  const header = new Text(), status = new Text(), inputArea = new Container();
  const footer = new Text(dim('Enter 发送 · Shift+Enter 换行 · PgUp/PgDn 滚动 · Ctrl+C 中断/退出'), 1, 0);
  const editor = new Editor(tui, editorTheme, { paddingX: 1 });
  editor.setAutocompleteProvider({
    triggerCharacters: ['/'],
    async getSuggestions(lines, cursorLine, cursorCol) {
      const prefix = lines[cursorLine]?.slice(0, cursorCol) || '';
      if (cursorLine !== 0 || !/^\/[a-z]*$/.test(prefix) || commands.some(item => item.value === prefix)) return null;
      const items = commands.filter(item => item.value.startsWith(prefix)).map(item => ({ ...item, label: item.value }));
      return items.length ? { items, prefix } : null;
    },
    applyCompletion(lines, cursorLine, cursorCol, item, prefix) {
      const copy = [...lines], suffix = ['/sensitive', '/semantic'].includes(item.value) ? ' ' : '';
      copy[cursorLine] = item.value + suffix + copy[cursorLine].slice(cursorCol);
      return { lines: copy, cursorLine, cursorCol: item.value.length + suffix.length };
    }
  });
  inputArea.addChild(editor);
  tui.setLayoutRoot(new VStack([
    { component: header, basis: 'auto' },
    { component: scroll, basis: 0, grow: 1, minSize: 1 },
    { component: status, basis: 'auto' },
    { component: inputArea, basis: 'auto', minSize: 3, maxSize: 12 },
    { component: footer, basis: 'auto' }
  ]));
  let session, currentAnswer, answerText = '', busy = false, pendingConsent, pendingField, closed = false;
  let resolveExit;
  const exited = new Promise(resolve => { resolveExit = resolve; });
  const refresh = () => tui.requestRender();
  const add = (text, style = x => x) => { transcript.addChild(new Text(style(safe(text)), 1, 0)); refresh(); };
  const updateHeader = () => header.setText(`${bold(' WhoAmI ')} ${dim('│')} ${access.demo ? '演示模式' : '个人档案'} ${dim('│')} ${safe(config.modelId)} ${dim('│')} ${config.isRemote ? '远程模型' : '本机模型'}`);
  const setStatus = value => { status.setText(value ? dim(` ${safe(value)}`) : ''); refresh(); };

  const consent = question => new Promise(resolve => {
    if (closed || pendingConsent) { resolve(false); return; }
    add(`\n${question}\n`, x => color('33', x));
    const input = new Input({ prompt: '允许？[y/N] ', placeholder: '输入 y 同意，直接回车拒绝' });
    const finish = allowed => {
      if (!pendingConsent) return;
      pendingConsent = undefined;
      inputArea.clear(); inputArea.addChild(editor); tui.setFocus(editor);
      scroll.scrollToEnd();
      add(allowed ? '已同意。' : '已拒绝。', dim);
      setStatus(busy ? '处理中…' : '');
      resolve(allowed);
    };
    pendingConsent = finish;
    input.onSubmit = answer => finish(/^(?:y|yes|是)$/i.test(answer.trim()));
    input.onEscape = () => finish(false);
    inputArea.clear(); inputArea.addChild(input); tui.setFocus(input);
    setStatus('请查看上方内容；可用 PageUp / PageDown 滚动。');
  });

  const askField = (question, { secret = false } = {}) => new Promise((resolve, reject) => {
    if (closed || pendingField) { reject(new Error('设置已取消')); return; }
    add(`\n${question}`, dim);
    const field = secret ? new HiddenInput({ prompt: ' ' }) : new Input({ prompt: ' ' });
    const finish = (value, cancelled = false) => {
      if (!pendingField) return;
      pendingField = undefined; inputArea.clear(); inputArea.addChild(editor); tui.setFocus(editor); refresh();
      if (cancelled) reject(new Error('设置已取消')); else resolve(value.trim());
    };
    pendingField = () => finish('', true);
    field.onSubmit = value => finish(value);
    field.onEscape = pendingField;
    inputArea.clear(); inputArea.addChild(field); tui.setFocus(field);
    setStatus('Enter 确认 · Esc 取消');
  });

  const resetSession = async (mode = 'memory') => {
    session?.dispose();
    session = await createSession({ root, consent, config, access, persistence: mode });
    session.subscribe(event => {
      if (event.type === 'message_update' && event.assistantMessageEvent.type === 'text_delta') {
        if (!currentAnswer) {
          add('\nWhoAmI', green);
          currentAnswer = new Markdown('', 1, 0, markdownTheme);
          answerText = ''; transcript.addChild(currentAnswer);
        }
        answerText += event.assistantMessageEvent.delta;
        currentAnswer.setText(safe(answerText)); refresh();
      } else if (event.type === 'tool_execution_start') {
        currentAnswer = undefined; add(`  ${toolNames[event.toolName] || event.toolName}…`, dim);
      }
    });
  };
  const close = async () => {
    if (closed) return;
    closed = true;
    if (pendingConsent) pendingConsent(false);
    if (pendingField) pendingField();
    if (busy) await session?.abort().catch(() => {});
    session?.dispose(); tui.stop(); resolveExit();
  };

  const showHistory = () => {
    for (const message of session.messages) {
      if (!['user', 'assistant'].includes(message.role)) continue;
      const contents = typeof message.content === 'string' ? message.content :
        (Array.isArray(message.content) ? message.content.filter(part => part?.type === 'text').map(part => part.text).join('\n') : '');
      if (!contents) continue;
      if (message.role === 'assistant') {
        add('\nWhoAmI', green);
        transcript.addChild(new Markdown(safe(contents), 1, 0, markdownTheme));
      } else add(`\n你\n${contents}`, bold);
    }
  };

  async function submit(input) {
    if (busy || closed) return;
    let question = input.trim();
    if (!question) return;
    scroll.scrollToEnd();
    editor.addToHistory(question);
    if (['/quit', '/exit'].includes(question)) { await close(); return; }
    busy = true; editor.disableSubmit = true;
    try {
      if (question === '/demo' || question === '/normal') {
        access.demo = question === '/demo'; access.sensitive = false; access.semantic = false;
        await resetSession(access.demo || persistence === 'memory' ? 'memory' : 'save');
        transcript.clear(); updateHeader();
        add(access.demo ? '已进入演示模式，仅使用演示数据。' : '已退出演示模式，开始新对话。', green);
        return;
      }
      if (question === '/' || question === '/help') {
        add('命令：/model 设置模型 · /import 导入对话 · /demo 演示 · /normal 返回 · /sensitive 问题 · /semantic 问题 · /quit 退出', dim);
        return;
      }
      if (question === '/model') {
        add(`当前模型：${config.modelId}\n当前接口：${config.endpoint}`, dim);
        const output = { write: text => { const line = String(text).trim(); if (line) add(line, dim); } };
        const next = await configureFirstRun(root, { ask: askField, validate: loadChatConfig, output, edit: true });
        try { await session.whoamiSetModel(next); }
        catch { add('设置已保存，但本次切换失败；请重启后使用。', x => color('31', x)); return; }
        access.remoteAllowed = false;
        updateHeader(); add('模型已更新。', green);
        return;
      }
      if (question === '/import') {
        add('导入对话：\n/import chatgpt  打开 ChatGPT\n/import claude  打开 Claude\n本机 Codex、Claude Code 或 OpenCode：直接告诉我要导入哪个。\n也可以先直接聊天。', dim);
        return;
      }
      if (question === '/import chatgpt' || question === '/import claude') {
        if (access.demo) throw new Error('演示模式不能打开真实账号的导出入口');
        const guide = await openExport(question.split(' ')[1]);
        add(`${guide.opened ? '已打开' : '请打开'} ${guide.url}\n${guide.instructions}`, dim);
        return;
      }
      if (/^\/[A-Za-z][\w-]*(?:\s|$)/.test(question) && !/^\/(?:sensitive|semantic)\s/.test(question)) {
        add('未知命令，输入 /help 查看可用命令。', dim); return;
      }
      if (!access.demo && /(?:进入|体验|使用|开始|按).{0,8}(?:演示|demo)/i.test(question)) {
        access.demo = true; await resetSession(); transcript.clear(); updateHeader();
        add('已进入演示模式，仅使用演示数据；输入 /normal 返回。', green);
      }
      const explicitSensitive = question.startsWith('/sensitive ');
      if (explicitSensitive) question = question.slice('/sensitive '.length).trim();
      access.semantic = !access.demo && question.startsWith('/semantic ');
      if (access.semantic) question = question.slice('/semantic '.length).trim();
      if (!question) return;
      access.sensitive = !access.demo && (explicitSensitive || /健康|身体|症状|就医|病|药|体检|过敏|血压|血糖|血脂|心率|睡眠|疫苗|治疗|诊断|化验|身份证|护照|证件|身份信息/.test(question));
      add(`\n你\n${question}`, bold);
      if (config.isRemote && !access.remoteAllowed) {
        if (!await consent(`本次会话的聊天及按需读取的个人档案会发送到 ${config.endpoint}。允许？`)) return;
        access.remoteAllowed = true;
      }
      currentAnswer = undefined; setStatus('正在思考…');
      await session.prompt(access.semantic ? `请使用 whoami_semantic_search 检索，再回查原文。问题：${question}` : question);
      const last = session.messages.at(-1);
      if (last?.role === 'assistant' && last.stopReason === 'error') add(`模型请求失败：${last.errorMessage || '请检查接口和模型配置'}`, x => color('31', x));
    } catch (error) { if (!closed) add(`操作失败：${error.message || '请重试'}`, x => color('31', x)); }
    finally { busy = false; editor.disableSubmit = false; currentAnswer = undefined; if (!closed) { setStatus(''); refresh(); } }
  }

  editor.onSubmit = text => { void submit(text); };
  tui.addInputListener(data => {
    if (!matchesKey(data, 'ctrl+c')) return;
    if (pendingConsent) pendingConsent(false);
    else if (pendingField) pendingField();
    else if (busy) { setStatus('正在中断…'); void session?.abort(); }
    else void close();
    return { consume: true };
  });
  try {
    await resetSession(persistence);
    updateHeader();
    if (persistence === 'resume') showHistory();
    add('输入问题开始，输入 / 查看命令。', dim);
    tui.setFocus(editor); tui.start();
    await exited;
  } finally {
    if (!closed) { session?.dispose(); tui.stop(); }
  }
}
