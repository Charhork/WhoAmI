# -*- coding: utf-8 -*-
"""Firefox 后端：WebDriver BiDi，只开一条 WebSocket。

和 Chromium 系的区别（2026-12-07 查证，Firefox 141 起成定局）：
- Firefox 141 把实验性的 CDP 实现整个删了，`remote.active-protocols` 也一并移除，现在只有 WebDriver BiDi；
- Firefox 没有「允许远程调试」那种常驻开关：只有**带 `--remote-debugging-port` 启动**的那一次才会开调试端口，
  已经在跑的 Firefox 不会补开；
- 连接不需要用户点「允许」，代价是：想用你平时的配置（带着登录态），就得用这个参数重新启动一次 Firefox。

两种用法：
- `profile=None`：临时配置 + `--no-remote`，和用户自己的 Firefox 互不影响，用来验证机制；
- `profile=<配置目录>`：用真实配置，带着登录态。要求那个配置当前没有在运行。

接口和 Chromium 后端一致：connect / navigate / eval / add_init_script / close。
"""
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time

import websocket

FIREFOX_PORT = 9422


class BidiError(Exception):
    pass


def find_firefox():
    for p in ("/Applications/Firefox.app/Contents/MacOS/firefox",
              os.path.expanduser("~/Applications/Firefox.app/Contents/MacOS/firefox")):
        if os.path.isfile(p):
            return p
    local = os.environ.get("LOCALAPPDATA", "")
    for p in (r"C:\Program Files\Mozilla Firefox\firefox.exe",
              os.path.join(local, "Mozilla Firefox", "firefox.exe")):
        if os.path.exists(p):
            return p
    return shutil.which("firefox") or shutil.which("firefox.exe")


def _port_alive(port):
    try:
        s = socket.create_connection(("127.0.0.1", port), timeout=2)
        s.close()
        return True
    except OSError:
        return False


class BidiConn:
    def __init__(self, url, log=print):
        self.url = url
        self.log = log
        self.ws = None
        self._id = 0

    def connect(self, timeout):
        try:
            self.ws = websocket.create_connection(self.url, timeout=timeout, suppress_origin=True)
        except websocket.WebSocketTimeoutException:
            raise BidiError("timeout")
        except (OSError, websocket.WebSocketException) as e:
            raise BidiError("%s %s" % (e.__class__.__name__, str(e)[:120]))

    def call(self, method, params=None, timeout=60):
        self._id += 1
        self.ws.settimeout(timeout)
        self.ws.send(json.dumps({"id": self._id, "method": method, "params": params or {}}))
        deadline = time.time() + timeout
        while True:
            left = deadline - time.time()
            if left <= 0:
                raise BidiError("%s 超时（%.0fs）" % (method, timeout))
            self.ws.settimeout(left)
            try:
                raw = self.ws.recv()
            except websocket.WebSocketTimeoutException:
                raise BidiError("%s 超时（%.0fs）" % (method, timeout))
            if not raw:
                raise BidiError("连接已断开")
            d = json.loads(raw)
            if d.get("id") != self._id:
                continue  # 事件
            if d.get("type") == "error":
                raise BidiError("%s 失败：%s" % (method, (d.get("message") or "")[:200]))
            return d.get("result", {})

    def close(self):
        if self.ws is not None:
            try:
                self.ws.close()
            except Exception:
                pass
            self.ws = None


class FirefoxBidiBackend:
    mode = "firefox"

    def __init__(self, log=print, profile=None, port=FIREFOX_PORT, extra_args=None, own_profile=True):
        self.log = log
        # profile=None：临时配置（用完即删）；否则是配置目录。
        # own_profile=True 表示这个配置是工具自己的（登录态可以长期存在里面），结束时把 Firefox 关掉；
        # False 表示用户平时的配置，只关我们开的标签页，不动用户的 Firefox。
        self.profile = profile
        self.own_profile = own_profile
        self.port = port
        self.extra_args = extra_args or []
        self.conn = None
        self.context = None
        self.proc = None
        self.tempdir = None
        self.init_script = None
        self.browser_name = "firefox"
        self.used_profile = None

    def connect(self):
        url = "ws://127.0.0.1:%d/session" % self.port
        if not _port_alive(self.port):
            self._launch()
        self.conn = BidiConn(url, self.log)
        self.conn.connect(timeout=30)
        self.conn.call("session.new", {"capabilities": {}})
        self.log("已连接 Firefox（%s）" % ("配置 " + self.profile if self.profile else "临时配置"))

    def _launch(self):
        exe = find_firefox()
        if not exe:
            raise BidiError("没有找到 Firefox")
        args = [exe, "--remote-debugging-port", str(self.port)]
        if self.profile:
            args += ["--profile", self.profile]
        else:
            self.tempdir = tempfile.mkdtemp(prefix="websync-ff-")
            args += ["--no-remote", "--profile", self.tempdir]
        args += self.extra_args + ["about:blank"]
        self.log("启动 Firefox：%s" % " ".join(args[1:]))
        self.proc = subprocess.Popen(args)
        end = time.time() + 60
        while time.time() < end:
            if _port_alive(self.port):
                break
            time.sleep(0.5)
        else:
            raise BidiError("Firefox 启动后 60 秒内没有开出调试端口。如果它本来就在运行，请先完全退出 Firefox 再试")

    def add_init_script(self, body):
        self.init_script = "function(){%s}" % body

    def navigate(self, url):
        r = self.conn.call("browsingContext.create", {"type": "tab"})
        self.context = r.get("context")
        if self.init_script:
            self.conn.call("script.addPreloadScript", {"functionDeclaration": self.init_script})
        self.conn.call("browsingContext.navigate", {"context": self.context, "url": url, "wait": "complete"},
                       timeout=120)
        time.sleep(2)

    def eval(self, body, *args, timeout=60):
        """结果一律 JSON 化后再传回，避免 BiDi 把对象变成「远程引用」。"""
        call_args = ",".join(json.dumps(a, ensure_ascii=True) for a in args)
        # 注意：函数体是 async 的，必须先 await 再 stringify，否则得到的是 Promise 的 "{}"
        expr = "(async () => JSON.stringify(await (async function(){%s})(%s)))()" % (body, call_args)
        r = self.conn.call("script.evaluate", {
            "expression": expr, "target": {"context": self.context},
            "awaitPromise": True, "userActivation": True,
        }, timeout=timeout)
        res = r.get("result") or {}
        if res.get("type") in ("undefined", "null"):
            return None
        v = res.get("value")
        if isinstance(v, str):
            try:
                return json.loads(v)
            except ValueError:
                return v
        return v

    def close_tab(self):
        try:
            if self.conn and self.context:
                self.conn.call("browsingContext.close", {"context": self.context}, timeout=10)
        except Exception:
            pass
        self.context = None

    def close(self):
        self.close_tab()
        try:
            if self.conn:
                self.conn.call("session.end", timeout=10)
        except Exception:
            pass
        if self.conn:
            self.conn.close()
        # 临时配置、工具自己的配置是我们拉起来的，收尾时关掉；用户的真实配置不碰
        if self.proc is not None and self.own_profile:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=10)
            except Exception:
                pass
        if self.tempdir:
            shutil.rmtree(self.tempdir, ignore_errors=True)
