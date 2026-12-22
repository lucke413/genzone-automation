"""Mattina 18/12/2026: schedule 06 mai partito, dispatch ponte #94
fallito, 0 approvati. Scenario ricalcolato sul regime 24/20/16
(22-23/12/2026, 8 articoli/giorno): mattina 24 riservati, 19 usati,
credito inutilizzato 5, residuo 41 = 5 retry + 20 mezzogiorno + 16 sera.

Pin: ONE same-session retry capped at verified unused credit (5),
12:00/18:00 caps fully protected, net cap 60 unchanged, no retry on
terminal gateway stop / approved>0 / missing final report, watchdog
dispatches retry-check + publisher in parallel, external trigger
times. Run: PYTHONPATH=scripts python3 -m unittest discover -s tests
"""
import json, sys, unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from genzone_editorial_clock import ROME, budget_for, ledger_summary, no_session_reason
from genzone_editorial_guard import (decide_session, verified_unused_report,
                                     completed_unused_credit,
                                     chronological_reservations,
                                     first_true_reservation)
from genzone_editorial_watchdog import recovery_plan, WORKFLOW, PUBLISHER, SOCIAL

def at(hour, minute=17, day=18):
    return datetime(2026, 12, day, hour, minute, tzinfo=ROME)

def entry(session, budget, run, day=18):
    return {"date": f"2026-12-{day:02d}", "session": session,
            "budget": budget, "run": run}

# #94 shape on 24/20/16: morning reserved 24, used 19, 0 approved
# -> credit 5, residual 41 = 5 retry + 20 noon + 16 evening.
MORNING_94 = [entry(8, 24, 9401)]
CREDIT_94 = {9401: 5}

class MorningRetryBudget(unittest.TestCase):
    def test_retry_same_session_capped_at_unused_credit(self):
        self.assertEqual(budget_for(at(8, 30), MORNING_94, (), CREDIT_94), (8, 5))
        self.assertEqual(
            decide_session(at(8, 30), MORNING_94, (), CREDIT_94,
                           event_name="workflow_dispatch"),
            (8, 5, False))
        # Schedule event too: hourly cron / watchdog dispatch both work.
        self.assertEqual(
            decide_session(at(9, 17), MORNING_94, (), CREDIT_94,
                           event_name="schedule"), (8, 5, False))

    def test_residual_41_protects_noon_and_evening(self):
        summary = ledger_summary(at(8, 30), MORNING_94, (), CREDIT_94)
        self.assertEqual((summary["gross_reserved"], summary["verified_credit"],
                          summary["net_reserved"], summary["daily_cap"]),
                         (24, 5, 19, 60))  # residual 41 = 5 retry + 20 + 16
        ledger = MORNING_94 + [entry(8, 5, 9402)]  # retry reserved
        self.assertEqual(budget_for(at(12, 2), ledger, (), CREDIT_94), (12, 20))
        ledger.append(entry(12, 20, 9403))
        self.assertEqual(budget_for(at(18, 2), ledger, (), CREDIT_94), (18, 16))
        ledger.append(entry(18, 16, 9404))
        self.assertEqual(budget_for(at(19), ledger, (), CREDIT_94), (None, 0))
        summary = ledger_summary(at(19), ledger, (), CREDIT_94)
        self.assertEqual(summary["net_reserved"], 60)

    def test_no_credit_no_retry_waits_noon(self):
        # Approved>0 or full spend or no proof: old behaviour, no burn.
        self.assertEqual(budget_for(at(8, 30), MORNING_94), (None, 0))
        self.assertEqual(no_session_reason(at(8, 30), MORNING_94),
                         "waiting_next_session_1200_rome")
        self.assertEqual(budget_for(at(12, 2), MORNING_94), (12, 20))

    def test_retry_window_closes_at_next_session(self):
        # Stale morning credit must not delay noon.
        self.assertEqual(budget_for(at(12, 2), MORNING_94, (), CREDIT_94), (12, 20))
        # Noon partial credit retries before 18, protects evening.
        ledger = [entry(8, 24, 1), entry(12, 20, 2)]
        self.assertEqual(budget_for(at(13), ledger, (), {2: 6}), (12, 6))
        ledger.append(entry(12, 6, 3))
        self.assertEqual(budget_for(at(18, 2), ledger, (), {2: 6}), (18, 16))

    def test_one_retry_only_no_loop(self):
        ledger = MORNING_94 + [entry(8, 5, 9402)]
        with self.assertRaises(ValueError):  # credit on retry entry: invalid
            budget_for(at(9), ledger, (), {9402: 2})
        # Retry spent, no new credit: wait for noon, evening intact.
        self.assertEqual(budget_for(at(9), ledger, (), CREDIT_94), (None, 0))

    def test_invalid_credit_fails_closed(self):
        for bad in ({9401: 24}, {9401: 0}, {9999: 5}):
            with self.assertRaises(ValueError):
                budget_for(at(8, 30), MORNING_94, (), bad)

    def test_evening_partial_keeps_recovery_path(self):
        ledger = [entry(8, 24, 1), entry(12, 20, 2), entry(18, 16, 3)]
        self.assertEqual(budget_for(at(19), ledger, (), {3: 14}), (20, 14))

    def test_zero_usage_and_full_day_unchanged(self):
        ledger = []
        for hour, session, budget in ((6, 8, 24), (12, 12, 20), (18, 18, 16)):
            self.assertEqual(budget_for(at(hour), ledger), (session, budget))
            ledger.append(entry(session, budget, 100 + session))
        self.assertEqual(budget_for(at(8, 30), [entry(8, 24, 7)], {7}), (8, 24))

