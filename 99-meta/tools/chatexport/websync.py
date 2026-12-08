# -*- coding: utf-8 -*-
"""WhoAmI 网页对话同步。

两种后端，共用同一份页面脚本（adapters/web/<platform>.py）：

  attach    接管你正在用的浏览器（默认优先）。不单开浏览器、不用重新登录。
            前提：在 chrome://inspect/#remote-debugging（Edge 同名页面）勾上
            「Allow remote debugging for this browser instance」，一次即可。
            每次运行浏览器会弹一次「允许远程调试」，点一下就行。
  isolated  独立浏览器 + 独立用户目录（DrissionPage）。用于无人值守的定时同步；
            第一次需要在弹出的窗口里登录，之后长期复用。

    python websync.py doubao                  增量；未登录就等，登录后自动继续
    python websync.py doubao --login          只确认登录，不抓取
    python websync.py doubao --full           全量重拉
    python websync.py doubao --only <会话id>   只处理某个会话
    python websync.py doubao --limit 2        只处理前 N 个会话（调试）
    python websync.py doubao --dry-run        抓取但不落盘、不改基线
    python websync.py doubao --browser chrome --profile Default
                                              指定浏览器和资料；指定过一次会记住
    python websync.py doubao --mode isolated  指定用独立浏览器
    python websync.py doubao --no-wait        无人值守：需要人操作时立刻退出，不等

退出码（调用方按码决定「继续」还是「停下来告诉用户」）：
  0 成功；2 未登录或等登录超时；3 抓取失败；4 触发风控；
  5 没有可接管的浏览器 / 没点「允许」/ 连接断开；6 需要用户选择浏览器或资料
"""
import argparse
import copy
import importlib
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import time

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import writer
from core.schema import Message
from core.state import StateError, StateStore

ROOT = os.environ.get(
    "WHOAMI_ROOT",
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")),
)
PROFILE_ROOT = os.path.join(ROOT, "99-meta", "tools", ".browser")
CONFIG_FILE = os.path.join(PROFILE_ROOT, "websync.json")
LOG_FILE = os.path.join(ROOT, "99-meta", "logs", "websync.log")

TOGGLE_HINT = (
    "一次性设置：在浏览器地址栏打开 chrome://inspect/#remote-debugging（Edge 是 edge://inspect/#remote-debugging），"
    "勾上「Allow remote debugging for this browser instance」，然后告诉我。"
)


class LoginTimeout(Exception):
    pass


class RiskControl(Exception):
    pass


class LoginRequired(Exception):
    pass


class CaptureError(Exception):
    pass


class NoBrowser(Exception):
    pass


class NeedChoice(Exception):
    pass


def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    except OSError:
        pass


def safe_name(s):
    return re.sub(r'[\\/:*?"<>|\s]+', "-", s or "")[:40] or "untitled"


def fmt_ts(ts):
    if not ts:
        return ""
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(int(ts)))
    except (ValueError, OverflowError, OSError):
        return ""


def load_adapter(platform):
    return importlib.import_module("adapters.web." + platform)


def build_md(ad, title, cid, msgs, header_extra=""):
    head = "# %s%s\n\n- 渠道: %s\n- 会话ID: %s\n- 标题: %s\n- 格式: whoami-markdown-v1\n- 导出时间: %s\n%s- 消息数: %d\n\n---\n\n" % (
        ad.NAME, "增量导出" if header_extra else "对话导出", ad.ID, cid, title or "",
        time.strftime("%Y-%m-%d %H:%M"), header_extra, len(msgs),
    )
    body = []
    for m in msgs:
        if m.get("role") not in ("user", "assistant"):
            raise ValueError("网页同步消息角色未知")
        who = "用户" if m.get("role") == "user" else ad.NAME
        when = fmt_ts(m.get("ts"))
        record = Message(id=m.get("id"), role=m.get("role"), text=m.get("text") or "",
                         meta={"locator": {"kind": "platform_index", "value": m.get("index")},
                               "source_timestamp": m.get("ts")})
        body.append("### %s%s\n\n%s\n\n%s\n\n" % (who, "（%s）" % when if when else "", writer.message_metadata(record), record.text))
    return head + "".join(body)


