import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from daily_issue import ROOT, load, check
from article_media import media_issues, supported_provider_url
from localwp_live_showcase import (
    exact_host_site, media_filename, local_image_record,
    make_showcase, MANIFEST, safe_imageinfo,
)


class ShowCaseTests(unittest.TestCase):
    class FakeWP:
        root = "http://genzone-test.local/wp-json/wp/v2"
        def __init__(self):
            self.requests = []
        def request(self, route, params=None, payload=None):
            self.requests.append((route, payload))
            if route == "settings":
                return {"url": "http://genzone-test.local"}, {}
            if route == "posts/157" and payload:
                return {"id": 157, "status": payload["status"]}, {}
            if route == "posts" and payload is None:
                return [], {}
            if route == "media":
                return [], {"X-WP-TotalPages": "1"}
            if route == "media/190":
                return {"id": 190, "media_type": "image",
                        "mime_type": "image/jpeg",
                        "source_url": "http://genzone-test.local/wp-content/uploads/genzone-editorial-test-cover.jpg"}, {}
            raise AssertionError((route, params, payload))
        def category_id(self, name):
            return 8
        def prepare_categories(self, names, offer_create=False):
            if offer_create:
                raise AssertionError("Should never create categories")

    def test_manifest_has_curated_images_for_seven_real_articles(self):
        config = load(MANIFEST)
        drafts = ROOT / "content" / "drafts"
        names = {p.stem for p in drafts.glob("*.json")}
        self.assertEqual(set(config["photos"]), names)
        self.assertEqual(len(names), 7)
        for slug, images in config["photos"].items():
            # Exact-title image policy: The Body remains without an unrelated cover.
            if slug == "the-body-top10-netflix-novembre-2026":
                self.assertEqual(images, [])
                continue
            self.assertTrue(images)
            self.assertEqual(images[0]["placement"], "cover")
            self.assertLessEqual(len(images), 3)
            for image in images:
                self.assertIn(image["license"], ("CC0 1.0", "CC BY-SA 4.0", "CC BY-SA 2.0"))
                self.assertIn("commons.wikimedia.org/wiki/File:", image["source_page"])
                self.assertIn("creativecommons.org/", image["license_url"])
                self.assertTrue(image["author"])
                self.assertTrue(image["alt"])
                self.assertTrue(media_filename(slug, image).startswith("genzone-editorial-"))

    def test_original_social_post_and_rainews_video_validated(self):
        self.assertTrue(supported_provider_url(
            "rainews", "https://www.rainews.it/video/2026/11/sara-sanremo-2026-ecco-i-nomi-dei-sei-giovani-finalisti-20e7d311-0c09-4b4b-af2b-b4646656e76b.html"))
        self.assertFalse(supported_provider_url("rainews", "https://www.rainews.it/"))
        self.assertFalse(supported_provider_url("rainews", "https://evil.it/video/2026/11/fake.html"))
        self.assertTrue(supported_provider_url("instagram", "https://www.instagram.com/p/Df2VpF-CraN/"))
        for id in ("samurai-jay-isobel-amici-coppia-maria-2026", "sanremo-giovani-2026-finalisti"):
            article = load(ROOT / "content" / "drafts" / (id + ".json"))
            self.assertEqual(media_issues(article["media"]), [])
            self.assertEqual(check(article, load(ROOT / "config" / "content_policy.json")), [])

    def test_offline_preview_refuses_to_change_localwp(self):
        wp = self.FakeWP()
        cfg = load(MANIFEST)
        article = load(ROOT / "content/drafts/flirt-vip-social-rumor-verifica.json")
        post = {"id": 157, "status": "draft"}
        result = make_showcase(wp, [(article, post)], cfg, apply=False)
        self.assertEqual(result, 0)
        self.assertFalse(any(payload is not None for _, payload in wp.requests))

    def test_declined_publication_writes_nothing(self):
        wp = self.FakeWP()
        cfg = load(MANIFEST)
        article = load(ROOT / "content/drafts/flirt-vip-social-rumor-verifica.json")
        post = {"id": 157, "status": "draft"}
        result = make_showcase(wp, [(article, post)], cfg, apply=True,
                               ask=lambda _: "n")
        self.assertEqual(result, 0)
        self.assertFalse(any(payload is not None for _, payload in wp.requests))

    def test_only_exact_localwp_host_allowed(self):
        wp = self.FakeWP()
        exact_host_site(wp)
        wp.root = "https://aivision.altervista.org/wp-json/wp/v2"
        with self.assertRaisesRegex(RuntimeError, "ONLY"):
            exact_host_site(wp)

    def test_image_record_contains_license_attribution(self):
        img = load(MANIFEST)["photos"]["samurai-jay-isobel-amici-coppia-maria-2026"][0]
        photo = local_image_record(img, 190, "cover")
        self.assertEqual(photo["credit"], "Ferdinando Traversa")
        self.assertEqual(photo["wp_media_id"], 190)
        self.assertEqual(photo["licence"], "CC BY-SA 4.0")

if __name__ == "__main__":
    unittest.main()
