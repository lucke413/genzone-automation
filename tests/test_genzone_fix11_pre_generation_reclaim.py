"""Fix11: offline-test import path + pre-generation crash reclaim.

Run #83 (16 Dec 2026) pulled the evening session forward (reserved
60/60), then the offline-test step failed importing
genzone_editorial_clock from the fix9 test (no scripts/ on sys.path;
the full verification suite masked it because earlier tests insert
the path in the same process). Zero AI calls, but no zero-usage
report existed, so the evening allowance looked burned.
"""
import json
import sys
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from genzone_editorial_clock import ROME, budget_for, pull_forward_budget
from genzone_editorial_guard import completed_pre_generation_failure

DAY = (2026, 12, 16)


def at(hour, minute=0):
    return datetime(*DAY, hour, minute, tzinfo=ROME)


# Real ledger after #83: 28 + 16 + 16 (pulled-forward evening) = 60.
LEDGER_83 = [
    {"session": 8, "budget": 28, "run": 79},
    {"session": 12, "budget": 16, "run": 80},
    {"session": 18, "budget": 16, "run": 83},
]


class PullForwardReclaim(unittest.TestCase):
    def test_verified_zero_evening_reclaimed_as_recovery(self):
        self.assertEqual(
            pull_forward_budget(at(13, 10), LEDGER_83, {83}, True), (20, 16))

    def test_without_zero_proof_no_reclaim(self):
        self.assertEqual(
            pull_forward_budget(at(13, 10), LEDGER_83, set(), True), (None, 0))

    def test_without_flag_no_reclaim(self):
        self.assertEqual(
            pull_forward_budget(at(13, 10), LEDGER_83, {83}, False), (None, 0))

    def test_recovery_reserved_blocks_evening_repeat(self):
        ledger = LEDGER_83 + [{"session": 20, "budget": 16, "run": 84}]
        self.assertEqual(budget_for(at(18, 17), ledger, {83}), (None, 0))
        self.assertEqual(
            pull_forward_budget(at(13, 30), ledger, {83}, True), (None, 0))


def fake_gh(gemini, test="failure", conclusion="failure", attempt=1):
    run = {"id": 83, "head_branch": "main",
           "head_repository": {"full_name": "lucke413/genzone-automation"},
           "path": ".github/workflows/genzone-gemini-editorial.yml",
           "run_attempt": attempt, "status": "completed",
           "conclusion": conclusion}
    steps = [{"name": "Test offline", "conclusion": test},
             {"name": "Scouting RSS (solo metadati)", "conclusion": "skipped"},
             {"name": "Gemini genera bozze e valida separatamente dossier ufficiali",
              "conclusion": gemini}]
    jobs = {"total_count": 1, "jobs": [
        {"name": "editorial-pilot", "status": "completed", "steps": steps}]}

    def gh(*args):
        if args[-1].endswith("/jobs?filter=latest&per_page=100"):
            return json.dumps(jobs)
        return json.dumps(run)
    return gh


class PreGenerationProof(unittest.TestCase):
    RES = {"session": 18, "budget": 16, "run": 83}

    def proof(self, gh):
        return completed_pre_generation_failure(
            gh, "lucke413/genzone-automation", self.RES, "2026-12-16")

    def test_run83_shape_accepted(self):
        self.assertTrue(self.proof(fake_gh("skipped")))

    def test_gemini_started_never_reclaimed(self):
        self.assertFalse(self.proof(fake_gh("failure")))
        self.assertFalse(self.proof(fake_gh("success")))

    def test_no_pre_ai_failure_rejected(self):
        self.assertFalse(self.proof(fake_gh("skipped", test="success")))

    def test_rerun_or_success_run_rejected(self):
        self.assertFalse(self.proof(fake_gh("skipped", attempt=2)))
        self.assertFalse(self.proof(fake_gh("skipped", conclusion="success")))


class WorkflowPath(unittest.TestCase):
    def test_offline_step_has_scripts_on_pythonpath(self):
        wf = (ROOT / ".github/workflows/genzone-gemini-editorial.yml").read_text()
        self.assertIn("PYTHONPATH: scripts", wf)
        self.assertIn("Zero-usage report on pre-generation failure", wf)


if __name__ == "__main__":
    unittest.main()
