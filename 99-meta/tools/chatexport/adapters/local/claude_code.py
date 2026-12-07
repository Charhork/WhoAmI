"""Claude Code 本地 JSONL adapter。"""
import os, glob, json
from adapters.base import Adapter
from core.schema import Message, SessionRef, Page

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, ".claude", "projects")


def strip_env(text):
    if not text:
        return ""
    if text.strip().startswith(("<environment_context>", "<recommended_plugins>")):
        return ""
    return text.strip()


class ClaudeCodeAdapter(Adapter):
    id = "claude-code"
    name = "Claude Code"

    def discover(self):
        out = []
        for path in glob.glob(os.path.join(BASE, "*", "**", "*.jsonl"), recursive=True):
            if os.sep + "subagents" + os.sep in path:
                continue
            sid = os.path.splitext(os.path.basename(path))[0]
            size = os.path.getsize(path)
            mt = os.path.getmtime(path)
            title = sid
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    for i, line in enumerate(f):
                        if i > 300:
                            break
                        if '"type":"user"' not in line and '"type": "user"' not in line:
                            continue
                        o = json.loads(line)
                        c = (o.get("message") or {}).get("content")
                        text = c if isinstance(c, str) else ""
                        if isinstance(c, list):
                            text = "".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                        text = strip_env(text)
                        if text:
                            title = " ".join(text.split())[:40]
                            break
            except Exception:
                pass
            out.append(SessionRef(id=sid, title=title,
                                  meta={"path": path, "size": size, "mtime": mt,
                                        "sig": f"{mt}:{size}"}))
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
                if o.get("type") not in ("user", "assistant"):
                    continue
                c = (o.get("message") or {}).get("content")
                text = c if isinstance(c, str) else ""
                if isinstance(c, list):
                    text = "".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                text = strip_env(text)
                if text:
                    msgs.append(Message(id=None, role=o["type"], text=text,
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
