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


class RecoveryPlanTests(unittest.TestCase):
    def setUp(self):
        from genzone_editorial_watchdog import ROME,WORKFLOW,PUBLISHER,SOCIAL
        self.now=datetime(2026,12,4,13,7,tzinfo=ROME)
        self.repo="owner/repo";self.ed=WORKFLOW;self.pub=PUBLISHER;self.social=SOCIAL
        self.names=(self.ed,self.pub,self.social)
    def row(self,workflow,created,updated=None,status="completed",conclusion="success"):
        return {"head_branch":"main","path":".github/workflows/"+workflow,"head_repository":{"full_name":self.repo},"created_at":self.now.replace(hour=created[0],minute=created[1]).isoformat(),"updated_at":self.now.replace(hour=(updated or created)[0],minute=(updated or created)[1]).isoformat(),"status":status,"conclusion":conclusion}
    def plan(self,ed=(),pub=(),social=()):
        from genzone_editorial_watchdog import recovery_plan
        return recovery_plan(self.now,self.repo,dict(zip(self.names,(ed,pub,social))))
    def test_missing_editorial_dispatch_only(self):
        self.assertEqual(self.plan(),[(self.ed,"scheduled editorial session missing")])
        self.assertEqual(self.plan([self.row(self.ed,(12,17),status="queued")]),[])
    def test_failed_editorial_not_replayed(self):
        self.assertEqual(self.plan([self.row(self.ed,(12,17),conclusion="failure")]),[])
    def test_missing_publisher_recovered_once(self):
        ed=[self.row(self.ed,(12,17),(12,30))]
        self.assertEqual(self.plan(ed),[(self.pub,"editorial completion did not trigger publisher")])
        self.assertEqual(self.plan(ed,[self.row(self.pub,(12,31),conclusion="failure")]),[])
        self.assertEqual(self.plan(ed,[self.row(self.pub,(12,31),status="in_progress")]),[])
    def test_missing_social_recovered_once(self):
        ed=[self.row(self.ed,(12,17),(12,30))]
        pub=[self.row(self.pub,(12,31),(12,40))]
        self.assertEqual(self.plan(ed,pub),[(self.social,"publisher completion did not trigger distribution")])
        self.assertEqual(self.plan(ed,pub,[self.row(self.social,(12,41))]),[])
        self.assertEqual(self.plan(ed,pub,[self.row(self.social,(12,41),conclusion="failure")]),[])
