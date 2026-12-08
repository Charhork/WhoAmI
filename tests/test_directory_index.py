import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "system/tools"))
import directory_index


class DirectoryIndexTests(unittest.TestCase):
    def test_reflects_add_rename_delete_without_writing_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            index = root / "INDEX.md"
            index.write_text("用户自己维护的待办\n", encoding="utf-8")
            file = root / "data/60-wiki" / "one.md"
            file.parent.mkdir(parents=True)
            file.write_text("first", encoding="utf-8")
            files = lambda: {e["path"] for e in directory_index.inventory(root)[0] if e["kind"] == "file"}
            self.assertEqual(files(), {"INDEX.md", "data/60-wiki/one.md"})
            empty = root / "data/30-life/work"
            empty.mkdir(parents=True)
            self.assertIn("data/30-life/work", {e["path"] for e in directory_index.inventory(root)[0] if e["kind"] == "directory"})
            renamed = file.with_name("two.md")
            file.rename(renamed)
            self.assertEqual(files(), {"INDEX.md", "data/60-wiki/two.md"})
            renamed.unlink()
            self.assertEqual(files(), {"INDEX.md"})
            self.assertEqual(index.read_text(encoding="utf-8"), "用户自己维护的待办\n")

    def test_sensitive_and_demo_paths_are_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("data/20-health/p.md", "data/30-life/identity/p.md", "data/00-inbox/demo/x.md", "data/60-wiki/self/DEMO-profile.md", "data/60-wiki/self/current.md"):
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("示例", encoding="utf-8")
            visible = [e["path"] for e in directory_index.inventory(root)[0] if e["kind"] == "file"]
            self.assertEqual(visible, ["data/60-wiki/self/current.md"])
            all_visible = [e["path"] for e in directory_index.inventory(root)[0]]
            self.assertNotIn("data/20-health", all_visible)
            self.assertNotIn("data/30-life/identity", all_visible)
            self.assertNotIn("data/00-inbox/demo", all_visible)
            all_files = [e for e in directory_index.inventory(root, include_sensitive=True, include_demo=True)[0] if e["kind"] == "file"]
            self.assertEqual(len(all_files), 5)


if __name__ == "__main__":
    unittest.main()
