"""ChatGPT 官方导出 importer。

支持 conversations.json 或包含它的 ZIP。结构是树，必须从 current_node 回溯。
"""
import json, os, zipfile, tempfile
from datetime import datetime

from core.schema import Message, SessionRef


def _load_json(path):
    if os.path.isdir(path):
        p = os.path.join(path, "conversations.json")
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            name = next((n for n in z.namelist() if n.endswith("conversations.json")), None)
            if not name:
                raise ValueError("ZIP 里没有 conversations.json")
            with z.open(name) as f:
                return json.loads(f.read().decode("utf-8"))
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _text_of(message):
    content = (message or {}).get("content") or {}
    parts = content.get("parts") or []
    return "\n".join(p for p in parts if isinstance(p, str)).strip()


def _iso(ts):
    if not ts:
        return None
    try:
        return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return None


def load(path):
    data = _load_json(path)
    out = []
    for conv in data:
        cid = conv.get("id") or conv.get("conversation_id") or conv.get("title") or "unknown"
        title = conv.get("title") or cid
        mapping = conv.get("mapping") or {}
        current = conv.get("current_node")
        chain = []
        if mapping and current:
            nid = current
            seen = set()
            while nid and nid not in seen:
                seen.add(nid)
                node = mapping.get(nid)
                if not node:
                    break
                chain.append(node)
                nid = node.get("parent")
            chain.reverse()
        else:
            chain = sorted(mapping.values(), key=lambda n: (n.get("message") or {}).get("create_time") or 0)
        msgs = []
        for node in chain:
            m = node.get("message")
            if not m:
                continue
            role = ((m.get("author") or {}).get("role") or "").lower()
            if role not in ("user", "assistant"):
                continue
            text = _text_of(m)
            if not text:
                continue
            msgs.append(Message(id=m.get("id"), role=role, text=text,
                                ts=_iso(m.get("create_time"))))
        out.append((SessionRef(id=cid, title=title,
                               created_at=_iso(conv.get("create_time")),
                               updated_at=_iso(conv.get("update_time"))), msgs))
    return out
