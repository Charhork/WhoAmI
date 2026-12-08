import { Container, Editor, Input, Markdown, ProcessTerminal, ScrollView, Text, TuiAltScreen, VStack,
  matchesKey, stripTerminalSequences } from '@earendil-works/pi-tui';
import { createSession } from './session.js';

const color = (code, value) => `\x1b[${code}m${value}\x1b[0m`;
const green = value => color('32', value), dim = value => color('2', value), bold = value => color('1', value);
const safe = value => stripTerminalSequences(String(value ?? '')).replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]/g, '');
const editorTheme = { borderColor: green, selectList: { selectedPrefix: green, selectedText: green, description: dim, scrollInfo: dim, noMatch: dim } };
const markdownTheme = { heading: bold, link: green, linkUrl: dim, code: green, codeBlock: x => x, codeBlockBorder: dim,
  quote: x => x, quoteBorder: dim, hr: dim, listBullet: green, bold, italic: x => x, strikethrough: x => x, underline: x => x };
const toolNames = { whoami_read: '读取档案', whoami_search: '搜索档案', whoami_semantic_search: '语义检索', whoami_inventory: '查看目录',
  whoami_write: '写入档案', whoami_check: '检查档案', whoami_dedupe: '查找重复', whoami_demo_setup: '准备演示',
  whoami_import_local: '导入本机会话', whoami_import_official: '导入官方对话', whoami_archive_original: '归档原件', whoami_update: '更新项目' };

export async function runTui({ root, config, persistence = 'memory', terminal = new ProcessTerminal() }) {
  const access = { sensitive: false, demo: false, semantic: false };
  const tui = new TuiAltScreen(terminal, false, undefined, { mouse: true });
  const transcript = new Container(), scroll = new ScrollView(transcript, { follow: 'end', primary: true, scrollbar: 'auto' });
  const header = new Text(), status = new Text(), inputArea = new Container();
  const footer = new Text(dim('Enter 发送 · Shift+Enter 换行 · PgUp/PgDn 滚动 · Ctrl+C 中断/退出'), 1, 0);
  const editor = new Editor(tui, editorTheme, { paddingX: 1 });
  inputArea.addChild(editor);
  tui.setLayoutRoot(new VStack([
    { component: header, basis: 'auto' },
    { component: scroll, basis: 0, grow: 1, minSize: 1 },
    { component: status, basis: 'auto' },
    { component: inputArea, basis: 'auto', minSize: 3, maxSize: 12 },
    { component: footer, basis: 'auto' }
  ]));
  let session, currentAnswer, answerText = '', busy = false, pendingConsent, closed = false;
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
    if (busy) await session?.abort().catch(() => {});
    session?.dispose(); tui.stop(); resolveExit();
  };

  const showHistory = () => {
    for (const message of session.messages) {
      if (!['user', 'assistant', 'toolResult'].includes(message.role)) continue;
      const contents = typeof message.content === 'string' ? message.content :
        (Array.isArray(message.content) ? message.content.filter(part => part?.type === 'text').map(part => part.text).join('\n') : '');
      if (!contents) continue;
      if (message.role === 'assistant') {
        add('\nWhoAmI', green);
        transcript.addChild(new Markdown(safe(contents), 1, 0, markdownTheme));
      } else add(`\n${message.role === 'user' ? '你' : '工具结果'}\n${contents}`, message.role === 'user' ? bold : dim);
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
      if (config.isRemote && !await consent(`将本次问题及对话上下文发送到 ${config.endpoint}。继续？`)) return;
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
    else if (busy) { setStatus('正在中断…'); void session?.abort(); }
    else void close();
    return { consume: true };
  });
  try {
    await resetSession(persistence);
    updateHeader();
    if (persistence === 'resume') showHistory();
    add('输入问题开始。/demo 演示 · /normal 返回 · /sensitive 问题 · /semantic 问题 · /quit 退出', dim);
    tui.setFocus(editor); tui.start();
    await exited;
  } finally {
    if (!closed) { session?.dispose(); tui.stop(); }
  }
}
