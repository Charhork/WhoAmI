#!/usr/bin/env python3
"""chatexport CLI

用法：
  python chatexport.py scan
  python chatexport.py channels
  python chatexport.py ingest opencode [--limit 20 | --all] [--session ID] [--full]
  python chatexport.py ingest claude-code [--limit 20 | --all] [--full]
  python chatexport.py ingest codex [--limit 20 | --all] [--full]
  python chatexport.py import chatgpt <zip|json|dir> [--limit N]
  python chatexport.py import claude  <zip|json|dir> [--limit N]
"""
import argparse, json, os, sys, importlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.state import StateStore, now
from core import writer
from core import ingest as ingest_core

ROOT = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(os.path.dirname(os.path.dirname(ROOT)))

ADAPTERS = {
    "opencode": "adapters.local.opencode:OpencodeAdapter",
    "claude-code": "adapters.local.claude_code:ClaudeCodeAdapter",
    "codex": "adapters.local.codex:CodexAdapter",
}


def get_adapter(name):
    mod, cls = ADAPTERS[name].split(":")
    return getattr(importlib.import_module(mod), cls)()


def cmd_ingest(args):
    adapter = get_adapter(args.channel)
    store = StateStore()
    refs = adapter.discover()
    print(f"{adapter.name}: 发现 {len(refs)} 个会话")
    limit = args.limit
    if not args.all and not args.session and limit is None:
        limit = 20
        print("（默认只处理最近 20 个；用 --all 处理全部）")
    stats = ingest_core.run(adapter, store, full=args.full, limit=limit or 0,
                            only_session=args.session, dry_run=args.dry_run,
                            report=lambda ref, message: print(f"[{ref.id}] {message}"))
    print(f"结果：新增 {stats['new']} / 全量 {stats['full']} / 跳过 {stats['skipped']} / 失败 {stats['failed']}")
    return 1 if stats['failed'] else 0


def cmd_import(args):
    mod = importlib.import_module(f"adapters.official.{args.platform}")
    try:
        sessions = mod.load(args.path)
    except Exception as exc:
        print(f"导出文件解析失败：{exc}", file=sys.stderr)
        return 1
    if args.limit:
        sessions = sessions[:args.limit]
    store = StateStore()
    base = os.path.join(WORK, "data/00-inbox", "chats", "official")
    count = 0
    failed = 0
    skipped = 0
    for ref, msgs in sessions:
        if not msgs:
            print(f"[{ref.id}] 跳过：没有可导入的消息")
            skipped += 1
            continue
        if args.dry_run:
            print(f"[{ref.id}] 将导入：{len(msgs)} 条消息")
            count += 1
            continue
        try:
            fn = writer.write(args.platform, ref.id, ref.title, msgs,
                              meta={"来源": os.path.basename(args.path)}, base=base)
            store.set(args.platform, ref.id, {
                "file": fn, "msgs": len(msgs), "title": ref.title,
                "last_ts": ref.updated_at, "imported_at": now(), "cursor": None,
            })
            print(f"[{ref.id}] 已导入：{len(msgs)} 条消息")
            count += 1
        except Exception as exc:
            print(f"[{ref.id}] 失败：{exc}", file=sys.stderr)
            failed += 1
    if args.dry_run:
        print(f"{args.platform}: 预览 {count} 个会话；未写入文件和状态")
    else:
        print(f"{args.platform}: 导入 {count} / 跳过 {skipped} / 失败 {failed} -> {os.path.join(base, args.platform)}")
    return 1 if failed else 0


def cmd_scan(_args):
    import scan
    scan.main()


def cmd_channels(_args):
    data = json.load(open(os.path.join(ROOT, "channels.json"), encoding="utf-8"))
    rows = data["channels"]
    print(f"共 {len(rows)} 个渠道")
    for c in data["categories"]:
        sub = [r for r in rows if r["category"] == c["id"]]
        done = [r for r in sub if r["status"] == "implemented"]
        print(f"  {c['name']}: {len(sub)}（已实现 {len(done)}）")


def cmd_platforms(_args):
    """按支持清单打印平台状态；只承诺 supported。"""
    path = os.path.join(ROOT, "platforms.json")
    data = json.load(open(path, encoding="utf-8"))
    rows = data.get("platforms") or []
    print("平台支持清单（更新于 %s）\n" % data.get("updated", "?"))
    print("%-12s %-14s %-8s %-12s %s" % ("平台", "方式", "状态", "最近验证", "备注"))
    for p in rows:
        print("%-12s %-14s %-8s %-12s %s" % (
            p.get("name", p.get("id")), p.get("method", ""), p.get("status", ""),
            p.get("last_verified", "-"), (p.get("notes") or "")[:40]))
    print("\n只有 supported 承诺可用；semi 需要人参与；planned 未实现。")
    print("详细步骤：docs/PLATFORMS.md")


def cmd_watch(args):
    from core import watch
    watch.run(os.path.expanduser(args.dir), WORK, once=args.once, interval=args.interval)


def cmd_archive(args):
    from core.archive import archive
    target = archive(args.path, args.channel, WORK)
    print(f"已保留原件副本：{target}（来源文件未删除）")


def main():
    p = argparse.ArgumentParser(description="统一对话获取工具箱")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("scan", help="扫描本机渠道").set_defaults(func=cmd_scan)
    sub.add_parser("channels", help="渠道目录统计").set_defaults(func=cmd_channels)
    sub.add_parser("platforms", help="平台支持清单与验证日期").set_defaults(func=cmd_platforms)

    ing = sub.add_parser("ingest", help="导入本机会话")
    ing.add_argument("channel", choices=sorted(ADAPTERS))
    ing.add_argument("--limit", type=int, default=None)
    ing.add_argument("--all", action="store_true")
    ing.add_argument("--session", default=None)
    ing.add_argument("--full", action="store_true")
    ing.add_argument("--dry-run", action="store_true", help="预览导入，不写入文件或状态")
    ing.set_defaults(func=cmd_ingest)

    imp = sub.add_parser("import", help="导入官方导出")
    imp.add_argument("platform", choices=["chatgpt", "claude"])
    imp.add_argument("path")
    imp.add_argument("--limit", type=int, default=None)
    imp.add_argument("--dry-run", action="store_true", help="预览导入，不写入文件或状态")
    imp.set_defaults(func=cmd_import)

    w = sub.add_parser("watch", help="监听下载目录，自动导入官方导出")
    w.add_argument("--dir", default="~/Downloads")
    w.add_argument("--once", action="store_true")
    w.add_argument("--interval", type=int, default=5)
    w.set_defaults(func=cmd_watch)

    a = sub.add_parser("archive", help="分流完成后保存原件副本")
    a.add_argument("channel", help="渠道名，如 chatgpt 或 codex")
    a.add_argument("path", help="原始文件路径")
    a.set_defaults(func=cmd_archive)

    args = p.parse_args()
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