class UnusedReportProof(unittest.TestCase):
    def report(self, **kw):
        base = {"mode": "daily", "date": "2026-12-18", "request_budget": 24,
                "api_requests": 19, "approved": 0, "published": 0,
                "drafts": 0, "gateway_stopped_status": None}
        return {**base, **kw}
    def test_credit_is_unused_part(self):
        self.assertEqual(verified_unused_report(self.report(), "2026-12-18", 24), 5)
    def test_no_credit_cases(self):
        for kw in ({"approved": 1}, {"api_requests": 24}, {"api_requests": 0},
                   {"gateway_stopped_status": 429},
                   {"gateway_stopped_status": 403},
                   {"published": 1}, {"mode": "breaking"}):
            self.assertEqual(
                verified_unused_report(self.report(**kw), "2026-12-18", 24), 0, kw)
        checkpoint = {"date": "2026-12-18", "drafts": 3, "approved": 0}
        self.assertEqual(verified_unused_report(checkpoint, "2026-12-18", 24), 0)

    def test_completed_proof_success_or_failure_exact_report(self):
        report = self.report()
        for conclusion, gemini in (("failure", "failure"), ("success", "success")):
            def gh(*args, conclusion=conclusion, gemini=gemini):
                if args[0] == "api" and args[1].endswith("/9401"):
                    return json.dumps({"id": 9401, "head_branch": "main",
                        "head_repository": {"full_name": "o/r"},
                        "path": ".github/workflows/genzone-gemini-editorial.yml",
                        "run_attempt": 1, "status": "completed",
                        "conclusion": conclusion})
                if args[0] == "api":
                    return json.dumps({"total_count": 1, "jobs": [{"id": 7,
                        "name": "editorial-pilot", "status": "completed",
                        "steps": [{"name": "Gemini genera bozze e valida separatamente dossier ufficiali",
                                   "conclusion": gemini}]}]})
                if args[:2] == ("run", "download"):
                    Path(args[-1], "report.json").write_text(json.dumps(report))
                    return ""
                return "GENZONE_GEMINI_EDITORIAL_REPORT: " + json.dumps(report)
            with TemporaryDirectory() as tmp:
                self.assertEqual(completed_unused_credit(
                    gh, "o/r", {"run": 9401, "budget": 24},
                    "2026-12-18", [(1, 9401)], Path(tmp)), 5)

