"""增量状态存储（按渠道隔离）。"""
import json, os, sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(ROOT, "state.json")


class StateStore:
    def __init__(self, path=None):
        self.path = path or os.environ.get("CHATEXPORT_STATE") or DEFAULT
        self.data = self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return {}
        try:
            return json.load(open(self.path, encoding="utf-8"))
        except Exception:
            return {}

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        json.dump(self.data, open(self.path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    def channel(self, channel):
        return self.data.setdefault(channel, {})

    def get(self, channel, sid):
        return self.data.get(channel, {}).get(sid)

    def set(self, channel, sid, entry):
        self.channel(channel)[sid] = entry
        self.save()

    def cursor(self, channel, sid):
        e = self.get(channel, sid) or {}
        if e.get("cursor"):
            return e["cursor"]
        # 兼容旧状态
        if e.get("last_id"):
            return {"kind": "message-id", "value": e["last_id"]}
        if e.get("offset") is not None:
            return {"kind": "offset", "value": e["offset"]}
        return None


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
