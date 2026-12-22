"""Regression: photo-search timeout isolation + never-anonymous covers.

Publisher #238/#239: unbounded double photo search, subprocess
TimeoutExpired aborted the edition (4 published, 11 missing).
Luca 17/12: exact repertory -> category context -> declared pertinent
illustration; 2-3 distinct contextual inside images alt/caption/credit.
"""
import pathlib
import sys
import time
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def make_doc(**over):
    body = " ".join(["parola"] * 70)
    doc = {
        "site": "https://genzone.altervista.org",
        "publication_authorized": True,
        "slug": "jeans-skinny-ritorno-moda-2026",
        "title": "Jeans skinny, il ritorno che divide la moda",
        "category_slug": "moda",
        "sections": [{"type": "paragraph", "text": body},
                     {"type": "h2", "text": "Come abbinare i jeans skinny"},
                     {"type": "paragraph", "text": body},
                     {"type": "h2", "text": "Denim e outfit da provare"},
                     {"type": "paragraph", "text": body}],
        "review": {k: True for k in (
            "facts_checked", "primary_sources_verified", "original_text_approved",
            "media_rights_approved", "title_checked", "editor_approved")},
        "sources": [{"url": "https://example.com/fonte"}],
        "media_mode": "commons_cover",
        "photo_specs": [{"commons_title": "File:Jeans.jpg", "credit": "A",
                         "license": "CC BY 4.0",
                         "license_url": "https://creativecommons.org/licenses/by/4.0/",
                         "alt": "Jeans", "filename": "jeans.jpg"}],
        "approval_evidence": {"editorial_review": {
            "all_facts_supported": True, "title_supported": True,
            "non_sensitive": True, "not_misleading": True}},
    }
    doc.update(over)
    return doc


def fake_photo(name, tier="commons_exact_metadata"):
    return ({"source_page": f"https://commons.wikimedia.org/wiki/File:{name}.jpg",
             "credit": "Autore", "license": "CC BY 4.0",
             "license_url": "https://creativecommons.org/licenses/by/4.0/",
             "alt": f"Foto di repertorio: {name}", "caption": f"Foto: {name}",
             "filename": f"{name}.jpg", "tier": tier,
             "rights_verified": True, "exact_subject_verified": True},
            b"\xff\xd8\xff" + b"x" * 30000)


class BudgetTest(unittest.TestCase):
    def test_deadline_caps_and_slice_is_fair(self):
        from genzone_media_budget import Deadline, article_slice
        d = Deadline(0.05)
        self.assertLessEqual(d.cap(25), 0.05)
        time.sleep(0.06)
        self.assertTrue(d.expired())
        edition = Deadline(1100)
        self.assertAlmostEqual(article_slice(edition, 11), 100.0, delta=1)   # 11 left
        self.assertEqual(article_slice(edition, 1), 210.0)    # clamped
        self.assertGreaterEqual(article_slice(Deadline(10), 15), 60.0)

    def test_slow_drip_read_cannot_outlive_deadline(self):
        import genzone_publish_pilot as pilot
        from genzone_media_budget import Deadline

        class Resp:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, n):
                time.sleep(0.03)
                return b"x" * 1024
        with mock.patch.object(pilot, "urlopen", return_value=Resp()):
            with self.assertRaises(TimeoutError):
                pilot.fetch_json("https://commons.wikimedia.org/x",
                                 deadline=Deadline(0.05))


class ChooseMediaTest(unittest.TestCase):
    def test_deadline_expiry_degrades_to_pertinent_illustrations(self):
        import genzone_publish_pilot as pilot
        import genzone_real_photo as rp
        from genzone_media_budget import Deadline
        with mock.patch.object(rp, "resolve_many", return_value=[]):
            mode, photos, blobs, ills = pilot.choose_media(
                make_doc(), deadline=Deadline(0.01))
        self.assertEqual(mode, "editorial_graphic")
        self.assertEqual(photos, [])
        self.assertEqual(len(ills), 2)                      # min 2 inside
        self.assertNotEqual(ills[0]["sha256"], ills[1]["sha256"])  # distinct
        for ill in ills:                                    # never anonymous
            self.assertIn("Jeans", ill["alt"])
            self.assertIn("non fotografia", ill["credit"])
            self.assertTrue(ill["caption"])

    def test_licensed_cover_plus_inside_topup_distinct(self):
        import genzone_publish_pilot as pilot
        import genzone_real_photo as rp
        calls = []

        def fake_resolve(doc, want, **kw):
            calls.append((want, kw.get("role")))
            if kw.get("role") == "cover":
                return [fake_photo("Jeans_cover")]
            return [fake_photo("Denim_inside", "commons_category_context")]
        with mock.patch.object(rp, "resolve_many", side_effect=fake_resolve):
            mode, photos, blobs, ills = pilot.choose_media(make_doc())
        self.assertEqual(mode, "commons_photos")
        self.assertEqual(len(photos), 2)                    # cover + 1 inside
        self.assertEqual(len(ills), 1)                      # total inside = 2
        sources = [p["source_page"] for p in photos]
        self.assertEqual(len(set(sources)), 2)

    def test_context_terms_are_concrete_not_anonymous(self):
        from genzone_real_photo import context_terms, context_match
        terms = context_terms(make_doc())
        self.assertTrue(any("jeans" in t.casefold() for t in terms))
        row = {"commons_title": "File:Blue jeans denim.jpg",
               "description": "A pair of blue jeans, denim clothing"}
        self.assertTrue(context_match(row, "blue jeans", make_doc()))  # context terms need >=2 concrete words
        generic = {"commons_title": "File:Pretty sunset.jpg",
                   "description": "A pretty sunset over hills"}
        self.assertFalse(context_match(generic, "blue jeans", make_doc()))


