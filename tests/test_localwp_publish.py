import sys
import unittest
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from localwp_publish import site_root, slugify, publish_one, eligible, run, WordPress

class LocalWPBridgeTests(unittest.TestCase):
    def test_local_only(self):
        self.assertEqual(site_root("http://genzone-test.local"), "http://genzone-test.local")
        self.assertEqual(site_root("http://localhost:10001"), "http://localhost:10001")
        for url in ("https://example.com", "http://example.com", "http://user:pass@genzone-test.local"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                site_root(url)

    def test_slug(self):
        self.assertEqual(slugify("Amore & Vita 2026"), "amore-vita-2026")

    def test_structurally_valid_unapproved_article_can_be_previewed(self):
        root = Path(__file__).resolve().parents[1]
        import json
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as temp:
            article = json.loads((root / "content/drafts/sanremo-giovani-2026-finalisti.json").read_text(encoding="utf-8"))
            Path(temp, "news.json").write_text(json.dumps(article), encoding="utf-8")
            rules = json.loads((root / "config/content_policy.json").read_text(encoding="utf-8"))
            self.assertEqual(len(list(eligible(temp, rules, "draft"))), 1)
            self.assertEqual(len(list(eligible(temp, rules, "publish"))), 0)

    def test_category_matching_decodes_html_entities_and_slugs(self):
        wp = WordPress("https://genzone-test.local", "test", "test")
        wp._cached_categories = [
            {"id": 11, "name": "People &amp; Gossip", "slug": "people-gossip"},
            {"id": 12, "name": "Amore e Vita", "slug": "amore-vita"},
        ]
        wp.prepare_categories(["People & Gossip", "Amore & Vita"])
        self.assertEqual(wp.category_id("People & Gossip"), 11)
        self.assertEqual(wp.category_id("Amore & Vita"), 12)

    def test_missing_category_without_consent_fails_before_posts(self):
        wp = WordPress("https://genzone-test.local", "test", "test")
        wp._cached_categories = [{"id": 1, "name": "Generale", "slug": "generale"}]
        with self.assertRaisesRegex(RuntimeError, "Categorie non trovate"):
            wp.prepare_categories(["People & Gossip"], offer_create=False)

    def test_explicit_consent_creates_missing_category_only(self):
        wp = WordPress("https://genzone-test.local", "test", "test")
        wp._cached_categories = [{"id": 8, "name": "Musica", "slug": "musica"}]
        posts = []
        def fake_request(route, params=None, payload=None):
            posts.append((route, payload))
            self.assertEqual(route, "categories")
            self.assertEqual(payload, {"name": "People & Gossip", "slug": "people-gossip"})
            return {"id": 29, "slug": "people-gossip"}, {}
        wp.request = fake_request
        with patch("builtins.input", return_value="s"):
            wp.prepare_categories(["Musica", "People & Gossip"], offer_create=True)
        self.assertEqual(len(posts), 1)
        self.assertEqual(wp.category_id("Musica"), 8)
        self.assertEqual(wp.category_id("People & Gossip"), 29)

    def test_declined_category_creation_does_not_write(self):
        wp = WordPress("https://genzone-test.local", "test", "test")
        wp._cached_categories = []
        def fail_request(*args, **kwargs):
            raise AssertionError("Cannot write categories if user declines")
        wp.request = fail_request
        with patch("builtins.input", return_value="n"):
            with self.assertRaisesRegex(RuntimeError, "non autorizzata"):
                wp.prepare_categories(["People & Gossip"], offer_create=True)

    def test_daily_cap_does_not_write(self):
        class MockWP:
            def all_posts(self, params):
                return []
            def category_id(self, name):
                return 1
            def request(self, *args, **kwargs):
                raise AssertionError("POST must not be called")
        article = {"id":"example", "category":"Musica", "headline":"Example",
                   "body":"body", "excerpt":"excerpt", "sources":[]}
        result = publish_one(MockWP(), article, "2026-11-22", 6, 6, "publish")
        self.assertEqual(result, 6)

    def test_duplicate_check_uses_valid_rest_query(self):
        class MockWP:
            def all_posts(self, params):
                self.params = params
                return [{"id": 8}]
            def request(self, *args, **kwargs):
                raise AssertionError("POST must not be called")
        wp = MockWP()
        self.assertEqual(publish_one(wp, {"id": "example"}, None, 0, 6, "draft"), 0)
        self.assertEqual(wp.params["status"], "publish")
        self.assertNotIn("context", wp.params)
        self.assertEqual(wp.params["slug"], "example")

    def test_draft_sync_skips_publication_count(self):
        root = Path(__file__).resolve().parents[1]
        article = root / "content/drafts/sanremo-giovani-2026-finalisti.json"
        class MockWP:
            def __init__(self, *args): self.calls = []
            def confirm_identity(self):
                self.calls.append("authenticated")
            def prepare_categories(self, names, offer_create=False):
                self.calls.append(("categories", tuple(names), offer_create))
            def all_posts(self, params):
                self.calls.append(params)
                if "after" in params: raise AssertionError("Draft mode must not query publication count")
                return []
            def category_id(self, name): return 1
            def request(self, route, params=None, payload=None):
                self.calls.append((route, payload))
                if payload is None:
                    if route != "posts" or params.get("status") != "publish":
                        raise AssertionError("Related posts must be public")
                    return [], {}
                if payload["status"] != "draft": raise AssertionError("Draft mode cannot publish")
                return {"id": 99, "status": "draft", "link": "http://genzone-test.local/?p=99"}, {}
        with TemporaryDirectory() as temp:
            import shutil
            shutil.copy(article, Path(temp) / article.name)
            args = SimpleNamespace(drafts=temp, mode="draft", url="http://genzone-test.local",
                                   username="test", password="test", confirm_live=False)
            with patch("localwp_publish.WordPress", MockWP):
                run(args)

    def test_status_queries_are_separate_and_stop_at_existing_draft(self):
        class MockWP:
            def __init__(self): self.queries = []
            def all_posts(self, params):
                self.queries.append(params)
                return [{"id": 13}] if params["status"] == "draft" else []
            def request(self, *args, **kwargs):
                raise AssertionError("Duplicate should not create a new post")
        wp = MockWP()
        self.assertEqual(publish_one(wp, {"id": "same"}, None, 0, 6, "draft"), 0)
        self.assertEqual([q["status"] for q in wp.queries], ["publish", "draft"])

    def test_duplicate_lookup_errors_fail_closed(self):
        class MockWP:
            def all_posts(self, params):
                raise RuntimeError("WordPress HTTP 400 rest_invalid_param")
            def request(self, *args, **kwargs):
                raise AssertionError("Must not POST if duplicate lookup fails")
        with self.assertRaisesRegex(RuntimeError, "HTTP 400"):
            publish_one(MockWP(), {"id": "test"}, None, 0, 6, "draft")

    def test_duplicate_does_not_write(self):
        class MockWP:
            def all_posts(self, params):
                return [{"id":12}]
            def request(self, *args, **kwargs):
                raise AssertionError("POST must not be called")
        article = {"id":"example"}
        self.assertEqual(publish_one(MockWP(), article, "2026-11-22", 0, 6, "publish"),0)

if __name__ == "__main__":
    unittest.main()
