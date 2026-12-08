# -*- coding: utf-8 -*-
"""豆包网页版适配器（DrissionPage 后端）。

接口、请求体和字段解析沿用 system/tools/doubao/ext/content.js 里的 WhoAmI 补丁
（v2 全量 / v7 侧栏清单 / v8 增量）。输出文件名和 state.json 结构保持不变，
所以扩展时代留下的基线可以直接接着增量。

页面脚本一律写成「函数体」，由 DrissionPage 的 run_js 包成 function(){} 执行；
异步动作放在 window.__ws 的方法里，返回 Promise，run_js 会等它完成。
"""

ID = "doubao"
NAME = "豆包"
ENTRY_URL = "https://www.doubao.com/chat/"
HOST_SUFFIX = "doubao.com"
LOCAL_PORT = 9411
FILE_PREFIX = "doubao"
STATE_FILE = "system/tools/doubao/state.json"  # 沿用旧基线
OUT_DIR = "data/00-inbox/chats"
LOGIN_HINT = "请在弹出的浏览器窗口里点「登录」并扫码；登录后会自动继续，不用再做别的"
LOGIN_WAIT_MIN = 20  # 分钟
PAGE_LIMIT = 20
MAX_SAFE_INT = 9007199254740991

# 页面内公共对象：请求一页消息。幂等，可重复注入。
PRELUDE_JS = r"""
if (window.__ws && window.__ws.v === 1) return 'ok';
const pmj = (v) => {
  if (typeof v === 'string') { try { return JSON.parse(v); } catch (e) { return null; } }
  return (v && typeof v === 'object') ? v : null;
};
const walkText = (o) => {
  if (typeof o === 'string') return o;
  if (Array.isArray(o)) return o.map(walkText).filter(Boolean).join('\n');
  if (o && typeof o === 'object') {
    if (typeof o.text === 'string') return o.text;
    if (typeof o.content === 'string') return o.content;
    return Object.values(o).map(walkText).filter(Boolean).join('\n');
  }
  return '';
};
const extractText = (raw) => {
  const block = pmj(raw.content_block);
  let t = '';
  if (block) t = walkText(block);
  if (!t) {
    for (const k of ['content', 'content_obj', 'message_content', 'brief', 'text', 'tts_content']) {
      const v = raw[k];
      const p = pmj(v);
      if (typeof p === 'string' && p.length) { t = p; break; }
      if (p && typeof p === 'object') {
        const c = p.text || p.content || p.message;
        if (typeof c === 'string' && c.length) { t = c; break; }
      }
    }
  }
  return (t || '').trim();
};
const inferRole = (raw) => {
  if (raw.sender_type === 1 || raw.user_type === 1 || raw.from_user_id || (raw.sender && raw.sender.user_id)) return 'user';
  if (raw.bot_reply_message_id || raw.reply_id || raw.sender_type === 2 || raw.user_type === 2) return 'assistant';
  if (raw.message_type === 1 && raw.content) return 'user';
  return (raw.content && !raw.brief) ? 'user' : 'assistant';
};
const tsOf = (m) => {
  for (const k of ['create_time', 'created_at', 'timestamp', 'time', 'send_time']) {
    const v = Number(m[k]);
    if (Number.isFinite(v) && v > 1000000000) return v > 1e12 ? Math.floor(v / 1000) : v;
  }
  return null;
};
const idxOf = (m) => Number(m.index_in_conv || m.index || m.message_index || 0);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
window.__ws = {
  v: 1,
  buildQs() {
    return new URLSearchParams({
      version_code: '20800', language: 'zh', device_platform: 'web', aid: '497858',
      real_aid: '497858', pkg_type: 'release_version', region: 'SG', sys_region: 'SG',
      samantha_web: '1', web_platform: 'browser', 'use-olympus-account': '1',
      web_tab_id: Math.random().toString(36).slice(2)
    }).toString();
  },
  // 拉一页：direction=1 往更早翻，3 往更新翻
  async page(cid, anchor, direction) {
    const body = {
      cmd: 3100,
      uplink_body: {
        pull_singe_chain_uplink_body: {
          conversation_id: cid, anchor_index: anchor, conversation_type: 3, direction,
          limit: PAGE_LIMIT_PLACEHOLDER, ext: {}, filter: { index_list: [] },
          evaluate_ab_params: '', evaluate_common_params: ''
        }
      },
      sequence_id: Math.random().toString(36).slice(2), channel: 2, version: '1'
    };
    let res;
    try {
      res = await fetch('/im/chain/single?' + this.buildQs(), {
        method: 'POST', credentials: 'include',
        headers: {
          accept: 'application/json, text/plain, */*', 'agw-js-conv': 'str',
          'content-type': 'application/json; encoding=utf-8'
        },
        body: JSON.stringify(body)
      });
    } catch (e) {
      return { error: 'network: ' + String(e).slice(0, 200) };
    }
    if (!res.ok) return { error: 'HTTP ' + res.status, status: res.status };
    let data;
    try { data = await res.json(); } catch (e) { return { error: 'bad json' }; }
    const d0 = data && data.downlink_body;
    const dl = (d0 && (d0.pull_singe_chain_downlink_body || d0.pull_single_chain_downlink_body))
      || (data && (data.pull_single_chain_downlink_body || data.pull_singe_chain_downlink_body))
      || (data && data.data && data.data.downlink_body && (data.data.downlink_body.pull_singe_chain_downlink_body || data.data.downlink_body.pull_single_chain_downlink_body));
    if (!dl) {
      return { error: 'no downlink', code: data && (data.code || data.status_code || data.status), snippet: JSON.stringify(data).slice(0, 300) };
    }
    const arr = Array.isArray(dl.messages) ? dl.messages : [];
    return {
      has_more: Boolean(dl.has_more), raw_count: arr.length,
      msgs: arr.map((m) => ({ role: inferRole(m), text: extractText(m), index: idxOf(m), ts: tsOf(m) }))
    };
  },
  // 滚动左侧栏，收集会话 id 与标题
  async list() {
    const map = new Map();
    const grab = () => {
      document.querySelectorAll('a[href*="/chat/"]').forEach((a) => {
        const mm = (a.getAttribute('href') || '').match(/\/chat\/(?:bot\/chat\/)?(\d+)/);
        if (mm) {
          const t = (a.innerText || '').trim().split('\n')[0].slice(0, 80);
          if (!map.has(mm[1]) || (!map.get(mm[1]) && t)) map.set(mm[1], t);
        }
      });
    };
    grab();
    let best = null;
    for (const el of document.querySelectorAll('div')) {
      const r = el.getBoundingClientRect();
      if (r.left < 450 && el.scrollHeight > el.clientHeight + 150 && el.clientHeight > 250) {
        if (!best || el.scrollHeight > best.scrollHeight) best = el;
      }
    }
    if (best) {
      let stable = 0;
      for (let i = 0; i < 80 && stable < 4; i++) {
        const before = best.scrollTop;
        best.scrollTop = Math.min(best.scrollHeight, best.scrollTop + best.clientHeight * 0.8);
        await sleep(600);
        grab();
        if (best.scrollTop === before) stable++; else stable = 0;
      }
      best.scrollTop = 0;
    }
    grab();
    return Array.from(map.entries()).map(([id, title]) => ({ id: id, title: title || '' }));
  }
};
return 'ok';
""".replace("PAGE_LIMIT_PLACEHOLDER", str(PAGE_LIMIT))

