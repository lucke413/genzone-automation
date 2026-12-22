"""Regressione dedupe definitivo publisher 17/12/2026.

Casi reali: Cinzia/Marco programmato con stesso titolo del pubblicato
id 723; Young People programmato due volte 18:10/18:30 (tenere il
primo). Mai rimuovere un pubblicato.
"""
import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from genzone_dedupe import (check_candidate, load_dedupe_rows, normalize_title,
                            plan_removals, slug_base)
import genzone_dedupe_cleanup as cleanup

CINZIA = "Cinzia e Marco, la lite in diretta scuote il pomeriggio televisivo"
YOUNG = "Young People, il nuovo format dei giovani debutta in prima serata"


def row(id, slug, title, status, rome, focus=None):
    return {"id": id, "slug": slug, "title": title, "status": status,
            "rome": rome, "focus_keyword": focus}


class NormalizeTests(unittest.TestCase):
    def test_accents_punctuation_entities_case(self):
        self.assertEqual(normalize_title("Città: l&rsquo;Élite,  DAVVERO?!"),
                         "citta l elite davvero")
        self.assertEqual(slug_base("storia-qualunque-2"), "storia-qualunque")
        self.assertEqual(slug_base("storia-qualunque-v3"), "storia-qualunque")


class PreSchedulingTests(unittest.TestCase):
    def test_cinzia_scheduled_copy_of_published_723_blocked(self):
        rows = [row(723, "cinzia-marco-lite", CINZIA, "publish", "2026-12-17T11:00:00")]
        cand = {"slug": "cinzia-marco-lite-pomeriggio", "title": CINZIA.upper() + "!"}
        match = check_candidate(cand, rows)
        self.assertEqual(match["reason"], "title")
        self.assertEqual(match["keeper"]["id"], 723)

    def test_young_people_second_scheduled_blocked(self):
        rows = [row(801, "young-people-format", YOUNG, "future", "2026-12-17T18:10:00")]
        cand = {"slug": "young-people-format-serata", "title": YOUNG}
        self.assertEqual(check_candidate(cand, rows)["keeper"]["rome"],
                         "2026-12-17T18:10:00")

    def test_slug_and_slug_base_variant(self):
        rows = [row(1, "storia-qualunque", "Titolo uno due tre quattro cinque",
                    "future", "2026-12-17T18:10:00")]
        self.assertEqual(check_candidate(
            {"slug": "storia-qualunque", "title": "Altro titolo del tutto diverso qui"},
            rows)["reason"], "slug")
        self.assertIsNotNone(check_candidate(
            {"slug": "storia-qualunque-2", "title": "Titolo uno due tre quattro cinque"},
            rows))

    def test_topic_similar_reworded_title(self):
        rows = [row(2, "a", "Sanremo 2026, Carlo Conti annuncia i cantanti in gara",
                    "publish", "2026-12-15T10:00:00")]
        cand = {"slug": "b", "title": "Carlo Conti annuncia i cantanti in gara a Sanremo 2026"}
        self.assertEqual(check_candidate(cand, rows)["reason"], "topic_title")

    def test_different_numbers_are_different_stories(self):
        rows = [row(3, "a", "Serie A, la Juventus vince 2 a 0 contro il Milan",
                    "publish", "2026-12-16T10:00:00")]
        cand = {"slug": "b", "title": "Serie A, la Juventus vince 3 a 1 contro il Milan"}
        self.assertIsNone(check_candidate(cand, rows))

    def test_same_category_different_topic_allowed(self):
        rows = [row(4, "a", "Amici, Riccardo e Lollo tra gara e compiti in casetta",
                    "publish", "2026-12-17T10:00:00")]
        cand = {"slug": "b", "title": "Bake Off, la Battenberg di Mary Berry in finale"}
        self.assertIsNone(check_candidate(cand, rows))

    def test_focus_topic_exact_with_similar_title(self):
        rows = [row(5, "a", "Cinzia e Marco, lite in diretta nel pomeriggio tv",
                    "future", "2026-12-17T19:00:00", focus="Cinzia Marco lite")]
        cand = {"slug": "b", "title": "Lite in diretta nel pomeriggio tv tra Cinzia e Marco",
                "focus_keyword": "cinzia marco lite"}
        self.assertIsNotNone(check_candidate(cand, rows))


