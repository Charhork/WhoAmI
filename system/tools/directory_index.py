#!/usr/bin/env python3
"""按需读取当前目录，不创建缓存、不修改手工 INDEX.md。"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

import search


def inventory(root, include_sensitive=False, include_demo=False, scopes=None):
    root = Path(root)
    entries, errors = [], []
    def record(path):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink() or (not include_sensitive and search.sensitive(rel)) or (not include_demo and search.demo(rel)):
            return
        try:
            info = path.stat()
            is_dir = path.is_dir()
            entries.append({"path": rel, "kind": "directory" if is_dir else "file", "bytes": None if is_dir else info.st_size,
                            "modified": datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat()})
        except OSError as exc:
            errors.append({"path": rel, "error": str(exc)})
    for name in (("INDEX.md",) + search.SCOPES if scopes is None else scopes):
        base = root / name
        if base.is_symlink() or not base.exists() or (not include_sensitive and search.sensitive(name)):
            continue
        if base.is_file():
            record(base)
            continue
        record(base)
        def onerror(exc):
            errors.append({"path": str(exc.filename), "error": str(exc)})
        for directory, dirs, files in os.walk(base, followlinks=False, onerror=onerror):
            dirs[:] = sorted(name for name in dirs if not (Path(directory) / name).is_symlink()
                             and (include_sensitive or not search.sensitive((Path(directory) / name).relative_to(root).as_posix()))
                             and (include_demo or not search.demo((Path(directory) / name).relative_to(root).as_posix())))
            for name in dirs:
                record(Path(directory) / name)
            for name in sorted(files):
                if name not in (".gitkeep", ".DS_Store"):
                    record(Path(directory) / name)
    return entries, errors


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="实时列出当前档案目录和文件；不缓存、不修改文件")
    p.add_argument("--include-sensitive", action="store_true")
    p.add_argument("--include-demo", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    entries, errors = inventory(search.ROOT, args.include_sensitive, args.include_demo)
    if args.json:
        print(json.dumps({"entries": entries, "errors": errors, "generated_at": datetime.now(timezone.utc).isoformat()}, ensure_ascii=False, indent=2))
    else:
        for entry in entries:
            print(entry["path"])
        print(f"共 {len(entries)} 个目录或文件，读取失败 {len(errors)} 个")
        for error in errors:
            print(f"读取失败 {error['path']}: {error['error']}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
