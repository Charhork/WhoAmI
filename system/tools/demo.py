# -*- coding: utf-8 -*-
"""把虚构示例放到独立目录；不覆盖或删除用户文件。"""
import argparse
import hashlib
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAMPLES = os.path.join(ROOT, "samples")
INBOX = os.path.join(ROOT, "data/00-inbox", "demo")
FILES = ["chatgpt-sample.zip", "claude-sample.zip", "doubao-sample.md"]


def same_content(first, second):
    def digest(path):
        h = hashlib.sha256()
        with open(path, "rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                h.update(block)
        return h.digest()
    return digest(first) == digest(second)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clean", action="store_true", help="只删除未修改的已知示例文件")
    args = ap.parse_args()
    missing = [name for name in FILES if not os.path.isfile(os.path.join(SAMPLES, name))]
    if missing:
        print("示例文件缺失：%s" % "、".join(missing))
        return 1
    paths = [(os.path.join(SAMPLES, name), os.path.join(INBOX, "demo-" + name)) for name in FILES]
    conflicts = [dst for src, dst in paths if os.path.lexists(dst) and
                 (os.path.islink(dst) or not os.path.isfile(dst) or not same_content(src, dst))]
    if conflicts:
        print("以下文件与原始示例不同，已保留，请手动检查：")
        for path in conflicts:
            print("  " + path)
        return 1
    if args.clean:
        count = 0
        for src, dst in paths:
            if os.path.isfile(dst) and not os.path.islink(dst) and same_content(src, dst):
                os.unlink(dst)
                count += 1
        print("已清理 %d 个未修改的示例文件；演示画像需自行处理。" % count)
        return 0
    os.makedirs(INBOX, exist_ok=True)
    for src, dst in paths:
        try:
            with open(src, "rb") as source, open(dst, "xb") as target:
                target.write(source.read())
        except FileExistsError:
            if os.path.islink(dst) or not os.path.isfile(dst) or not same_content(src, dst):
                print("目标已存在且内容不同，已保留：" + dst)
                return 1
    print("示例已放入 data/00-inbox/demo/；请在 AI 软件中说：按演示模式导入演示数据。")
    print("示例是虚构的；演示只写 DEMO-profile.md，不写真实台账。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
