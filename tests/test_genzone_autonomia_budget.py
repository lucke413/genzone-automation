"""Autonomia budget/sessioni (17 Dec 2026).

Diagnosis being locked in: on 16 Dec the guard printed
``NO NEW SESSION DUE reserved 76`` at the evening slot. 76 was the
*gross* ledger sum (24+20+16 pulled-forward evening, proved
zero-usage, +16 recovery spent earlier): net spend was the 60 cap,
and session 18 did not start because its allowance had already been
spent, not because budget was lost. These tests pin the hardened
behaviour: daily ledger reset, gross/credit/net accounting,
automatic zero-usage reclaim, scheduled sessions starting with no
manual flag, and pull-forward never borrowing tomorrow.
"""
import json
import sys
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from genzone_editorial_clock import (
    ROME, budget_for, ledger_summary, no_session_reason, pull_forward_budget)
from genzone_editorial_guard import completed_zero_usage, decide_session


def at(day, hour, minute=17):
    return datetime(2026, 12, day, hour, minute, tzinfo=ROME)


def entry(day, session, budget, run, **extra):
    return {"date": f"2026-12-{day:02d}", "session": session,
            "budget": budget, "run": run, **extra}


# Evening ledger shape recalculated on the 24/20/16 regime (22-23 Dec
# 2026, 8 articles/day): morning, noon, pulled-forward evening
# proved zero-usage (run 83), recovery spent earlier (run 84).
LEDGER_76 = [entry(16, 8, 24, 79), entry(16, 12, 20, 80),
             entry(16, 18, 16, 83), entry(16, 20, 16, 84)]


class Reserved76Diagnosis(unittest.TestCase):
    def test_gross_76_is_net_60_with_verified_credit(self):
        summary = ledger_summary(at(16, 18), LEDGER_76, {83})
        self.assertEqual(summary["gross_reserved"], 76)
        self.assertEqual(summary["verified_credit"], 16)
        self.assertEqual(summary["net_reserved"], 60)
        self.assertEqual(summary["daily_cap"], 60)
        self.assertEqual(summary["sessions_consumed"], [8, 12, 18, 20])

    def test_evening_does_not_repeat_after_recovery_spent(self):
        self.assertEqual(budget_for(at(16, 18), LEDGER_76, {83}), (None, 0))
        self.assertEqual(
            decide_session(at(16, 18), LEDGER_76, {83}, event_name="schedule"),
            (None, 0, False))
        self.assertEqual(no_session_reason(at(16, 18), LEDGER_76, {83}),
                         "all_sessions_and_recovery_consumed")

    def test_gross_over_cap_without_zero_proof_fails_closed(self):
        # No proof -> no credit -> ValueError; guard turns this into a
        # clean invalid_ledger no-op, never a spend and never a guess.
        with self.assertRaises(ValueError):
            budget_for(at(16, 18), LEDGER_76)
        with self.assertRaises(ValueError):
            decide_session(at(16, 18), LEDGER_76, event_name="schedule")


class DailyReset(unittest.TestCase):
    def test_next_morning_starts_fresh(self):
        self.assertEqual(budget_for(at(17, 6), []), (8, 24))
        self.assertEqual(
            decide_session(at(17, 6), [], event_name="schedule"),
            (8, 24, False))

    def test_yesterdays_ledger_never_blocks_today(self):
        # Even if yesterday's entries somehow leak into today's list,
        # the date filter resets the ledger.
        self.assertEqual(budget_for(at(17, 6), LEDGER_76, {83}), (8, 24))
        summary = ledger_summary(at(17, 6), LEDGER_76, {83})
        self.assertEqual(summary["gross_reserved"], 0)
        self.assertEqual(summary["net_reserved"], 0)

    def test_full_automatic_day_06_12_18_no_manual_flag(self):
        ledger = []
        for hour, session, budget in ((6, 8, 24), (12, 12, 20), (18, 18, 16)):
            got, amount, pulled = decide_session(
                at(17, hour), ledger, event_name="schedule")
            self.assertEqual((got, amount, pulled), (session, budget, False))
            ledger.append(entry(17, session, budget, 100 + session))
        self.assertEqual(sum(x["budget"] for x in ledger), 60)
        # Hourly cron keeps firing; nothing repeats, nothing overspends.
        for hour in (19, 20, 21):
            self.assertEqual(
                decide_session(at(17, hour), ledger, event_name="schedule"),
                (None, 0, False))
        self.assertEqual(no_session_reason(at(17, 19), ledger),
                         "daily_budget_exhausted_net")

    def test_waiting_reason_between_sessions(self):
        ledger = [entry(17, 8, 24, 101)]
        self.assertEqual(decide_session(at(17, 9), ledger,
                                        event_name="schedule"),
                         (None, 0, False))
        self.assertEqual(no_session_reason(at(17, 9), ledger),
                         "waiting_next_session_1200_rome")


