"""统一 ingest 流程。"""
from core import writer as writer_mod


def run(adapter, store, full=False, limit=0, only_session=None):
    refs = adapter.discover()
    if only_session:
        refs = [r for r in refs if r.id == only_session]
    if limit:
        refs = refs[:limit]
    stats = {"new": 0, "full": 0, "skipped": 0}
    for ref in refs:
        entry = store.get(adapter.id, ref.id)
        if not full and entry and adapter.unchanged(ref, entry):
            stats["skipped"] += 1
            continue
        cursor = None if full else store.cursor(adapter.id, ref.id)
        page = adapter.fetch(ref, cursor)
        if not page.messages:
            if entry:
                store.set(adapter.id, ref.id, adapter.touch(ref, entry))
            stats["skipped"] += 1
            continue
        incremental = bool(entry and cursor)
        meta = {"来源": ref.meta.get("source") or ref.meta.get("path") or ref.meta.get("cwd"),
                "增量": "yes" if incremental else ""}
        fn = writer_mod.write(adapter.folder or adapter.id, ref.id, ref.title,
                              page.messages, meta=meta, incremental=incremental)
        store.set(adapter.id, ref.id, adapter.state_update(ref, page, entry, fn, incremental))
        stats["new" if incremental else "full"] += 1
    return stats
