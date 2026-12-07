"""Codex CLI 本地 JSONL adapter。"""
import os, glob, json
from adapters.base import Adapter
from core.schema import Message, SessionRef, Page

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, ".codex", "sessions")


def strip_env(text):
    if not text:
        return ""
    if text.strip().startswith(("<environment_context>", "<recommended_plugins>")):
        return ""
    return text.strip()


class CodexAdapter(Adapter):
    id = "codex"
    name = "Codex CLI"

    def discover(self):
        out = []
        for path in glob.glob(os.path.join(BASE, "**", "*.jsonl"), recursive=True):
            sid = os.path.splitext(os.path.basename(path))[0]
            title = sid
            cwd = ""
            try:
                with open(path, "rb") as f:
                    first = f.readline().decode("utf-8", "replace")
                if '"session_meta"' in first:
                    p = json.loads(first).get("payload") or {}
                    sid = p.get("id") or sid
                    cwd = p.get("cwd") or ""
                    title = os.path.basename(cwd.rstrip("\\/")) if cwd else sid
            except Exception:
                pass
            size = os.path.getsize(path)
            mt = os.path.getmtime(path)
            out.append(SessionRef(id=sid, title=title,
                                  meta={"path": path, "cwd": cwd, "size": size,
                                        "mtime": mt, "sig": f"{mt}:{size}"}))
        out.sort(key=lambda r: r.meta.get("mtime") or 0, reverse=True)
        return out

    def unchanged(self, ref, entry):
        return entry.get("sig") == ref.meta.get("sig")

    def fetch(self, ref, cursor=None):
        path = ref.meta["path"]
        offset = 0
        if cursor and cursor.get("kind") == "offset":
            offset = int(cursor.get("value") or 0)
            if os.path.getsize(path) < offset:
                offset = 0
        msgs = []
        with open(path, "rb") as f:
            f.seek(offset)
            for raw in f:
                line = raw.decode("utf-8", "replace")
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                if o.get("type") != "response_item":
                    continue
                p = o.get("payload") or {}
                if p.get("type") != "message" or p.get("role") not in ("user", "assistant"):
                    continue
                texts = [c.get("text", "") for c in (p.get("content") or [])
                         if c.get("type") in ("input_text", "output_text")]
                text = strip_env("\n".join(texts))
                if text:
                    msgs.append(Message(id=None, role=p["role"], text=text,
                                        ts=(o.get("timestamp") or "")[:19]))
            new_offset = f.tell()
        return Page(messages=msgs,
                    next_cursor={"kind": "offset", "value": new_offset},
                    has_more=False)

    def state_update(self, ref, page, prev, file, incremental):
        e = super().state_update(ref, page, prev, file, incremental)
        e["offset"] = (page.next_cursor or {}).get("value")
        e["sig"] = ref.meta.get("sig")
        e["size"] = ref.meta.get("size")
        return e
