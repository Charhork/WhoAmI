"""统一 ingest 流程。"""
from core import writer as writer_mod


def run(adapter, store, full=False, limit=0, only_session=None, dry_run=False, report=None):
    refs = adapter.discover()
    if only_session:
        refs = [r for r in refs if r.id == only_session]
    if limit:
        refs = refs[:limit]
    stats = {"new": 0, "full": 0, "skipped": 0, "failed": 0}
    for ref in refs:
        try:
            entry = store.get(adapter.id, ref.id)
            if not full and entry and adapter.unchanged(ref, entry):
                stats["skipped"] += 1
                if report: report(ref, "跳过：来源未变化")
                continue
            cursor = None if full else store.cursor(adapter.id, ref.id)
            page = adapter.fetch(ref, cursor)
            if not page.messages:
                if entry and not dry_run:
                    store.set(adapter.id, ref.id, adapter.touch(ref, entry))
                stats["skipped"] += 1
                if report: report(ref, "跳过：没有可导入的新消息")
                continue
            incremental = bool(entry and cursor)
            meta = {"来源": ref.meta.get("source") or ref.meta.get("path") or ref.meta.get("cwd"),
                    "增量": "yes" if incremental else ""}
            if not dry_run:
                fn = writer_mod.write(adapter.folder or adapter.id, ref.id, ref.title,
                                      page.messages, meta=meta, incremental=incremental)
                store.set(adapter.id, ref.id, adapter.state_update(ref, page, entry, fn, incremental))
            stats["new" if incremental else "full"] += 1
            if report: report(ref, ("将导入" if dry_run else "已导入") + f"：{len(page.messages)} 条消息")
        except Exception as exc:
            stats["failed"] += 1
            if report: report(ref, f"失败：{exc}")
    return stats
