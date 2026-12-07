"""Claude 官方导出 importer（conversations.json，列表结构）。"""
import json, os, zipfile
from core.schema import Message, SessionRef


def _load_json(path):
    if os.path.isdir(path):
        p = os.path.join(path, "conversations.json")
        return json.load(open(p, encoding="utf-8"))
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            name = next((n for n in z.namelist() if n.endswith("conversations.json")), None)
            if not name:
                raise ValueError("ZIP 里没有 conversations.json")
            with z.open(name) as f:
                return json.loads(f.read().decode("utf-8"))
    return json.load(open(path, encoding="utf-8"))


def _text(msg):
    t = msg.get("text")
    if isinstance(t, str) and t.strip():
        return t.strip()
    parts = []
    for c in msg.get("content") or []:
        if isinstance(c, dict) and c.get("type") == "text" and c.get("text"):
            parts.append(c["text"])
    return "\n".join(parts).strip()


def load(path):
    data = _load_json(path)
    out = []
    for conv in data:
        cid = conv.get("uuid") or conv.get("id") or conv.get("name") or "unknown"
        title = conv.get("name") or cid
        msgs = []
        for m in conv.get("chat_messages") or []:
            sender = (m.get("sender") or "").lower()
            role = "user" if sender in ("human", "user") else "assistant"
            text = _text(m)
            if text:
                msgs.append(Message(id=m.get("uuid"), role=role, text=text,
                                    ts=(m.get("created_at") or "")[:19]))
        out.append((SessionRef(id=cid, title=title,
                               created_at=(conv.get("created_at") or "")[:19],
                               updated_at=(conv.get("updated_at") or "")[:19]), msgs))
    return out
