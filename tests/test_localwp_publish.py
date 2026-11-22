import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from localwp_publish import safe_base, slugify, publish_one

class LocalWPBridgeTests(unittest.TestCase):
    def test_local_only(self):
        self.assertEqual(safe_base("http://genzone-test.local"), "http://genzone-test.local")
        self.assertEqual(safe_base("http://localhost:10001"), "http://localhost:10001")
        for url in ("https://example.com", "http://example.com", "http://user:pass@genzone-test.local"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                safe_base(url)

    def test_slug(self):
        self.assertEqual(slugify("Amore & Vita 2026"), "amore-vita-2026")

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
