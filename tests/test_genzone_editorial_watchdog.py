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
    # Watchdog policy since 18/12/2026 (see recovery_plan): a due
    # session completed >=30 min ago gets ONE guard retry-check dispatch
    # (the editorial guard owns budget/reservations and no-ops when
    # nothing is due); the publisher is dispatched in parallel when a
    # completed editorial produced no publisher attempt within 5 min.
    # Existing publisher/social attempts are never replayed, and the
    # social step is only dispatched when no earlier step is pending.
    # self.now is 13:07 Rome, due slot 12:00.
    def test_failed_editorial_guard_retry_check_not_replay(self):
        retry=(self.ed,"due session completed; guard retry-check")
        pub=(self.pub,"editorial completion did not trigger publisher")
        # Failed at 12:17, no publisher attempt: retry-check + publisher
        # (approved checkpoint/reserves may exist despite the failure).
        self.assertEqual(self.plan([self.row(self.ed,(12,17),conclusion="failure")]),[retry,pub])
        # Completed 17 min ago: no retry-check yet, publisher only.
        self.assertEqual(self.plan([self.row(self.ed,(12,40),(12,50),conclusion="failure")]),[pub])
        # Completed 2 min ago: neither gate reached, nothing dispatched.
        self.assertEqual(self.plan([self.row(self.ed,(13,0),(13,5),conclusion="failure")]),[])
    def test_missing_publisher_recovered_once(self):
        retry=(self.ed,"due session completed; guard retry-check")
        pub=(self.pub,"editorial completion did not trigger publisher")
        # Editorial done 17 min ago (retry-check not due): publisher only.
        self.assertEqual(self.plan([self.row(self.ed,(12,40),(12,50))]),[pub])
        # Editorial done 37 min ago: publisher in parallel with retry-check.
        ed=[self.row(self.ed,(12,17),(12,30))]
        self.assertEqual(self.plan(ed),[retry,pub])
        # An existing publisher attempt is never replayed; only the
        # independent editorial retry-check remains.
        self.assertEqual(self.plan(ed,[self.row(self.pub,(12,31),conclusion="failure")]),[retry])
        self.assertEqual(self.plan(ed,[self.row(self.pub,(12,31),status="in_progress")]),[retry])
    def test_missing_social_recovered_once(self):
        social=(self.social,"publisher completion did not trigger distribution")
        # Editorial done 22 min ago (no retry-check pending), publisher
        # succeeded 12 min ago with no social attempt: social dispatched.
        ed=[self.row(self.ed,(12,17),(12,45))]
        pub=[self.row(self.pub,(12,46),(12,55))]
        self.assertEqual(self.plan(ed,pub),[social])
        self.assertEqual(self.plan(ed,pub,[self.row(self.social,(12,56))]),[])
        self.assertEqual(self.plan(ed,pub,[self.row(self.social,(12,56),conclusion="failure")]),[])
        # While an editorial retry-check is pending the social step is
        # deferred to a later check, never dispatched in parallel.
        retry=(self.ed,"due session completed; guard retry-check")
        old_ed=[self.row(self.ed,(12,17),(12,30))]
        old_pub=[self.row(self.pub,(12,31),(12,40))]
        self.assertEqual(self.plan(old_ed,old_pub),[retry])
