#!/usr/bin/env python3
"""本地备份个人档案；恢复只能写入新目录。"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
DIRS = ("data/00-inbox", "data/10-journal", "data/20-health", "data/30-life", "data/35-plans", "data/40-projects",
        "data/45-learning", "data/50-knowledge", "data/55-media", "data/60-wiki", "data/90-archive",
        "00-inbox", "10-journal", "20-health", "30-life", "35-plans", "40-projects",
        "45-learning", "50-knowledge", "55-media", "60-wiki", "90-archive",
        "system/rules", "system/templates", "system/logs", "system/reports",
        "99-meta/rules", "99-meta/templates", "99-meta/logs", "99-meta/reports", ".agents/skills")
FILES = ("INDEX.md", "AGENTS.md", "system/config.json", "system/embedding.json", "system/tools/chatexport/state.json",
         "system/tools/chatexport/core/watch-state.json", "system/tools/doubao/state.json", "99-meta/config.json", "99-meta/embedding.json",
         "99-meta/tools/chatexport/state.json", "99-meta/tools/chatexport/core/watch-state.json", "99-meta/tools/doubao/state.json")
MANIFEST = "whoami-backup-manifest.json"


def files_for_backup(root):
    root = Path(root)
    for rel in DIRS:
        base = root / rel
        if base.is_symlink():
            raise ValueError(f"不支持符号链接：{base}")
        if not base.exists():
            continue
        for directory, dirs, files in os.walk(base, followlinks=False):
            for name in dirs + files:
                if (Path(directory) / name).is_symlink():
                    raise ValueError(f"不支持符号链接：{Path(directory) / name}")
            for name in sorted(files):
                path = Path(directory) / name
                yield path, path.relative_to(root).as_posix()
    for rel in FILES:
        path = root / rel
        if path.is_symlink():
            raise ValueError(f"不支持符号链接：{path}")
        if path.is_file():
            yield path, rel


def create(root, target):
    target = Path(target).absolute()
    if target.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError("请将备份保存到项目目录之外，避免误提交个人数据")
    sources = list(files_for_backup(root))
    if any(path.resolve() == target for path, _ in sources):
        raise ValueError("备份文件不能是已有档案文件")
    manifest = {}
    with open(target, "xb") as raw:
        try:
            with zipfile.ZipFile(raw, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
                for path, rel in sources:
                    before = path.stat()
                    h = hashlib.sha256()
                    with path.open("rb") as src, z.open(rel, "w", force_zip64=True) as dst:
                        for block in iter(lambda: src.read(1024 * 1024), b""):
                            h.update(block)
                            dst.write(block)
                    after = path.stat()
                    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                        raise ValueError(f"备份期间文件发生变化：{path}")
                    manifest[rel] = h.hexdigest()
                z.writestr(MANIFEST, json.dumps({"version": 1, "files": manifest}, ensure_ascii=False))
        except BaseException:
            raw.close()
            target.unlink()
            raise
    return len(manifest)


def verify(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or names.count(MANIFEST) != 1:
            raise ValueError("备份文件包含重复或缺失的清单")
        data = json.loads(z.read(MANIFEST))
        files = data.get("files")
        if data.get("version") != 1 or not isinstance(files, dict) or set(names) != set(files) | {MANIFEST}:
            raise ValueError("备份清单与内容不一致")
        for name, expected in files.items():
            parts = PurePosixPath(name)
            if (not name or "\\" in name or parts.is_absolute() or
                    any(p in ("", ".", "..") for p in name.split("/")) or ":" in name or
                    not (name in FILES or any(name.startswith(d + "/") for d in DIRS))):
                raise ValueError(f"备份包含不安全路径：{name}")
            info = z.getinfo(name)
            if info.is_dir() or (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f"备份包含不支持的文件类型：{name}")
            h = hashlib.sha256()
            with z.open(name) as f:
                for block in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(block)
            if h.hexdigest() != expected:
                raise ValueError(f"校验失败：{name}")
        return sorted(files)


def restore(path, target):
    names = verify(path)
    target = Path(target)
    target.mkdir(parents=False, exist_ok=False)
    with zipfile.ZipFile(path) as z:
        for name in names:
            dest = target.joinpath(*PurePosixPath(name).parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(name) as src, dest.open("xb") as out:
                for block in iter(lambda: src.read(1024 * 1024), b""):
                    out.write(block)
    return len(names)


def main():
    parser = argparse.ArgumentParser(description="本地备份、校验与恢复个人档案")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("create", help="创建新的备份 ZIP")
    b.add_argument("path")
    v = sub.add_parser("verify", help="校验并预览备份")
    v.add_argument("path")
    r = sub.add_parser("restore", help="校验并恢复到不存在的目录")
    r.add_argument("path")
    r.add_argument("destination")
    args = parser.parse_args()
    try:
        if args.command == "create":
            print(f"已备份 {create(ROOT, args.path)} 个文件至 {args.path}")
        elif args.command == "verify":
            names = verify(args.path)
            print(f"校验通过：{len(names)} 个文件")
            for name in names:
                print(name)
        else:
            print(f"已恢复 {restore(args.path, args.destination)} 个文件至 {args.destination}")
        return 0
    except (OSError, ValueError, zipfile.BadZipFile, KeyError) as exc:
        print(f"操作失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
