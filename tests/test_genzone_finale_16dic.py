"""Finale 16/12/2026: evening slots, manual-edition freshness.

Cap updated to the 22/12/2026 regime: 8 articles/day (slots remain
placements). Freshness gate widened 17/12/2026 to 168h in config
(current_news_policy.maximum_source_age_hours); manual-edition rule
still allows a same-day reviewed dossier with source up to 30d old.
"""
import json, re, sys, unittest
from datetime import date, datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from genzone_edition_policy import (ROME, bridge_slots, daily_target, schedulable_slots,
                                    edition_slots, validate_schedule_rome, UnsafeScheduleSlot)
from genzone_news_policy import verified_news

ROOT = Path(__file__).resolve().parents[1]

def manual_doc(news_at, reviewed="2026-12-16T17:20:00+01:00", edition="2026-12-16"):
    return {"slug": "test-manuale", "news_published_at": news_at,
            "approval_method": "editorial_source_review_photo",
            "approval_evidence": {
                "manual_edition_date": edition, "reviewed_at": reviewed,
                "editorial_review": {"all_facts_supported": True,
                                     "title_supported": True,
                                     "non_sensitive": True,
                                     "not_misleading": True}}}

class FinaleSlots(unittest.TestCase):
    def test_target_is_8_slots_are_placements(self):
        self.assertEqual(daily_target(date(2026, 12, 16)), 8)
        slots = edition_slots(date(2026, 12, 16))
        # Desired 26; installed bridge accepts only the legacy 15 until advertised.
        self.assertEqual(len(slots),26)
        self.assertEqual(schedulable_slots(date(2026,12,16)),bridge_slots())
        self.assertEqual(len(bridge_slots()),15)
        evening = [s for s in slots if s >= "17:30"]
        self.assertEqual(evening[0], "17:30")
        self.assertIn("21:10", evening)   # 20 min before taken 21:30
        self.assertIn("21:50", evening)   # 20 min after taken 21:30
        minutes = [int(s[:2]) * 60 + int(s[3:]) for s in evening]
        self.assertTrue(all(b - a == 20 for a, b in zip(minutes, minutes[1:])))
        # 12 placements tonight excluding the already-taken 21:30.
        self.assertGreaterEqual(len([s for s in evening if s != "21:30"]), 12)

    def test_php_allowlist_mirrors_config(self):
        php = (ROOT / "wordpress/genzone-secure-bridge/genzone-scheduling.php").read_text()
        block = re.search(r"function gzbr_rome_slots\(\)\s*\{(.*?)\n\}", php, re.S)
        self.assertIsNotNone(block)
        self.assertEqual(tuple(re.findall(r"\d\d:\d\d", block.group(1))), edition_slots(date(2026,12,16)))  # repo PHP = desired, advertised via ping once installed

    def test_evening_slots_validate_same_day(self):
        now = datetime(2026, 12, 16, 17, 0, tzinfo=ROME)
        for slot in ("17:30", "18:30", "21:30"):
            self.assertEqual(validate_schedule_rome("2026-12-16T%s:00" % slot, now).date(),
                             date(2026, 12, 16))
        for slot in ("18:10", "21:10", "21:50", "22:30"):  # desired, not installed
            with self.assertRaises(UnsafeScheduleSlot):
                validate_schedule_rome("2026-12-16T%s:00" % slot, now)
            self.assertEqual(validate_schedule_rome("2026-12-16T%s:00" % slot, now,
                             list(edition_slots(date(2026,12,16)))).date(), date(2026,12,16))

class FinaleFreshness(unittest.TestCase):
    NOW = datetime(2026, 12, 16, 20, 0, tzinfo=ROME)
    def test_manual_edition_real_old_date_passes(self):
        # Sanremo announcement 11/12, Alfabeto presentation 27/11: real
        # dates, reviewed today, event still live -> current tonight.
        self.assertTrue(verified_news(manual_doc("2026-12-11T22:20:18+01:00"), self.NOW))
        self.assertTrue(verified_news(manual_doc("2026-11-27"), self.NOW))
    def test_manual_edition_limits(self):
        # Source 2026-12-05 is >168h old (automatic gate closed) but
        # <=30d, so only a valid same-day manual edition can pass it;
        # that isolates each manual-edition limit below.
        self.assertTrue(verified_news(manual_doc("2026-12-05"), self.NOW))
        self.assertFalse(verified_news(manual_doc("2026-11-01"), self.NOW))  # >30d
        self.assertFalse(verified_news(manual_doc("2026-12-05", edition="2026-12-15"), self.NOW))
        self.assertFalse(verified_news(manual_doc("2026-12-05", reviewed="2026-12-15T10:00:00+01:00"), self.NOW))
        doc = manual_doc("2026-12-05")
        doc["approval_evidence"]["editorial_review"]["not_misleading"] = False
        self.assertFalse(verified_news(doc, self.NOW))
    def test_automatic_stale_still_blocked(self):
        # Allarga 17/12/2026: automatic gate is 168h, so 11/12 still
        # passes on 16/12 evening; beyond 168h it is blocked.
        doc = {"slug": "auto", "news_published_at": "2026-12-11T22:20:18+01:00"}
        self.assertTrue(verified_news(doc, self.NOW))
        doc = {"slug": "auto", "news_published_at": "2026-12-08T22:20:18+01:00"}
        self.assertFalse(verified_news(doc, self.NOW))
        fresh = {"slug": "auto", "news_published_at": "2026-12-16T12:00:00+01:00"}
        self.assertTrue(verified_news(fresh, self.NOW))

if __name__ == "__main__":
    unittest.main()
