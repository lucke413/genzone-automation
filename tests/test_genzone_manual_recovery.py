import sys,unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_manual_recovery import counts_from_inventory,choose_recovery,dispatch
from genzone_editorial_watchdog import WORKFLOW,PUBLISHER,SOCIAL,ROME

class ManualRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.repo="owner/repo"
        self.now=datetime(2026,12,4,17,21,tzinfo=ROME)
        self.rows={WORKFLOW:[],PUBLISHER:[],SOCIAL:[]}
    def active(self,workflow):
        return {"id":5,"status":"in_progress","head_branch":"main","path":".github/workflows/"+workflow,"head_repository":{"full_name":self.repo},"created_at":self.now.isoformat()}
    def test_counts_only_ordinary(self):
        self.assertEqual(counts_from_inventory({"ok":True,"rows":[{"kind":"ordinary","status":"publish"},{"kind":"ordinary","status":"future"},{"kind":"breaking","status":"publish"},{"kind":"ordinary","status":"draft"}]}),(1,1))
        with self.assertRaises(RuntimeError):counts_from_inventory({"ok":False,"rows":[]})
    def test_missing_articles_use_editorial(self):
        self.assertEqual(choose_recovery(self.now,1,1,10,self.rows,self.repo),(WORKFLOW,None))
    def test_running_editorial_not_restarted(self):
        self.rows[WORKFLOW]=[self.active(WORKFLOW)]
        self.assertEqual(choose_recovery(self.now,1,1,10,self.rows,self.repo),(None,self.rows[WORKFLOW][0]))
    def test_full_edition_or_night_repair_only(self):
        self.assertEqual(choose_recovery(self.now,5,5,10,self.rows,self.repo),(PUBLISHER,None))
        self.assertEqual(choose_recovery(self.now.replace(hour=23),1,1,10,self.rows,self.repo),(PUBLISHER,None))
    def test_active_publisher_not_restarted(self):
        self.rows[PUBLISHER]=[self.active(PUBLISHER)]
        self.assertEqual(choose_recovery(self.now,10,0,10,self.rows,self.repo),(None,self.rows[PUBLISHER][0]))
    def test_dispatch_only_allowed_workflows(self):
        with patch("genzone_manual_recovery.subprocess.run") as run:
            dispatch(self.repo,WORKFLOW)
            self.assertIn('"recover_now": true',run.call_args.kwargs["input"])
            with self.assertRaises(ValueError):dispatch(self.repo,"unrelated.yml")
            self.assertEqual(run.call_count,1)

    def test_publisher_uses_supported_manual_mode(self):
        with patch("genzone_manual_recovery.subprocess.run") as run:
            dispatch(self.repo,PUBLISHER)
            self.assertIn('"mode": "schedule"',run.call_args.kwargs["input"])

    def test_automatic_morning_checks_real_publication(self):
        from genzone_manual_recovery import choose_automatic_recovery
        now=self.now.replace(hour=9,minute=50)
        self.assertEqual(choose_automatic_recovery(now,0,0,10,self.rows,self.repo),(WORKFLOW,None))
        self.rows[WORKFLOW]=[{**self.active(WORKFLOW),"status":"completed","created_at":now.replace(hour=7).isoformat()}]
        # An earlier skipped run without a reservation is not a morning edition.
        self.assertEqual(choose_automatic_recovery(now,0,0,10,self.rows,self.repo,True),(WORKFLOW,None))
        self.assertEqual(choose_automatic_recovery(now,0,0,10,self.rows,self.repo,False),(PUBLISHER,None))
        self.rows[PUBLISHER]=[{**self.active(PUBLISHER),"status":"completed","created_at":now.replace(minute=40).isoformat()}]
        self.assertEqual(choose_automatic_recovery(now,0,0,10,self.rows,self.repo,False),(None,None))
        self.assertEqual(choose_automatic_recovery(now,1,9,10,self.rows,self.repo),(None,None))
    def test_automatic_does_not_duplicate_active_publisher(self):
        from genzone_manual_recovery import choose_automatic_recovery
        self.rows[PUBLISHER]=[self.active(PUBLISHER)]
        self.assertEqual(choose_automatic_recovery(self.now,0,0,10,self.rows,self.repo),(None,self.rows[PUBLISHER][0]))

    def test_manual_uses_publisher_when_no_unreserved_session(self):
        self.assertEqual(choose_recovery(self.now,0,0,10,self.rows,self.repo,False),(PUBLISHER,None))
    def test_manual_never_competes_with_active_publisher(self):
        self.rows[PUBLISHER]=[self.active(PUBLISHER)]
        self.assertEqual(choose_recovery(self.now,0,0,10,self.rows,self.repo,True),(None,self.rows[PUBLISHER][0]))
    def test_automatic_no_blind_editorial_dispatch_after_quota_reserved(self):
        from genzone_manual_recovery import choose_automatic_recovery
        now=self.now.replace(hour=9,minute=50)
        self.assertEqual(choose_automatic_recovery(now,0,0,10,self.rows,self.repo,False),(PUBLISHER,None))
    def test_ledger_lookup_fails_closed(self):
        from genzone_manual_recovery import available_editorial_session
        with patch("genzone_manual_recovery.subprocess.check_output",side_effect=RuntimeError("unavailable")):
            self.assertFalse(available_editorial_session(self.now,self.repo))

    def test_skipped_overnight_run_does_not_block_morning(self):
        from genzone_manual_recovery import choose_automatic_recovery
        now=self.now.replace(hour=8,minute=35)
        self.rows[WORKFLOW]=[{**self.active(WORKFLOW),"status":"completed","created_at":now.replace(hour=0,minute=15).isoformat()}]
        self.assertEqual(choose_automatic_recovery(now,0,0,10,self.rows,self.repo,True),(WORKFLOW,None))
    def test_recent_unreserved_attempt_has_cooldown(self):
        from genzone_manual_recovery import choose_automatic_recovery
        now=self.now.replace(hour=8,minute=35)
        self.rows[WORKFLOW]=[{**self.active(WORKFLOW),"status":"completed","created_at":now.replace(minute=25).isoformat()}]
        self.assertEqual(choose_automatic_recovery(now,0,0,10,self.rows,self.repo,True),(None,None))