ENSURE_JS = "return (window.__ws && window.__ws.v === 1) ? 'ready' : 'missing'"
LIST_JS = "return window.__ws.list()"
PAGE_JS = "return window.__ws.page(arguments[0], arguments[1], arguments[2])"

# 登录状态：'in' / 'out' / 'unknown'
# 未登录时页面右上有可见的「登录」按钮；登录后按钮消失、侧栏出现带数字 id 的会话链接。
# 2026-12-07 实测（未登录页）：「登录」元素是 div/span，不是 button；侧栏只有 /chat/workspace 一个链接。
LOGIN_JS = r"""
const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
const convLink = Array.from(document.querySelectorAll('a[href*="/chat/"]'))
  .some((a) => /\/chat\/(?:bot\/chat\/)?\d{8,}/.test(a.getAttribute('href') || ''));
if (convLink) return 'in';
for (const e of document.querySelectorAll('button, a, div, span')) {
  if ((e.innerText || '').trim() === '登录' && vis(e)) return 'out';
}
if (document.readyState !== 'complete') return 'unknown';
if (!document.body || (document.body.innerText || '').trim().length < 20) return 'unknown';
if (!document.querySelector('textarea, [contenteditable="true"]')) return 'unknown';
return 'in';
"""

# 风控：被带到验证页
RISK_JS = r"""
const h = location.hostname;
if (h && !h.endsWith('HOST_SUFFIX_PLACEHOLDER')) return 'offsite:' + location.href.slice(0, 120);
if (/verify|captcha|sec-\?challenge/i.test(location.href)) return 'verify:' + location.href.slice(0, 120);
return '';
""".replace("HOST_SUFFIX_PLACEHOLDER", HOST_SUFFIX)

READY_JS = "return document.querySelectorAll('a[href*=\"/chat/\"]').length"
