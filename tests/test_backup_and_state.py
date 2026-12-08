import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "system/tools"
sys.path.insert(0, str(TOOLS / "chatexport"))
from core.state import StateStore, StateError
from core import ingest, writer
from core.schema import SessionRef
from adapters.local import opencode

spec = importlib.util.spec_from_file_location("backup", TOOLS / "backup.py")
backup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)


class StateTests(unittest.TestCase):
    def test_stale_state_merges_different_sessions_and_rejects_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "state.json")
            first, second = StateStore(path), StateStore(path)
            first.set("codex", "one", {"cursor": 1})
            second.set("codex", "two", {"cursor": 2})
            self.assertEqual(set(StateStore(path).data["codex"]), {"one", "two"})
            a, b = StateStore(path), StateStore(path)
            a.set("codex", "one", {"cursor": 3})
            with self.assertRaises(StateError):
                b.set("codex", "one", {"cursor": 4})
            self.assertEqual(StateStore(path).get("codex", "one"), {"cursor": 3})

    def test_real_parallel_processes_retain_both_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "state.json")
            script = ("import sys,time;sys.path.insert(0,sys.argv[1]);"
                      "from core.state import StateStore;"
                      "s=StateStore(sys.argv[2]);time.sleep(.3);s.set('codex',sys.argv[3],{'n':1})")
            args = [sys.executable, "-c", script, str(TOOLS / "chatexport"), path]
            a = subprocess.Popen(args + ["a"])
            b = subprocess.Popen(args + ["b"])
            self.assertEqual(a.wait(), 0)
            self.assertEqual(b.wait(), 0)
            self.assertEqual(set(StateStore(path).data["codex"]), {"a", "b"})

    def test_opencode_malformed_message_does_not_advance(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "opencode.db")
            with sqlite3.connect(db) as con:
                con.execute("CREATE TABLE session_v2 (id TEXT, title TEXT, directory TEXT, time_updated INTEGER)")
                con.execute("CREATE TABLE session_message (id TEXT, type TEXT, time_created INTEGER, data TEXT, session_id TEXT, seq INTEGER)")
                con.execute("INSERT INTO session_v2 VALUES ('s','title','/',1)")
                con.execute("INSERT INTO session_message VALUES ('a','user',1,?, 's', 1)", (json.dumps({"text":"one"}),))
                con.execute("INSERT INTO session_message VALUES ('b','user',2,'{bad', 's', 2)")
            con.close()
            store = StateStore(str(Path(tmp) / "state.json"))
            reports = []
            with mock.patch.object(opencode, "DB", db), mock.patch.object(writer, "BASE", str(Path(tmp) / "out")):
                stats = ingest.run(opencode.OpencodeAdapter(), store, report=lambda r, msg: reports.append(msg))
            self.assertEqual(stats["failed"], 1)
            self.assertIsNone(store.get("opencode", "s"))
            self.assertIn("无法解析", reports[0])
            self.assertFalse((Path(tmp) / "out").exists())

    def test_preview_does_not_write_state_or_messages(self):
        from adapters.local.codex import CodexAdapter
        from adapters.local import codex
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sessions = root / "sessions"
            sessions.mkdir()
            obj = {"type":"response_item", "payload":{"type":"message","role":"user","content":[{"type":"input_text","text":"hello"}]}}
            (sessions / "a.jsonl").write_text(json.dumps(obj) + "\n", encoding="utf-8")
            store = StateStore(str(root / "state.json"))
            with mock.patch.object(codex, "BASE", str(sessions)), mock.patch.object(writer, "BASE", str(root / "output")):
                stats = ingest.run(CodexAdapter(), store, dry_run=True)
            self.assertEqual(stats["full"], 1)
            self.assertFalse((root / "state.json").exists())
            self.assertFalse((root / "output").exists())


class BackupTests(unittest.TestCase):
    def test_roundtrip_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "wiki"
            (root / "data/20-health").mkdir(parents=True)
            (root / "data/20-health/profile.md").write_text("private", encoding="utf-8")
            (root / "INDEX.md").write_text("index", encoding="utf-8")
            path = Path(tmp) / "backup.zip"
            with self.assertRaises(ValueError):
                backup.create(root, root / "private.zip")
            self.assertEqual(backup.create(root, path), 2)
            self.assertEqual(len(backup.verify(path)), 2)
            with self.assertRaises(FileExistsError):
                backup.create(root, path)
            dest = Path(tmp) / "restored"
            self.assertEqual(backup.restore(path, dest), 2)
            self.assertEqual((dest / "data/20-health/profile.md").read_text(encoding="utf-8"), "private")
            with self.assertRaises(FileExistsError):
                backup.restore(path, dest)

    def test_official_import_preview_exits_without_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state.json"
            env = os.environ.copy()
            env["CHATEXPORT_STATE"] = str(state)
            env["PYTHONUTF8"] = "1"
            cli = TOOLS / "chatexport/chatexport.py"
            sample = ROOT / "samples/chatgpt-sample.zip"
            result = subprocess.run([sys.executable, str(cli), "import", "chatgpt", str(sample), "--dry-run"],
                                    env=env, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("未写入", result.stdout)
            self.assertFalse(state.exists())

    def test_rejects_tampered_and_unsafe_archives_before_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.zip"
            for name, contents in [("data/20-health/a.md", "modified"), ("../outside", "x")]:
                with zipfile.ZipFile(path, "w") as z:
                    z.writestr(name, contents)
                    z.writestr(backup.MANIFEST, json.dumps({"version":1,"files":{name:"invalid"}}))
                dest = Path(tmp) / "restored"
                with self.assertRaises(ValueError):
                    backup.restore(path, dest)
                self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main()
