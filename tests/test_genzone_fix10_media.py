import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from genzone_media_enrichment import (canonical_social,
                                      promote_social_candidates,
                                      split_photo_specs, validate_product)
from genzone_backfill_media import audit_post

SRC = "https://newsroom.tiktok.com/it/news/example"
VERIFIED = {"provider": "tiktok",
            "url": "https://www.tiktok.com/@genzone/video/1234567890123456789",
            "account": "@genzone", "evidence_url": SRC,
            "official_account_verified": True, "story_match_verified": True,
            "public_post_verified": True,
            "title": "Video ufficiale della notizia GenZone"}


class SocialPromotionTests(unittest.TestCase):
    def test_verified_candidate_promoted(self):
        out = promote_social_candidates([VERIFIED], [SRC], "Titolo notizia")
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["provider"], "tiktok")

    def test_unverified_never_promoted(self):
        bad = dict(VERIFIED, official_account_verified=False)
        self.assertEqual(promote_social_candidates([bad], [SRC]), [])

    def test_evidence_must_be_approved_source(self):
        # Fix13: first-party/reputable-secondary evidence host counts;
        # unknown evidence hosts never do.
        self.assertEqual(len(promote_social_candidates(
            [VERIFIED], ["https://example.com/x"])), 1)
        bad = dict(VERIFIED, evidence_url="https://unknown.example/post")
        self.assertEqual(
            promote_social_candidates([bad], ["https://example.com/x"]), [])

    def test_instagram_canonical_and_account_required(self):
        # Tracking query is stripped; same post, canonical URL.
        self.assertEqual(
            canonical_social("instagram",
                             "https://instagram.com/reel/ABC123xyz/?utm=1"),
            "https://www.instagram.com/reel/ABC123xyz/")
        self.assertEqual(
            canonical_social("instagram",
                             "https://www.instagram.com/reel/ABC123xyz/"),
            "https://www.instagram.com/reel/ABC123xyz/")

    def test_max_two_distinct(self):
        ig = {"provider": "instagram",
              "url": "https://www.instagram.com/p/ABC123xyz/",
              "account": "@genzone", "evidence_url": SRC,
              "official_account_verified": True, "story_match_verified": True,
              "public_post_verified": True, "title": "Post ufficiale GenZone"}
        yt = {"provider": "youtube",
              "url": "https://www.youtube.com/watch?v=ABCDEFGHIJK",
              "account": "@genzone", "evidence_url": SRC,
              "official_account_verified": True, "story_match_verified": True,
              "public_post_verified": True, "title": "Video ufficiale GenZone"}
        out = promote_social_candidates([VERIFIED, ig, yt, VERIFIED], [SRC])
        self.assertEqual(len(out), 2)


class ProductTests(unittest.TestCase):
    def test_named_product_kept_without_price_asin_url(self):
        out = validate_product(
            {"name": "Nike Air Bakin", "brand": "Nike", "model": "Air Bakin",
             "category": "sneakers", "price": "99", "asin": "B000000000"},
            "Le Nike Air Bakin tornano", "Le sneaker Nike Air Bakin...")
        self.assertEqual(out["search_term"], "Nike Air Bakin")
        self.assertNotIn("price", out)
        self.assertNotIn("asin", out)

    def test_product_not_in_article_rejected(self):
        self.assertIsNone(validate_product(
            {"name": "Prodotto Inventato"}, "Altra notizia", "Testo diverso"))

    def test_sensitive_topic_rejected(self):
        self.assertIsNone(validate_product(
            {"name": "Nike Air Bakin"}, "Lutto nel mondo Nike Air Bakin",
            "Nike Air Bakin"))


class PhotoSplitTests(unittest.TestCase):
    def test_cover_plus_three_inside_distinct(self):
        specs = [{"commons_title": f"File:{i}.jpg"} for i in range(6)]
        specs.append({"commons_title": "File:0.jpg"})
        cover, inside = split_photo_specs(specs)
        self.assertEqual(cover["commons_title"], "File:0.jpg")
        self.assertEqual(len(inside), 3)


class BackfillAuditTests(unittest.TestCase):
    def test_audit_reports_missing_without_inventing(self):
        post = {"id": 1, "date": "2026-12-01T10:00:00",
                "link": "https://genzone.altervista.org/x/",
                "title": {"rendered": "Titolo"},
                "content": {"rendered": "<p>Testo</p>"}}
        report = audit_post(post, "<html>nessun box</html>")
        self.assertEqual(report["inside_photos_in_content"], 0)
        self.assertFalse(report["amazon_box_rendered"])
        self.assertTrue(any("do not invent" in a for a in report["actions"]))


class PhpContractTests(unittest.TestCase):
    def read(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_bridge_inside_photos_and_caption(self):
        php = self.read("wordpress/genzone-secure-bridge/genzone-secure-bridge.php")
        self.assertIn("inside_photos", php)
        self.assertIn('data-gz-caption="keep"', php)
        self.assertIn("gzbr_attribution($photo)", php)

    def test_publication_product_and_repair_endpoint(self):
        php = self.read("wordpress/genzone-secure-bridge/genzone-publication.php")
        self.assertIn("_gzbr_product", php)
        self.assertIn("repair-inside-photos", php)
        self.assertIn("_gzbr_backfill_backup", php)

    def test_amazon_disclosure_and_sponsored(self):
        php = self.read("wordpress/mu-plugins/genzone-v18-3-amazon-engine.php")
        self.assertIn("Affiliato Amazon", php)
        self.assertIn("nofollow sponsored", php)
        self.assertIn("_gzbr_product", php)


if __name__ == "__main__":
    unittest.main()