class RemovalPlanTests(unittest.TestCase):
    def test_cinzia_plan_removes_scheduled_keeps_published_723(self):
        rows = [row(723, "cinzia-marco", CINZIA, "publish", "2026-12-17T11:00:00"),
                row(790, "cinzia-marco-2", CINZIA, "future", "2026-12-17T20:10:00")]
        plan = plan_removals(rows)
        self.assertEqual([(p["remove"]["id"], p["keeper"]["id"], p["reason"]) for p in plan],
                         [(790, 723, "duplicate_of_published")])

    def test_young_people_plan_keeps_1810_removes_1830(self):
        rows = [row(802, "young-people-2", YOUNG, "future", "2026-12-17T18:30:00"),
                row(801, "young-people", YOUNG, "future", "2026-12-17T18:10:00")]
        plan = plan_removals(rows)
        self.assertEqual([(p["remove"]["id"], p["keeper"]["id"]) for p in plan],
                         [(802, 801)])

    def test_never_removes_published_or_draft(self):
        rows = [row(1, "a", CINZIA, "publish", "2026-12-17T10:00:00"),
                row(2, "b", CINZIA, "publish", "2026-12-17T12:00:00"),
                row(3, "c", CINZIA, "draft", "2026-12-17T18:00:00"),
                row(4, "d", CINZIA, "trash", "2026-12-17T19:00:00")]
        self.assertEqual(plan_removals(rows), [])

    def test_published_keeper_even_if_future_is_earlier(self):
        rows = [row(9, "a", YOUNG, "future", "2026-12-17T09:30:00"),
                row(723, "b", YOUNG, "publish", "2026-12-17T11:00:00")]
        plan = plan_removals(rows)
        self.assertEqual((plan[0]["remove"]["id"], plan[0]["keeper"]["id"]), (9, 723))


class LoadRowsTests(unittest.TestCase):
    def test_bridge_rows_authoritative(self):
        rows, src = load_dedupe_rows(
            "s", {"dedupe_revision": 1}, None,
            lambda *a, **k: {"ok": True, "rows": [{"slug": "x"}]})
        self.assertEqual((rows, src), ([{"slug": "x"}], "bridge"))

    def test_fallback_public_catches_published_title(self):
        inv = {"rows": [], "pending": [{"slug": "cinzia-marco-2", "status": "future"}]}
        public = lambda: [row(723, "cinzia-marco", CINZIA, "publish", None)]
        rows, src = load_dedupe_rows("s", {}, inv, lambda *a, **k: {}, public)
        self.assertIn("scheduled titles unknown", src)
        cand = {"slug": "altro", "title": CINZIA}
        self.assertEqual(check_candidate(cand, rows)["keeper"]["id"], 723)

    def test_degraded_never_raises(self):
        def boom():
            raise RuntimeError("rete giu")
        rows, _ = load_dedupe_rows("s", {"dedupe_revision": 1}, {"rows": [], "pending": []},
                                   lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x")),
                                   boom)
        self.assertEqual(rows, [])


