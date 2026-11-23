import json
import sys
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from source_mentions import update_source_mentions


class SourceMentionsTests(unittest.TestCase):
    def test_idempotent_patch_preserves_unrelated_copy_and_backs_up(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            article_id = "tiktok-per-te-come-funziona"
            file = folder / (article_id + ".json")
            old = {
                "id": article_id,
                "body": "Inizio. TikTok spiega che le raccomandazioni sono diverse. Finale.",
                "review": {"editor_approved": False},
                "sources": [{"url": "https://support.tiktok.com"}]
            }
            file.write_text(json.dumps(old), encoding="utf-8")
            self.assertEqual(update_source_mentions(folder, apply=False)[article_id], "preview")
            self.assertEqual(json.loads(file.read_text())["body"], old["body"])
            self.assertEqual(update_source_mentions(folder, apply=True)[article_id], "updated")
            after = json.loads(file.read_text())
            self.assertIn("[[source:0|TikTok spiega]]", after["body"])
            self.assertTrue(after["body"].endswith("Finale."))
            self.assertEqual(after["review"], old["review"])
            backups = list(folder.glob("*.backup-sources-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(json.loads(backups[0].read_text()), old)
            self.assertEqual(update_source_mentions(folder, apply=True)[article_id], "already-updated")
            self.assertEqual(len(list(folder.glob("*.backup-sources-*"))), 1)

    def test_manual_edit_skipped_without_write(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            article_id = "sanremo-giovani-2026-finalisti"
            file = folder / (article_id + ".json")
            original = {"id": article_id, "body": "Testo riscritto a mano."}
            file.write_text(json.dumps(original), encoding="utf-8")
            self.assertEqual(update_source_mentions(folder, apply=True)[article_id], "manual-change")
            self.assertEqual(json.loads(file.read_text()), original)
            self.assertEqual(len(list(folder.glob("*.backup*"))), 0)


if __name__ == "__main__":
    unittest.main()
