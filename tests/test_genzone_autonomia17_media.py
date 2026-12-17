"""Autonomia 17/12 pezzo C: media/test alignment.

Cover search wider + declared pertinent illustration, verified video
discovery/promotion, automatic Amazon product meta, scheduler 24/25
and slot single-source. Offline: network functions are mocked.
"""
import json
import pathlib
import sys
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import genzone_real_photo as real_photo
from genzone_photo_relevance import archive_queries
from genzone_media_enrichment import canonical_social, derive_product
from genzone_graphic_cover import subject_of
import genzone_video_discovery as vd

DOC = {"slug": "djokovic-adelaide-2027",
       "title": "Djokovic ad Adelaide 2027, primo torneo della stagione",
       "category_slug": "lifestyle", "photo_query": "Novak Djokovic",
       "sections": [{"text": "Novak Djokovic torna in campo ad Adelaide."}]}


class CoverSearchTests(unittest.TestCase):
    def test_missing_bank_never_crashes(self):
        with patch.object(real_photo, "ROOT", pathlib.Path("/nonexistent")):
            self.assertEqual(list(real_photo.curated(DOC)), [])

    def test_bank_seeded_and_curated(self):
        doc = {"title": "Sanremo 77, i 25 big in gara",
               "sections": [{"text": "Festival di Sanremo all'Ariston"}]}
        rows = list(real_photo.curated(doc))
        self.assertTrue(rows and "Ariston" in rows[0]["title"])

    def test_search_terms_use_hints_people_and_archive(self):
        terms = real_photo.search_terms(DOC)
        self.assertIn("Novak Djokovic", terms)
        self.assertTrue(any("tennis" in t for t in terms))
        self.assertGreaterEqual(len(terms), 5)

    def test_metadata_match_exact_subject_only(self):
        good = {"commons_title": "File:Novak Djokovic at 2025 Miami Open.jpg",
                "description": "Novak Djokovic playing tennis"}
        generic = {"commons_title": "File:Generic stadium.jpg",
                   "description": "A tennis stadium at night"}
        self.assertTrue(real_photo.metadata_match(good, "Novak Djokovic", DOC))
        self.assertFalse(real_photo.metadata_match(generic, "Novak Djokovic", DOC))

    def test_subject_logo_pertinent_screenshot_blocked(self):
        logo = {"commons_title": "File:MasterChef Italia logo.jpg",
                "description": "MasterChef Italia television show logo"}
        shot = {"commons_title": "File:MasterChef Italia screenshot.jpg",
                "description": "MasterChef Italia screenshot"}
        doc = {"title": "MasterChef Italia 16, Shock Test",
               "sections": [{"text": "MasterChef Italia torna in tv"}]}
        self.assertTrue(real_photo.metadata_match(logo, "MasterChef Italia", doc))
        self.assertFalse(real_photo.metadata_match(shot, "MasterChef Italia", doc))

    def test_archive_queries_wider_but_anchored(self):
        qs = archive_queries(DOC["title"], "", ["Novak Djokovic"], "lifestyle")
        self.assertGreaterEqual(len(qs), 5)
        self.assertTrue(all("Djokovic" in q for q in qs))

    def test_illustration_subject_never_generic(self):
        doc = {"title": "Ecco cosa sapere sul nuovo album",
               "focus_keyword": "Marco Lume Aurora",
               "product": {"name": "Aurora Marco Lume"}}
        self.assertEqual(subject_of(doc), "Marco Lume Aurora")


