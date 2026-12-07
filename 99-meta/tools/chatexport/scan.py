#!/usr/bin/env python3
"""chatexport 本地渠道扫描器（只读）

扫描本机可离线获取的 AI 会话来源，输出数量/时间范围/体积，
用于决定先接哪些渠道。不修改任何原始文件。

用法：
    python scan.py            # 打印摘要
    python scan.py --json     # 输出 JSON
"""
import os, sys, json, glob, sqlite3, io
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HOME = os.path.expanduser("~")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT_MD = os.path.join(ROOT, "99-meta", "reports", "chatexport-scan.md")


def iso(ts):
    if not ts:
        return None
    if isinstance(ts, (int, float)):
        if ts > 1e12:
            ts = ts / 1000
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
    return str(ts)[:16]


def scan_claude_code():
    base = os.path.join(HOME, ".claude", "projects")
    rows = []
    if not os.path.isdir(base):
        return {"channel": "claude-code", "available": False, "sessions": 0}
    for path in glob.glob(os.path.join(base, "*", "**", "*.jsonl"), recursive=True):
        if os.sep + "subagents" + os.sep in path:
            continue
        n_user = n_asst = 0
        first = last = None
        try:
            with io.open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if '"type":"user"' in line or '"type": "user"' in line:
                        n_user += 1
                    elif '"type":"assistant"' in line or '"type": "assistant"' in line:
                        n_asst += 1
                    if '"timestamp":"' in line:
                        t = line.split('"timestamp":"', 1)[1][:19]
                        first = first or t
                        last = t
        except Exception:
            continue
        rows.append({"file": path.replace(HOME, "~"), "user": n_user, "assistant": n_asst,
                     "first": first, "last": last, "size": os.path.getsize(path)})
    rows.sort(key=lambda r: r["last"] or "")
    return {"channel": "claude-code", "available": True, "path": base.replace(HOME, "~"),
            "sessions": len(rows), "messages": sum(r["user"] + r["assistant"] for r in rows),
            "first": rows[0]["first"] if rows else None, "last": rows[-1]["last"] if rows else None,
            "size": sum(r["size"] for r in rows), "items": rows}


def scan_codex():
    base = os.path.join(HOME, ".codex", "sessions")
    rows = []
    if not os.path.isdir(base):
        return {"channel": "codex", "available": False, "sessions": 0}
    for path in glob.glob(os.path.join(base, "**", "*.jsonl"), recursive=True):
        sid = cwd = None
        n_user = n_asst = 0
        first = last = None
        try:
            with io.open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if '"type":"session_meta"' in line or '"type": "session_meta"' in line:
                        try:
                            o = json.loads(line)
                            p = o.get("payload") or {}
                            sid = p.get("id")
                            cwd = p.get("cwd")
                            first = p.get("timestamp") or o.get("timestamp")
                        except Exception:
                            pass
                    if '"role":"user"' in line or '"role": "user"' in line:
                        n_user += 1
                    elif '"role":"assistant"' in line or '"role": "assistant"' in line:
                        n_asst += 1
                    if '"timestamp":"' in line:
                        last = line.split('"timestamp":"', 1)[1][:19]
        except Exception:
            continue
        rows.append({"file": path.replace(HOME, "~"), "id": sid, "cwd": cwd,
                     "user": n_user, "assistant": n_asst,
                     "first": first, "last": last, "size": os.path.getsize(path)})
    rows.sort(key=lambda r: r["last"] or "")
    return {"channel": "codex", "available": True, "path": base.replace(HOME, "~"),
            "sessions": len(rows), "messages": sum(r["user"] + r["assistant"] for r in rows),
            "first": rows[0]["first"] if rows else None, "last": rows[-1]["last"] if rows else None,
            "size": sum(r["size"] for r in rows), "items": rows}


def scan_opencode():
    db = os.path.join(HOME, ".local", "share", "opencode", "opencode.db")
    if not os.path.exists(db):
        return {"channel": "opencode", "available": False, "sessions": 0}
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=3)
        cur = con.cursor()
        cols = [c[1] for c in cur.execute("PRAGMA table_info(session_v2)")]
        time_col = "time_created" if "time_created" in cols else None
        if time_col:
            q = f"SELECT id, title, directory, {time_col} FROM session_v2"
        else:
            q = "SELECT id, title, directory, NULL FROM session_v2"
        rows = []
        for sid, title, directory, t in cur.execute(q):
            rows.append({"id": sid, "title": title, "directory": directory, "time": iso(t)})
        u = cur.execute("SELECT COUNT(*) FROM session_message WHERE type='user'").fetchone()[0]
        a = cur.execute("SELECT COUNT(*) FROM session_message WHERE type='assistant'").fetchone()[0]
        old = cur.execute("SELECT COUNT(*) FROM session").fetchone()[0]
        con.close()
        rows.sort(key=lambda r: r["time"] or "")
        return {"channel": "opencode", "available": True, "path": db.replace(HOME, "~"),
                "sessions": len(rows) + old, "messages": u + a,
                "first": rows[0]["time"] if rows else None, "last": rows[-1]["time"] if rows else None,
                "note": f"session_v2={len(rows)}, legacy_session={old}; user={u}, assistant={a}",
                "items": rows}
    except Exception as e:
        return {"channel": "opencode", "available": False, "sessions": 0, "error": str(e)}


def scan_transcripts():
    base = os.path.join(HOME, ".claude", "transcripts")
    rows = []
    if not os.path.isdir(base):
        return {"channel": "transcripts", "available": False, "sessions": 0}
    for path in glob.glob(os.path.join(base, "*.jsonl")):
        first = last = None
        try:
            with io.open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if '"timestamp":"' in line:
                        t = line.split('"timestamp":"', 1)[1][:19]
                        first = first or t
                        last = t
        except Exception:
            continue
        rows.append({"file": os.path.basename(path), "first": first, "last": last,
                     "size": os.path.getsize(path)})
    rows.sort(key=lambda r: r["last"] or "")
    return {"channel": "transcripts", "available": True, "path": base.replace(HOME, "~"),
            "sessions": len(rows), "messages": None,
            "first": rows[0]["first"] if rows else None, "last": rows[-1]["last"] if rows else None,
            "size": sum(r["size"] for r in rows), "items": rows}


def human(n):
    if n is None:
        return "-"
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}TB"


def main():
    res = [scan_claude_code(), scan_codex(), scan_opencode(), scan_transcripts()]
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    lines = ["# 本地渠道扫描报告", "", f"生成时间：{datetime.now():%Y-%m-%d %H:%M}", "",
             "| 渠道 | 可用 | 会话数 | 消息数 | 最早 | 最新 | 体积 |", "|---|---|---|---|---|---|---|"]
    for r in res:
        lines.append(f"| {r['channel']} | {'✅' if r.get('available') else '❌'} | {r.get('sessions')} | "
                     f"{r.get('messages') or '-'} | {r.get('first') or '-'} | {r.get('last') or '-'} | "
                     f"{human(r.get('size')) if r.get('size') is not None else '-'} |")
    lines.append("")
    for r in res:
        lines.append(f"## {r['channel']}")
        lines.append("")
        lines.append(f"- 路径：`{r.get('path','-')}`")
        if r.get("note"):
            lines.append(f"- 说明：{r['note']}")
        if r.get("error"):
            lines.append(f"- 错误：{r['error']}")
        lines.append("")
    io.open(OUT_MD, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[:12]))
    print(f"\n报告：{OUT_MD}")


if __name__ == "__main__":
    main()
