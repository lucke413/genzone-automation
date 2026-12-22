"""Offline checks for Gen-Zone's broad editorial source coverage."""
import json
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
read = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))

class SourceCoverageTests(unittest.TestCase):
    def test_all_categories_have_topics_and_sources(self):
        catalog = read("config/source_catalog.json")
        topics = read("config/topic_coverage.json")
        expected = set(catalog["coverage_goal"])
        self.assertEqual(len(expected), 11)
        self.assertEqual({x["category"] for x in topics["watch"]}, expected)
        self.assertFalse(topics["subcategories_verified_on_wordpress"])
        for name in expected:
            self.assertTrue(any(name in x["categories"] for x in catalog["monitoring_sources"]), name)
            self.assertTrue(next(x for x in topics["watch"] if x["category"] == name)["topics"])

    def test_all_feed_hosts_and_categories_are_well_formed(self):
        feeds = read("config/feeds.json")["feeds"]
        self.assertGreaterEqual(len(feeds), 12)
        names = [f["name"] for f in feeds]
        self.assertEqual(len(names), len(set(names)))
        categories = set(read("config/source_catalog.json")["coverage_goal"])
        for f in feeds:
            parsed = urlparse(f["url"])
            self.assertEqual(parsed.scheme, "https")
            self.assertIn(parsed.hostname, {f["site_host"], "www." + f["site_host"]})
            self.assertTrue(f["default_category"] is None or f["default_category"] in categories)
            self.assertLessEqual(f["max_items"], 40)

    def test_social_rumors_are_blocked_from_autopublishing(self):
        obj = read("config/social_watchlist.json")
        self.assertEqual(obj["policy"]["auto_publication_restrictions"]["anonymous_tips"], "never")
        self.assertEqual(obj["policy"]["auto_publication_restrictions"]["unconfirmed_relationships"], "never")
        for x in obj["gen_z_editorial_channels"]:
            self.assertEqual(x["access"], "manual_or_authorized_api")
            self.assertIn(x["confidence_role"], ("secondary_editorial","trend_scouting","unverified_gossip","entertainment_ideas"))
        self.assertIn("pending_handle_confirmation", [x["verification"] for x in obj["gen_z_editorial_channels"]])

    def test_publication_limit_preserved(self):
        pub = read("config/editions.json")["publication"]
        # Regime 22/12/2026 (Luca): 8 articles/day. Slot lists below are
        # placements, not the article cap.
        self.assertEqual(pub["max_articles_per_day"], 8)
        # Finale 16/12 desired evening 20 min; autonomia 17/12 installed
        # bridge allowlist stays legacy 15 until ping advertises the 26.
        self.assertEqual(pub["legacy_daily_slots_rome"], pub["bridge_installed_slots_rome"])
        self.assertEqual(len(pub["bridge_installed_slots_rome"]), 15)
        self.assertTrue(set(pub["bridge_installed_slots_rome"]) < set(pub["daily_slots_rome"]))
        self.assertGreaterEqual(len(pub["daily_slots_rome"]), 15)
        self.assertIn("21:10", pub["daily_slots_rome"])
        self.assertIn("21:50", pub["daily_slots_rome"])
        self.assertTrue(pub["publish_only_after_manual_approval"])

if __name__ == "__main__":
    unittest.main()