class VideoTests(unittest.TestCase):
    def doc(self, **kw):
        base = {"title": "MasterChef Italia 16, Shock Test domani",
                "excerpt": "MasterChef Italia torna",
                "sections": [{"text": "La Masterclass di MasterChef Italia si completa."}],
                "sources": [{"url": "https://endemolshine.it/news/masterchef/"}],
                "social_candidates": [], "social_embeds": []}
        base.update(kw)
        return base

    def test_canonical_embed_shorts_and_tracking(self):
        self.assertEqual(
            canonical_social("youtube", "https://www.youtube.com/embed/ABCDEFGHIJK"),
            "https://www.youtube.com/watch?v=ABCDEFGHIJK")
        self.assertEqual(
            canonical_social("tiktok",
                             "https://www.tiktok.com/@genzone/video/1234567890123456789?_t=abc"),
            "https://www.tiktok.com/@genzone/video/1234567890123456789")

    def test_direct_candidate_verified_by_oembed(self):
        cand = {"provider": "youtube",
                "url": "https://www.youtube.com/embed/ABCDEFGHIJK",
                "evidence_url": "https://endemolshine.it/news/masterchef/",
                "official_account_verified": False,
                "story_match_verified": False, "public_post_verified": False}
        meta = {"title": "MasterChef Italia 2026, la nuova stagione",
                "author_url": "https://www.youtube.com/@Sky"}
        with patch.object(vd, "metadata", return_value=meta), \
                patch.object(vd, "read_page", side_effect=ValueError("down")):
            out = vd.discover(self.doc(social_candidates=[cand]))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["account"], "@Sky")
        self.assertTrue(out[0]["official_account_verified"])

    def test_unrelated_video_rejected(self):
        cand = {"provider": "youtube",
                "url": "https://www.youtube.com/watch?v=ABCDEFGHIJK",
                "evidence_url": "https://endemolshine.it/news/masterchef/"}
        meta = {"title": "Ricette di cucina facile per tutti",
                "author_url": "https://www.youtube.com/@Cucina"}
        with patch.object(vd, "metadata", return_value=meta), \
                patch.object(vd, "read_page", side_effect=ValueError("down")):
            self.assertEqual(vd.discover(self.doc(social_candidates=[cand])), [])

    def test_unknown_evidence_host_never_promoted(self):
        cand = {"provider": "youtube",
                "url": "https://www.youtube.com/watch?v=ABCDEFGHIJK",
                "evidence_url": "https://unknown.example/post"}
        with patch.object(vd, "metadata") as meta, \
                patch.object(vd, "read_page", side_effect=ValueError("down")):
            self.assertEqual(vd.discover(self.doc(social_candidates=[cand])), [])
            meta.assert_not_called()

    def test_existing_embed_topped_up_not_duplicated(self):
        existing = {"provider": "instagram",
                    "url": "https://www.instagram.com/p/ABC123xyz/",
                    "account": "@masterchefitalia",
                    "evidence_url": "https://endemolshine.it/news/masterchef/",
                    "official_account_verified": True,
                    "story_match_verified": True, "public_post_verified": True,
                    "title": "Post ufficiale MasterChef Italia"}
        cand = {"provider": "youtube",
                "url": "https://www.youtube.com/watch?v=ABCDEFGHIJK",
                "evidence_url": "https://endemolshine.it/news/masterchef/"}
        meta = {"title": "MasterChef Italia 2026 Shock Test",
                "author_url": "https://www.youtube.com/@Sky"}
        with patch.object(vd, "metadata", return_value=meta), \
                patch.object(vd, "read_page", side_effect=ValueError("down")):
            out = vd.discover(self.doc(social_embeds=[existing],
                                       social_candidates=[cand]))
        self.assertEqual(len(out), 2)
        self.assertEqual(len({e["url"] for e in out}), 2)


class AmazonProductTests(unittest.TestCase):
    def test_nota_shopping_derived(self):
        out = derive_product(
            None, "Djokovic ad Adelaide",
            "Nota shopping: tra le racchette c'è la HEAD Speed 26 "
            "Racchetta da Tennis, pensata per i più giovani.")
        self.assertEqual(out["name"], "HEAD Speed 26 Racchetta da Tennis")
        self.assertNotIn("price", out)
        self.assertNotIn("asin", out)

    def test_brand_model_derived(self):
        out = derive_product(None, "Le Nike Air Force 1 tornano",
                             "Le Nike Air Force 1 sono disponibili.")
        self.assertEqual(out["search_term"], "Nike Air Force 1")

    def test_quoted_work_derived(self):
        out = derive_product(None, "Esce il manga in fumetteria",
                             "Il manga «Metaphor ReFantazio» volume 1 arriva.")
        self.assertEqual(out["name"], "Metaphor ReFantazio")

    def test_no_product_invented(self):
        self.assertIsNone(derive_product(
            None, "Sanremo 77, i 25 big in gara",
            "Festival di Sanremo al Teatro Ariston con i cantanti."))

    def test_sensitive_never_derived(self):
        self.assertIsNone(derive_product(
            None, "Lutto, addio al campione Nike Air Force",
            "Le Nike Air Force 1 del campione scomparso."))


class SchedulerAlignmentTests(unittest.TestCase):
    def test_slots_single_source_config_php(self):
        import re
        from genzone_daily_scheduler import SLOTS, MAX_DAILY
        from genzone_edition_policy import bridge_slots
        cfg = json.loads((ROOT / "config/editions.json").read_text())
        php = (ROOT / "wordpress/genzone-secure-bridge/genzone-scheduling.php").read_text()
        block = re.search(r"function gzbr_rome_slots\(\)\s*\{(.*?)\n\}", php, re.S)
        self.assertEqual(SLOTS, bridge_slots())
        self.assertEqual(list(SLOTS), cfg["publication"]["bridge_installed_slots_rome"])
        self.assertEqual(tuple(re.findall(r"\d\d:\d\d", block.group(1))), tuple(cfg["publication"]["daily_slots_rome"]))
        self.assertEqual(MAX_DAILY, 15)

    def test_exit_24_25_skip_continue_both_schedulers(self):
        for name in ("genzone_native_scheduler.py", "genzone_daily_scheduler.py"):
            src = (ROOT / "scripts" / name).read_text()
            self.assertTrue(any(x in src for x in ("(24,25)","(21,24,25)","(24,25,26)","(21,24,25,26)")), name)
            self.assertIn("GRAPHIC_INVALID_SKIP", src, name)
            self.assertIn("SEO_KEYWORD_SKIP", src, name)


if __name__ == "__main__":
    unittest.main()
