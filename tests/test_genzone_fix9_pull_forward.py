"""Fix9: owner-authorized pull-forward of the next editorial session.

Regime (Luca, 22-23 Dec 2026): 8 articles/day, free budget 60/day,
session caps 24/20/16,
unchanged daily total. Anticipating the evening session must spend its own
allowance once, never extra quota, and the scheduled 18:00 run must
not repeat it.
"""
import sys,unittest
from datetime import datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))

from genzone_editorial_clock import ROME, budget_for, pull_forward_budget

DAY = (2026, 12, 16)


def at(hour, minute=0):
    return datetime(*DAY, hour, minute, tzinfo=ROME)


# Ledger at 12:55 on 24/20/16: morning 24 + noon 20 = 44 reserved.
PRIOR_44 = [
    {"session": 8, "budget": 24, "run": 1},
    {"session": 12, "budget": 20, "run": 2},
]


class PullForwardTests(unittest.TestCase):
    def test_evening_pulled_forward_once_within_daily_cap(self):
        session, budget = pull_forward_budget(at(12, 55), PRIOR_44, (), True)
        self.assertEqual((session, budget), (18, 16))
        self.assertLessEqual(44 + budget, 60)

    def test_scheduled_evening_does_not_run_again(self):
        ledger = PRIOR_44 + [{"session": 18, "budget": 16, "run": 3}]
        self.assertEqual(budget_for(at(18, 17), ledger), (None, 0))
        self.assertEqual(pull_forward_budget(at(18, 17), ledger, (), True), (None, 0))

    def test_without_flag_nothing_is_due(self):
        # Default scheduled/manual-recovery behaviour unchanged.
        self.assertEqual(budget_for(at(12, 55), PRIOR_44), (None, 0))
        self.assertEqual(pull_forward_budget(at(12, 55), PRIOR_44), (None, 0))
        self.assertEqual(pull_forward_budget(at(12, 55), PRIOR_44, (), False), (None, 0))

    def test_budget_beyond_sixty_refused(self):
        full = PRIOR_44 + [{"session": 18, "budget": 16, "run": 3}]
        self.assertEqual(sum(x["budget"] for x in full), 60)
        self.assertEqual(pull_forward_budget(at(13), full, (), True), (None, 0))
        over = [
            {"session": 8, "budget": 24, "run": 1},
            {"session": 12, "budget": 20, "run": 2},
            {"session": 15, "budget": 12, "run": 3},
            {"session": 9, "budget": 12, "run": 4},
        ]
        with self.assertRaises(ValueError):
            pull_forward_budget(at(13), over, (), True)

    def test_due_session_is_never_skipped(self):
        # Morning not yet reserved at 10:00: it is due, pull-forward
        # must not jump over it to the noon session.
        self.assertEqual(pull_forward_budget(at(10), [], (), True), (None, 0))
        self.assertEqual(budget_for(at(10), []), (8, 24))

    def test_next_session_only_and_outside_window(self):
        morning = [{"session": 8, "budget": 24, "run": 1}]
        self.assertEqual(pull_forward_budget(at(10), morning, (), True), (12, 20))
        self.assertEqual(pull_forward_budget(at(5), PRIOR_44, (), True), (None, 0))
        self.assertEqual(pull_forward_budget(at(22), PRIOR_44, (), True), (None, 0))


if __name__ == "__main__":
    unittest.main()
