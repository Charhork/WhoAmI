# -*- coding: utf-8 -*-
"""WhoAmI 安装向导。

用法：
    python system/tools/setup.py            # 检查环境 + 给出下一步
    python system/tools/setup.py --check    # 只检查，不打印引导

原则：不自动安装、不改浏览器设置、不联网；--check 只检查，默认模式还会创建目录并写入配置。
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
        "requests": "requests",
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
    line("OpenCode CLI", exe or "未找到（可选；也可使用 Codex 等 AI 软件）", bool(exe))
    return exe


BROWSERS = [
    ("Chrome", [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"], "chrome.exe"),
    ("Edge", [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"], "msedge.exe"),
    ("Firefox", [r"C:\Program Files\Mozilla Firefox\firefox.exe"], "firefox.exe"),
]


MAC_BROWSERS = [
    ("Chrome", ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"], "google-chrome"),
    ("Edge", ["/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"], "microsoft-edge"),
    ("Firefox", ["/Applications/Firefox.app/Contents/MacOS/firefox"], "firefox"),
]


def check_browsers():
    found = []
    browsers = MAC_BROWSERS if sys.platform == "darwin" else BROWSERS
    for name, paths, exe in browsers:
        candidates = list(paths)
        if sys.platform == "darwin":
            candidates += [os.path.join(HOME, p.lstrip("/")) for p in paths]
        p = next((x for x in candidates if os.path.isfile(x)), None) or shutil.which(exe)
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
    p = os.path.join(ROOT, "data/00-inbox", "chats")
    n = 0
    for base, _dirs, files in os.walk(p):
        n += len([f for f in files if not f.startswith(".") and not f.lower().startswith("readme")])
    line("收集箱", "%d 个文件（data/00-inbox/chats）" % n, n > 0)
    return n


def ensure_structure():
    required = [
        "data/00-inbox/chats", "data/00-inbox/demo", "data/10-journal/notes", "data/10-journal/reviews", "data/20-health/symptoms", "data/20-health/checkups", "data/20-health/visits",
        "data/30-life/people", "data/30-life/identity", "data/30-life/devices", "data/30-life/finance",
        "data/35-plans", "data/40-projects", "data/45-learning", "data/50-knowledge", "data/55-media",
        "data/60-wiki/self", "data/60-wiki/playbooks", "data/60-wiki/answers", "data/90-archive/imported-chats",
        "system/rules", "system/tools", "system/logs",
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
    path = os.path.join(ROOT, "system", "config.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)
    return path


def guide(inbox_count, sources):
    print("\n下一步：\n")
    print("1) 接入聊天记录（可选，先接一种就够）：")
    print("   · ChatGPT / Claude：设置 → 导出数据 → 下载 zip → 放进 data/00-inbox/chats/")
    print("   · 本机会话：python system/tools/chatexport/chatexport.py scan")
    if "opencode" in sources:
        print("     （检测到 OpenCode，可先跑：... ingest opencode --limit 20）")
    print("   · 豆包：读 system/rules/sync-and-tools.md，按说明开一次浏览器开关再同步")
    print("   · 任何 md / json / txt / zip 都可以直接丢进 data/00-inbox/chats/")
    print("\n2) 在 Codex、OpenCode 或其他能访问本地文件的 AI 软件中打开这个文件夹。")
    print("   在聊天框输入：请先阅读 AGENTS.md 和 system/rules/first-run.md，帮我首次建档。")
    print("\n3) 按 AI 软件的提示配置模型和文件访问权限；日常聊天时可让它整理和检索档案。")
    print("\n隐私：不要把个人数据推到公开仓库；远程模型可能接收提交给它的内容（见 system/rules/privacy.md）。")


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

    legacy = ("00-inbox", "10-journal", "20-health", "30-life", "35-plans", "40-projects",
              "45-learning", "50-knowledge", "55-media", "60-wiki", "90-archive")
    if any(os.path.isdir(os.path.join(ROOT, name)) for name in legacy) or os.path.isdir(os.path.join(ROOT, "99-meta")):
        print("\n发现旧版档案或设置。请先备份并运行 python system/tools/migrate_data.py 预览迁移。")

    made = ensure_structure()
    if made:
        print("\n已补齐目录：%s" % "、".join(made))
    cfg = os.path.join(ROOT, "system", "config.json")
    if os.path.exists(cfg):
        print("保留现有配置：%s" % cfg)
    elif os.path.isdir(os.path.join(ROOT, "99-meta")) and os.path.isfile(os.path.join(ROOT, "99-meta", "config.json")):
        print("旧配置尚未迁移，暂不创建新配置。")
    else:
        cfg = write_config(browsers, sources)
        print("已写入配置：%s" % cfg)

    guide(inbox, sources)
    if not (py_ok and deps_ok):
        print("\n注意：Python 或依赖不满足，先处理上面的 [ -- ] 项。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
