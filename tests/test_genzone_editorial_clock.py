import sys,unittest
from datetime import datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_editorial_clock import budget_for,ROME
from genzone_daily_scheduler import elapsed_slots
class TestCatchup(unittest.TestCase):
    def at(self,h,m=0):return datetime(2026,11,26,h,m,tzinfo=ROME)
    def test_late_morning(self):
        self.assertEqual(budget_for(self.at(10,42),[]),(8,40))
        self.assertEqual(budget_for(self.at(10,42),[{"session":8,"budget":40}]),(None,0))
    def test_no_repeat(self):
        self.assertEqual(budget_for(self.at(8,45),[{"session":8,"budget":40}]),(None,0))
    def test_full_day_cap(self):
        self.assertEqual(budget_for(self.at(20),[{"session":h,"budget":b} for h,b in ((8,40),(9,12),(12,12),(15,12),(18,12))]),(None,0))
    def test_morning_advanced_and_compatible_ledger(self):
        self.assertEqual(budget_for(self.at(5,59),[]),(None,0))
        self.assertEqual(budget_for(self.at(6,17),[]),(8,40))
        self.assertEqual(budget_for(self.at(7,47),[{"session":8,"budget":40}]),(None,0))
        self.assertEqual(budget_for(self.at(9,17),[{"session":8,"budget":40}]),(None,0))
        self.assertEqual(budget_for(self.at(12,17),[{"session":8,"budget":40},{"session":9,"budget":12}]),(12,24))
        self.assertEqual(budget_for(self.at(18,17),[{"session":8,"budget":40},{"session":9,"budget":12},{"session":12,"budget":24}]),(18,12))
        self.assertEqual(budget_for(self.at(18,17),[{"session":8,"budget":40},{"session":12,"budget":24}]),(18,24))
    def test_december_reduced_budget(self):
        # Align with the configured session caps instead of a stale
        # hard-coded split. Regime (Luca, 22-23/12/2026): 8 articles/day,
        # 60 requests/day, sessions 06/12/18 Rome = ledger ids 8/12/18
        # with caps 24+20+16.
        # Clear the policy cache first: another test module in the same
        # process must not leak a different editions.json into this one.
        from genzone_edition_policy import daily_request_cap,editorial_sessions,publication_policy
        publication_policy.cache_clear()
        caps=editorial_sessions(datetime(2026,12,2).date())
        self.assertEqual(caps,((8,24),(12,20),(18,16)))
        prior=[]
        for h,(session,expected) in zip((6,12,18),caps):
            now=datetime(2026,12,2,h,17,tzinfo=ROME)
            self.assertEqual(budget_for(now,prior),(session,expected))
            prior.append({"session":session,"budget":expected})
        self.assertEqual(sum(r["budget"] for r in prior),daily_request_cap(now.date()))
        self.assertEqual(budget_for(now.replace(hour=21),prior),(None,0))
    def test_night(self):
        self.assertEqual(budget_for(self.at(2),[]),(None,0))
    def test_elapsed_slots(self):
        self.assertEqual(elapsed_slots(self.at(9,29)),0)
        self.assertEqual(elapsed_slots(self.at(9,59)),1)
        self.assertEqual(elapsed_slots(self.at(12,40)),5)
        self.assertEqual(elapsed_slots(self.at(21,55)),15)
        self.assertEqual(elapsed_slots(self.at(22,6)),0)

    def test_recovery_requires_verified_zero_evening_run(self):
        prior=[{"session":8,"budget":40,"run":1},{"session":12,"budget":24,"run":2},{"session":18,"budget":24,"run":3}]
        self.assertEqual(budget_for(self.at(19),prior),(None,0))
        self.assertEqual(budget_for(self.at(19),prior,{2}),(None,0))
        self.assertEqual(budget_for(self.at(19),prior,{3}),(20,24))
        recovered=prior+[{"session":20,"budget":24,"run":4}]
        self.assertEqual(budget_for(self.at(20),recovered,{3}),(None,0))
        with self.assertRaises(ValueError):budget_for(self.at(20),recovered)
    def test_zero_usage_proof_rejects_partial_or_consumed_report(self):
        from genzone_editorial_guard import verified_zero_report
        report={"mode":"daily","date":"2026-11-26","request_budget":24,"api_requests":0,"model_requests":{},"drafts":0,"published":0,"attempted":1,"skipped":[{}]}
        self.assertTrue(verified_zero_report(report,"2026-11-26",24))
        self.assertFalse(verified_zero_report({**report,"api_requests":1},"2026-11-26",24))
        self.assertFalse(verified_zero_report({"date":"2026-11-26","drafts":0},"2026-11-26",24))
        self.assertFalse(verified_zero_report(report,"2026-11-27",24))

    def test_early_repair_reallocates_existing_cap(self):
        from genzone_editorial_clock import early_repair_budget
        at=datetime(2026,12,3,11,0,tzinfo=ROME)
        prior=[{"session":8,"budget":24},{"session":12,"budget":20}]
        self.assertEqual(early_repair_budget(at,prior,True),(15,6))
        self.assertEqual(early_repair_budget(at,prior,False),(None,0))
        prior.append({"session":15,"budget":6})
        self.assertEqual(early_repair_budget(at,prior,True),(None,0))
        self.assertEqual(budget_for(at.replace(hour=18),prior),(18,10))
        self.assertEqual(sum(x["budget"] for x in prior)+10,60)

    def test_owner_advance_evening_uses_remaining_allowance_once(self):
        from genzone_editorial_clock import advance_evening_budget
        at=datetime(2026,12,3,11,15,tzinfo=ROME)
        prior=[{"session":8,"budget":24},{"session":12,"budget":20},{"session":15,"budget":6}]
        self.assertEqual(advance_evening_budget(at,prior,False),(None,0))
        self.assertEqual(advance_evening_budget(at,prior,True),(18,10))
        self.assertEqual(advance_evening_budget(at,prior[:1],True),(None,0))
        self.assertEqual(advance_evening_budget(at.replace(hour=2),prior,True),(None,0))
        prior.append({"session":18,"budget":10})
        self.assertEqual(advance_evening_budget(at,prior,True),(None,0))
        self.assertEqual(budget_for(at.replace(hour=18),prior),(None,0))
        self.assertEqual(sum(r["budget"] for r in prior),60)