# ---------- 记住用户的选择（浏览器 / 资料） ----------
def load_config():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            cfg = json.load(f)
        return cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(platform, entry):
    os.makedirs(PROFILE_ROOT, exist_ok=True)
    cfg = load_config()
    cur = cfg.get(platform)
    if not isinstance(cur, dict):
        cur = {}
    cur.update({k: v for k, v in entry.items() if v})
    cfg[platform] = cur
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)


def browser_profiles(browser):
    """{资料目录: 显示名}。读不到就返回空。"""
    from cdp_attach import user_data_roots

    root = user_data_roots().get(browser)
    if not root:
        return {}
    try:
        with open(os.path.join(root, "Local State"), encoding="utf-8") as f:
            info = (json.load(f).get("profile") or {}).get("info_cache") or {}
    except (OSError, ValueError):
        info = {}
    out = {d: (i.get("name") or d) for d, i in info.items() if isinstance(i, dict)}
    if not out and os.path.isdir(os.path.join(root, "Default")):
        out = {"Default": "Default"}
    return out


def profiles_with_login(browser, host_suffix):
    """哪些资料里有这个平台未过期的 cookie。只看域名和有效期，不读内容。

    Cookie 库被运行中的浏览器锁住时读不到，这样的资料放进第二个返回值（未知）。
    """
    from cdp_attach import user_data_roots

    root = user_data_roots().get(browser)
    hits, unknown = [], []
    if not root:
        return hits, unknown
    now_us = int((time.time() + 11644473600) * 1e6)  # Chrome 的时间戳从 1601 年起算
    tmp = tempfile.mkdtemp(prefix="websync-ck-")
    try:
        for prof in browser_profiles(browser):
            src = os.path.join(root, prof, "Network", "Cookies")
            dst = os.path.join(tmp, prof.replace(" ", "_") + ".db")
            try:
                shutil.copy2(src, dst)
                c = sqlite3.connect(dst)
                n = c.execute(
                    "select count(*) from cookies where host_key like ? and expires_utc > ?",
                    ("%" + host_suffix, now_us),
                ).fetchone()[0]
                c.close()
            except Exception:
                unknown.append(prof)
                continue
            if n:
                hits.append(prof)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return hits, unknown


def choose_target(ad, args, logger):
    """决定接管哪个浏览器、哪个资料。优先级：命令行 > 上次记住的 > 自动判断 > 问用户。"""
    from cdp_attach import LABELS as KNOWN_BROWSER_IDS
    from cdp_attach import find_devtools_ws, label

    cfg = load_config().get(ad.ID)
    cfg = cfg if isinstance(cfg, dict) else {}
    browser = args.browser or cfg.get("browser")
    profile = args.profile or cfg.get("profile")

    cands = find_devtools_ws()
    if browser:
        cands = [c for c in cands if c[0] == browser]
        if not cands:
            raise NoBrowser("%s 没有开启远程调试" % label(browser))
    else:
        # 内嵌的 Chromium（小程序框架、WebView 等）也会有这个文件，只在没有登记过的浏览器时才考虑它们
        registered = [c for c in cands if c[0] in KNOWN_BROWSER_IDS]
        if registered:
            cands = registered
    if not cands:
        raise NoBrowser("没有发现已开启远程调试的浏览器")
    if len(cands) > 1:
        raise NeedChoice("发现多个可接管的浏览器（%s），请告诉我要用哪一个" % "、".join(label(c[0]) for c in cands))
    browser = cands[0][0]

    if not profile:
        profs = browser_profiles(browser)
        if len(profs) > 1:
            hits, unknown = profiles_with_login(browser, ad.HOST_SUFFIX)
            if len(hits) == 1:
                profile = hits[0]
                logger("%s 有多个资料，「%s」里有 %s 的 cookie，先用它（可能仍需登录一次）"
                       % (label(browser), profs[profile], ad.NAME))
            else:
                lines = ["  --browser %s --profile \"%s\"    （%s）" % (browser, d, n) for d, n in profs.items()]
                raise NeedChoice("%s 有多个资料，请告诉我要用哪一个（选一次以后会记住）：\n%s"
                                 % (label(browser), "\n".join(lines)))
        elif len(profs) == 1:
            profile = next(iter(profs))

    if args.browser or args.profile:  # 用户明确指定的，立刻记住
        save_config(ad.ID, {"browser": browser, "profile": profile})
    return browser, profile