class CleanupTests(unittest.TestCase):
    ROWS = [row(723, "cinzia-marco", CINZIA, "publish", "2026-12-17T11:00:00"),
            row(790, "cinzia-marco-2", CINZIA, "future", "2026-12-17T20:10:00"),
            row(801, "young-people", YOUNG, "future", "2026-12-17T18:10:00"),
            row(802, "young-people-2", YOUNG, "future", "2026-12-17T18:30:00")]

    def fake(self, calls, backup=None):
        def request_fn(endpoint, payload, secret, timeout=25):
            calls.append((endpoint, payload))
            if endpoint == "ping":
                return {"ok": True, "dedupe_revision": 1}
            if endpoint == "dedupe-inventory":
                return {"ok": True, "rows": self.ROWS}
            if endpoint == "dedupe-remove-scheduled":
                # backup must already exist before the destructive call
                self.assertTrue(backup and Path(backup).is_file())
                return {"ok": True, "removed_ids": payload["ids"],
                        "keepers": [{"id": 723, "status": "publish", "slug": "cinzia-marco"}]}
            raise AssertionError(endpoint)
        return request_fn

    def args(self, **kw):
        base = dict(mode="dry-run", ids="", confirm="", backup="",
                    title_contains="", keeper_id=None)
        base.update(kw)
        return argparse.Namespace(**base)

    def test_dry_run_writes_nothing(self):
        calls = []
        self.assertEqual(cleanup.run(self.args(), self.fake(calls), secret="s"), 0)
        self.assertNotIn("dedupe-remove-scheduled", [c[0] for c in calls])

    def test_apply_with_backup_and_exact_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            backup = str(Path(tmp) / "backup.json")
            calls = []
            rc = cleanup.run(self.args(mode="apply", ids="790,802",
                                       confirm=cleanup.CONFIRM, backup=backup),
                             self.fake(calls, backup), secret="s")
            self.assertEqual(rc, 0)
            saved = json.loads(Path(backup).read_text())
            self.assertEqual([p["remove"]["id"] for p in saved["plan"]], [790, 802])
            self.assertEqual([p["keeper"]["id"] for p in saved["plan"]], [723, 801])

    def test_apply_refuses_published_id_and_missing_confirm(self):
        calls = []
        with self.assertRaises(RuntimeError):
            cleanup.run(self.args(mode="apply", ids="723", confirm=cleanup.CONFIRM),
                        self.fake(calls), secret="s")
        with self.assertRaises(RuntimeError):
            cleanup.run(self.args(mode="apply", ids="790", confirm=""),
                        self.fake(calls), secret="s")
        self.assertNotIn("dedupe-remove-scheduled", [c[0] for c in calls])

    def test_old_bridge_refused_before_any_write(self):
        calls = []
        old = lambda *a, **k: {"ok": True}
        with self.assertRaises(RuntimeError):
            cleanup.run(self.args(), old, secret="s")


class WiringTests(unittest.TestCase):
    def read(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_schedulers_check_before_pilot_subprocess(self):
        for rel in ("scripts/genzone_native_scheduler.py",
                    "scripts/genzone_daily_scheduler.py"):
            src = self.read(rel)
            self.assertIn("DEDUPE INDEX", src)
            self.assertLess(src.index("dedupe_skip(doc,dedupe_rows)"),
                            src.index("genzone_publish_pilot.py"))

    def test_pilot_guard_before_uploads_and_exit26(self):
        # Dedupe guard lives in the schedulers before the pilot subprocess
        # (see test_schedulers_check_before_pilot_subprocess); the pilot
        # itself keeps the bridge duplicate rejection handling.
        src = self.read("scripts/genzone_publish_pilot.py")
        self.assertIn("gzbr_duplicate", src)
        # is_bridge_candidate_rejected: HTTP 409 + gzbr_duplicate -> exit 26
        self.assertIn('"gzbr_duplicate" in text', src)

    def test_bridge_client_endpoints(self):
        src = self.read("scripts/genzone_bridge.py")
        self.assertIn('"dedupe-inventory"', src)
        self.assertIn('"dedupe-remove-scheduled"', src)

    def test_php_guard_trash_only_future_never_delete(self):
        php = self.read("wordpress/genzone-secure-bridge/genzone-dedupe.php")
        for required in ("/dedupe-inventory", "/dedupe-remove-scheduled",
                         "gzbr_validate_signature", "wp_trash_post($id)",
                         "get_post_status($id) !== 'future'",
                         "_gzbr_dedupe_backup", "wp_clear_scheduled_hook",
                         "gzbr_duplicate_topic", "'status' => 409"):
            self.assertIn(required, php)
        self.assertNotIn("wp_delete_post", php)
        main = self.read("wordpress/genzone-secure-bridge/genzone-secure-bridge.php")
        self.assertIn("'dedupe_revision'=>1", main)
        self.assertIn("genzone-dedupe.php", main)
        self.assertLess(main.index("gzbr_dedupe_guard($doc)"),
                        main.index("wp_insert_post("))
        sched = self.read("wordpress/genzone-secure-bridge/genzone-scheduling.php")
        self.assertIn("'title'=>$post->post_title", sched)

    def test_photo_fixes_preserved(self):
        pilot = self.read("scripts/genzone_publish_pilot.py")
        self.assertIn("PHOTO_UPLOAD_REJECTED_DROPPED", pilot)   # fix-photo-type
        self.assertIn("genzone_media_budget", pilot)            # fix-foto-timeout
        native = self.read("scripts/genzone_native_scheduler.py")
        self.assertIn("ARTICLE_TIMEOUT_SKIP", native)
        self.assertIn("BRIDGE_CANDIDATE_SKIP", native)


if __name__ == "__main__":
    unittest.main()
