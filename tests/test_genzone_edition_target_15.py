import json,sys,unittest
from datetime import date
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_edition_policy import daily_target,edition_slots,bridge_slots,schedulable_slots
ROOT=Path(__file__).resolve().parents[1]
class TestEditionTarget8(unittest.TestCase):
    def test_eight_daily_cap_supported_slots(self):
        self.assertEqual(daily_target(date(2026,12,16)),8)
        self.assertGreaterEqual(len(edition_slots(date(2026,12,16))),8)  # desired placements, cap stays 8
        # Only installed-bridge-accepted slots are schedulable until advertised.
        self.assertEqual(schedulable_slots(date(2026,12,16)),bridge_slots())
        self.assertEqual(len(bridge_slots()),15)
    def test_limits_agree(self):
        cfg=json.loads((ROOT/"config/editions.json").read_text())["publication"]
        self.assertEqual(cfg["max_articles_per_day"],8)
        self.assertEqual(cfg["continuity"]["daily_max"],8)
        self.assertEqual(cfg["gemini_pilot"]["max_drafts"],8)
        self.assertEqual(sum(cfg["current_news_policy"]["category_targets"].values()),8)
        # Existing free request budget is not increased by restoring the edition size.
        self.assertEqual(cfg["gemini_pilot"]["recovery"]["planned_scheduled_requests_max"],60)
    def test_workflow_and_recovery_limits(self):
        self.assertIn("inputs.limit || '8'",(ROOT/".github/workflows/genzone-gemini-editorial.yml").read_text())
        self.assertIn('"limit":"8"',(ROOT/"scripts/genzone_manual_recovery.py").read_text())
        self.assertIn('"mode": "schedule"',(ROOT/"scripts/genzone_editorial_watchdog.py").read_text())
if __name__=="__main__":unittest.main()
