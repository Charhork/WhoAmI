# -*- coding: utf-8 -*-
"""把示例对话复制进收集箱，体验「导入 → 建档 → 提问」。示例全部是虚构数据。

用法：
    python 99-meta/tools/demo.py          # 复制示例到 00-inbox/chats
    python 99-meta/tools/demo.py --clean  # 清掉演示文件
"""
import argparse
import os
import shutil
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAMPLES = os.path.join(ROOT, "samples")
INBOX = os.path.join(ROOT, "00-inbox", "chats")
FILES = ["chatgpt-sample.zip", "claude-sample.zip", "doubao-sample.md"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clean", action="store_true", help="删除 00-inbox/chats 里的 demo-* 文件")
    args = ap.parse_args()

    os.makedirs(INBOX, exist_ok=True)
    if args.clean:
        n = 0
        for name in os.listdir(INBOX):
            if name.startswith("demo-"):
                os.remove(os.path.join(INBOX, name))
                n += 1
        print("已删除 %d 个演示文件。" % n)
        print("如果不想留演示画像，可以删掉 60-wiki/self/DEMO-profile.md。")
        return 0

    missing = [f for f in FILES if not os.path.exists(os.path.join(SAMPLES, f))]
    if missing:
        print("示例文件缺失：%s" % "、".join(missing))
        return 1

    for name in FILES:
        shutil.copy2(os.path.join(SAMPLES, name), os.path.join(INBOX, "demo-" + name))

    print("已把 %d 个演示文件放进 00-inbox/chats/：" % len(FILES))
    for name in FILES:
        print("  demo-" + name)
    print("\n下一步：在 Codex、OpenCode 等能访问本地文件的 AI 软件中打开此文件夹。")
    print("对 AI 说：请阅读 AGENTS.md 和 99-meta/rules/first-run.md，按演示模式导入演示数据。")
    print("演示模式要求只写 60-wiki/self/DEMO-profile.md，不写真实台账。")
    print("清理：python 99-meta/tools/demo.py --clean（删除收集箱里所有 demo-* 文件；画像需单独处理）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
