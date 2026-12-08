'use strict';

const $ = id => document.getElementById(id);
const tokenFromUrl = location.hash.slice(1);
if (tokenFromUrl) {
  sessionStorage.setItem('whoami-ui-token', tokenFromUrl);
  history.replaceState(null, '', location.pathname);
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