class WatchdogPlan(unittest.TestCase):
    repo = "owner/repo"
    def row(self, workflow, created, updated=None, status="completed",
            conclusion="success"):
        now = at(7, 7)
        fmt = lambda hm: now.replace(hour=hm[0], minute=hm[1]).isoformat()
        return {"head_branch": "main", "path": ".github/workflows/" + workflow,
                "head_repository": {"full_name": self.repo},
                "created_at": fmt(created), "updated_at": fmt(updated or created),
                "status": status, "conclusion": conclusion}
    def plan(self, now, ed=(), pub=(), social=()):
        return recovery_plan(now, self.repo,
                             {WORKFLOW: list(ed), PUBLISHER: list(pub),
                              SOCIAL: list(social)})
    def test_missing_morning_dispatch(self):
        self.assertEqual(self.plan(at(7, 7)),
                         [(WORKFLOW, "scheduled editorial session missing")])
    def test_failed_94_retry_and_publisher_parallel(self):
        ed = [self.row(WORKFLOW, (6, 2), (6, 35), conclusion="failure")]
        self.assertEqual(self.plan(at(7, 7), ed),
                         [(WORKFLOW, "due session completed; guard retry-check"),
                          (PUBLISHER, "editorial completion did not trigger publisher")])
    def test_no_retry_while_active_or_recent(self):
        active = [self.row(WORKFLOW, (6, 2), status="in_progress")]
        self.assertEqual(self.plan(at(7, 7), active), [])
        recent = [self.row(WORKFLOW, (6, 40), (6, 55), conclusion="failure")]
        # Publisher immediate; editorial retry only after 30 min cooldown.
        self.assertEqual(self.plan(at(7, 7), recent),
                         [(PUBLISHER, "editorial completion did not trigger publisher")])
    def test_publisher_attempt_never_replayed(self):
        ed = [self.row(WORKFLOW, (6, 2), (6, 30))]
        pub = [self.row(PUBLISHER, (6, 31), (6, 40), conclusion="failure")]
        plan = self.plan(at(7, 7), ed, pub)
        self.assertNotIn(PUBLISHER, [w for w, _ in plan])

class RetryDiedInTests18Dec(unittest.TestCase):
    """#94 shape on 24/20/16: 24 used19 credit5; #95 retry5 died in
    offline tests; #96 log gross29 credit5 net24 consumed[8].
    Root cause: completed_pre_generation_failure referenced undefined
    `conclusions` (NameError swallowed) so #95 zero-usage never proved,
    and clock treated any second reservation as consuming the retry."""
    prior=[{"date":"2026-12-18","session":8,"budget":24,"run":94},
           {"date":"2026-12-18","session":8,"budget":5,"run":95}]
    def test_reproduces_96_log_without_zero_proof(self):
        summary=ledger_summary(at(9,30),self.prior,(),{94:5})
        self.assertEqual((summary["gross_reserved"],summary["verified_credit"],
                          summary["net_reserved"],summary["sessions_consumed"]),
                         (29,5,24,[8]))
        self.assertEqual(budget_for(at(9,30),self.prior,(),{94:5}),(None,0))
    def test_zero_usage_retry_reoffered_budget5(self):
        self.assertEqual(budget_for(at(9,30),self.prior,(95,),{94:5}),(8,5))
        summary=ledger_summary(at(9,30),self.prior,(95,),{94:5})
        self.assertEqual((summary["verified_credit"],summary["net_reserved"],
                          summary["sessions_consumed"]),(10,19,[]))
    def test_paid_retry_still_only_once(self):
        prior=self.prior+[{"date":"2026-12-18","session":8,"budget":5,"run":97}]
        self.assertEqual(budget_for(at(9,30),prior,(95,),{94:5}),(None,0))
        summary=ledger_summary(at(9,30),prior,(95,),{94:5})
        self.assertEqual((summary["gross_reserved"],summary["net_reserved"]), (34,24))
    def test_pre_generation_proof_no_nameerror(self):
        import genzone_editorial_guard as guard, json as _json
        def gh(*args):
            if args[0]=="api" and "/jobs" in args[1]:
                return _json.dumps({"total_count":1,"jobs":[{"name":"editorial-pilot",
                    "status":"completed","steps":[
                    {"name":"Test offline","conclusion":"failure"},
                    {"name":"Gemini genera bozze e valida separatamente dossier ufficiali",
                     "conclusion":"skipped"}]}]})
            return _json.dumps({"id":95,"head_branch":"main",
                "head_repository":{"full_name":"o/r"},
                "path":".github/workflows/genzone-gemini-editorial.yml",
                "run_attempt":1,"status":"completed","conclusion":"failure"})
        self.assertTrue(guard.completed_pre_generation_failure(
            gh,"o/r",{"run":95,"budget":5},"2026-12-18"))
    def test_watchdog_schedule_spacing(self):
        text=(ROOT/"scripts/genzone_editorial_watchdog.py").read_text()
        self.assertIn('"mode": "schedule"',text)


