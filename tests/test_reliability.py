import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "system" / "tools"
sys.path.insert(0, str(TOOLS / "chatexport"))
from core import archive, ingest, writer, watch
from core.state import StateStore, StateError
from core.schema import Message, SessionRef
from adapters.local.codex import CodexAdapter
from adapters.local.claude_code import ClaudeCodeAdapter
from adapters.local import codex
import cdp_attach


def load_file(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ImportTests(unittest.TestCase):
    def test_unfinished_lines_remain_available(self):
        examples = [
            (CodexAdapter(), {"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "second"}]}}),
            (ClaudeCodeAdapter(), {"type": "user", "message": {"content": "second"}}),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "session.jsonl"
            for adapter, obj in examples:
                encoded = json.dumps(obj).encode() + b"\n"
                path.write_bytes(encoded + encoded[:len(encoded)//2])
                ref = SessionRef(id="a", meta={"path": str(path)})
                first = adapter.fetch(ref)
                self.assertEqual([m.text for m in first.messages], ["second"])
                self.assertEqual(first.next_cursor["value"], len(encoded))
                with path.open("ab") as out:
                    out.write(encoded[len(encoded)//2:])
                second = adapter.fetch(ref, first.next_cursor)
                self.assertEqual([m.text for m in second.messages], ["second"])
                path.write_bytes(b"{invalid}\n")
                with self.assertRaises(ValueError):
                    adapter.fetch(ref)

    def test_writer_does_not_overwrite_and_repeats_are_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            one = [Message(None, "user", "first")]
            two = [Message(None, "user", "second")]
            first = writer.write("codex", "id", "title", one, incremental=True, base=tmp)
            second = writer.write("codex", "id", "title", two, incremental=True, base=tmp)
            self.assertNotEqual(first, second)
            self.assertIn("first", Path(first).read_text(encoding="utf-8"))
            self.assertIn("second", Path(second).read_text(encoding="utf-8"))
            self.assertEqual(first, writer.write("codex", "id", "title", one, incremental=True, base=tmp))

    def test_incremental_ingest_recovers_a_partially_written_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sessions = root / "sessions"
            sessions.mkdir()
            source = sessions / "conversation.jsonl"
            def record(text):
                return (json.dumps({"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": text}]}}) + "\n").encode()
            first, second = record("first"), record("second")
            source.write_bytes(first + second[:10])
            store = StateStore(str(root / "state.json"))
            with mock.patch.object(codex, "BASE", str(sessions)), mock.patch.object(writer, "BASE", str(root / "output")):
                ingest.run(CodexAdapter(), store)
                with source.open("ab") as out:
                    out.write(second[10:])
                ingest.run(CodexAdapter(), store)
            files = list((root / "output" / "codex").glob("*.md"))
            self.assertEqual(len(files), 2)
            self.assertEqual(sum("first" in p.read_text(encoding="utf-8") for p in files), 1)
            self.assertEqual(sum("second" in p.read_text(encoding="utf-8") for p in files), 1)

    def test_corrupt_state_is_preserved_and_atomic_failure_preserves_previous(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            path.write_text("{broken", encoding="utf-8")
            with self.assertRaises(StateError):
                StateStore(str(path))
            self.assertEqual(path.read_text(encoding="utf-8"), "{broken")
            path.write_text('{"old": 1}', encoding="utf-8")
            store = StateStore(str(path))
            store.data["new"] = 2
            with mock.patch("core.state.os.replace", side_effect=OSError("failure")):
                with self.assertRaises(OSError):
                    store.save()
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"old": 1})
            self.assertEqual(list(Path(tmp).glob(".state-*.tmp")), [])

    def test_archive_preserves_source_and_distinct_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.json"
            source.write_text("original", encoding="utf-8")
            one = Path(archive.archive(str(source), "chatgpt", tmp))
            self.assertEqual(source.read_text(encoding="utf-8"), "original")
            self.assertEqual(one.read_text(encoding="utf-8"), "original")
            self.assertEqual(one, Path(archive.archive(str(source), "chatgpt", tmp)))
            source.write_text("new", encoding="utf-8")
            two = Path(archive.archive(str(source), "chatgpt", tmp))
            self.assertNotEqual(one, two)
            self.assertEqual(two.read_text(encoding="utf-8"), "new")
            with self.assertRaises(ValueError):
                archive.archive(str(source), "../unsafe", tmp)

    def test_watch_keeps_original_and_skips_unchanged_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            downloads = root / "downloads"
            downloads.mkdir()
            source = downloads / "chatgpt.json"
            source.write_text(json.dumps([{"id": "a", "title": "test", "mapping": {
                "n": {"message": {"author": {"role": "user"}, "content": {"parts": ["hello"]}}}
            }}]), encoding="utf-8")
            initial = source.read_bytes()
            with mock.patch.object(watch, "__file__", str(root / "watch.py")), \
                 mock.patch.dict(os.environ, {"CHATEXPORT_STATE": str(root / "state.json")}):
                watch.run(str(downloads), tmp, once=True)
                watch.run(str(downloads), tmp, once=True)
            self.assertEqual(source.read_bytes(), initial)
            copies = list((root / "data/00-inbox/chats/official/_processed").glob("*"))
            self.assertEqual(len(copies), 1)
            self.assertEqual(copies[0].read_bytes(), initial)
            self.assertEqual(len(list((root / "data/00-inbox/chats/official/chatgpt").glob("*.md"))), 1)


class DemoTests(unittest.TestCase):
    def test_demo_does_not_touch_other_or_modified_files(self):
        demo = load_file("whoami_demo", TOOLS / "demo.py")
        with tempfile.TemporaryDirectory() as tmp:
            samples, inbox = Path(tmp) / "samples", Path(tmp) / "demo"
            samples.mkdir()
            for name in demo.FILES:
                (samples / name).write_bytes(name.encode())
            with mock.patch.object(demo, "SAMPLES", str(samples)), mock.patch.object(demo, "INBOX", str(inbox)):
                with mock.patch.object(sys, "argv", ["demo.py"]):
                    self.assertEqual(demo.main(), 0)
                    self.assertEqual(demo.main(), 0)
                extra = inbox / "demo-my-personal-file"
                extra.write_text("keep", encoding="utf-8")
                modified = inbox / ("demo-" + demo.FILES[0])
                modified.write_text("personal", encoding="utf-8")
                with mock.patch.object(sys, "argv", ["demo.py", "--clean"]):
                    self.assertEqual(demo.main(), 1)
                    self.assertEqual(modified.read_text(encoding="utf-8"), "personal")
                    self.assertTrue((inbox / ("demo-" + demo.FILES[1])).exists())
                    modified.write_bytes((samples / demo.FILES[0]).read_bytes())
                    self.assertEqual(demo.main(), 0)
                self.assertEqual(extra.read_text(encoding="utf-8"), "keep")


class SetupAndPrivacyTests(unittest.TestCase):
    def test_macos_browser_discovery_uses_application_support(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Google" / "Chrome"
            root.mkdir(parents=True)
            (root / "DevToolsActivePort").write_text("9222\n/devtools/browser/test\n", encoding="utf-8")
            with mock.patch.object(cdp_attach.sys, "platform", "darwin"), \
                 mock.patch.object(cdp_attach, "_roots", return_value=[tmp]):
                self.assertEqual(Path(cdp_attach.user_data_roots()["chrome"]), root)
                self.assertIn(("chrome", "ws://127.0.0.1:9222/devtools/browser/test"), cdp_attach.find_devtools_ws())

    def test_setup_detects_macos_browsers(self):
        setup = load_file("whoami_setup_mac", TOOLS / "setup.py")
        chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        with mock.patch.object(setup.sys, "platform", "darwin"), \
             mock.patch.object(setup.os.path, "isfile", side_effect=lambda path: path == chrome), \
             mock.patch.object(setup.shutil, "which", return_value=None):
            self.assertEqual(setup.check_browsers(), ["Chrome"])

    def test_setup_creates_health_and_archive_directories(self):
        setup = load_file("whoami_setup", TOOLS / "setup.py")
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(setup, "ROOT", tmp):
            setup.ensure_structure()
            for name in ("data/20-health/checkups", "data/20-health/visits", "data/90-archive/imported-chats", "data/00-inbox/demo"):
                self.assertTrue((Path(tmp) / name).is_dir())

    def test_staged_guard_catches_tracked_personal_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.pop("WHOAMI_ALLOW_PERSONAL_STAGED", None)
            env["PYTHONUTF8"] = "1"
            subprocess.run(["git", "init", "-q", tmp], env=env, check=True)
            data = Path(tmp) / "data/20-health" / "profile.md"
            data.parent.mkdir(parents=True)
            data.write_text("private", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=tmp, env=env, check=True)
            result = subprocess.run([sys.executable, str(TOOLS / "check_staged_privacy.py")], cwd=tmp, env=env, capture_output=True)
            self.assertEqual(result.returncode, 1)
            env["WHOAMI_ALLOW_PERSONAL_STAGED"] = "1"
            result = subprocess.run([sys.executable, str(TOOLS / "check_staged_privacy.py")], cwd=tmp, env=env, capture_output=True)
            self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
