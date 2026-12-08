"""以独占创建和内容校验保留原始文件，不修改来源。"""
import hashlib
import os
import re
from datetime import datetime


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.digest()


def copy_preserving(source, directory):
    source = os.path.abspath(source)
    if not os.path.isfile(source):
        raise ValueError(f"原件不是文件：{source}")
    source_hash = digest(source)
    os.makedirs(directory, exist_ok=True)
    name = os.path.basename(source)
    stem, ext = os.path.splitext(name)
    for i in range(1, 100000):
        target = os.path.join(directory, name if i == 1 else f"{stem}-{i}{ext}")
        try:
            with open(target, "xb") as out:
                try:
                    with open(source, "rb") as inp:
                        for block in iter(lambda: inp.read(1024 * 1024), b""):
                            out.write(block)
                except BaseException:
                    out.close()
                    os.unlink(target)
                    raise
            if digest(target) != source_hash or digest(source) != source_hash:
                os.unlink(target)
                raise ValueError(f"复制时原件发生变化，未保留不完整副本：{source}")
            return target
        except FileExistsError:
            if not os.path.islink(target) and os.path.isfile(target) and digest(target) == source_hash:
                return target
    raise RuntimeError(f"无法为原件创建不重复的副本：{source}")


def archive(source, channel, work):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", channel):
        raise ValueError("渠道只能包含英文字母、数字、连字符和下划线")
    directory = os.path.join(work, "data/90-archive", "imported-chats",
                             f"{channel}-{datetime.now():%Y-%m-%d}")
    return copy_preserving(source, directory)
