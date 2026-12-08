"""OpenCode 本地会话 adapter。

优先直接读 SQLite（session_v2 / session_message）。早期版本调用 `opencode export`，
但该 CLI 读不到 v2 会话（报 `Session not found`），会让旧项目会话漏采。
"""
import os, json, sqlite3, subprocess
from adapters.base import Adapter
from core.schema import Message, SessionRef, Page

HOME = os.path.expanduser("~")
DB = os.path.join(HOME, ".local", "share", "opencode", "opencode.db")


def _connect():
    return sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=3)


def _extract_text(mtype, data):
    if mtype == "user":
        return (data.get("text") or "").strip()
    if mtype == "assistant":
        parts = [c.get("text", "") for c in data.get("content", [])
                 if c.get("type") == "text"]
        return "\n".join(parts).strip()
    return ""


class OpencodeAdapter(Adapter):
    id = "opencode"
    name = "OpenCode"

    def discover(self):
        if not os.path.exists(DB):
            return []
        con = _connect()
        cur = con.cursor()
        rows = cur.execute("SELECT id, title, directory, time_updated FROM session_v2 ORDER BY time_updated DESC").fetchall()
        con.close()
        return [SessionRef(id=r[0], title=r[1] or r[0], updated_at=str(r[3]),
                           meta={"dir": r[2], "updated": r[3]}) for r in rows]

    def unchanged(self, ref, entry):
        return bool(entry.get("time_updated") and ref.meta.get("updated")
                    and entry["time_updated"] == ref.meta["updated"])

    def fetch(self, ref, cursor=None):
        if os.path.exists(DB):
            con = _connect()
            rows = con.execute(
                "SELECT id, type, time_created, data FROM session_message "
                "WHERE session_id=? ORDER BY seq", (ref.id,)).fetchall()
            con.close()
            if rows:
                msgs = []
                for mid, mtype, ts, data in rows:
                    try:
                        d = json.loads(data)
                    except (ValueError, TypeError) as exc:
                        raise ValueError(f"OpenCode 会话 {ref.id} 的消息 {mid} 无法解析；进度未更新，请检查原数据库") from exc
                    if not isinstance(d, dict):
                        raise ValueError(f"OpenCode 会话 {ref.id} 的消息 {mid} 格式无效；进度未更新")
                    text = _extract_text(mtype, d)
                    if not text:
                        continue
                    msgs.append(Message(id=mid, role=mtype, text=text, ts=str(ts) if ts is not None else None,
                                        meta={"locator": {"kind": "message_id", "value": mid}}))
                ids = [m.id for m in msgs if m.id]
                if cursor and cursor.get("kind") == "message-id" and cursor.get("value") in ids:
                    idx = ids.index(cursor["value"])
                    msgs = msgs[idx + 1:]
                return Page(messages=msgs,
                            next_cursor={"kind": "message-id", "value": ids[-1] if ids else None},
                            has_more=False)

        # 兜底：旧会话/旧库仍走 CLI
        p = subprocess.run(["opencode", "export", ref.id], capture_output=True)
        raw = p.stdout.decode("utf-8", "replace")
        if not raw.strip():
            raise RuntimeError((p.stderr or b"").decode("utf-8", "replace")[:200])
        data = json.loads(raw, strict=False)
        msgs = []
        for m in data.get("messages") or []:
            mi = m.get("info") or {}
            role = mi.get("role")
            if role not in ("user", "assistant"):
                continue
            texts = [p.get("text", "") for p in (m.get("parts") or []) if p.get("type") == "text"]
            text = "\n".join(texts).strip()
            if not text:
                continue
            msgs.append(Message(id=mi.get("id"), role=role, text=text,
                                ts=(mi.get("time") or {}).get("created"),
                                meta={"locator": {"kind": "message_id", "value": mi.get("id")}}))
        ids = [m.id for m in msgs if m.id]
        if cursor and cursor.get("kind") == "message-id" and cursor.get("value") in ids:
            idx = ids.index(cursor["value"])
            msgs = msgs[idx + 1:]
        return Page(messages=msgs,
                    next_cursor={"kind": "message-id", "value": ids[-1] if ids else None},
                    has_more=False)

    def state_update(self, ref, page, prev, file, incremental):
        e = super().state_update(ref, page, prev, file, incremental)
        e["last_id"] = (page.next_cursor or {}).get("value")
        e["time_updated"] = ref.meta.get("updated")
        return e

