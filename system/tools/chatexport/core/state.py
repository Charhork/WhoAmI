"""增量状态存储（按渠道隔离）。"""
import copy, json, os, tempfile, time
from contextlib import contextmanager
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(ROOT, "state.json")


class StateError(RuntimeError):
    """状态文件不可读取或格式无效；不得静默当作首次导入。"""


@contextmanager
def _lock(path, timeout=10):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path + ".lock", "a+b") as f:
        f.seek(0, os.SEEK_END)
        if f.tell() == 0:
            f.write(b"0")
            f.flush()
        deadline = time.monotonic() + timeout
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except (OSError, BlockingIOError):
                if time.monotonic() >= deadline:
                    raise StateError("导入状态正被其他进程使用，请稍后重试")
                time.sleep(0.05)
        try:
            yield
        finally:
            if os.name == "nt":
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


_MISSING = object()


def _merge(base, local, current):
    if local == base:
        return current
    if current == base or local == current:
        return local
    if base is _MISSING and isinstance(local, dict) and isinstance(current, dict):
        base = {}
    if isinstance(base, dict) and isinstance(local, dict) and isinstance(current, dict):
        out = {}
        for key in base.keys() | local.keys() | current.keys():
            value = _merge(base.get(key, _MISSING), local.get(key, _MISSING), current.get(key, _MISSING))
            if value is not _MISSING:
                out[key] = value
        return out
    raise StateError("导入状态与其他进程发生冲突；已保留已有状态，请重试该导入")


class StateStore:
    def __init__(self, path=None):
        self.path = path or os.environ.get("CHATEXPORT_STATE") or DEFAULT
        self.data = self._load()
        self._base = copy.deepcopy(self.data)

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
        with _lock(self.path):
            merged = _merge(self._base, self.data, self._load())
            self._save(merged)
            self.data = merged
            self._base = copy.deepcopy(merged)

    def _save(self, data):
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".state-", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                json.dump(data, out, ensure_ascii=False, indent=1)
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
        previous = copy.deepcopy(self.data)
        self.channel(channel)[sid] = entry
        try:
            self.save()
        except Exception:
            self.data = previous
            raise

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
