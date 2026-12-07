"""Markdown 落盘。"""
import os, re
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # chatexport
WORK = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
BASE = os.environ.get("CHATEXPORT_OUT") or os.path.join(WORK, "00-inbox", "chats", "local")


def safe(s, n=50):
    return re.sub(r'[\\/:*?"<>|\s]+', "-", s or "")[:n] or "untitled"


def write(channel, sid, title, messages, meta=None, incremental=False, base=None):
    d = os.path.join(base or BASE, channel)
    os.makedirs(d, exist_ok=True)
    suffix = f"-增量-{datetime.now():%Y%m%d-%H%M}" if incremental else ""
    fn = os.path.join(d, f"{safe(sid, 40)}-{safe(title)}{suffix}.md")
    head = [f"# {title or sid}" + ("（增量）" if incremental else ""), "",
            f"- 渠道: {channel}", f"- 会话ID: {sid}"]
    for k, v in (meta or {}).items():
        if v:
            head.append(f"- {k}: {v}")
    head += [f"- 消息数: {len(messages)}", "", "---", ""]
    body = []
    for m in messages:
        ts = f" ({m.ts})" if getattr(m, "ts", None) else ""
        body.append(f"### {'用户' if m.role == 'user' else '助手'}{ts}\n\n{m.text}\n")
    content = "\n".join(head) + "\n" + "\n".join(body)
    stem, ext = os.path.splitext(fn)
    for number in range(1, 100000):
        candidate = fn if number == 1 else f"{stem}-{number}{ext}"
        try:
            with open(candidate, "x", encoding="utf-8", newline="\n") as out:
                try:
                    out.write(content)
                except BaseException:
                    out.close()
                    os.unlink(candidate)
                    raise
            return candidate
        except FileExistsError:
            with open(candidate, encoding="utf-8") as existing:
                if existing.read() == content:
                    return candidate
    raise RuntimeError(f"无法为会话创建不重复的文件：{sid}")
