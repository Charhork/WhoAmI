"""读取完整的 JSONL 记录，不跨过正在写入的末尾。"""
import json


def records(path, offset, include_offsets=False):
    with open(path, "rb") as source:
        source.seek(offset)
        complete_offset = offset
        items = []
        while True:
            start = source.tell()
            raw = source.readline()
            if not raw:
                break
            try:
                item = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                if not raw.endswith(b"\n"):
                    break
                raise ValueError(f"会话文件第 {start} 字节处的记录无效，请检查原文件：{path}") from exc
            items.append((item, start) if include_offsets else item)
            complete_offset = source.tell()
        return items, complete_offset
