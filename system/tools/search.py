#!/usr/bin/env python3
"""本地逐行全文检索，不创建索引或上传数据。"""
import argparse
from datetime import date as Date
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
SCOPES = ("data/60-wiki", "data/35-plans", "data/30-life", "data/20-health", "data/40-projects", "data/45-learning",
          "data/55-media", "data/10-journal", "data/50-knowledge", "data/00-inbox", "data/90-archive")
SENSITIVE = ("data/20-health", "data/30-life/identity")


def sensitive(rel):
    rel = rel.casefold()
    return any(rel == prefix or rel.startswith(prefix + "/") for prefix in SENSITIVE)


def demo(rel):
    lowered = rel.casefold()
    return lowered == "data/00-inbox/demo" or lowered.startswith("data/00-inbox/demo/") or lowered == "data/60-wiki/self/demo-profile.md"


def search(root, terms, source=None, date=None, include_sensitive=False, limit=20,
           since=None, until=None, include_demo=False, scopes=None):
    root = Path(root)
    terms = [term.casefold() for term in terms if term]
    if not terms:
        raise ValueError("至少需要一个非空关键词")
    if limit < 1:
        raise ValueError("结果数量必须大于零")
    results, errors = [], []
    for scope in SCOPES if scopes is None else scopes:
        base = root / scope
        if not base.exists() or base.is_symlink() or (sensitive(scope) and not include_sensitive):
            continue
        walks = [(str(base.parent), [], [base.name])] if base.is_file() else os.walk(base, followlinks=False)
        for directory, dirs, files in walks:
            dirs[:] = sorted(d for d in dirs if not (Path(directory) / d).is_symlink() and
                             (include_sensitive or not sensitive((Path(directory) / d).relative_to(root).as_posix())) and
                             (include_demo or not demo((Path(directory) / d).relative_to(root).as_posix())))
            for name in sorted(files):
                path = Path(directory) / name
                rel = path.relative_to(root).as_posix()
                if path.is_symlink() or path.suffix.lower() not in (".md", ".txt") or (sensitive(rel) and not include_sensitive) or (demo(rel) and not include_demo):
                    continue
                try:
                    with path.open(encoding="utf-8") as f:
                        lines = f.read().splitlines()
                except (OSError, UnicodeError) as exc:
                    errors.append({"path": rel, "error": str(exc)})
                    continue
                header = "\n".join(lines[:15])
                if source and source.casefold() not in (rel + "\n" + header).casefold():
                    continue
                heading = ""
                message = None
                for number, line in enumerate(lines, 1):
                    if re.match(r"^#{1,6}\s", line):
                        heading = line
                        message = None
                    if "<!-- whoami-message:" in line:
                        match = re.fullmatch(r"\s*<!-- whoami-message: (\{.*\}) -->\s*", line)
                        if match:
                            try:
                                payload = json.loads(match.group(1))
                                if isinstance(payload, dict) and payload.get("v") == 1:
                                    message = payload
                            except ValueError:
                                pass
                        continue
                    text = line.casefold()
                    if not all(term in text for term in terms):
                        continue
                    if date and date not in (rel + "\n" + heading + "\n" + line):
                        continue
                    dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", heading + "\n" + line + "\n" + rel)
                    valid_dates = []
                    for value in dates:
                        try:
                            valid_dates.append(Date.fromisoformat(value))
                        except ValueError:
                            pass
                    if since or until:
                        start = Date.fromisoformat(since) if since else Date.min
                        end = Date.fromisoformat(until) if until else Date.max
                        if not any(start <= value <= end for value in valid_dates):
                            continue
                    results.append({"path": rel, "line": number, "heading": heading, "text": line,
                                    "matched_dates": [value.isoformat() for value in valid_dates], "message": message})
                    if len(results) >= limit:
                        return results, errors, True
    return results, errors, False


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="搜索本地 Markdown / 文本文件；匹配不代表事实已确认")
    p.add_argument("terms", nargs="+", help="关键词；同一行需包含全部关键词")
    p.add_argument("--source", help="限制路径或文件前 15 行中包含的来源文字")
    p.add_argument("--date", help="限制路径、标题或匹配行中的 YYYY-MM-DD；不代表事件日期")
    p.add_argument("--since", help="匹配路径、标题或匹配行中的日期范围起点（含）")
    p.add_argument("--until", help="匹配日期范围终点（含）")
    p.add_argument("--include-sensitive", action="store_true", help="明确查询健康和身份目录")
    p.add_argument("--include-demo", action="store_true", help="包括虚构示例及演示画像")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--json", action="store_true", help="以 JSON 输出，供 AI 软件读取")
    args = p.parse_args()
    for value in (args.date, args.since, args.until):
        if value:
            try:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                    raise ValueError()
                Date.fromisoformat(value)
            except ValueError:
                p.error("日期应为有效的 YYYY-MM-DD")
    if args.since and args.until and args.since > args.until:
        p.error("日期范围起点不能晚于终点")
    try:
        results, errors, truncated = search(ROOT, args.terms, args.source, args.date, args.include_sensitive, args.limit,
                                           args.since, args.until, args.include_demo)
    except ValueError as exc:
        p.error(str(exc))
    if args.json:
        print(json.dumps({"results": results, "errors": errors, "limit_reached": truncated}, ensure_ascii=False, indent=2))
    else:
        for result in results:
            print(f"{result['path']}:{result['line']}  {result['text']}")
            if result["heading"] and result["heading"] != result["text"]:
                print("  " + result["heading"])
        print(f"结果 {len(results)} 条；读取失败 {len(errors)} 个文件" + ("；已达到结果上限" if truncated else ""))
        for error in errors:
            print(f"读取失败 {error['path']}: {error['error']}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
