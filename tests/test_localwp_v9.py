import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from daily_issue import ROOT, load, check
from article_media import media_issues
from localwp_v9_apply import (
    CATEGORY_TREE, articles_to_show, assert_local, prepare_categories,
    prepare_article_media, local_ui, post_matches, publish_local, MANIFEST,
)


class FakeWP:
    root = "http://genzone-test.local/wp-json/wp/v2"
    def __init__(self):
        self.posts = []
        self.categories = [
            {"id": 8, "name": "People & Gossip", "slug": "people-gossip", "parent": 0},
            {"id": 14, "name": "Musica", "slug": "musica", "parent": 0},
            {"id": 20, "name": "Cinema & TV", "slug": "cinema-tv", "parent": 0},
            {"id": 39, "name": "Lifestyle", "slug": "lifestyle", "parent": 0},
            {"id": 45, "name": "Amore & Vita", "slug": "amore-vita", "parent": 0},
            {"id": 2, "name": "Trend & Viral", "slug": "trend-viral", "parent": 0},
        ]
        self.writes = []
    def request(self, route, params=None, payload=None):
        if payload is not None:
            self.writes.append((route, payload))
            if route == "categories":
                id = 100 + len(self.categories)
                obj = {"id": id, **payload}
                self.categories.append(obj)
                return obj, {}
            if route == "pages":
                return {"id": 600, "status": "publish", "link": self.root.partition("/wp-json/")[0] + "/social"}, {}
            if route.startswith("posts"):
                post_id = 300 if route == "posts" else int(route.rsplit("/", 1)[1])
                return {"id": post_id, "status": payload.get("status", "publish")}, {}
            raise AssertionError(route)
        if route == "settings":
            return {"url":"http://genzone-test.local"}, {}
        if route == "media":
            return [], {"X-WP-TotalPages":"1"}
        if route == "pages":
            return [], {}
        if route == "posts":
            return [], {"X-WP-TotalPages":"1"}
        if route == "categories":
            return self.categories, {"X-WP-TotalPages":"1"}
        raise AssertionError((route, params))
    def all_categories(self):
        return list(self.categories)
    def all_posts(self, params):
        return list(self.posts)
    def category_id(self, name):
        return getattr(self, "_category_ids", {}).get(name, 14)


class NewVersionTests(unittest.TestCase):
    def test_ten_complete_articles_validate(self):
        docs = articles_to_show()
        self.assertEqual(len(docs), 10)
        self.assertEqual(set(docs), set(CATEGORY_TREE))
        rules = load(ROOT / "config/content_policy.json")
        for id, article in docs.items():
            with self.subTest(id=id):
                self.assertEqual(check(article, rules), [])
                self.assertFalse(article["review"]["editor_approved"])
                self.assertFalse(article["publication"]["status"] == "approved")

    def test_no_unrelated_the_body_photo(self):
        m = load(MANIFEST)
        self.assertEqual(m["photos"]["the-body-top10-netflix-novembre-2026"], [])
        article = articles_to_show()["the-body-top10-netflix-novembre-2026"]
        self.assertTrue(any(x["provider"] == "netflix" for x in article["media"]))
        wp = FakeWP()
        prepared = prepare_article_media(article, m, {}, wp)
        self.assertEqual(prepared["photo"]["status"], "none")

    def test_exact_one_original_relevant_instagram_post(self):
        a = articles_to_show()["samurai-jay-isobel-amici-coppia-maria-2026"]
        instagram = [x for x in a["media"] if x["provider"] == "instagram"]
        self.assertEqual(len(instagram), 1)
        self.assertEqual(instagram[0]["url"], "https://www.instagram.com/p/Df2VpF-CraN/")
        self.assertEqual(instagram[0]["display"], "link")
        self.assertEqual(media_issues(instagram), [])

    def test_parent_child_taxonomy_creates_new_parents_only_when_needed(self):
        wp = FakeWP()
        assigned = prepare_categories(wp)
        self.assertEqual(len(assigned), 10)
        self.assertEqual(assigned["samurai-jay-isobel-amici-coppia-maria-2026"][0], 8)
        self.assertEqual(assigned["playlist-concerto-preparazione"][0], 14)
        self.assertEqual(assigned["game-awards-2026-candidature-voto"][0], next(
            x["id"] for x in wp.categories if x["name"] == "Game & Tech"))
        for id, (parent, child) in CATEGORY_TREE.items():
            parent_id, child_id = assigned[id]
            child_item = next(x for x in wp.categories if x["id"] == child_id)
            self.assertEqual(child_item["parent"], parent_id)
        before = len(wp.categories)
        prepare_categories(wp)
        self.assertEqual(len(wp.categories), before)

    def test_host_guard_rejects_nonlocal_sites(self):
        wp = FakeWP()
        assert_local(wp)
        wp.root = "https://aivision.altervista.org/wp-json/wp/v2"
        with self.assertRaisesRegex(RuntimeError, "Only"):
            assert_local(wp)

    def test_dry_run_creates_nothing(self):
        wp = FakeWP()
        published = publish_local(wp, articles_to_show(), apply=False)
        self.assertEqual(published, 0)
        self.assertEqual(wp.writes, [])

    def test_declined_run_creates_nothing(self):
        wp = FakeWP()
        published = publish_local(wp, articles_to_show(), apply=True, ask=lambda _: "no")
        self.assertEqual(published, 0)
        self.assertEqual(wp.writes, [])

    def test_ui_shortcodes_are_real_not_fake_counts(self):
        a = articles_to_show()["game-awards-2026-candidature-voto"]
        markup = local_ui(a)
        self.assertIn('[genzone_poll id="gaming"]',markup)
        self.assertIn('[genzone_social]',markup)
        self.assertNotIn("1000 follower",markup)

if __name__ == "__main__":
    unittest.main()
