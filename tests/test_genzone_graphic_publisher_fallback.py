import sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from genzone_media_policy import GRAPHIC, NEWS_GRAPHIC, CORE
from genzone_publish_pilot import choose_media, RealCoverUnavailable

FLAGS = ("facts_checked", "primary_sources_verified", "original_text_approved",
         "media_rights_approved", "title_checked", "editor_approved")

def graphic_doc():
    return {
        "site": "https://genzone.altervista.org",
        "slug": "genzone-graphic-fallback-test",
        "title": "Una notizia originale verificata per GENZONE",
        "category_slug": "people-gossip",
        "sections": [{"type": "paragraph", "text": "Una notizia originale verificata per GENZONE. " * 55}
                     for _ in range(4)],
        "sources": [{"name": "Fonte ufficiale", "url": "https://www.wittytv.it/amici/nuova-puntata/"}],
        "photo_specs": [],
        "media_mode": GRAPHIC,
        "publication_authorized": True,
        "review": {k: True for k in FLAGS},
        "approval_method": NEWS_GRAPHIC,
        "approval_evidence": {
            "primary_url": "https://www.wittytv.it/amici/nuova-puntata/",
            "text_review": {"pass": True, "issues": []},
            "editorial_review": {**{k: True for k in CORE},
                                 "current_news_angle": True, "issues": []},
        },
    }

class GraphicPublisherFallbackTests(unittest.TestCase):
    def test_approved_graphic_publishes_when_no_real_cover(self):
        with patch("genzone_real_photo.resolve_many", return_value=[]):
            mode, photos, blobs, illustrations = choose_media(graphic_doc())
            self.assertEqual((mode, photos, blobs), (GRAPHIC, [], []))
            self.assertEqual(len(illustrations), 2)

    def test_unapproved_graphic_still_fails_closed(self):
        doc = graphic_doc()
        doc["approval_evidence"]["editorial_review"]["all_facts_supported"] = False
        with patch("genzone_real_photo.resolve_many", return_value=[]):
            with self.assertRaises(ValueError):
                choose_media(doc)

if __name__ == "__main__":
    unittest.main()
