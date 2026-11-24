"""Tests: Rome schedule, fail-closed publication queue and V18 contract."""
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from genzone_daily_scheduler import due_slot, load_queue, SLOTS, MAX_DAILY

class SchedulerTests(unittest.TestCase):
    def test_fifteen_slots_every_day(self):
        self.assertEqual(len(SLOTS),15)
        self.assertEqual(MAX_DAILY,15)
        self.assertEqual(len(set(SLOTS)),15)
        self.assertEqual(SLOTS[0],"09:30")
        self.assertEqual(SLOTS[-1],"21:30")

    def test_dst_rome_clock(self):
        # 08:30 UTC is 09:30 CET; 07:30 UTC is 09:30 CEST.
        self.assertEqual(due_slot(datetime(2026,11,24,8,30,tzinfo=timezone.utc)),"09:30")
        self.assertEqual(due_slot(datetime(2027,7,1,7,30,tzinfo=timezone.utc)),"09:30")
        self.assertEqual(due_slot(datetime(2026,11,24,20,30,tzinfo=timezone.utc)),"21:30")
        self.assertIsNone(due_slot(datetime(2026,11,24,7,15,tzinfo=timezone.utc)))

    def test_read_only_empty_queue(self):
        self.assertEqual(load_queue(),[])
        data=json.loads((ROOT/"editorial/approved/queue.json").read_text(encoding="utf-8"))
        self.assertEqual(data["articles"],[])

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
