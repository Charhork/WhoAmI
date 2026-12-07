# -*- coding: utf-8 -*-
"""接管正在运行的浏览器（chrome://inspect 远程调试开关）——只开一条 WebSocket 的最小 CDP 客户端。

背景：
- Chromium 系浏览器 136 起，`--remote-debugging-port` 在默认用户目录上被直接忽略；
- 144 起官方给的替代入口是 `chrome://inspect/#remote-debugging`（各浏览器换成自己的协议前缀）里的
  「Allow remote debugging for this browser instance」开关，打开后不用重启浏览器；
- 这条路线 `/json/*` 返回 404、页面级 socket 返回 403，只能连浏览器级 WebSocket，
  而且**每建立一条 WebSocket，浏览器就弹一次「允许远程调试」**。

所以这里：只开一条连接、只尝试一次（重试等于多弹一次窗），所有命令都走它；
结束时只关掉自己开的标签页，不动用户的浏览器和其他标签。

多浏览器：不按「品牌」判断，按「能力」判断——只要用户目录里出现 DevToolsActivePort，
就说明这个浏览器开了开关、可以接管。已知浏览器给出名字和可执行文件路径（用于按资料打开标签页），
没登记的 Chromium 系浏览器靠通配搜索兜底。

依据（2026-12-07 查证）：Chrome for Developers 博客
《Let your Coding Agent debug your browser session》；kumak.dev
《Attach to Your Running Chrome Tag》（2026-10-15，Chrome 154 / Edge 155 实测）。
"""
import json
import os
import socket
import subprocess
import sys
import time
from urllib.parse import urlsplit

import websocket


class AttachError(Exception):
    pass


# (id, 用户目录相对路径, 可执行文件名, 内部协议前缀, 验证情况)
# 「未验证」= 路径与可执行文件名按各家惯例填写，没有实机验证过。
KNOWN_BROWSERS = [
    ("chrome", r"Google\Chrome\User Data", "chrome.exe", "chrome://", "2026-12-07 本机 Chrome 158 实测"),
    ("edge", r"Microsoft\Edge\User Data", "msedge.exe", "edge://", "kumak.dev 2026-10-15 Edge 155 实测"),
    ("brave", r"BraveSoftware\Brave-Browser\User Data", "brave.exe", "brave://", "未验证"),
    ("vivaldi", r"Vivaldi\User Data", "vivaldi.exe", "vivaldi://", "未验证"),
    ("arc", r"Arc\User Data", "arc.exe", "arc://", "未验证"),
    ("opera", r"Opera Software\Opera Stable", "opera.exe", "opera://", "未验证"),
    ("chromium", r"Chromium\User Data", "chromium.exe", "chrome://", "未验证"),
    ("360chromex", r"360ChromeX\Chrome\User Data", "360chromex.exe", "chrome://", "未验证"),
    ("qqbrowser", r"Tencent\QQBrowser\User Data", "QQBrowser.exe", "chrome://", "未验证"),
]

_COMMON_EXE = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

