"""增量状态存储（按渠道隔离）。"""
import json, os, tempfile
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(ROOT, "state.json")


class StateError(RuntimeError):
    """状态文件不可读取或格式无效；不得静默当作首次导入。"""


class StateStore:
    def __init__(self, path=None):
        self.path = path or os.environ.get("CHATEXPORT_STATE") or DEFAULT
        self.data = self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return {}
        try:
            with open(self.path, encoding="utf-8") as source:
                data = json.load(source)
            if not isinstance(data, dict):
                raise ValueError("根节点必须是对象")
            return data
        except (OSError, ValueError, UnicodeError) as exc:
            raise StateError(f"无法读取导入状态 {self.path}；请保留原文件并检查或从备份恢复：{exc}") from exc

    def save(self):
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".state-", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                json.dump(self.data, out, ensure_ascii=False, indent=1)
                out.flush()
                os.fsync(out.fileno())
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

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