class ZeroUsageReclaim(unittest.TestCase):
    def test_noon_zero_crash_retried_by_next_scheduled_run(self):
        ledger = [entry(17, 8, 24, 101), entry(17, 12, 20, 102)]
        self.assertEqual(
            decide_session(at(17, 13), ledger, {102}, event_name="schedule"),
            (12, 20, False))
        # Retry reserved: evening still gets its full 16 (net 44+16=60).
        ledger.append(entry(17, 12, 20, 103))
        self.assertEqual(budget_for(at(17, 18), ledger, {102}), (18, 16))
        summary = ledger_summary(at(17, 18), ledger, {102})
        self.assertEqual((summary["gross_reserved"],
                          summary["verified_credit"],
                          summary["net_reserved"]), (64, 20, 44))

    def test_evening_zero_crash_recovered_automatically_at_18(self):
        ledger = [entry(17, 8, 24, 101), entry(17, 12, 20, 102),
                  entry(17, 18, 16, 103)]
        self.assertEqual(
            decide_session(at(17, 19), ledger, {103}, event_name="schedule"),
            (20, 16, False))

    def test_pulled_forward_zero_reclaimed_without_manual_flag(self):
        # Evening pulled to 13:00, crashed pre-generation, proved zero:
        # the next *scheduled* run spends the credit; 18:00 no repeat.
        ledger = [entry(17, 8, 24, 101), entry(17, 12, 20, 102),
                  entry(17, 18, 16, 103, pulled_forward=True,
                        reserved_at=at(17, 13, 0).isoformat())]
        self.assertEqual(
            decide_session(at(17, 14), ledger, {103}, event_name="schedule"),
            (20, 16, False))
        ledger.append(entry(17, 20, 16, 104))
        self.assertEqual(budget_for(at(17, 18), ledger, {103}), (None, 0))

    def test_legacy_unmarked_zero_evening_waits_for_18_or_flag(self):
        # Entries written before the pulled_forward marker keep the
        # old, conservative timing.
        ledger = [entry(16, 8, 24, 79), entry(16, 12, 20, 80),
                  entry(16, 18, 16, 83)]
        self.assertEqual(budget_for(at(16, 14), ledger, {83}), (None, 0))
        self.assertEqual(no_session_reason(at(16, 14), ledger, {83}),
                         "zero_usage_recovery_at_1800_rome")
        self.assertEqual(
            pull_forward_budget(at(16, 14), ledger, {83}, True), (20, 16))

    def test_zero_proof_survives_summary_step_failure(self):
        report = {"mode": "daily", "date": "2026-12-17",
                  "request_budget": 16, "api_requests": 0,
                  "model_requests": {}, "drafts": 0, "published": 0,
                  "attempted": 1, "skipped": [{"reason": "pre_generation_failure"}]}
        repo = "owner/repo"; rid = 103

        def gh(*args):
            if args[0] == "api" and args[1].endswith("/103"):
                return json.dumps({"id": rid, "head_branch": "main",
                    "head_repository": {"full_name": repo},
                    "path": ".github/workflows/genzone-gemini-editorial.yml",
                    "run_attempt": 1, "status": "completed",
                    "conclusion": "failure"})
            if args[0] == "api":
                return json.dumps({"total_count": 1, "jobs": [
                    {"id": 7, "name": "editorial-pilot", "status": "completed",
                     "steps": [
                        {"name": "Scouting RSS (solo metadati)",
                         "conclusion": "failure"},
                        {"name": "Gemini genera bozze e valida separatamente dossier ufficiali",
                         "conclusion": "skipped"},
                        {"name": "Report actual draft and approval counts",
                         "conclusion": "failure"}]}]})
            if args[:2] == ("run", "download"):
                Path(args[-1], "report.json").write_text(json.dumps(report))
                return ""
            return "GENZONE_GEMINI_EDITORIAL_REPORT: " + json.dumps(report)

        with TemporaryDirectory() as tmp:
            self.assertTrue(completed_zero_usage(
                gh, repo, {"run": rid, "budget": 16}, "2026-12-17",
                [(1, rid)], Path(tmp)))


class PullForwardKeepsTomorrow(unittest.TestCase):
    def test_pull_forward_spends_today_only(self):
        ledger = [entry(17, 8, 24, 101), entry(17, 12, 20, 102)]
        self.assertEqual(
            decide_session(at(17, 13), ledger, event_name="workflow_dispatch",
                           pull_forward=True),
            (18, 16, True))
        ledger.append(entry(17, 18, 16, 103, pulled_forward=True,
                            reserved_at=at(17, 13, 0).isoformat()))
        # Scheduled evening does not repeat; late evening cannot pull
        # tomorrow's morning; tomorrow starts at the full 24.
        self.assertEqual(budget_for(at(17, 18), ledger), (None, 0))
        self.assertEqual(
            pull_forward_budget(at(17, 21), ledger, (), True), (None, 0))
        self.assertEqual(budget_for(at(18, 6), ledger), (8, 24))

    def test_schedule_event_ignores_pull_forward_flag(self):
        ledger = [entry(17, 8, 24, 101), entry(17, 12, 20, 102)]
        self.assertEqual(
            decide_session(at(17, 13), ledger, event_name="schedule",
                           pull_forward=True, manual_recovery=True),
            (None, 0, False))


class ManualRecoveryPrecheck(unittest.TestCase):
    def test_over_gross_ledger_defers_to_guard_instead_of_blocking(self):
        # available_editorial_session cannot verify zero-usage; with a
        # gross-76 ledger it must dispatch and let the guard reconcile,
        # not silently suppress automatic recovery all evening.
        import genzone_manual_recovery as mr

        def fake_check_output(cmd, **kw):
            if any("artifacts?name=" in str(x) for x in cmd):
                return "\n".join(f"{i}\t{x['run']}"
                                 for i, x in enumerate(LEDGER_76, 1))
            # gh run download: write that run's reservation.json
            rid = int(cmd[3]); dest = Path(cmd[-1])
            item = next(x for x in LEDGER_76 if x["run"] == rid)
            (dest / "reservation.json").write_text(json.dumps(
                {**item, "date": at(17, 6).date().isoformat()}))
            return ""

        with patch.object(mr.subprocess, "check_output", fake_check_output):
            self.assertTrue(mr.available_editorial_session(at(17, 18), "owner/repo"))


if __name__ == "__main__":
    unittest.main()