MAC_BROWSERS = {
    "chrome": ("Google/Chrome", "Google Chrome.app/Contents/MacOS/Google Chrome"),
    "edge": ("Microsoft Edge", "Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    "brave": ("BraveSoftware/Brave-Browser", "Brave Browser.app/Contents/MacOS/Brave Browser"),
    "vivaldi": ("Vivaldi", "Vivaldi.app/Contents/MacOS/Vivaldi"),
    "arc": ("Arc/User Data", "Arc.app/Contents/MacOS/Arc"),
    "opera": ("com.operasoftware.Opera", "Opera.app/Contents/MacOS/Opera"),
    "chromium": ("Chromium", "Chromium.app/Contents/MacOS/Chromium"),
}

LABELS = {
    "chrome": "Chrome", "edge": "Edge", "brave": "Brave", "vivaldi": "Vivaldi", "arc": "Arc",
    "opera": "Opera", "chromium": "Chromium", "360chromex": "360 极速浏览器X", "qqbrowser": "QQ 浏览器",
}


def label(name):
    return LABELS.get(name, name)


def _roots():
    if sys.platform == "darwin":
        return [os.path.expanduser("~/Library/Application Support")]
    return [p for p in (os.environ.get("LOCALAPPDATA"), os.environ.get("APPDATA")) if p]


def user_data_roots():
    """{浏览器 id: 用户目录}，只返回本机实际存在的。"""
    out = {}
    if sys.platform == "darwin":
        base = _roots()[0]
        for bid, (rel, _exe) in MAC_BROWSERS.items():
            root = os.path.join(base, rel)
            if os.path.isdir(root):
                out[bid] = root
        return out
    for bid, rel, _exe, _scheme, _note in KNOWN_BROWSERS:
        for base in _roots():
            root = os.path.join(base, rel)
            if os.path.isdir(root):
                out[bid] = root
                break
    return out


def find_exe(bid):
    """浏览器可执行文件路径：先查已知表，再查常见安装位置和 PATH。"""
    import shutil

    if sys.platform == "darwin":
        entry = MAC_BROWSERS.get(bid)
        if not entry:
            return None
        for base in ("/Applications", os.path.expanduser("~/Applications")):
            path = os.path.join(base, entry[1])
            if os.path.isfile(path):
                return path
        return None

    exe = next((e for b, _r, e, _s, _n in KNOWN_BROWSERS if b == bid), None)
    if not exe:
        return None
    for p in _COMMON_EXE:
        if os.path.basename(p).lower() == exe.lower() and os.path.exists(p):
            return p
    return shutil.which(exe)


def settings_url(bid):
    """远程调试开关所在页面：各浏览器只是协议前缀不同。"""
    scheme = next((s for b, _r, _e, s, _n in KNOWN_BROWSERS if b == bid), "chrome://")
    return scheme + "inspect/#remote-debugging"


def _read_active_port(root):
    """读 DevToolsActivePort（两行：端口、浏览器路径）。文件在开关关闭后仍会残留，只是线索。"""
    try:
        with open(os.path.join(root, "DevToolsActivePort"), encoding="utf-8") as f:
            lines = [x.strip() for x in f.read().splitlines() if x.strip()]
    except OSError:
        return None
    if len(lines) >= 2 and lines[0].isdigit() and lines[1].startswith("/devtools/"):
        return "ws://127.0.0.1:%s%s" % (lines[0], lines[1])
    return None


def find_devtools_ws():
    """找出所有开了远程调试开关的浏览器。返回 [(浏览器 id, ws 地址)]，按已知表优先。"""
    out = []
    seen = set()
    for bid, root in user_data_roots().items():
        url = _read_active_port(root)
        if url:
            out.append((bid, url))
            seen.add(os.path.normcase(root))
    # 没登记的 Chromium 系浏览器：用户目录里同样会有这个文件
    import glob

    for base in _roots():
        for pattern in (os.path.join(base, "*", "*", "DevToolsActivePort"),
                        os.path.join(base, "*", "*", "*", "DevToolsActivePort")):
            for p in glob.glob(pattern):
                root = os.path.dirname(p)
                if os.path.normcase(root) in seen:
                    continue
                seen.add(os.path.normcase(root))
                url = _read_active_port(root)
                if url:
                    out.append((os.path.basename(root).replace(" ", "").lower() or "browser", url))
    return out


def _port_alive(ws_url):
    """只做 TCP 层探测，不建 WebSocket（建 WebSocket 会触发浏览器的「允许」弹窗）。"""
    try:
        s = socket.create_connection(("127.0.0.1", urlsplit(ws_url).port), timeout=2)
        s.close()
        return True
    except OSError:
        return False


class CdpConn:
    """一条 WebSocket 上的同步 CDP 调用。事件一律丢弃。"""

    def __init__(self, url, log=print):
        self.url = url
        self.log = log
        self.ws = None
        self._id = 0

    def connect(self, timeout):
        try:
            self.ws = websocket.create_connection(self.url, timeout=timeout, suppress_origin=True)
        except websocket.WebSocketTimeoutException:
            raise AttachError("timeout")
        except websocket.WebSocketBadStatusException as e:
            raise AttachError("rejected (HTTP %s)" % e.status_code)
        except (OSError, websocket.WebSocketException) as e:
            raise AttachError(e.__class__.__name__)

    def call(self, method, params=None, session=None, timeout=60):
        self._id += 1
        msg = {"id": self._id, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        deadline = time.time() + timeout
        self.ws.settimeout(max(0.1, deadline - time.time()))
        self.ws.send(json.dumps(msg))
        while True:
            left = deadline - time.time()
            if left <= 0:
                raise AttachError("%s 超时（%.0fs）" % (method, timeout))
            self.ws.settimeout(left)
            try:
                raw = self.ws.recv()
            except websocket.WebSocketTimeoutException:
                raise AttachError("%s 超时（%.0fs）" % (method, timeout))
            if not raw:
                raise AttachError("连接已断开")
            d = json.loads(raw)
            if d.get("id") != self._id:
                continue  # 事件，忽略
            if "error" in d:
                raise AttachError("%s 失败：%s" % (method, d["error"].get("message")))
            return d.get("result", {})

    def eval(self, body, args=(), session=None, timeout=60):
        """把 JS 函数体包成 (function(){...})(args...) 执行；返回 Promise 时等它完成。"""
        call_args = ",".join(json.dumps(a, ensure_ascii=True) for a in args)
        expr = "(function(){%s})(%s)" % (body, call_args)
        r = self.call("Runtime.evaluate", {
            "expression": expr, "awaitPromise": True, "returnByValue": True, "userGesture": True,
        }, session=session, timeout=timeout)
        exc = r.get("exceptionDetails")
        if exc:
            desc = (exc.get("exception") or {}).get("description") or exc.get("text") or "JS error"
            raise AttachError("页面脚本报错：%s" % desc.split("\n")[0][:300])
        return (r.get("result") or {}).get("value")

    def close(self):
        if self.ws is not None:
            try:
                self.ws.close()
            except Exception:
                pass
            self.ws = None


class AttachBackend:
    """Backend 接口：connect / navigate / eval / close。"""

    mode = "attach"

    def __init__(self, log=print, wait_s=1200, browser=None, profile=None):
        self.log = log
        self.wait_s = wait_s
        self.want = browser  # 浏览器 id，None 表示自动
        self.profile = profile  # 浏览器资料目录名（如 Default），None 表示不指定
        self.conn = None
        self.target = None
        self.session = None
        self.browser_name = None
        self.used_profile = None
        self.init_script = None

    def add_init_script(self, body):
        """在页面脚本之前注入（抓包钩子用）。要在 navigate 之前调用。"""
        self.init_script = "(function(){%s})()" % body

    def _install_init_and_navigate(self, url):
        self.conn.call("Page.enable", {}, session=self.session)
        self.conn.call("Page.addScriptToEvaluateOnNewDocument", {"source": self.init_script},
                       session=self.session)
        self.conn.call("Page.navigate", {"url": url}, session=self.session)
        time.sleep(2)

    def connect(self):
        from cdp_attach import find_devtools_ws  # 自引用，便于单测替换

        cands = find_devtools_ws()
        if self.want:
            cands = [c for c in cands if c[0] == self.want]
        if not cands:
            raise AttachError("没有发现已开启远程调试的浏览器")
        errs = []
        for name, url in cands:
            if not _port_alive(url):
                # DevToolsActivePort 是残留（浏览器已退出或开关已关），换下一个；这一步不建 WebSocket
                errs.append("%s: 端口无响应" % label(name))
                continue
            self.browser_name = name
            self.log("连接 %s（浏览器会弹「允许远程调试」，请点允许；最长等 %.0f 分钟）"
                     % (label(name), self.wait_s / 60))
            conn = CdpConn(url, self.log)
            try:
                conn.connect(timeout=self.wait_s)
            except AttachError as e:
                # 超时 = 没人点允许；被拒 = 点了拒绝。两种都不再试，重试只会多弹一次窗
                raise AttachError("连接 %s 失败：%s" % (label(name), e))
            self.conn = conn
            self.log("已接管 %s（只开一个标签页，结束时自己关掉）" % label(name))
            return
        raise AttachError("没有可接管的浏览器（%s）" % "；".join(errs))

    def navigate(self, url):
        """在目标浏览器里打开页面并挂上会话。

        指定了资料目录时，用浏览器自己的命令行把页面开到那个资料的窗口里
        （Target.createTarget 开不到指定资料），再按 URL 里的随机标记找到这个标签页。
        """
        if self.profile:
            nonce = "websync-%d" % int(time.time() * 1000)
            exe = find_exe(self.browser_name)
            if exe:
                sep = "&" if "?" in url else "?"
                subprocess.Popen([exe, "--profile-directory=" + self.profile,
                                  url + sep + "websync=" + nonce])
                target = self._wait_target(nonce)
                if target:
                    self.target = target
                    self.used_profile = self.profile
                    self._attach()
                    if self.init_script:
                        self._install_init_and_navigate(url)  # 钩子装好后再进一次页面
                    return
            self.log("没能按资料「%s」打开标签页，改为在当前窗口打开" % self.profile)
        # 单开一个窗口放我们的标签页：不和用户自己的标签混在一起，用户一眼能认出，也方便关
        r = self.conn.call("Target.createTarget", {"url": "about:blank" if self.init_script else url,
                                                   "newWindow": True})
        self.target = r.get("targetId")
        if not self.target:
            raise AttachError("无法新建标签页")
        self._attach()
        if self.init_script:
            self._install_init_and_navigate(url)
        time.sleep(2)

    def _attach(self):
        self.session = self.conn.call(
            "Target.attachToTarget", {"targetId": self.target, "flatten": True}
        ).get("sessionId")
        time.sleep(2)

    def _wait_target(self, nonce, timeout=40):
        end = time.time() + timeout
        while time.time() < end:
            try:
                targets = self.conn.call("Target.getTargets", timeout=10).get("targetInfos") or []
            except AttachError:
                targets = []
            for t in targets:
                if t.get("type") == "page" and nonce in (t.get("url") or ""):
                    return t.get("targetId")
            time.sleep(1)
        return None

    def eval(self, body, *args, timeout=60):
        return self.conn.eval(body, args, session=self.session, timeout=timeout)

    def close_tab(self):
        """只关我们开的标签页（连同它所在的窗口），连接保持，可以继续开下一个。"""
        try:
            if self.conn and self.target:
                self.conn.call("Target.closeTarget", {"targetId": self.target}, timeout=10)
        except Exception:
            pass
        self.target = None
        self.session = None

    def close(self):
        self.close_tab()
        if self.conn:
            self.conn.close()
