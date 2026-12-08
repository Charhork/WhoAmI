'use strict';

const $ = id => document.getElementById(id);
const tokenFromUrl = location.hash.slice(1);
if (tokenFromUrl) {
  sessionStorage.setItem('whoami-ui-token', tokenFromUrl);
}
const token = sessionStorage.getItem('whoami-ui-token') || '';
let version = null, saved = false, dirty = false, busy = false, keyAvailable = false;
const form = $('settings');

async function api(url, body) {
  const options = { headers: { 'X-Whoami-Token': token } };
  if (body !== undefined) { options.method = 'POST'; options.headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(body); }
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || '操作失败，请重试。');
  return data;
}

function selected() { return form.querySelector('input[name="provider"]:checked')?.value || 'openai-compatible'; }
function display(message, error = false) {
  const el = $('result'); el.hidden = !message; el.textContent = message; el.classList.toggle('error', error);
}
function sync() {
  const remote = selected() === 'openai-compatible';
  $('remote-fields').hidden = !remote; $('local-fields').hidden = remote;
  $('details-title').textContent = remote ? '远程接口' : '本地模型';
  $('details-description').textContent = remote ? '填写服务商提供的接口地址和 embedding 模型名。' : '指定已经下载好的 Sentence Transformers 模型目录。';
  $('test-explainer').textContent = remote ? '测试会向接口发送固定测试文字，不会发送你的档案，可能产生费用。' : '测试会加载本地模型并处理固定的测试文字，不会自动下载。';
  $('key-status').textContent = keyAvailable && !dirty ? '已在当前服务环境中检测到该变量；密钥不会显示或保存到配置。' : '仅填写变量名；测试时本机进程会读取该变量，不会显示或保存密钥。';
  $('test').disabled = busy || !saved || dirty;
  $('save').disabled = busy;
}
function values() {
  const provider = selected();
  return { provider, model: (provider === 'openai-compatible' ? $('remote-model') : $('local-model')).value.trim(),
    endpoint: $('endpoint').value.trim(), api_key_env: $('api-key-env').value.trim(), device: $('device').value,
    revision: $('revision').value.trim(), batch_size: Number($('batch-size').value), max_chunk_chars: Number($('max-chars').value), min_score: Number($('min-score').value) };
}
async function load() {
  const data = await api('/api/config');
  version = data.version; saved = data.saved; dirty = false; keyAvailable = data.keyAvailable;
  const c = data.config;
  const radio = form.querySelector(`input[name="provider"][value="${c.provider === 'sentence-transformers' ? 'sentence-transformers' : 'openai-compatible'}"]`);
  radio.checked = true;
  $('endpoint').value = c.endpoint || ''; $('api-key-env').value = c.api_key_env || '';
  $('remote-model').value = c.provider === 'openai-compatible' ? c.model || '' : '';
  $('local-model').value = c.provider === 'sentence-transformers' ? c.model || '' : '';
  if (c.device && ![...$('device').options].some(option => option.value === c.device)) $('device').add(new Option(c.device, c.device));
  $('device').value = c.device || 'cpu'; $('revision').value = c.revision ?? '1';
  $('batch-size').value = c.batch_size ?? 16; $('max-chars').value = c.max_chunk_chars ?? 1200; $('min-score').value = c.min_score ?? 0;
  sync();
}
form.addEventListener('input', () => { dirty = true; display(''); sync(); });
form.addEventListener('change', () => { dirty = true; sync(); });
form.addEventListener('submit', async event => {
  event.preventDefault(); busy = true; display(''); sync();
  try { await api('/api/config', { version, config: values() }); await load(); display('设置已保存。现在可以主动测试连接。'); }
  catch (error) { display(error.message, true); }
  finally { busy = false; sync(); }
});
$('test').addEventListener('click', async () => {
  busy = true; display('正在测试，请稍候…'); sync();
  try { const result = await api('/api/test', { version }); display(`测试成功 · 向量维度 ${result.dimensions}`); }
  catch (error) { display(error.message, true); }
  finally { busy = false; sync(); }
});
load().catch(error => { $('alert').hidden = false; $('alert').textContent = error.message; form.hidden = true; });