class ResolveDeadlineTest(unittest.TestCase):
    def test_resolve_many_stops_at_deadline(self):
        import genzone_real_photo as rp
        import genzone_gemini_editorial as ge
        from genzone_media_budget import Deadline
        calls = []

        def slow_search(q, used, deadline=None, openverse=True):
            calls.append(q)
            time.sleep(0.04)
            return []
        with mock.patch.object(ge, "search_photos", side_effect=slow_search), \
             mock.patch.object(rp, "curated", return_value=iter([])):
            start = time.monotonic()
            found = rp.resolve_many(make_doc(), 1, inventory={"used": {}},
                                    deadline=Deadline(0.09))
            elapsed = time.monotonic() - start
        self.assertEqual(found, [])
        self.assertLess(elapsed, 0.35)          # bounded, not 14 queries x3
        self.assertLessEqual(len(calls), 4)


class SchedulerIsolationTest(unittest.TestCase):
    def test_no_double_search_no_320_abort(self):
        for name in ("genzone_native_scheduler.py", "genzone_daily_scheduler.py"):
            src = (ROOT / "scripts" / name).read_text()
            self.assertNotIn("choose_media(doc", src, name)   # single search
            self.assertNotIn("timeout=320", src, name)
            self.assertIn("ARTICLE_TIMEOUT_SKIP", src, name)  # isolation
            self.assertIn("GENZONE_ARTICLE_BUDGET_S", src, name)
            self.assertIn("GENZONE_RESERVED_SOURCES", src, name)

    def test_video_discovery_respects_deadline(self):
        import genzone_video_discovery as vd
        from genzone_media_budget import Deadline
        doc = make_doc(social_candidates=[
            {"provider": "youtube", "url": "https://www.youtube.com/watch?v=abcdefghijk",
             "evidence_url": "https://www.netflix.com/x"}])
        with mock.patch.object(vd, "metadata", side_effect=AssertionError("called")):
            self.assertEqual(vd.discover(doc, deadline=Deadline(0)), [])


class BackfillTest(unittest.TestCase):
    def test_jeans_graphic_cover_zero_inside_plan(self):
        import genzone_backfill_covers_inside as bf
        import genzone_real_photo as rp
        from genzone_media_budget import Deadline
        info = {"id": 1, "slug": "jeans-skinny-ritorno-moda-2026",
                "title": "Jeans skinny, il ritorno che divide la moda",
                "category_slug": "moda", "graphic_or_missing_cover": True,
                "inside_figures": 0, "headings": ["Come abbinarli"]}
        with mock.patch.object(rp, "resolve_many", return_value=[]):
            plan, cover, inside, ills = bf.plan_post(info, Deadline(30), set())
        self.assertEqual(plan["cover_action"], "pertinent_illustration")
        self.assertEqual(len(ills), 2)
        self.assertIn("Jeans", ills[0]["alt"])


class BridgeStaticTest(unittest.TestCase):
    def test_php_inside_law_and_repairs(self):
        pub = (ROOT / "wordpress/genzone-secure-bridge/genzone-publication.php").read_text()
        main = (ROOT / "wordpress/genzone-secure-bridge/genzone-secure-bridge.php").read_text()
        self.assertIn("gzbr_inside_count", pub)               # 2-3 inside
        self.assertIn("repair-cover-illustration", pub)
        self.assertIn("inside_illustrations", pub)            # top-up repair
        self.assertIn("inside_illustrations_revision", main)  # ping declares
        self.assertIn("gzbr-inside-illustration", main)       # figures+caption


if __name__ == "__main__":
    unittest.main()
