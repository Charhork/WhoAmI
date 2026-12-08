import importlib.util
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "system/tools"
sys.path.insert(0, str(TOOLS / "chatexport"))
from adapters.local import claude_code, codex, opencode
from adapters.official import chatgpt, claude
from core.schema import Message, SessionRef
from core.state import StateError
from core import writer
import websync

spec = importlib.util.spec_from_file_location("whoami_search", TOOLS / "search.py")
search = importlib.util.module_from_spec(spec)
spec.loader.exec_module(search)


class SearchTests(unittest.TestCase):
    def test_source_date_line_and_privacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            normal = root / "data/00-inbox/chats/codex/record.md"
            health = root / "data/20-health/note.md"
            identity = root / "data/30-life/identity/note.md"
            for path in (normal, health, identity):
                path.parent.mkdir(parents=True, exist_ok=True)
            msg = Message("m1", "user", "这个例子包含关键词", meta={"locator": {"kind": "byte_offset", "value": 10}})
            normal.write_text("- 渠道: codex\n### 用户 (2026-01-01)\n" + writer.message_metadata(msg) + "\n这个例子包含关键词\n", encoding="utf-8")
            health.write_text("关键词\n", encoding="utf-8")
            identity.write_text("关键词\n", encoding="utf-8")
            result, errors, capped = search.search(root, ["关键词"], source="codex", date="2026-01-01")
            self.assertEqual(errors, [])
            self.assertFalse(capped)
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0]["line"], 4)
            self.assertEqual(result[0]["message"]["source_message_id"], "m1")
            all_default, _, _ = search.search(root, ["关键词"])
            self.assertEqual(len(all_default), 1)
            all_sensitive, _, _ = search.search(root, ["关键词"], include_sensitive=True)
            self.assertEqual(len(all_sensitive), 3)
            self.assertEqual(search.search(root, ["关键词"], date="2025-01-01")[0], [])
            self.assertEqual(len(search.search(root, ["关键词"], since="2026-01-01", until="2026-02-01")[0]), 1)
            self.assertEqual(search.search(root, ["关键词"], since="2026-02-01")[0], [])

    def test_demo_excluded_without_explicit_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("data/00-inbox/demo/example.md", "data/60-wiki/self/DEMO-profile.md", "data/60-wiki/self/current.md"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("关键词\n", encoding="utf-8")
            self.assertEqual(len(search.search(root, ["关键词"])[0]), 1)
            self.assertEqual(len(search.search(root, ["关键词"], include_demo=True)[0]), 3)

    def test_old_files_and_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data/60-wiki" / "old.md"
            path.parent.mkdir(parents=True)
            path.write_text("# 标题\n关键词一\n关键词二\n", encoding="utf-8")
            found, errors, capped = search.search(tmp, ["关键词"], limit=1)
            self.assertTrue(capped)
            self.assertEqual(found[0]["line"], 2)
            self.assertIsNone(found[0]["message"])
            self.assertEqual(errors, [])


class SourceTests(unittest.TestCase):
    def test_opencode_message_id_survives_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.db"
            con = sqlite3.connect(path)
            con.execute("CREATE TABLE session_v2 (id TEXT, title TEXT, directory TEXT, time_updated INTEGER)")
            con.execute("CREATE TABLE session_message (id TEXT, type TEXT, time_created INTEGER, data TEXT, session_id TEXT, seq INTEGER)")
            con.execute("INSERT INTO session_v2 VALUES ('s','title','/',1)")
            con.execute("INSERT INTO session_message VALUES ('m1','user',123,?, 's', 1)", (json.dumps({"text":"hello"}),))
            con.commit()
            con.close()
            with mock.patch.object(opencode, "DB", str(path)):
                adapter = opencode.OpencodeAdapter()
                ref = adapter.discover()[0]
                message = adapter.fetch(ref).messages[0]
                output = writer.write("opencode", ref.id, ref.title, [message], base=tmp)
            data = Path(output).read_text(encoding="utf-8")
            self.assertIn('"source_message_id":"m1"', data)
            self.assertIn('"kind":"message_id"', data)

    def test_local_jsonl_has_stable_file_offsets_and_ids(self):
        examples = [
            (codex.CodexAdapter(), {"timestamp":"2026-01-01T10:00:00Z", "type":"response_item", "payload":{"type":"message","role":"user","content":[{"type":"input_text","text":"hello"}]}}),
            (claude_code.ClaudeCodeAdapter(), {"uuid":"msg-claude", "timestamp":"2026-01-01T10:00:00Z", "type":"user", "message":{"content":"hello"}}),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.jsonl"
            for adapter, obj in examples:
                path.write_text(json.dumps(obj) + "\n", encoding="utf-8")
                ref = SessionRef(id="s", meta={"path":str(path)})
                message = adapter.fetch(ref).messages[0]
                self.assertEqual(message.meta["locator"], {"kind":"byte_offset", "value":0})
                self.assertEqual(message.ts, "2026-01-01T10:00:00Z")
                if adapter.id == "claude-code":
                    self.assertEqual(message.id, "msg-claude")

    def test_official_export_branch_and_attachment_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.json"
            obj = [{"id":"s", "current_node":"n2", "mapping": {
                "n1":{"parent":None,"message":{"id":"m1","author":{"role":"user"},"content":{"parts":["文字", {"type":"image"}]},"create_time":0}},
                "n2":{"parent":"n1","message":{"id":"m2","author":{"role":"assistant"},"content":{"parts":[{"type":"image"}]}}},
                "unused":{"parent":"n1","message":{"id":"other","author":{"role":"user"},"content":{"parts":["other"]}}}
            }}]
            path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
            messages = chatgpt.load(str(path))[0][1]
            self.assertEqual([m.id for m in messages], ["m1", "m2"])
            self.assertEqual(messages[0].ts, "1970-01-01T00:00:00+00:00")
            self.assertEqual(messages[0].meta["locator"]["value"], "n1")
            self.assertEqual(messages[0].meta["omitted_nontext_parts"], 1)
            self.assertIn("未提取", messages[1].text)
            obj = [{"uuid":"s", "chat_messages":[{"uuid":"m", "sender":"human", "text":"hi", "created_at":"2026-01-01T09:00:00+08:00"}]}]
            path.write_text(json.dumps(obj), encoding="utf-8")
            message = claude.load(str(path))[0][1][0]
            self.assertEqual(message.id, "m")
            self.assertEqual(message.meta["locator"]["value"], 0)
            self.assertEqual(message.ts, "2026-01-01T09:00:00+08:00")
            obj[0]["chat_messages"][0]["sender"] = "unknown"
            path.write_text(json.dumps(obj), encoding="utf-8")
            with self.assertRaises(ValueError):
                claude.load(str(path))

    def test_websync_metadata_state_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ad = SimpleNamespace(ID="doubao", NAME="豆包", FILE_PREFIX="doubao", STATE_FILE="state.json", OUT_DIR="out")
            args = SimpleNamespace(no_wait=True, wait=1, login=False, only=None, limit=None, full=True, dry_run=False, profile=None)
            backend = SimpleNamespace(mode="test", browser_name=None, used_profile=None)
            with mock.patch.object(websync, "ROOT", str(root)), mock.patch.object(websync, "make_backend", return_value=backend), \
                 mock.patch.object(websync, "log"), mock.patch.object(websync, "save_config"):
                sync = websync.Sync(ad, args)
                sync.goto = lambda: None
                sync.ensure_login = lambda: None
                sync.list_conversations = lambda: [{"id":"s", "title":"标题"}]
                sync.fetch_all = lambda cid: ([{"role":"user", "text":"第一条", "index":1, "ts":1700000000}], 1)
                self.assertEqual(sync.run(), 0)
                sync.fetch_all = lambda cid: ([{"role":"user", "text":"第二条", "index":2, "ts":1700000001}], 1)
                self.assertEqual(sync.run(), 0)
                files = list((root / "out").glob("*.md"))
                self.assertEqual(len(files), 2)
                self.assertTrue(any('"kind":"platform_index"' in p.read_text(encoding="utf-8") for p in files))
                self.assertEqual(json.loads((root / "state.json").read_text(encoding="utf-8"))["conversations"]["s"]["last_index"], 2)
                (root / "state.json").write_text("{bad", encoding="utf-8")
                with self.assertRaises(StateError):
                    sync.load_state()
                self.assertEqual((root / "state.json").read_text(encoding="utf-8"), "{bad")

    def test_websync_preserves_reference_across_state_saves(self):
        with tempfile.TemporaryDirectory() as tmp:
            ad = SimpleNamespace(STATE_FILE="state.json", OUT_DIR="out")
            args = SimpleNamespace(no_wait=True, wait=1)
            with mock.patch.object(websync, "ROOT", tmp):
                sync = websync.Sync(ad, args)
                state = sync.load_state()
                conversations = state["conversations"]
                conversations["one"] = {"last_index": 1}
                sync.save_state(state)
                conversations["two"] = {"last_index": 2}
                sync.save_state(state)
                data = json.loads((Path(tmp) / "state.json").read_text(encoding="utf-8"))
                self.assertEqual(set(data["conversations"]), {"one", "two"})


if __name__ == "__main__":
    unittest.main()
