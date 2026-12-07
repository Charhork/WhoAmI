"""监听下载目录，自动导入 ChatGPT/Claude 官方导出。"""
import os, sys, json, time, shutil, zipfile, glob
from datetime import datetime

from core import writer
from core.state import StateStore, now
from adapters.official import chatgpt, claude


def detect(path):
    name = os.path.basename(path).lower()
    if "chatgpt" in name:
        return "chatgpt"
    if "claude" in name or "anthropic" in name:
        return "claude"
    try:
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as z:
                n = next((x for x in z.namelist() if x.endswith("conversations.json")), None)
                if not n:
                    return None
                data = json.loads(z.read(n).decode("utf-8"))
        else:
            data = json.load(open(path, encoding="utf-8"))
        if not isinstance(data, list) or not data:
            return None
        first = data[0]
        if "mapping" in first:
            return "chatgpt"
        if "chat_messages" in first:
            return "claude"
    except Exception:
        return None
    return None


def import_file(path, platform, work):
    mod = chatgpt if platform == "chatgpt" else claude
    sessions = mod.load(path)
    store = StateStore()
    base = os.path.join(work, "00-inbox", "chats", "official")
    count = 0
    for ref, msgs in sessions:
        if not msgs:
            continue
        fn = writer.write(platform, ref.id, ref.title, msgs,
                          meta={"来源": os.path.basename(path)}, base=base)
        store.set(platform, ref.id, {
            "file": fn, "msgs": len(msgs), "title": ref.title,
            "last_ts": ref.updated_at, "imported_at": now(), "cursor": None,
        })
        count += 1
    return count


def run(watch_dir, work, once=False, interval=5):
    os.makedirs(watch_dir, exist_ok=True)
    processed = os.path.join(work, "00-inbox", "chats", "official", "_processed")
    os.makedirs(processed, exist_ok=True)
    seen_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "watch-state.json")
    seen = {}
    if os.path.exists(seen_path):
        try:
            seen = json.load(open(seen_path, encoding="utf-8"))
        except Exception:
            seen = {}
    print(f"监听：{watch_dir}（Ctrl+C 退出）")
    while True:
        files = []
        for ext in ("*.zip", "*.json"):
            files += glob.glob(os.path.join(watch_dir, ext))
        for path in files:
            sig = f"{os.path.getmtime(path)}:{os.path.getsize(path)}"
            if seen.get(path) == sig:
                continue
            platform = detect(path)
            if not platform:
                continue
            try:
                n = import_file(path, platform, work)
                seen[path] = sig
                json.dump(seen, open(seen_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                dst = os.path.join(processed, f"{datetime.now():%Y%m%d-%H%M%S}-{os.path.basename(path)}")
                shutil.move(path, dst)
                print(f"[{datetime.now():%H:%M:%S}] {platform}: 导入 {n} 个会话 -> {os.path.basename(dst)}")
            except Exception as e:
                print(f"[{datetime.now():%H:%M:%S}] 失败 {os.path.basename(path)}: {e}")
        if once:
            break
        time.sleep(interval)