// 问答与模型配置：检索始终在本机；发送前展示明确的资料预览。
let chatVersion = null, chatConfig = null, conversation = [];
function showView(name) {
  for (const key of ['chat', 'model', 'embedding']) $(key + '-view').hidden = key !== name;
  for (const button of document.querySelectorAll('[data-view]')) button.classList.toggle('active', button.dataset.view === name);
  document.body.classList.toggle('chat-active', name === 'chat');
  $('page-title').textContent = { chat: '个人问答', model: '设置 / 聊天模型', embedding: '设置 / 语义检索' }[name];
}
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => showView(button.dataset.view)));
function chatStatus(message, error = false, target = 'chat-status') {
  const element = $(target); element.hidden = !message; element.textContent = message; element.classList.toggle('error', error);
}
async function loadChatConfig() {
  const data = await api('/api/chat/config');
  chatVersion = data.version; chatConfig = data.config;
  $('chat-endpoint').value = chatConfig.endpoint || '';
  $('chat-model').value = chatConfig.model || '';
  $('chat-key-env').value = chatConfig.api_key_env ?? 'WHOAMI_CHAT_API_KEY';
  $('chat-key-status').textContent = data.keyStored ? '已为当前接口保存本机密钥；密钥不会显示。' : data.keyAvailable ? '已检测到环境变量；当前接口没有保存的本机密钥。' : '没有保存本机密钥时，可使用启动服务时的环境变量。';
}
$('chat-settings').addEventListener('submit', async event => {
  event.preventDefault(); $('chat-save').disabled = true; chatStatus('', false, 'chat-settings-result');
  try {
    const config = { endpoint: $('chat-endpoint').value.trim(), model: $('chat-model').value.trim(), api_key_env: $('chat-key-env').value.trim() };
    const apiKey = $('chat-api-key').value;
    if (apiKey && $('chat-forget-key').checked) throw new Error('请填写新密钥或选择删除，不要同时进行。');
    await api('/api/chat/config', { version: chatVersion, config, apiKey, forgetKey: $('chat-forget-key').checked });
    $('chat-api-key').value = ''; $('chat-forget-key').checked = false;
    await loadChatConfig();
    chatStatus('聊天模型已保存。回到个人问答查找资料。', false, 'chat-settings-result');
  } catch (error) { chatStatus(error.message, true, 'chat-settings-result'); }
  finally { $('chat-save').disabled = false; }
});
$('chat-test').addEventListener('click', async () => {
  if (!chatVersion) { chatStatus('请先保存聊天模型配置。', true, 'chat-settings-result'); return; }
  $('chat-test').disabled = true; chatStatus('正在发送固定测试文字…', false, 'chat-settings-result');
  try { await api('/api/chat/test', { configVersion: chatVersion }); chatStatus('连接成功。', false, 'chat-settings-result'); }
  catch (error) { chatStatus(error.message, true, 'chat-settings-result'); }
  finally { $('chat-test').disabled = false; }
});
function scrollChat() { $('chat-scroll').scrollTop = $('chat-scroll').scrollHeight; }
function resizeComposer() {
  const input = $('question'); input.style.height = 'auto'; input.style.height = Math.min(input.scrollHeight, 180) + 'px';
  if (!input.disabled) $('search-button').disabled = !input.value.trim();
}
function appendInline(parent, text) {
  const pattern = /(\*\*[^*\n]+\*\*|`[^`\n]+`|\[[^\]\n]+\]\(https?:\/\/[^\s)]+\))/g;
  let position = 0, match;
  while ((match = pattern.exec(text))) {
    parent.append(document.createTextNode(text.slice(position, match.index)));
    const token = match[0]; let element;
    if (token.startsWith('**')) { element = document.createElement('strong'); element.textContent = token.slice(2, -2); }
    else if (token.startsWith('`')) { element = document.createElement('code'); element.textContent = token.slice(1, -1); }
    else { const split = token.lastIndexOf(']('); element = document.createElement('a'); element.textContent = token.slice(1, split); element.href = token.slice(split + 2, -1); element.target = '_blank'; element.rel = 'noopener noreferrer'; }
    parent.append(element); position = pattern.lastIndex;
  }
  parent.append(document.createTextNode(text.slice(position)));
}
function renderAnswer(container, text) {
  let list = null, code = null;
  for (const line of text.split('\n')) {
    if (/^\s*```/.test(line)) {
      if (code) { code = null; } else { const pre = document.createElement('pre'); code = document.createElement('code'); pre.append(code); container.append(pre); }
      list = null; continue;
    }
    if (code) { code.textContent += (code.textContent ? '\n' : '') + line; continue; }
    if (!line.trim()) { list = null; continue; }
    const item = line.match(/^\s*(?:[-*•]|\d+[.)])\s+(.+)$/);
    if (item) {
      if (!list) { list = document.createElement('ul'); container.append(list); }
      const li = document.createElement('li'); appendInline(li, item[1]); list.append(li); continue;
    }
    list = null;
    const heading = line.match(/^#{1,4}\s+(.+)$/);
    const element = document.createElement(heading ? 'h3' : 'p'); appendInline(element, heading ? heading[1] : line); container.append(element);
  }
}
$('question').addEventListener('input', resizeComposer);
$('question').addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing && event.keyCode !== 229) { event.preventDefault(); $('question-form').requestSubmit(); }
});
$('question-form').addEventListener('submit', async event => {
  event.preventDefault();
  const question = $('question').value.trim();
  if (!question) return;
  if (!chatVersion || !chatConfig?.endpoint) { chatStatus('请先在“聊天模型”中配置模型。', true); return; }
  const history = conversation.slice(-6).map(item => ({ role: item.role, content: item.content.slice(0, 1200) }));
  $('search-button').disabled = true; $('question').disabled = true; $('new-chat').disabled = true; chatStatus('');
  $('welcome').hidden = true; $('conversation').hidden = false;
  const entry = document.createElement('div'); entry.className = 'conversation-turn';
  const userMessage = document.createElement('div'); userMessage.className = 'message-user'; userMessage.textContent = question;
  const assistant = document.createElement('div'); assistant.className = 'message-assistant';
  const avatar = document.createElement('span'); avatar.className = 'assistant-avatar'; avatar.textContent = 'W'; avatar.setAttribute('aria-hidden', 'true');
  const body = document.createElement('div'); body.className = 'assistant-body';
  const pending = document.createElement('div'); pending.className = 'thinking'; pending.setAttribute('role', 'status'); pending.textContent = '正在思考';
  body.append(pending); assistant.append(avatar, body); entry.append(userMessage, assistant); $('conversation-items').append(entry); scrollChat();
  try {
    const plan = await api('/api/chat/plan', { question, history, configVersion: chatVersion });
    const search = await api('/api/chat/search', { question, level: plan.level, terms: plan.terms, web: plan.web, automatic: true, history });
    const data = await api('/api/chat/answer', { searchId: search.searchId, configVersion: chatVersion, confirm: true });
    conversation.push({ role: 'user', content: question }, { role: 'assistant', content: data.answer });
    pending.remove(); renderAnswer(body, data.answer);
    for (const [i, source] of data.sources.entries()) {
      const details = document.createElement('details'); details.className = 'source';
      const summary = document.createElement('summary'); summary.textContent = source.kind === 'web' ? `[${i + 1}] 网页 · ${source.heading}` : `[${i + 1}] ${source.path}:${source.line}`;
      const excerpt = document.createElement('pre'); excerpt.textContent = source.excerpt;
      details.append(summary, excerpt);
      if (source.kind === 'web') { const link = document.createElement('a'); link.href = source.path; link.target = '_blank'; link.rel = 'noopener noreferrer'; link.textContent = '打开网页来源'; details.append(link); }
      body.append(details);
    }
    $('question').value = '';
    chatStatus(search.notice.includes('联网搜索失败') ? search.notice : '');
    scrollChat();
  } catch (error) { entry.remove(); if (!conversation.length) { $('conversation').hidden = true; $('welcome').hidden = false; } chatStatus(error.message, true); }
  finally { $('question').disabled = false; $('new-chat').disabled = false; resizeComposer(); $('question').focus(); }
});
$('new-chat').addEventListener('click', () => { conversation = []; $('conversation-items').replaceChildren(); $('conversation').hidden = true; $('welcome').hidden = false; $('question').value = ''; chatStatus(''); showView('chat'); resizeComposer(); $('question').focus(); });
showView('chat'); resizeComposer();
loadChatConfig().catch(error => chatStatus(error.message, true));
