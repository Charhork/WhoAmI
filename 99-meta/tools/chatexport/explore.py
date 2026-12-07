# -*- coding: utf-8 -*-
"""探路模式：把平台页面实际调用的接口录下来，用来给新平台写适配器。

做法：在页面脚本之前装一个 fetch / XHR 钩子，录下请求和 JSON 响应；打开平台入口，
再点进第一个会话。不依赖浏览器的网络调试域，所以 Chromium 和 Firefox 两套后端都能用。

录到的内容含真实对话，只落在本机 `99-meta/tools/.browser/explore/`（不进 git）。
终端只打印不含内容的摘要：次数、状态码、最大体积、响应的顶层字段名。

    python websync.py chatgpt,claude,gemini --explore
    python websync.py doubao --explore --mode firefox
"""
import json
import os
import re
import time
from urllib.parse import urlsplit

CAPTURE_HOOK_JS = r"""
if (window.__cap && window.__cap.v === 1) return;
const cap = { v: 1, items: [], max: 400, maxBody: 300000 };
window.__cap = cap;
const isJson = (ct) => /json|javascript|text\/plain/i.test(ct || '');
const push = (r) => { if (cap.items.length < cap.max) cap.items.push(r); };
const of = window.fetch;
if (typeof of === 'function') {
  window.fetch = function(input, init) {
    const url = typeof input === 'string' ? input : (input && input.url) || '';
    const method = (init && init.method) || (input && input.method) || 'GET';
    let req = init && init.body;
    if (typeof req !== 'string') req = req ? String(req) : null;
    const t0 = Date.now();
    return of.apply(this, arguments).then((res) => {
      const ct = res.headers.get('content-type') || '';
      if (isJson(ct)) {
        res.clone().text().then((txt) => push({ t: 'fetch', url: url, method: method, status: res.status,
          ct: ct.slice(0, 60), ms: Date.now() - t0, req: req ? req.slice(0, 6000) : null,
          body: txt.slice(0, cap.maxBody) })).catch(() => {});
      }
      return res;
    }, (e) => { push({ t: 'fetch', url: url, method: method, status: -1, err: String(e).slice(0, 200) }); throw e; });
  };
}
const xo = XMLHttpRequest.prototype.open;
const xs = XMLHttpRequest.prototype.send;
XMLHttpRequest.prototype.open = function(m, u) { this.__m = m; this.__u = u; return xo.apply(this, arguments); };
XMLHttpRequest.prototype.send = function(body) {
  this.addEventListener('loadend', () => {
    const ct = this.getResponseHeader('content-type') || '';
    if (!isJson(ct)) return;
    let txt = '';
    try { if (typeof this.responseText === 'string') txt = this.responseText; } catch (e) {}
    push({ t: 'xhr', url: this.__u, method: this.__m, status: this.status, ct: ct.slice(0, 60),
      req: typeof body === 'string' ? body.slice(0, 6000) : null, body: txt.slice(0, cap.maxBody) });
  });
  return xs.apply(this, arguments);
};
return;
"""

# 已知入口和「会话链接」的样子；只用于探路，正式抓取靠 adapters/web/ 里的适配器
EXPLORE_HINTS = {
    "chatgpt": {"entry": "https://chatgpt.com/", "link": r"^/c/[0-9A-Za-z_-]{8,}"},
    "claude": {"entry": "https://claude.ai/recents", "link": r"^/chat/[0-9a-fA-F-]{8,}"},
    "gemini": {"entry": "https://gemini.google.com/app", "link": r"^/app/[0-9A-Za-z_-]{6,}"},
    "doubao": {"entry": "https://www.doubao.com/chat/", "link": r"^/chat/\d{8,}"},
}
PAGE_INFO_JS = r"""
const txt = (document.body && document.body.innerText || '').slice(0, 4000);
return { url: location.href.slice(0, 160), title: document.title.slice(0, 80),
  loginButton: /(登录|Log in|Sign in)/i.test(txt) };
"""
CLICK_FIRST_JS = r"""
const re = new RegExp(arguments[0]);
const a = Array.from(document.querySelectorAll('a[href]')).find((x) => re.test(x.getAttribute('href') || ''));
if (!a) return null;
a.click();
return (a.getAttribute('href') || '').slice(0, 100);
"""
DUMP_JS = "return window.__cap ? window.__cap.items : []"


def mask(path):
    """摘要里不出现真实会话 id。"""
    return re.sub(r"[0-9a-fA-F]{16,}|\d{9,}", "<id>", path)