class Retry2Ordering97(unittest.TestCase):
    """#97: ZERO AI USAGE RECONCILED #95 credit5, then NO NEW SESSION
    gross29 verified_credit5 net24 consumed[8]. Expected credit10
    (5 unused #94 + 5 zero #95) and retry budget5. Cause: guard
    first_by_session setdefault over artifact discovery order picked
    #95 (newest first, already verified zero) and never checked #94;
    clock likewise assumed caller order was chronological."""
    # Discovery order as returned by the artifacts API: newest first.
    reversed_ledger=[entry(8,5,95),entry(8,24,94)]
    def test_chronological_sort_and_first_true(self):
        self.assertEqual([d["run"] for d in
                          chronological_reservations(self.reversed_ledger)],
                         [94,95])
        self.assertEqual(first_true_reservation(
            self.reversed_ledger,8,{95})["run"],94)
        # All verified zero: no true reservation, no unused check.
        self.assertIsNone(first_true_reservation(self.reversed_ledger,8,{94,95}))
    def test_97_fixed_credit10_retry5_any_order(self):
        for ledger in (self.reversed_ledger,list(reversed(self.reversed_ledger))):
            self.assertEqual(budget_for(at(9,45),ledger,(95,),{94:5}),(8,5))
            summary=ledger_summary(at(9,45),ledger,(95,),{94:5})
            self.assertEqual((summary["gross_reserved"],
                              summary["verified_credit"],
                              summary["net_reserved"],
                              summary["sessions_consumed"]),
                             (29,10,19,[]))
    def test_paid_retry_once_then_noon_evening_protected(self):
        ledger=[entry(8,5,97),entry(8,5,95),entry(8,24,94)]  # reversed
        self.assertEqual(budget_for(at(10),ledger,(95,),{94:5}),(None,0))
        summary=ledger_summary(at(10),ledger,(95,),{94:5})
        self.assertEqual((summary["gross_reserved"],summary["verified_credit"],
                          summary["net_reserved"],summary["sessions_consumed"]),
                         (34,10,24,[8]))
        self.assertEqual(budget_for(at(12,2),ledger,(95,),{94:5}),(12,20))
        ledger.append(entry(12,20,98))
        self.assertEqual(budget_for(at(18,2),ledger,(95,),{94:5}),(18,16))
        ledger.append(entry(18,16,99))
        self.assertEqual(ledger_summary(at(19),ledger,(95,),{94:5})
                         ["net_reserved"],60)
    def test_partial_only_first_true_never_on_paid_retry(self):
        # Zero-usage first, true second: credit belongs to the true one.
        ledger=[entry(8,24,2),entry(8,24,1)]
        self.assertEqual(budget_for(at(9),ledger,(1,),{2:5}),(8,5))
        # Credit on the paid retry after a partial owner: invalid.
        ledger=[entry(8,24,94),entry(8,5,95),entry(8,5,97)]
        with self.assertRaises(ValueError):
            budget_for(at(10),ledger,(95,),{97:2})
        # Credit on a later true reservation after an earlier true one.
        with self.assertRaises(ValueError):
            budget_for(at(10),[entry(8,24,94),entry(8,5,95)],(),{95:2})
    def _gh(self,report,marker_reports=None,artifact_rows=((1,94),),
            conclusion="failure",gemini="failure"):
        def gh(*args):
            if args[0]=="api" and args[1].endswith("/94"):
                return json.dumps({"id":94,"head_branch":"main",
                    "head_repository":{"full_name":"o/r"},
                    "path":".github/workflows/genzone-gemini-editorial.yml",
                    "run_attempt":1,"status":"completed",
                    "conclusion":conclusion})
            if args[0]=="api":
                return json.dumps({"total_count":1,"jobs":[{"id":7,
                    "name":"editorial-pilot","status":"completed",
                    "steps":[{"name":"Gemini genera bozze e valida separatamente dossier ufficiali",
                               "conclusion":gemini}]}]})
            if args[:2]==("run","download"):
                Path(args[-1],"report.json").write_text(json.dumps(report))
                return ""
            markers=marker_reports if marker_reports is not None else [report]
            return "\n".join("GENZONE_GEMINI_EDITORIAL_REPORT: "+json.dumps(m)
                             for m in markers)
        return gh
    def _report(self,**kw):
        base={"mode":"daily","date":"2026-12-18","request_budget":24,
              "api_requests":19,"approved":0,"published":0,"drafts":0,
              "gateway_stopped_status":None}
        return {**base,**kw}
    def _credit_and_log(self,gh,rows=((1,94),)):
        import contextlib,io
        out=io.StringIO()
        with TemporaryDirectory() as tmp,contextlib.redirect_stdout(out):
            credit=completed_unused_credit(gh,"o/r",{"run":94,"budget":24},
                                           "2026-12-18",list(rows),Path(tmp))
        return credit,out.getvalue()
    def test_94_proof_ok_credit5(self):
        credit,log=self._credit_and_log(self._gh(self._report()))
        self.assertEqual(credit,5)
        self.assertNotIn("USAGE PROOF FAILED",log)
    def test_proof_failure_reasons_logged_fail_closed(self):
        cases=[
            (self._gh(self._report(gateway_stopped_status=429)),
             ((1,94),),"reason=gateway_stop_429"),
            (self._gh(self._report(approved=1)),
             ((1,94),),"reason=report_approved_not_zero"),
            (self._gh(self._report(api_requests=24)),
             ((1,94),),"reason=report_api_requests_not_below_budget"),
            (self._gh(self._report()),((1,94),(2,94)),
             "reason=drafts_artifact_count_not_1 count=2"),
            (self._gh(self._report()),(),
             "reason=drafts_artifact_count_not_1 count=0"),
            (self._gh(self._report(),marker_reports=[]),
             ((1,94),),"reason=final_marker_count_not_1 count=0"),
            (self._gh(self._report(),
                      marker_reports=[self._report(),self._report()]),
             ((1,94),),"reason=final_marker_count_not_1 count=2"),
            (self._gh(self._report(),
                      marker_reports=[self._report(api_requests=18)]),
             ((1,94),),
             "reason=final_marker_report_mismatch differing_keys=['api_requests']"),
            (self._gh(self._report(),conclusion="cancelled"),
             ((1,94),),"reason=run_conclusion_not_allowed"),
        ]
        for gh,rows,expected in cases:
            credit,log=self._credit_and_log(gh,rows)
            self.assertEqual(credit,0,expected)
            self.assertIn("USAGE PROOF FAILED: purpose=unused run=94",log)
            self.assertIn(expected,log)

if __name__ == "__main__":
    unittest.main()
