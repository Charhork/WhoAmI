# -*- coding: utf-8 -*-
"""WhoAmI 安装向导。

用法：
    python 99-meta/tools/setup.py            # 检查环境 + 给出下一步
    python 99-meta/tools/setup.py --check    # 只检查，不打印引导

原则：只读检查，不自动安装、不改浏览器设置、不联网。
"""
import argparse
import json
import os
import shutil
import sys
import importlib.util

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOCAL = os.environ.get("LOCALAPPDATA", "")
APPDATA = os.environ.get("APPDATA", "")
HOME = os.path.expanduser("~")


def ok(x):
    return "[ok]   " if x else "[ -- ] "


def line(label, value, good=None):
    mark = ok(good) if good is not None else "       "
    print("%s%s %s" % (mark, label, value))


def check_python():
    v = sys.version_info
    line("Python", "%d.%d.%d" % (v.major, v.minor, v.micro), v >= (3, 9))
    return v >= (3, 9)


def check_deps():
    deps = {
        "websocket-client": "websocket",
        "DrissionPage": "DrissionPage",
    }
    all_ok = True
    for name, mod in deps.items():
        got = importlib.util.find_spec(mod) is not None
        all_ok = all_ok and got
        line("依赖", "%s %s" % (name, "已安装" if got else "未安装"), got)
    if not all_ok:
        print("       安装：pip install -r requirements.txt")
    return all_ok


def check_opencode():
    exe = shutil.which("opencode") or shutil.which("opencode.exe")
    line("OpenCode", exe or "未找到（AI 终端，用于整理档案）", bool(exe))
    return exe


BROWSERS = [
    ("Chrome", [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"], "chrome.exe"),
    ("Edge", [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"], "msedge.exe"),
    ("Firefox", [r"C:\Program Files\Mozilla Firefox\firefox.exe"], "firefox.exe"),
]


def check_browsers():
    found = []
    for name, paths, exe in BROWSERS:
        p = next((x for x in paths if os.path.exists(x)), None) or shutil.which(exe)
        if p:
            found.append(name)
            line("浏览器", "%s（%s）" % (name, p), True)
        else:
            line("浏览器", "%s 未安装" % name, False)
    return found


def check_local_sources():
    sources = []
    oc = os.path.join(HOME, ".local", "share", "opencode", "opencode.db")
    line("本机会话", "OpenCode 数据库" + ("（找到）" if os.path.exists(oc) else "（无）"), os.path.exists(oc))
    if os.path.exists(oc):
        sources.append("opencode")
    cc = os.path.join(HOME, ".claude", "projects")
    has_cc = os.path.isdir(cc) and any(os.scandir(cc))
    line("本机会话", "Claude Code 目录" + ("（找到）" if has_cc else "（无）"), has_cc)
    if has_cc:
        sources.append("claude-code")
    cx = os.path.join(HOME, ".codex", "sessions")
    has_cx = os.path.isdir(cx)
    line("本机会话", "Codex 目录" + ("（找到）" if has_cx else "（无）"), has_cx)
    if has_cx:
        sources.append("codex")
    return sources


def check_inbox():
    p = os.path.join(ROOT, "00-inbox", "chats")
    n = 0
    for base, _dirs, files in os.walk(p):
        n += len([f for f in files if not f.startswith(".") and not f.lower().startswith("readme")])
    line("收集箱", "%d 个文件（00-inbox/chats）" % n, n > 0)
    return n


def ensure_structure():
    required = [
        "00-inbox/chats", "10-journal/notes", "10-journal/reviews", "20-health/symptoms",
        "30-life/people", "30-life/identity", "30-life/devices", "30-life/finance",
        "35-plans", "40-projects", "45-learning", "50-knowledge", "55-media",
        "60-wiki/self", "60-wiki/playbooks", "60-wiki/answers", "90-archive",
        "99-meta/rules", "99-meta/tools", "99-meta/logs",
    ]
    made = []
    for rel in required:
        p = os.path.join(ROOT, rel)
        if not os.path.isdir(p):
            os.makedirs(p, exist_ok=True)
            made.append(rel)
    return made


def write_config(browsers, sources):
    cfg = {
        "version": 1,
        "browsers": browsers,
        "local_sources": sources,
    }
    path = os.path.join(ROOT, "99-meta", "config.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)
    return path


def guide(inbox_count, sources):
    print("\n下一步：\n")
    print("1) 接入聊天记录（可选，先接一种就够）：")
    print("   · ChatGPT / Claude：设置 → 导出数据 → 下载 zip → 放进 00-inbox/chats/")
    print("   · 本机会话：python 99-meta/tools/chatexport/chatexport.py scan")
    if "opencode" in sources:
        print("     （检测到 OpenCode，可先跑：... ingest opencode --limit 20）")
    print("   · 豆包：读 99-meta/rules/sync-and-tools.md，按说明开一次浏览器开关再同步")
    print("   · 任何 md / json / txt / zip 都可以直接丢进 00-inbox/chats/")
    print("\n2) 用 OpenCode 打开这个文件夹，输入：开始")
    print("   AI 会按 99-meta/rules/first-run.md 带你完成第一次建档。")
    print("\n3) 之后正常聊天就行：记录、整理、检索都由 AI 完成。")
    print("\n隐私：数据只在这个文件夹里；不要把它推到公开仓库（见 99-meta/rules/privacy.md）。")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只检查环境")
    args = ap.parse_args()

    print("=" * 56)
    print("WhoAmI 安装向导")
    print("工作目录：%s" % ROOT)
    print("=" * 56)
    py_ok = check_python()
    deps_ok = check_deps()
    check_opencode()
    browsers = check_browsers()
    sources = check_local_sources()
    inbox = check_inbox()

    if args.check:
        print("\n环境检查完成。")
        return 0 if (py_ok and deps_ok) else 1

    made = ensure_structure()
    if made:
        print("\n已补齐目录：%s" % "、".join(made))
    cfg = write_config(browsers, sources)
    print("已写入配置：%s" % cfg)

    guide(inbox, sources)
    if not (py_ok and deps_ok):
        print("\n注意：Python 或依赖不满足，先处理上面的 [ -- ] 项。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
