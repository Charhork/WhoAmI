"""Claude 官方导出 importer（conversations.json，列表结构）。"""
import json, os, zipfile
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
        for index, m in enumerate(conv.get("chat_messages") or []):
            sender = (m.get("sender") or "").lower()
            if sender not in ("human", "user", "assistant"):
                raise ValueError(f"Claude 会话 {cid} 的第 {index} 条消息角色未知：{sender!r}")
            role = "user" if sender in ("human", "user") else "assistant"
            text = _text(m)
            parts = m.get("content") or []
            attachments = m.get("attachments") or []
            omitted = sum(isinstance(c, dict) and c.get("type") != "text" for c in parts)
            if isinstance(attachments, list):
                omitted += len(attachments)
            if not text and omitted:
                text = "[非文本内容未提取，请查看原始导出]"
            if text:
                msgs.append(Message(id=m.get("uuid"), role=role, text=text,
                                    ts=m.get("created_at"),
                                    meta={"locator": {"kind": "array_index", "value": index},
                                          "omitted_nontext_parts": omitted}))
        out.append((SessionRef(id=cid, title=title,
                               created_at=conv.get("created_at"),
                               updated_at=conv.get("updated_at")), msgs))
    return out
