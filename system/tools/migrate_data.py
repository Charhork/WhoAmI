#!/usr/bin/env python3
"""Copy legacy archives and local settings without overwriting or deleting originals."""
import argparse
import filecmp
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
NAMES = ("00-inbox", "10-journal", "20-health", "30-life", "35-plans", "40-projects",
         "45-learning", "50-knowledge", "55-media", "60-wiki", "90-archive")
SYSTEM_FILES = ("config.json", "embedding.json", "chat-model.json", "chat-secret.json",
                "tools/chatexport/state.json", "tools/chatexport/core/watch-state.json", "tools/doubao/state.json")
SYSTEM_DIRS = ("logs", "reports")


def migrate(root, apply=False):
    root = Path(root)
    copies, conflicts = [], []

    def consider(source, target):
        for parent in (target, *target.parents):
            if parent == root:
                break
            if parent.is_symlink():
                raise ValueError(f"目标不能包含符号链接：{parent}")
        if target.exists():
            if not target.is_file() or not filecmp.cmp(source, target, shallow=False):
                conflicts.append((source, target))
        else:
            copies.append((source, target))

    directories = [(root / name, root / 'data' / name) for name in NAMES]
    directories += [(root / '99-meta' / name, root / 'system' / name) for name in SYSTEM_DIRS]
    if (root / '99-meta').is_symlink():
        raise ValueError("旧系统目录不能是符号链接")
    for name in SYSTEM_FILES:
        source = root / '99-meta' / name
        for parent in (source, *source.parents):
            if parent == root:
                break
            if parent.is_symlink():
                raise ValueError(f"旧文件不能包含符号链接：{parent}")
        if source.is_file():
            consider(source, root / 'system' / name)
    for source_root, target_root in directories:
        if source_root.is_symlink():
            raise ValueError(f"旧目录不能是符号链接：{source_root}")
        if not source_root.is_dir():
            continue
        for directory, dirs, files in os.walk(source_root, followlinks=False):
            for item in dirs + files:
                if (Path(directory) / item).is_symlink():
                    raise ValueError(f"不支持符号链接：{Path(directory) / item}")
            for item in files:
                source = Path(directory) / item
                consider(source, target_root / source.relative_to(source_root))
    if apply:
        copied = []
        for source, target in copies:
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                with source.open('rb') as src, target.open('xb') as dst:
                    try:
                        shutil.copyfileobj(src, dst)
                    except BaseException:
                        dst.close()
                        target.unlink()
                        raise
                copied.append((source, target))
            except FileExistsError:
                conflicts.append((source, target))
        copies = copied
    return copies, conflicts


def main():
    parser = argparse.ArgumentParser(description="预览或复制旧版档案和本机设置，保留原件且不覆盖")
    parser.add_argument('--apply', action='store_true', help='执行复制；默认仅预览')
    args = parser.parse_args()
    try:
        copies, conflicts = migrate(ROOT, apply=args.apply)
    except (OSError, ValueError) as exc:
        print(f"迁移失败：{exc}", file=sys.stderr)
        return 1
    print(f"{'已复制' if args.apply else '可复制'} {len(copies)} 个文件；冲突 {len(conflicts)} 个。旧文件均保留。")
    for source, target in conflicts:
        print(f"冲突（未覆盖）：{source.relative_to(ROOT)} -> {target.relative_to(ROOT)}")
    if conflicts:
        print("请手动比较冲突文件并保留需要的内容，再重新运行。")
    return 1 if conflicts else 0


if __name__ == '__main__':
    sys.exit(main())
