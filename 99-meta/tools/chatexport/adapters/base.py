"""Adapter 基类。"""
from datetime import datetime


class Adapter:
    id = "base"
    name = "Base"
    folder = None  # 输出子目录，默认 id

    def discover(self):
        raise NotImplementedError

    def fetch(self, ref, cursor=None):
        raise NotImplementedError

    def unchanged(self, ref, entry):
        return False

    def state_update(self, ref, page, prev, file, incremental):
        return {
            **(prev or {}),
            "cursor": page.next_cursor,
            "file": file,
            "msgs": int((prev or {}).get("msgs") or 0) + len(page.messages),
            "title": ref.title,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def touch(self, ref, entry):
        """无新消息时更新检查时间。"""
        e = dict(entry or {})
        e["checked_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return e
