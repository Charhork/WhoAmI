import importlib.util
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "system/tools"
sys.path.insert(0, str(TOOLS))
import retrieve


class LayeredRetrievalTests(unittest.TestCase):
    def make_file(self, root, rel, text):
        path = Path(root) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_quick_returns_current_file_without_scanning_chat(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_file(tmp, "data/60-wiki/self/current.md", "当前项目：星图\n")
            self.make_file(tmp, "data/00-inbox/chats/local/chat.md", "星图的历史\n")
            result = retrieve.retrieve(tmp, "我在做什么项目？", ["星图"])
            self.assertEqual(result["level"], "quick")
            self.assertEqual([x["path"] for x in result["results"]], ["data/60-wiki/self/current.md"])
            self.assertTrue(result["evidence_review_required"])
            self.assertTrue(result["scope_is_partial"])

    def test_auto_widens_when_no_match_and_deepens_for_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_file(tmp, "data/00-inbox/chats/local/chat.md", "原话：离职时考虑了通勤\n")
            self.make_file(tmp, "data/90-archive/imported-chats/old.md", "离职前做过比较\n")
            result = retrieve.retrieve(tmp, "我有什么打算？", ["离职"])
            self.assertEqual(result["level"], "detail")
            self.assertEqual([x["level"] for x in result["attempted"]], ["quick", "detail"])
            result = retrieve.retrieve(tmp, "找到原话并按时间整理", ["离职"])
            self.assertEqual(result["level"], "deep")
            self.assertEqual(len(result["results"]), 2)
            self.assertEqual([x["level"] for x in result["attempted"]], ["deep"])
            missing = retrieve.retrieve(tmp, "我在做什么？", ["不存在"])
            self.assertEqual(missing["level"], "deep")
            self.assertEqual(missing["results"], [])

    def test_alternates_privacy_and_demo_filters(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_file(tmp, "data/60-wiki/self/current.md", "曾考虑离职\n")
            self.make_file(tmp, "data/20-health/private.md", "曾考虑离职\n")
            self.make_file(tmp, "data/30-life/identity/private.md", "曾考虑离职\n")
            self.make_file(tmp, "data/00-inbox/demo/sample.md", "曾考虑离职\n")
            result = retrieve.retrieve(tmp, "我的情况？", ["跳槽"], alternate=["离职"])
            self.assertEqual(result["level"], "quick")
            self.assertEqual(len(result["results"]), 1)
            result = retrieve.retrieve(tmp, "按时间核对", ["跳槽"], alternate=["离职"],
                                       include_sensitive=True, include_demo=True)
            self.assertEqual(len(result["results"]), 4)

    def test_filters_and_explicit_level(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_file(tmp, "data/00-inbox/chats/codex/chat.md", "- 渠道: codex\n### 用户 (2026-01-01)\n关键词\n")
            found = retrieve.retrieve(tmp, "问题", ["关键词"], source="codex", since="2025-01-01", until="2026-12-31")
            self.assertEqual(found["level"], "deep")
            self.assertEqual(found["results"][0]["line"], 3)
            restricted = retrieve.retrieve(tmp, "原话", ["关键词"], level="quick")
            self.assertEqual(restricted["level"], "quick")
            self.assertFalse(restricted["results"])

    def test_command_runs_from_private_folder_without_external_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tool_dir = root / "system/tools"
            tool_dir.mkdir(parents=True)
            for name in ("search.py", "retrieve.py"):
                shutil.copy2(TOOLS / name, tool_dir / name)
            self.make_file(root, "data/60-wiki/self/current.md", "正在阅读星图 🚀\n")
            result = subprocess.run([sys.executable, str(tool_dir / "retrieve.py"), "星图", "--question", "我在做什么？"],
                                    capture_output=True, text=True, encoding="utf-8", env=os.environ.copy())
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["level"], "quick")
            self.assertEqual(data["results"][0]["text"], "正在阅读星图 🚀")


if __name__ == "__main__":
    unittest.main()