class IsolatedBackend:
    """DrissionPage + 独立用户目录。"""

    mode = "isolated"

    def __init__(self, ad, args, logger):
        self.ad = ad
        self.args = args
        self.log = logger
        self.profile = os.path.join(PROFILE_ROOT, ad.ID)
        self.browser = None
        self.tab = None
        self.browser_name = None
        self.used_profile = None

    def connect(self):
        from DrissionPage import Chromium, ChromiumOptions

        os.makedirs(self.profile, exist_ok=True)
        co = ChromiumOptions()
        co.set_local_port(self.ad.LOCAL_PORT)
        co.set_user_data_path(self.profile)
        co.set_argument("--window-size", "1400,900")
        if self.args.browser_path:
            co.set_browser_path(self.args.browser_path)
        if self.args.headless:
            co.headless(True)
        self.browser = Chromium(co)
        # 刚启动时首个标签页可能还没建好，等一下
        for _ in range(20):
            self.tab = self.browser.latest_tab
            if self.tab is not None:
                break
            time.sleep(0.5)
        self.log("独立浏览器就绪（登录态保存在 %s）" % self.profile)

    def navigate(self, url):
        if self.tab is None:
            self.tab = self.browser.new_tab(url)
        else:
            self.tab.get(url)
        time.sleep(2)

    def eval(self, body, *args, timeout=60):
        return self.tab.run_js(body, *args, timeout=timeout)

    def close(self):
        if self.browser is not None and not self.args.keep:
            try:
                self.browser.quit()
            except Exception:
                pass
            self.browser = None


def make_backend(ad, args, logger):
    if args.mode == "isolated":
        b = IsolatedBackend(ad, args, logger)
        b.connect()
        return b
    if args.mode == "firefox":
        from bidi_attach import BidiError, FirefoxBidiBackend

        prof = args.profile or os.path.join(PROFILE_ROOT, ad.ID, "firefox")
        b = FirefoxBidiBackend(logger, profile=prof, own_profile=not args.profile,
                               port=args.firefox_port)
        try:
            b.connect()
        except BidiError as e:
            raise NoBrowser("Firefox：%s" % e)
        return b
    from cdp_attach import AttachBackend, AttachError, find_devtools_ws

    if args.mode == "auto" and not find_devtools_ws():
        raise NoBrowser("没有发现已开启远程调试的浏览器")
    browser, profile = choose_target(ad, args, logger)
    wait_min = args.wait if args.wait is not None else getattr(ad, "LOGIN_WAIT_MIN", 20)
    wait_s = 5 if args.no_wait else wait_min * 60
    b = AttachBackend(logger, wait_s=wait_s, browser=browser, profile=profile)
    try:
        b.connect()
    except AttachError as e:
        raise NoBrowser(str(e))
    return b


