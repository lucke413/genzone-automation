import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import genzone_publish_pilot as pilot

DOC = {"slug": "metaphor-refantazio-manga-jpop-volume-1",
       "title": "Metaphor ReFantazio diventa manga: il volume 1 J-POP",
       "category_slug": "manga-libri", "cover_kind": "original_illustration",
       "photo_query": "Metaphor ReFantazio manga"}

class GraphicConflictRetry(unittest.TestCase):
    def test_409_conflict_is_identity_rejection(self):
        exc = RuntimeError("GENZONE Bridge HTTP 409, WordPress code=gzbr_graphic_conflict")
        self.assertTrue(pilot.is_graphic_invalid(exc))
        self.assertFalse(pilot.is_graphic_invalid(RuntimeError("HTTP 500 boom")))

    def test_retry_fresh_identity_after_conflict(self):
        calls = []
        def bridge(endpoint, payload, key):
            calls.append((payload["slug"], payload["media_kind"]))
            if not payload["slug"].endswith("-v2"):
                raise RuntimeError("GENZONE Bridge HTTP 409, WordPress code=gzbr_graphic_conflict")
            return {"media_id": 999, "sha256": payload["sha256"]}
        media_id, payload = pilot.upload_graphic(DOC, "k", bridge=bridge)
        self.assertEqual(media_id, 999)
        self.assertEqual(payload["slug"], DOC["slug"] + "-v2")
        self.assertGreaterEqual(len(calls), 2)

    def test_other_errors_still_abort(self):
        def bridge(endpoint, payload, key):
            raise RuntimeError("GENZONE Bridge HTTP 500, WordPress code=gzbr_upload")
        with self.assertRaises(RuntimeError):
            pilot.upload_graphic(DOC, "k", bridge=bridge)

if __name__ == "__main__":
    unittest.main()
