import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from localwp_v12_stable import (
    articles, intro_inline, assets_to_prepare, assert_site, ensure_title,
    publish_stable, STABLE_MARKER, PREFIX,
)


class FakeWP:
    root = "http://genzone-test.local/wp-json/wp/v2"
    def __init__(self):
        self.calls = []
    def request(self, route, params=None, payload=None):
        self.calls.append((route, payload))
        if route == "settings":
            return {"url": "http://genzone-test.local"}, {}
        raise AssertionError("Unexpected REST request: " + route)


class StableTests(unittest.TestCase):
    def test_exactly_twenty_original_articles(self):
        old, new = articles()
        self.assertEqual(len(old), 10)
        self.assertEqual(len(new), 10)
        self.assertEqual(len({x["id"] for x in old + new}), 20)
        for a in new:
            self.assertGreaterEqual(len(a["body"].split()), 170)
            self.assertTrue(a["sources"])
            self.assertTrue(all(s["url"].startswith("https://") for s in a["sources"]))
            self.assertTrue(a["subcategory"])
            self.assertFalse(a["review"]["editor_approved"])

    def test_all_new_articles_render_without_external_media_or_source_errors(self):
        from localwp_publish import build_content
        _, additions = articles()
        for article in additions:
            with self.subTest(slug=article["id"]):
                rendered = build_content(
                    {**article, "recommendations": None,
                     "photo": {"status": "none"}}, None)
                self.assertIn("<p>", rendered)
                self.assertNotIn("[[source:", rendered)
                self.assertNotIn("<h2>Fonti</h2>", rendered)
                self.assertGreater(len(rendered), 1400)

    def test_additive_inside_visual_does_not_remove_article_content(self):
        text = "<h2>Intro</h2><p>Uno</p><p>Due</p><p>Tre</p><p>Fine</p>"
        one, changed = intro_inline(text, "http://genzone-test.local/wp-content/uploads/inside.png", "example")
        self.assertTrue(changed)
        self.assertIn("<p>Uno</p>", one)
        self.assertIn("<p>Due</p>", one)
        self.assertIn("<p>Tre</p>", one)
        self.assertIn("genzone-v12-original-visual", one)
        self.assertEqual(one.count("<figure"), 1)
        again, changed2 = intro_inline(one, "http://genzone-test.local/wp-content/uploads/inside.png", "example")
        self.assertFalse(changed2)
        self.assertEqual(one, again)

    def test_dont_replace_user_article_title(self):
        item = {"id":"test", "headline":"Titolo originale"}
        post = {"title": {"raw":"Titolo modificato"}}
        with self.assertRaisesRegex(RuntimeError,"title changed"):
            ensure_title(post, item)

    def test_missing_asset_fails_before_wordpress_writes(self):
        old, new = articles()
        with patch("localwp_v12_stable.ART_DIR", Path("/no/gz12/assets")):
            with self.assertRaisesRegex(RuntimeError, "Missing packaged editorial image"):
                assets_to_prepare(old, new, {a["id"]: {"featured_media": 0} for a in old})

    def test_local_host_guard(self):
        wp = FakeWP()
        assert_site(wp)
        wp.root = "https://genzone.altervista.org/wp-json/wp/v2"
        with self.assertRaisesRegex(RuntimeError, "solo genzone-test.local"):
            assert_site(wp)

    def test_no_article_data_overwrites_in_dry_run(self):
        old, new = articles()
        # No need to read Media Library or create subcategories on dry run.
        existing = {a["id"]: {"id":i+157,"slug":a["id"],"status":"publish",
                 "featured_media":180+i,"content":{"raw":"<p>Originale</p>"}} for i,a in enumerate(old)}
        wp = FakeWP()
        with TemporaryDirectory() as temp:
            for a in old + new:
                for suffix in ("cover","inline"):
                    file=Path(temp)/(PREFIX+a["id"]+"-"+suffix+".png")
                    file.write_bytes(b"\x89PNG\r\n\x1a\n"+b"a"*1020)
            with patch("localwp_v12_stable.ART_DIR", Path(temp)):
                with patch("localwp_v12_stable.all_local_posts", return_value=existing):
                    self.assertEqual(publish_stable(wp, apply=False), 0)
        self.assertFalse(any(payload is not None for _,payload in wp.calls))


if __name__ == "__main__":
    unittest.main()
