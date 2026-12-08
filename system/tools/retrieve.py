#!/usr/bin/env python3
"""分层查找本地档案；证据是否足够由调用方检查原文。"""
import argparse
from datetime import date
import json
import re
import sys

import search

LEVELS = {
    "quick": ("INDEX.md", "data/60-wiki/self", "data/35-plans", "data/40-projects", "data/30-life", "data/20-health"),
    "detail": ("INDEX.md",) + tuple(s for s in search.SCOPES if s != "data/90-archive"),
    "deep": ("INDEX.md",) + search.SCOPES,
}
DEEP_HINTS = ("原话", "原文", "逐条", "所有", "全部", "完整", "时间线", "按时间", "变化", "对比",
              "最近一次", "最后一次", "上次", "什么时候", "准确", "精确", "矛盾", "冲突", "核实")
DETAIL_HINTS = ("详细", "具体", "细节", "之前", "曾经", "哪些", "为何", "为什么", "怎么选择")


def initial_level(question, source=None, exact_date=None, since=None, until=None):
    if since or until or any(hint in question for hint in DEEP_HINTS):
        return "deep"
    if source or exact_date or any(hint in question for hint in DETAIL_HINTS):
        return "detail"
    return "quick"


def retrieve(root, question, terms, alternate=(), level="auto", source=None, exact_date=None,
             since=None, until=None, include_sensitive=False, include_demo=False, limit=20,
             semantic=False, allow_remote=False):
    if level not in ("auto", "quick", "detail", "deep"):
        raise ValueError("未知检索层级")
    if not question.strip():
        raise ValueError("问题不能为空")
    if not terms or any(not term.strip() for term in terms):
        raise ValueError("至少需要一个非空关键词")
    if limit < 1:
        raise ValueError("结果数量必须大于零")
    config = None
    if semantic:
        import embedding
        config = embedding.load_config(root, allow_remote)
    alternatives = [terms] + [[word] for word in alternate if word.strip()]
    first = initial_level(question, source, exact_date, since, until) if level == "auto" else level
    order = ["quick", "detail", "deep"]
    stages = ["deep"] if semantic and level == "auto" else order[order.index(first):] if level == "auto" else [first]
    attempted = []
    for stage in stages:
        found, errors, capped, seen = [], [], False, set()
        for words in alternatives:
            if len(found) >= limit:
                capped = True
                break
            hits, problems, reached = search.search(root, words, source, exact_date, include_sensitive,
                                                    limit, since, until, include_demo, scopes=LEVELS[stage])
            for hit in hits:
                key = (hit["path"], hit["line"])
                if key not in seen:
                    found.append(hit)
                    seen.add(key)
                    if len(found) >= limit:
                        capped = True
                        break
            for problem in problems:
                if problem not in errors:
                    errors.append(problem)
            capped = capped or reached
        if semantic and len(found) < limit:
            hits, problems, reached = embedding.rank(root, question, LEVELS[stage], config,
                                                       include_sensitive, include_demo, source,
                                                       exact_date, since, until, limit)
            for hit in hits:
                key = (hit["path"], hit["line"])
                if key not in seen:
                    found.append(hit)
                    seen.add(key)
                    if len(found) >= limit:
                        capped = True
                        break
            for problem in problems:
                if problem not in errors:
                    errors.append(problem)
            capped = capped or reached
        attempted.append({"level": stage, "matches": len(found), "read_errors": len(errors)})
        if found or stage == stages[-1]:
            return {"level": stage, "attempted": attempted, "results": found,
                    "errors": errors, "limit_reached": capped,
                    "evidence_review_required": True,
                    "all_selected_text_scopes_scanned": stage == "deep" and not capped and not errors,
                    "scope_is_partial": True,
                    "semantic_enabled": semantic,
                    "notice": "检索结果需回查上下文、时效和来源；未纳入压缩包、图片、PDF，不能保证找全。"}


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="分层本地检索；匹配后仍需 AI 读取原文并判断证据")
    p.add_argument("terms", nargs="+", help="同一行必须包含的关键词")
    p.add_argument("--question", required=True, help="用户的问题，用于选择检索层级")
    p.add_argument("--alternate", action="append", default=[], help="另一种关键词表达，可多次提供；与主关键词为或关系")
    p.add_argument("--level", choices=("auto", "quick", "detail", "deep"), default="auto")
    p.add_argument("--source", help="限制路径或文件开头的来源文字")
    p.add_argument("--date", help="匹配路径、标题或正文行的日期")
    p.add_argument("--since", help="日期范围起点")
    p.add_argument("--until", help="日期范围终点")
    p.add_argument("--include-sensitive", action="store_true")
    p.add_argument("--include-demo", action="store_true")
    p.add_argument("--semantic", action="store_true", help="使用用户配置的本地或远程 embedding 检索")
    p.add_argument("--allow-remote", action="store_true", help="确认向配置的远程服务发送问题和索引段落")
    p.add_argument("--limit", type=int, default=20)
    args = p.parse_args()
    for value in (args.date, args.since, args.until):
        if value:
            try:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                    raise ValueError()
                date.fromisoformat(value)
            except ValueError:
                p.error("日期应为有效的 YYYY-MM-DD")
    if args.since and args.until and args.since > args.until:
        p.error("日期范围起点不能晚于终点")
    try:
        result = retrieve(search.ROOT, args.question, args.terms, args.alternate, args.level,
                          args.source, args.date, args.since, args.until, args.include_sensitive,
                          args.include_demo, args.limit, args.semantic, args.allow_remote)
    except (ValueError, RuntimeError) as exc:
        p.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
