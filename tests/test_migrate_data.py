import sys
import tempfile
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'system/tools'))
import backup
import migrate_data


class MigrationTests(unittest.TestCase):
    def test_preview_copy_and_conflict_keep_originals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / '10-journal/notes/old.md'
            source.parent.mkdir(parents=True)
            source.write_text('original', encoding='utf-8')
            copies, conflicts = migrate_data.migrate(root)
            self.assertEqual((len(copies), len(conflicts)), (1, 0))
            target = root / 'data/10-journal/notes/old.md'
            self.assertFalse(target.exists())
            migrate_data.migrate(root, apply=True)
            self.assertEqual(target.read_text(encoding='utf-8'), 'original')
            target.write_text('different', encoding='utf-8')
            copies, conflicts = migrate_data.migrate(root, apply=True)
            self.assertEqual((len(copies), len(conflicts)), (0, 1))
            self.assertEqual(source.read_text(encoding='utf-8'), 'original')
            self.assertEqual(target.read_text(encoding='utf-8'), 'different')

    def test_legacy_archive_is_included_in_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'project'
            source = root / '20-health/profile.md'
            source.parent.mkdir(parents=True)
            source.write_text('original', encoding='utf-8')
            archive = Path(tmp) / 'backup.zip'
            backup.create(root, archive)
            self.assertIn('20-health/profile.md', backup.verify(archive))

    def test_legacy_settings_and_backup_remain_available(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'project'
            source = root / '99-meta/chat-secret.json'
            source.parent.mkdir(parents=True)
            source.write_text('secret', encoding='utf-8')
            state = root / '99-meta/tools/chatexport/state.json'
            state.parent.mkdir(parents=True)
            state.write_text('state', encoding='utf-8')
            web_state = root / '99-meta/tools/doubao/state.json'
            web_state.parent.mkdir(parents=True)
            web_state.write_text('web-state', encoding='utf-8')
            archive = Path(tmp) / 'backup.zip'
            backup.create(root, archive)
            self.assertIn('99-meta/tools/chatexport/state.json', backup.verify(archive))
            migrate_data.migrate(root, apply=True)
            self.assertEqual((root / 'system/chat-secret.json').read_text(encoding='utf-8'), 'secret')
            self.assertEqual((root / 'system/tools/chatexport/state.json').read_text(encoding='utf-8'), 'state')
            self.assertEqual((root / 'system/tools/doubao/state.json').read_text(encoding='utf-8'), 'web-state')
            self.assertTrue(source.exists())


if __name__ == '__main__':
    unittest.main()
