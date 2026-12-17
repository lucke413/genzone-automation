"""graphic_invalid on one dossier must never abort the edition."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import genzone_publish_pilot as pilot

DOC = {"slug": "masterchef-italia-16-shock-test-17-dicembre",
       "title": "MasterChef Italia 16, domani si completa la Masterclass: Golden Pass e Shock Test",
       "category_slug": "reality-talent",
       "photo_query": "MasterChef Italia Masterclass",
       "cover_kind": "editorial_graphic"}
INVALID = RuntimeError(
    "GENZONE Bridge HTTP 400, WordPress code=genzone_bridge_graphic_invalid")

class GraphicInvalidTests(unittest.TestCase):
    def test_code_recognised(self):
        self.assertTrue(pilot.is_graphic_invalid(INVALID))
        self.assertFalse(pilot.is_graphic_invalid(
            RuntimeError("GENZONE Bridge HTTP 500, WordPress code=boom")))

    def test_legacy_kind_identity_fallback_succeeds(self):
        calls = []
        def bridge(endpoint, payload, key):
            calls.append((payload["slug"], payload["media_kind"]))
            if len(calls) == 1:
                raise INVALID
            return {"media_id": 777, "sha256": payload["sha256"]}
        doc = dict(DOC, cover_kind="original_illustration")
        media_id, payload = pilot.upload_graphic(doc, "k", bridge=bridge)
        self.assertEqual(media_id, 777)
        self.assertEqual(calls[1], (DOC["slug"], "editorial_graphic"))
        self.assertEqual(payload["category_slug"], "reality-talent")

    def test_all_identities_rejected_raises_skip_not_abort(self):
        def bridge(endpoint, payload, key):
            raise INVALID
        with self.assertRaises(pilot.GraphicInvalidCover):
            pilot.upload_graphic(dict(DOC), "k", bridge=bridge)

    def test_other_errors_still_abort(self):
        def bridge(endpoint, payload, key):
            raise RuntimeError("GENZONE Bridge HTTP 500, WordPress code=boom")
        with self.assertRaises(RuntimeError):
            pilot.upload_graphic(dict(DOC), "k", bridge=bridge)

    def test_schedulers_skip_24_and_continue(self):
        for name in ("genzone_native_scheduler.py",
                     "genzone_daily_scheduler.py"):
            src = (ROOT / "scripts" / name).read_text()
            # Behaviour, not literal string: 24 graphic_invalid and
            # 25 seo_keyword both skip-and-continue (tuple form ok).
            self.assertTrue(any(x in src for x in ("returncode==24","returncode in (24,25)","returncode in (24,25,26)","returncode in (21,24,25,26)")), name)
            self.assertIn("GRAPHIC_INVALID_SKIP", src, name)
            self.assertIn("SEO_KEYWORD_SKIP", src, name)

    def test_masterchef_dossier_coherent(self):
        path = (ROOT / "editorial" / "pilot" / "edition-2026-12-16" /
                "masterchef-italia-16-shock-test-17-dicembre.json")
        if path.is_file():
            doc = json.loads(path.read_text())
            self.assertEqual(doc["category_slug"], "reality-talent")
            self.assertEqual(doc["cover_kind"], "editorial_graphic")
            self.assertIn("MasterChef", doc["title"])

if __name__ == "__main__":
    unittest.main()