class TestManualRecoveryBudget(unittest.TestCase):
    def test_existing_evening_only_once(self):
        from genzone_editorial_clock import manual_recovery_budget
        at=datetime(2026,12,4,17,21,tzinfo=ROME)
        prior=[{"session":8,"budget":24},{"session":12,"budget":20}]
        self.assertEqual(manual_recovery_budget(at,prior),(18,16))
        self.assertEqual(manual_recovery_budget(at.replace(hour=14),prior),(None,0))
        self.assertEqual(manual_recovery_budget(at,prior+[{"session":18,"budget":16}]),(None,0))
        self.assertEqual(manual_recovery_budget(at,[*prior,{"session":15,"budget":6}]),(18,10))
    def test_existing_midday_only_within_one_hour(self):
        from genzone_editorial_clock import manual_recovery_budget
        at=datetime(2026,12,4,11,30,tzinfo=ROME)
        prior=[{"session":8,"budget":24}]
        self.assertEqual(manual_recovery_budget(at,prior),(12,20))
        self.assertEqual(manual_recovery_budget(at.replace(hour=10),prior),(None,0))
        self.assertEqual(manual_recovery_budget(at.replace(hour=12),prior),(12,20))
        self.assertEqual(manual_recovery_budget(at.replace(hour=22),prior),(None,0))

    def test_partial_credit_keeps_failed_request_and_probe_counted(self):
        at=datetime(2026,12,5,20,45,tzinfo=ROME)
        prior=[{"session":8,"budget":24,"run":1},{"session":12,"budget":20,"run":2},{"session":18,"budget":16,"run":3}]
        self.assertEqual(budget_for(at,prior),(None,0))
        self.assertEqual(budget_for(at,prior,verified_unused_credits={3:14}),(20,14))
        recovered=prior+[{"session":20,"budget":14,"run":4}]
        self.assertEqual(budget_for(at,recovered,verified_unused_credits={3:14}),(None,0))
        with self.assertRaises(ValueError):budget_for(at,prior,verified_unused_credits={3:16})
        # 18/12/2026 retry ledger: a verified unused credit on the noon
        # session is valid too (same-session retry before 18:00); at 20:45
        # its window has closed, so it offers nothing instead of raising.
        self.assertEqual(budget_for(at,prior,verified_unused_credits={2:14}),(None,0))
        self.assertEqual(budget_for(at.replace(hour=13),prior[:2],verified_unused_credits={2:14}),(12,14))
        with self.assertRaises(ValueError):budget_for(at,recovered)
    def test_partial_credit_requires_exact_denial_report(self):
        from genzone_editorial_guard import verified_single_groq_denial
        report={"mode":"daily","date":"2026-12-05","request_budget":20,"api_requests":1,
                "model_requests":{"groq/openai/gpt-oss-120b":1},"gateway_errors":{"403":1},
                "gateway_stopped_status":403,"drafts":0,"approved":0,"published":0,
                "attempted":1,"skipped":[{"id":"test","reason":"gemini_403"}]}
        self.assertTrue(verified_single_groq_denial(report,"2026-12-05",20))
        self.assertFalse(verified_single_groq_denial({**report,"api_requests":2},"2026-12-05",20))
        self.assertFalse(verified_single_groq_denial({**report,"gateway_stopped_status":402},"2026-12-05",20))
        self.assertFalse(verified_single_groq_denial({**report,"approved":1},"2026-12-05",20))
        self.assertFalse(verified_single_groq_denial(report,"2026-12-06",20))

    def test_usage_proofs_extract_independently(self):
        import json
        from tempfile import TemporaryDirectory
        from genzone_editorial_guard import completed_zero_usage,verified_single_groq_denial
        report={"mode":"daily","date":"2026-12-05","request_budget":20,"api_requests":1,
                "model_requests":{"groq/openai/gpt-oss-120b":1},"gateway_errors":{"403":1},
                "gateway_stopped_status":403,"drafts":0,"approved":0,"published":0,
                "attempted":1,"skipped":[{"id":"test","reason":"gemini_403"}]}
        repo="owner/repo";rid=123;seen=[]
        def gh(*args):
            if args[0]=="api" and args[1].endswith("/123"):
                return json.dumps({"id":rid,"head_branch":"main","head_repository":{"full_name":repo},
                    "path":".github/workflows/genzone-gemini-editorial.yml","run_attempt":1,"status":"completed","conclusion":"failure"})
            if args[0]=="api":
                return json.dumps({"total_count":1,"jobs":[{"id":456,"name":"editorial-pilot","status":"completed","steps":[
                    {"name":"Gemini genera bozze e valida separatamente dossier ufficiali","conclusion":"failure"},
                    {"name":"Report actual draft and approval counts","conclusion":"success"}]}]})
            if args[:2]==("run","download"):
                dest=Path(args[-1])
                self.assertNotIn(dest,seen);seen.append(dest)
                (dest/"report.json").write_text(json.dumps(report))
                return ""
            return "GENZONE_GEMINI_EDITORIAL_REPORT: "+json.dumps(report)
        with TemporaryDirectory() as tmp:
            args=(gh,repo,{"run":rid,"budget":20},"2026-12-05",[(1,rid)],Path(tmp))
            self.assertFalse(completed_zero_usage(*args))
            self.assertTrue(completed_zero_usage(*args,verified_single_groq_denial))
            self.assertEqual(len(seen),2)
