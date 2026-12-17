import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from genzone_media_policy import review_valid, NEWS_PHOTO

def metadata_doc():
    return {
        "slug": "genzone-lazza-tour-2027-date",
        "category_slug": "people-gossip",
        "title": "Lazza tour 2027",
        "approval_method": NEWS_PHOTO,
        "approval_date": "2026-12-17",
        "media_mode": "commons_cover",
        "photo_specs": [{"commons_title": "File:Lazza.jpg", "credit": "Radio Bruno",
                         "license": "CC BY 3.0", "license_url": "https://creativecommons.org/licenses/by/3.0/",
                         "alt": "Lazza (immagine illustrativa)"}],
        "approval_evidence": {
            "primary_url": "https://example.com/lazza",
            "cover_verification": "commons_exact_metadata",
            "editorial_review": {"all_facts_supported": True, "title_supported": True,
                                 "non_sensitive": True, "not_misleading": True},
        },
        "sources": [{"name": "x", "url": "https://example.com/lazza"}],
    }

class RestoreQueue17Dic(unittest.TestCase):
    def test_metadata_cover_review_valid(self):
        # Regression 17/12: editorial approved, restore dropped silently
        # because metadata cover has no visual_review key.
        self.assertTrue(review_valid(metadata_doc()))

    def test_metadata_cover_without_license_rejected(self):
        doc = metadata_doc(); doc["photo_specs"][0]["license"] = ""
        self.assertFalse(review_valid(doc))

    def test_reject_reason_named(self):
        from genzone_restore_auto_queue import reject_reason
        doc = metadata_doc(); doc["approval_date"] = "2026-12-16"
        self.assertEqual(reject_reason(doc, "2026-12-17"), "approval_date")

if __name__ == "__main__":
    unittest.main()
