"""Tests: Rome schedule, fail-closed publication queue and V18 contract."""
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from genzone_daily_scheduler import due_slot, load_queue, load_reserve, combined_queue, slot_occupied, published_rome, SLOTS, MAX_DAILY
from unittest.mock import patch
from tempfile import TemporaryDirectory

class SchedulerTests(unittest.TestCase):
    def test_slots_are_placements_cap_stays_fifteen(self):
        # Single source: config via edition policy; placements may
        # exceed the 15/day cap (evening catch-up), cap never grows.
        from genzone_edition_policy import bridge_slots
        self.assertEqual(SLOTS,bridge_slots())
        self.assertGreaterEqual(len(SLOTS),15)
        self.assertEqual(MAX_DAILY,15)
        self.assertEqual(len(set(SLOTS)),len(SLOTS))
        self.assertEqual(SLOTS[0],"09:30")
        self.assertEqual(SLOTS[-1],"21:30")  # accepted installed; desired 22:30 only if advertised

    def test_dst_rome_clock(self):
        # 08:30 UTC is 09:30 CET; 07:30 UTC is 09:30 CEST.
        self.assertEqual(due_slot(datetime(2026,11,24,8,30,tzinfo=timezone.utc)),"09:30")
        self.assertEqual(due_slot(datetime(2027,7,1,7,30,tzinfo=timezone.utc)),"09:30")
        self.assertEqual(due_slot(datetime(2026,11,24,20,30,tzinfo=timezone.utc)),"21:30")
        self.assertIsNone(due_slot(datetime(2026,11,24,7,15,tzinfo=timezone.utc)))

    def test_read_only_empty_queue(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"queue.json"
            path.write_text(json.dumps({"articles":[]}),encoding="utf-8")
            with patch("genzone_daily_scheduler.QUEUE",path):
                self.assertEqual(load_queue(),[])
            path.write_text(json.dumps({"articles":[{"manifest":"editorial/pilot/test.json"}]}),encoding="utf-8")
            with patch("genzone_daily_scheduler.QUEUE",path):
                with self.assertRaisesRegex(ValueError,"edition_date"):
                    load_queue()

    def test_reserve_priority_and_duplicate(self):
        daily=[{"slug":"news","priority":100}]
        reserve=[{"slug":"news","priority":1},{"slug":"guide","priority":2}]
        self.assertEqual([x["slug"] for x in combined_queue(daily,reserve)],["news","guide"])

    def test_expired_reserve_skipped_and_unapproved_blocked(self):
        now=datetime(2026,11,25,8,0,tzinfo=timezone.utc)
        with TemporaryDirectory() as tmp:
            root=Path(tmp);bank=root/"reserve.json"
            item={"manifest":"editorial/pilot/test.json","priority":1,"valid_from":"2026-10-01","valid_until":"2026-10-31","type":"evergreen"}
            bank.write_text(json.dumps({"articles":[item]}))
            with patch("genzone_daily_scheduler.RESERVE",bank),patch("genzone_daily_scheduler.ROOT",root):
                self.assertEqual(load_reserve(now),[])
                item["valid_from"]="2026-11-01";item["valid_until"]="2026-12-01"
                manifest=root/item["manifest"];manifest.parent.mkdir(parents=True)
                manifest.write_text(json.dumps({"site":"https://genzone.altervista.org","slug":"test","publication_authorized":False}))
                bank.write_text(json.dumps({"articles":[item]}))
                with self.assertRaisesRegex(ValueError,"approval"):load_reserve(now)
                with patch("genzone_publish_pilot.validate_pilot",return_value=True):
                    self.assertEqual(load_reserve(now)[0]["slug"],"test")

    def test_grace_period_does_not_overlap_next_slot(self):
        self.assertEqual(due_slot(datetime(2026,11,25,9,5,tzinfo=timezone.utc)),"09:30")
        self.assertIsNone(due_slot(datetime(2026,11,25,9,6,tzinfo=timezone.utc)))
        self.assertEqual(due_slot(datetime(2026,11,25,9,15,tzinfo=timezone.utc)),"10:15")

    def test_tolerant_reserve_skips_bad_entry(self):
        now=datetime(2026,11,25,8,0,tzinfo=timezone.utc)
        with TemporaryDirectory() as tmp:
            root=Path(tmp);bank=root/"reserve.json"
            item={"manifest":"editorial/pilot/test.json","priority":1,"valid_from":"2026-11-01","valid_until":"2026-12-01","type":"evergreen"}
            manifest=root/item["manifest"];manifest.parent.mkdir(parents=True)
            manifest.write_text(json.dumps({"site":"https://genzone.altervista.org","slug":"test"}))
            bank.write_text(json.dumps({"articles":[{"invalid":True},item]}))
            with patch("genzone_daily_scheduler.RESERVE",bank),patch("genzone_daily_scheduler.ROOT",root),patch("genzone_publish_pilot.validate_pilot",return_value=True):
                self.assertEqual(load_reserve(now,tolerant=True)[0]["slug"],"test")
                with self.assertRaises(ValueError):load_reserve(now)

    def test_slot_cannot_publish_twice(self):
        at=datetime(2026,11,25,8,45,tzinfo=timezone.utc)
        first=published_rome({"date_gmt":"2026-11-25T08:34:00"})
        earlier=published_rome({"date_gmt":"2026-11-25T07:59:00"})
        self.assertTrue(slot_occupied([first],at,"09:30"))
        self.assertFalse(slot_occupied([earlier],at,"09:30"))
        self.assertFalse(slot_occupied([first],at,"10:15"))

    def test_utc_publication_timestamp_in_summer(self):
        stamp=published_rome({"date_gmt":"2027-07-01T07:30:00"})
        self.assertEqual(stamp.strftime("%H:%M"),"09:30")
        with self.assertRaises(RuntimeError):
            published_rome({})

    def test_publisher_never_generates_unreviewed_news(self):
        script=(ROOT/"scripts/genzone_daily_scheduler.py").read_text(encoding="utf-8")
        self.assertIn("validate_pilot(doc)",script)
        self.assertIn("already_online(item",script)
        self.assertIn("GENZONE_BRIDGE_SECRET",script)
        self.assertIn("MAX_DAILY = 15",script)
        self.assertIn("editorial/pilot/",script)

    def test_new_module_packaged_not_independent_plugin(self):
        suite=(ROOT/"wordpress/altervista-suite/genzone-altervista-suite.php").read_text(encoding="utf-8")
        build=(ROOT/".github/workflows/build-genzone-altervista-suite.yml").read_text(encoding="utf-8")
        module=(ROOT/"wordpress/mu-plugins/genzone-v18-polish.php").read_text(encoding="utf-8")
        self.assertIn("genzone-v18-polish.php",suite)
        self.assertIn("genzone-v18-polish.php",build)
        self.assertIn("function gz18_post_extras",module)
        self.assertIn("function gz18_retire_managed_pages",module)
        self.assertIn("function gz18_social_hub_shortcode",module)
        self.assertNotIn("wp_update_post(",module)
        self.assertNotIn("wp_delete_post(",module)

if __name__=="__main__":
    unittest.main()