class Sync:
    def __init__(self, ad, args):
        self.ad = ad
        self.args = args
        self.wait_s = 0 if args.no_wait else args.wait * 60
        self.state_path = os.path.join(ROOT, ad.STATE_FILE)
        self.out_dir = os.path.join(ROOT, ad.OUT_DIR)
        self.b = None
        self.login_needed = False
        self.logins = 0
        self.t0 = time.time()

    # ---------- 页面 ----------
    def goto(self):
        self.b.navigate(self.ad.ENTRY_URL)

    def login_hint(self):
        if self.b.mode == "attach":
            return "在刚打开的豆包标签页里点「登录」并扫码；登录后会自动继续，不用再做别的"
        if self.b.mode == "firefox":
            return "在弹出的 Firefox 窗口里登录；登录后会自动继续"
        return self.ad.LOGIN_HINT

    def _state(self):
        risk = self.b.eval(self.ad.RISK_JS)
        if risk:
            raise RiskControl(risk)
        return self.b.eval(self.ad.LOGIN_JS)

    def ensure_login(self):
        """未登录就等，登录后自动继续；无人值守模式下不等，直接退出。"""
        stable = 0
        told = False
        start = time.time()
        unknown_since = None
        errors = 0
        last_err = None
        while True:
            try:
                st = self._state()
                errors = 0
            except RiskControl:
                raise
            except Exception as e:  # 页面导航中，或脚本/连接出了问题
                st = "unknown"
                errors += 1
                last_err = e
                if errors == 5:
                    log("页面脚本暂时不可用，继续重试：%r" % (e,))
                if errors >= 20:
                    raise CaptureError("页面脚本连续失败（约 40 秒）：%r" % (last_err,))
            if st == "unknown":
                unknown_since = unknown_since or time.time()
            else:
                unknown_since = None

            if st == "in":
                stable += 1
                if stable >= 2:
                    if told:
                        log("检测到已登录，继续")
                    self.wait_ready()
                    return
            else:
                stable = 0
                long_unknown = bool(unknown_since) and time.time() - unknown_since > 20
                need_user = st == "out" or long_unknown
                if need_user and not told:
                    log(self.login_hint())
                    self.login_needed = True
                    self.logins += 1
                    if self.args.no_wait:
                        raise LoginTimeout("未登录（无人值守模式不等待）")
                    log("（最长等待 %.0f 分钟；二维码过期就刷新一下）" % self.args.wait)
                    told = True
            if time.time() - start > self.wait_s:
                raise LoginTimeout("等待登录超时（%.0f 分钟）" % self.args.wait)
            time.sleep(2)

    def wait_ready(self):
        """登录后等侧栏出现；全新账号没有会话也不算失败。"""
        end = time.time() + 30
        while time.time() < end:
            try:
                if self.b.eval(self.ad.READY_JS) >= 2:
                    break
            except Exception:
                pass
            time.sleep(1)
        time.sleep(2)

    def ensure_prelude(self):
        if self.b.eval(self.ad.ENSURE_JS) != "ready":
            self.b.eval(self.ad.PRELUDE_JS)

    def list_conversations(self):
        self.ensure_prelude()
        return self.b.eval(self.ad.LIST_JS, timeout=180) or []

    def page_retry(self, cid, anchor, direction):
        """拉一页；登录态失效时先等登录再重试一次。"""
        for attempt in (1, 2):
            self.ensure_prelude()
            r = self.b.eval(self.ad.PAGE_JS, cid, anchor, direction)
            if not r:
                raise CaptureError("接口返回空")
            err = r.get("error")
            if not err:
                return r
            if attempt == 2:
                raise CaptureError("%s %s" % (err, r.get("snippet") or ""))
            if r.get("status") in (401, 403):
                self._relogin_or_raise()
            elif err == "no downlink":
                self._relogin_or_raise(r.get("snippet"))
            else:
                time.sleep(3)
        raise CaptureError("unreachable")

    def _relogin_or_raise(self, snippet=None):
        try:
            st = self._state()
        except RiskControl:
            raise
        except Exception:
            st = "unknown"
        if st == "out":
            log("登录态已失效，回到等待登录")
            self.ensure_login()
            return
        if st == "in":
            raise CaptureError("页面显示已登录，但接口拒绝（%s）" % (snippet or "HTTP 401/403"))
        raise LoginRequired("登录状态未知")

    # ---------- 抓取循环（Python 侧控速） ----------
    def fetch_all(self, cid):
        out, seen, calls = [], set(), 0
        anchor, direction, guard = self.ad.MAX_SAFE_INT, 1, 0
        while True:
            guard += 1
            if guard > 400:
                break
            pg = self.page_retry(cid, anchor, direction)
            calls += 1
            arr = pg.get("msgs") or []
            if not arr:
                if direction == 1 and not out:
                    direction, anchor = 3, 0
                    continue
                break
            added = 0
            for m in arr:
                if m["index"] not in seen:
                    seen.add(m["index"])
                    out.append(m)
                    added += 1
            idxs = [m["index"] for m in arr]
            if not idxs:
                break
            mn = min(idxs)
            anchor = mn if mn < anchor else max(1, mn - 1)
            direction = 1
            if not pg.get("has_more") and added == 0:
                break
            time.sleep(self.args.gap)
        out.sort(key=lambda m: m["index"])
        return out, calls

    def fetch_new(self, cid, last):
        out, seen, calls = [], set(), 0
        cursor, guard = last + 1, 0
        while True:
            guard += 1
            if guard > 100:
                break
            pg = self.page_retry(cid, cursor, 3)
            calls += 1
            arr = pg.get("msgs") or []
            if not arr:
                break
            added = 0
            for m in arr:
                if m["index"] <= last:
                    continue
                if m["index"] not in seen:
                    seen.add(m["index"])
                    out.append(m)
                    added += 1
            idxs = [m["index"] for m in arr]
            if not idxs:
                break
            mx = max(idxs)
            if mx < cursor and added == 0:
                break
            cursor = mx + 1
            if len(arr) < self.ad.PAGE_LIMIT:
                break
            if not pg.get("has_more") and added == 0:
                break
            time.sleep(self.args.gap)
        out.sort(key=lambda m: m["index"])
        return out, calls

    def incremental(self, cid, last):
        """与扩展 v8 相同：先往新方向翻；没有新消息时做一次自检，防止方向语义变化导致漏抓。"""
        msgs, calls = self.fetch_new(cid, last)
        if not msgs:
            probe = self.page_retry(cid, self.ad.MAX_SAFE_INT, 1)
            calls += 1
            mx = max([m["index"] for m in probe.get("msgs") or []] or [0])
            if mx > last:
                allm, c2 = self.fetch_all(cid)
                calls += c2
                msgs = [m for m in allm if m["index"] > last]
        return msgs, calls

    # ---------- 状态与落盘 ----------
    def load_state(self):
        self.state_store = StateStore(self.state_path)
        st = self.state_store.data
        st.setdefault("conversations", {})
        if not isinstance(st["conversations"], dict):
            raise StateError("网页同步状态的 conversations 格式无效，请保留原文件并检查")
        return st

    def save_state(self, st):
        st["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        self.state_store.data = st
        self.state_store.save()
        merged = copy.deepcopy(self.state_store.data)
        known = st["conversations"]
        known.clear()
        known.update(merged["conversations"])
        st.update(merged)
        st["conversations"] = known
        self.state_store.data = st

    # ---------- 主流程 ----------
    def run(self):
        ad = self.ad
        args = self.args
        self.b = make_backend(ad, args, log)
        self.goto()
        self.ensure_login()
        if args.login:
            log("[DONE] login ok（%s）" % self.b.mode)
            return 0

        convs = self.list_conversations()
        log("发现 %d 个会话" % len(convs))
        state = self.load_state()
        known = state["conversations"]

        if args.only:
            hit = [c for c in convs if c["id"] == args.only]
            if not hit and args.only in known:
                hit = [{"id": args.only, "title": known[args.only].get("title", "")}]
            convs = hit
            if not convs:
                log("没有找到会话 %s" % args.only)
                return 3
        if args.limit:
            convs = convs[: args.limit]

        stamp = time.strftime("%Y%m%d-%H%M")
        n_full = n_inc = n_new = n_files = n_err = 0
        for i, c in enumerate(convs, 1):
            cid, title = str(c["id"]), c.get("title") or ""
            base = known.get(cid)
            has_base = bool(base) and base.get("last_index") is not None and not args.full
            label = "%d/%d %s" % (i, len(convs), (title or cid)[:28])
            try:
                if has_base:
                    msgs, calls = self.incremental(cid, int(base["last_index"]))
                    mode = "inc"
                else:
                    msgs, calls = self.fetch_all(cid)
                    mode = "full"
            except LoginRequired:
                log("[SKIP] %s：登录状态未知" % label)
                n_err += 1
                continue
            except CaptureError as e:
                log("[FAIL] %s：%s" % (label, e))
                n_err += 1
                continue

            times = [m.get("ts") for m in msgs if m.get("ts")]
            if mode == "full":
                last_index = max([m["index"] for m in msgs] or [None])
                last_ts = max(times) if times else None
            else:
                last_index = max([m["index"] for m in msgs] or [int(base["last_index"])])
                last_ts = max(times) if times else base.get("last_ts")

            if mode == "inc" and not msgs:
                log("[INC ] %s：0 条新消息（%d 次请求）" % (label, calls))
                n_inc += 1
                if not args.dry_run:
                    base["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                continue

            if mode == "inc":
                md = build_md(ad, title, cid, msgs, "- 增量范围: index > %s\n" % base["last_index"])
                fn = "%s-%s-增量-%s.md" % (ad.FILE_PREFIX, safe_name(cid), stamp)
                n_inc += 1
            else:
                md = build_md(ad, title, cid, msgs)
                fn = "%s-%s-%s.md" % (ad.FILE_PREFIX, safe_name(cid), safe_name(title))
                n_full += 1
            n_new += len(msgs)

            if not args.dry_run:
                os.makedirs(self.out_dir, exist_ok=True)
                fn = os.path.basename(writer.write_content(os.path.join(self.out_dir, fn), md))
                n_files += 1
                prev = base or {}
                count = len(msgs) if mode == "full" else int(prev.get("count") or 0) + len(msgs)
                entry = {
                    "title": title or prev.get("title", ""),
                    "last_index": last_index,
                    "last_ts": last_ts,
                    "count": count,
                    "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                }
                if mode == "full":
                    entry["file"] = fn
                else:
                    if prev.get("file"):
                        entry["file"] = prev["file"]
                    entry["last_incremental_file"] = fn
                known[cid] = entry
                self.save_state(state)
            log("[%s] %s：%d 条消息，%d 次请求 -> %s" % (mode.upper(), label, len(msgs), calls, fn))

        if not args.dry_run:
            state["last_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
            state["last_mode"] = "full" if args.full else "inc"
            state["last_new_msgs"] = n_new
            state["last_engine"] = "websync/" + self.b.mode
            self.save_state(state)
            # 这次实际用到的浏览器和资料，记下来，下次不用再选
            save_config(ad.ID, {
                "mode": self.b.mode,
                "browser": getattr(self.b, "browser_name", None),
                "profile": getattr(self.b, "used_profile", None) or args.profile,
            })
        log(
            "[DONE] mode=%s conversations=%d full=%d inc=%d new_msgs=%d files=%d errors=%d "
            "login_needed=%s elapsed=%.0fs%s"
            % (self.b.mode, len(convs), n_full, n_inc, n_new, n_files, n_err, self.login_needed,
               time.time() - self.t0, " (dry-run)" if args.dry_run else "")
        )
        return 0 if n_err == 0 else 3

    def close(self):
        if self.b is not None:
            self.b.close()
            self.b = None


def main():
    ap = argparse.ArgumentParser(description="WhoAmI 网页对话同步")
    ap.add_argument("platform", help="平台 id，例如 doubao")
    ap.add_argument("--mode", choices=["auto", "attach", "isolated", "firefox"], default="auto",
                    help="auto：优先接管现有浏览器；firefox：用 Firefox（WebDriver BiDi）")
    ap.add_argument("--browser", help="接管哪个浏览器：chrome / edge / …")
    ap.add_argument("--profile",
                    help="浏览器的资料目录名（如 Default、\"Profile 3\"）；Firefox 模式下是配置目录路径")
    ap.add_argument("--explore", action="store_true",
                    help="探路：录下平台页面调用的接口（只打印不含内容的摘要）")
    ap.add_argument("--url", help="探路时的入口地址（默认用内置的入口）")
    ap.add_argument("--explore-wait", type=float, default=10, help="探路时每步等待秒数")
    ap.add_argument("--firefox-port", type=int, default=9422, help="Firefox 调试端口")
    ap.add_argument("--login", action="store_true", help="只确认登录，不抓取")
    ap.add_argument("--full", action="store_true", help="全量重拉")
    ap.add_argument("--only", help="只处理某个会话 id")
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 个会话")
    ap.add_argument("--dry-run", action="store_true", help="不落盘、不改基线")
    ap.add_argument("--no-wait", action="store_true", help="无人值守：需要人操作时立刻退出")
    ap.add_argument("--headless", action="store_true", help="isolated 模式下无窗口")
    ap.add_argument("--browser-path", help="isolated 模式下浏览器可执行文件路径")
    ap.add_argument("--wait", type=float, default=None, help="等待「允许」与登录的最长分钟数")
    ap.add_argument("--gap", type=float, default=0.3, help="每次请求之间的间隔秒数")
    ap.add_argument("--keep", action="store_true", help="isolated 模式结束后不关闭浏览器")
    args = ap.parse_args()

    if args.explore:
        try:
            import explore

            return explore.run(args, log, PROFILE_ROOT)
        except NeedChoice as e:
            log("[CHOOSE] %s" % e)
            return 6
        except NoBrowser as e:
            log("[NEED YOU] %s" % e)
            log(TOGGLE_HINT)
            return 5
        except RiskControl as e:
            log("[RISK] %s" % e)
            return 4
        except KeyboardInterrupt:
            log("[ABORT] 用户中断")
            return 130
        except Exception as e:
            log("[FAIL] 探路失败（%s）：%s" % (type(e).__name__, str(e)[:300]))
            return 3

    try:
        ad = load_adapter(args.platform)
    except ImportError as e:
        print("未知平台 %s：%s" % (args.platform, e))
        return 1
    if args.wait is None:
        args.wait = getattr(ad, "LOGIN_WAIT_MIN", 20)

    s = Sync(ad, args)
    try:
        if args.explore:
            import explore

            code = explore.run(args, log, PROFILE_ROOT)
        else:
            code = s.run()
    except NeedChoice as e:
        log("[CHOOSE] %s" % e)
        code = 6
    except NoBrowser as e:
        log("[NEED YOU] %s" % e)
        log(TOGGLE_HINT)
        code = 5
    except LoginTimeout as e:
        log("[NEED YOU] %s" % e)
        code = 2
    except RiskControl as e:
        log("[RISK] 疑似触发风控，已停止：%s" % e)
        code = 4
    except CaptureError as e:
        log("[FAIL] %s" % e)
        code = 3
    except StateError as e:
        log("[FAIL] 状态文件不可用：%s" % e)
        code = 3
    except KeyboardInterrupt:
        log("[ABORT] 用户中断")
        code = 130
    except Exception as e:
        # 接管模式下最常见的是用户关掉了我们开的窗口，或点了「停止」
        log("[NEED YOU] 连接断开（%s: %s）。如果刚关掉了同步工具开的窗口或点了「停止」，重新运行即可"
            % (type(e).__name__, str(e)[:200]))
        code = 5
    finally:
        s.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
