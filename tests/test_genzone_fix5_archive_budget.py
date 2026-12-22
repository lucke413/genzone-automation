"""Fix5 (16 Dec 2026): WordPress archive timeout must not burn a session.

Run #80 crashed in archives() on a WordPress read timeout before generating
anything, yet the noon reservation stayed spent and run #81 was a no-op.
These tests pin: retry with backoff, fail-closed zero-usage report, and
reservation reclaim without double spending the 60/day budget.
"""
import importlib.util
import json
import sys
import tempfile
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

# Local partial checkouts may lack some sibling modules; stub only the
# missing ones so archives()/report logic can be exercised offline. In CI
# the real modules exist and are used.
for _name, _attrs in {
    "genzone_freellmapi": {"RouterClient": object},
    "genzone_multi_ai": {"TavilyDiscovery": object, "enabled": lambda: False},
    "genzone_adsense_archive": {"Body": object},
}.items():
    if importlib.util.find_spec(_name) is None:
        _mod = types.ModuleType(_name)
        for _k, _v in _attrs.items():
            setattr(_mod, _k, _v)
        sys.modules[_name] = _mod

import genzone_gemini_editorial as editorial
from genzone_editorial_clock import budget_for, ROME
from genzone_editorial_guard import verified_zero_report


class ArchiveRetryTests(unittest.TestCase):
    def test_transient_timeout_recovers_within_run(self):
        calls = {"n": 0}

        def flaky(params):
            calls["n"] += 1
            if calls["n"] < 3:
                raise TimeoutError("read timed out")
            return []

        audit = types.ModuleType("genzone_image_audit")
        audit.archive_inventory = lambda: {"used": set()}
        with mock.patch.object(editorial, "public_posts", flaky), \
             mock.patch.dict(sys.modules, {"genzone_image_audit": audit}), \
             mock.patch.object(editorial.time, "sleep", lambda s: None):
            titles, urls, photos = editorial.archives()
        self.assertEqual(calls["n"], 3)
        self.assertIsInstance(titles, list)

    def test_persistent_timeout_raises_archive_unavailable(self):
        def always_timeout(params):
            raise TimeoutError("read timed out")

        with mock.patch.object(editorial, "public_posts", always_timeout), \
             mock.patch.object(editorial.time, "sleep", lambda s: None):
            with self.assertRaises(editorial.ArchiveUnavailable):
                editorial.archives()

    def test_zero_usage_report_matches_guard_proof_and_preserves_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "drafts.json").write_text('[{"id": "keep"}]')
            (out / "approved.json").write_text('[{"slug": "keep"}]')
            report = editorial.write_zero_usage_report(
                out, "daily", 20, "wordpress_archive_unavailable")
            day = datetime.now(ROME).date().isoformat()
            self.assertTrue(verified_zero_report(report, day, 20))
            self.assertEqual(json.loads((out / "report.json").read_text()), report)
            # Checkpoint from the morning session must survive for the retry.
            self.assertEqual(json.loads((out / "drafts.json").read_text()),
                             [{"id": "keep"}])
            self.assertEqual(json.loads((out / "approved.json").read_text()),
                             [{"slug": "keep"}])


class ReservationReclaimTests(unittest.TestCase):
    # Shape recalculated on 24/20/16 (22-23 Dec 2026): morning 24
    # reserved, noon 20 reserved then crashed pre-generation (run 80),
    # daily cap 60.
    def at(self, h, m=0):
        return datetime(2026, 12, 16, h, m, tzinfo=ROME)

    def test_noon_crash_zero_usage_reclaims_same_session(self):
        prior = [{"session": 8, "budget": 24, "run": 79},
                 {"session": 12, "budget": 20, "run": 80}]
        self.assertEqual(budget_for(self.at(12, 30), prior), (None, 0))
        self.assertEqual(budget_for(self.at(12, 30), prior, {80}), (12, 20))

    def test_retry_does_not_double_spend_evening(self):
        prior = [{"session": 8, "budget": 24, "run": 79},
                 {"session": 12, "budget": 20, "run": 80},
                 {"session": 12, "budget": 20, "run": 82}]
        # Effective spend 24+20 = 44 of 60; evening still gets its full 16.
        self.assertEqual(budget_for(self.at(18, 5), prior, {80}), (18, 16))

    def test_duplicate_session_without_zero_proof_rejected(self):
        prior = [{"session": 8, "budget": 24, "run": 79},
                 {"session": 12, "budget": 20, "run": 80},
                 {"session": 12, "budget": 20, "run": 82}]
        with self.assertRaises(ValueError):
            budget_for(self.at(18, 5), prior)

    def test_old_crash_not_reclaimable_after_later_session(self):
        prior = [{"session": 8, "budget": 24, "run": 79},
                 {"session": 12, "budget": 20, "run": 80},
                 {"session": 18, "budget": 16, "run": 83}]
        self.assertEqual(budget_for(self.at(19), prior, {80}), (None, 0))


if __name__ == "__main__":
    unittest.main()