def summarize(items):
    """按「方法 + 域名 + 路径」归并；只输出次数、状态码、最大体积和响应的顶层字段名。"""
    groups, order = {}, []
    for it in items:
        p = urlsplit(it.get("url") or "")
        if not p.netloc:
            continue
        key = "%s %s%s" % (it.get("method"), p.netloc, mask(p.path))
        if key not in groups:
            groups[key] = {"n": 0, "status": [], "size": 0, "keys": None}
            order.append(key)
        g = groups[key]
        g["n"] += 1
        if it.get("status") not in g["status"]:
            g["status"].append(it.get("status"))
        g["size"] = max(g["size"], len(it.get("body") or ""))
        if g["keys"] is None:
            try:
                obj = json.loads(it.get("body") or "")
                if isinstance(obj, dict):
                    g["keys"] = sorted(obj.keys())[:12]
                elif isinstance(obj, list):
                    g["keys"] = ["<list:%d>" % len(obj)]
                else:
                    g["keys"] = [type(obj).__name__]
            except ValueError:
                g["keys"] = ["<non-json>"]
    return [(k, groups[k]) for k in order]


def run(args, log, profile_root):
    import websync as w
    from cdp_attach import LABELS, AttachBackend, AttachError, find_devtools_ws

    names = [x.strip() for x in args.platform.split(",") if x.strip()]
    if args.mode == "firefox":
        from bidi_attach import BidiError, FirefoxBidiBackend

        b = FirefoxBidiBackend(log, profile=args.profile, own_profile=False, port=args.firefox_port)
        try:
            b.connect()
        except BidiError as e:
            raise w.NoBrowser("Firefox：%s" % e)
    else:
        if args.mode == "isolated":
            raise w.NoBrowser("探路模式请用 attach（默认）或 firefox")
        if not find_devtools_ws():
            raise w.NoBrowser("没有发现已开启远程调试的浏览器")
        cands = find_devtools_ws()
        registered = [c for c in cands if c[0] in LABELS]
        cands = registered or cands
        if args.browser:
            cands = [c for c in cands if c[0] == args.browser]
        if not cands:
            raise w.NoBrowser("%s 没有开启远程调试" % args.browser)
        if len(cands) > 1:
            raise w.NeedChoice("发现多个可接管的浏览器（%s），请告诉我要用哪一个"
                               % "、".join(LABELS.get(c[0], c[0]) for c in cands))
        wait_min = args.wait if args.wait is not None else 20
        b = AttachBackend(log, wait_s=5 if args.no_wait else wait_min * 60,
                          browser=cands[0][0], profile=args.profile)
        try:
            b.connect()
        except AttachError as e:
            raise w.NoBrowser(str(e))

    outdir = os.path.join(profile_root, "explore")
    os.makedirs(outdir, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    b.add_init_script(CAPTURE_HOOK_JS)
    try:
        for name in names:
            hint = EXPLORE_HINTS.get(name, {})
            url = args.url or hint.get("entry")
            if not url:
                log("没有 %s 的入口地址，用 --url 指定" % name)
                continue
            b.navigate(url)
            time.sleep(args.explore_wait)
            info = b.eval(PAGE_INFO_JS) or {}
            log("[%s] %s | %s | %s" % (name, info.get("url"), info.get("title"),
                                      "页面有登录按钮" if info.get("loginButton") else "未见登录按钮"))
            first = b.eval(DUMP_JS, timeout=120) or []
            clicked = None
            if hint.get("link"):
                clicked = b.eval(CLICK_FIRST_JS, hint["link"])
                if clicked:
                    log("[%s] 已点进第一个会话：%s" % (name, mask(clicked)))
                    time.sleep(args.explore_wait)
            second = b.eval(DUMP_JS, timeout=120) or []
            # 点进去如果是单页路由，钩子还在，second 已经包含 first；如果是整页跳转，两段拼起来
            same_page = bool(first) and bool(second) and second[:1] == first[:1]
            items = second if (same_page or not first) else first + second
            path = os.path.join(outdir, "%s-%s.json" % (name, stamp))
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"platform": name, "page": info, "clicked": clicked, "items": items},
                          f, ensure_ascii=False)
            log("[%s] 录到 %d 个 JSON 响应 -> %s" % (name, len(items), path))
            for key, g in summarize(items):
                log("    %2dx %-72s %s %7dB %s" % (g["n"], key[:72], g["status"], g["size"], g["keys"]))
            b.close_tab()
    finally:
        b.close()
    return 0
