import sys,unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_editorial_watchdog import stale,PATH
class WatchdogTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,11,27,10,tzinfo=timezone.utc)
        self.repo="owner/repo"
        self.run={"status":"in_progress","head_branch":"main","path":PATH,
                  "head_repository":{"full_name":self.repo},
                  "run_started_at":(self.now-timedelta(minutes=46)).isoformat()}
    def test_stale(self):
        self.assertTrue(stale(self.run,self.now,self.repo))
    def test_active_recent_or_waiting(self):
        self.assertFalse(stale({**self.run,"run_started_at":(self.now-timedelta(minutes=44)).isoformat()},self.now,self.repo))
        for status in ("pending","queued","completed","cancelled"):
            self.assertFalse(stale({**self.run,"status":status},self.now,self.repo))
    def test_no_other_workflows_or_branches(self):
        for key,value in (("path",".github/workflows/genzone-publish-now.yml"),("head_branch","test"),("head_repository",{"full_name":"other/repo"})):
            self.assertFalse(stale({**self.run,key:value},self.now,self.repo))
    def test_bad_time(self):
        self.assertFalse(stale({**self.run,"run_started_at":""},self.now,self.repo))
