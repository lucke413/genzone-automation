"""Fix13 (Luca 16/12/2026 17:03): drastic control reduction.

Truth/rights minimum only; single reputable secondary attributed;
pertinent covers (repertory, else declared AI, else original
illustration), never anonymous graphics; format/mix/evergreen quotas
never discard; video/Amazon present without invented data.
"""
import base64
import io
import json
import os
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from genzone_editorial_clock import ROME
from genzone_auto_approval import single_secondary, promote, relevant_photos
from genzone_media_policy import truth_review, approved_graphic, GRAPHIC, NEWS_GRAPHIC
from genzone_gemini_editorial import article_valid, overlap, RISK
from genzone_graphic_cover import render, subject_of, upload_payload
from genzone_ai_cover import generate_ai_cover, cover_prompt, DISCLOSURE
from genzone_media_enrichment import validate_product, promote_social_candidates
from genzone_topic_mix import mix_allows, reader_relevant
from genzone_news_policy import verified_news, reserve_available
from genzone_focus_keyword import prepare_focus_keyword

NOW = datetime.now(ROME)
FRESH = (NOW - timedelta(hours=3)).isoformat()
BODY = ("Il cantante Marco Lume ha annunciato il nuovo album Aurora in "
        "uscita venerdi prossimo con dodici brani inediti e un tour nei "
        "palazzetti italiani da marzo, prevendita da lunedi. ") * 3

def src(host, when=FRESH, body=BODY):
    return {"url": f"https://{host}/notizie/marco-lume-album-aurora",
            "title": "Marco Lume annuncia album Aurora e tour",
            "text": body, "published_at": when}

TRUTH = {"pass": True, "all_facts_supported": True, "title_supported": True,
         "non_sensitive": True, "not_misleading": True, "issues": ["stile"]}

class SingleSecondaryTests(unittest.TestCase):
    def test_reputable_single_admitted(self):
        self.assertEqual(len(single_secondary("Musica", src("ansa.it"), NOW)), 1)
    def test_unknown_social_stale_rejected(self):
        self.assertEqual(single_secondary("Musica", src("unknown.example"), NOW), [])
        self.assertEqual(single_secondary("Musica", src("instagram.com"), NOW), [])
        old = (NOW - timedelta(hours=200)).isoformat()  # Allarga 17/12: 168h gate
        self.assertEqual(single_secondary("Musica", src("ansa.it", old), NOW), [])
        self.assertEqual(single_secondary("Musica", src("ansa.it", body="corto"), NOW), [])

class TruthReviewTests(unittest.TestCase):
    def test_value_angle_issues_never_discard(self):
        self.assertTrue(truth_review({**TRUTH, "specific_editorial_value": False,
                                      "current_news_angle": False, "original": False}))
        self.assertTrue(truth_review({"pass": True, "issues": []}))
    def test_truth_flag_false_blocks(self):
        for k in ("all_facts_supported", "title_supported", "non_sensitive", "not_misleading"):
            self.assertFalse(truth_review({**TRUTH, k: False}))

class FormatTests(unittest.TestCase):
    def test_minimum_format_admitted(self):
        doc = {"status": "draft", "title": "Marco Lume torna live",
               "excerpt": "Album e tour annunciati oggi.",
               "sections": [{"type": "paragraph", "text": " ".join(["parola"] * 65)}
                            for _ in range(3)],
               "primary_evidence_used": ["S1"]}
        self.assertTrue(article_valid(doc))
    def test_risk_narrowed(self):
        self.assertIsNone(RISK.search("Morto il cantante, malattia annunciata dalla famiglia"))
        self.assertIsNone(RISK.search("Rumor su una presunta relazione"))  # Allarga 17/12: attributed reporting is news
        self.assertIsNone(RISK.search("Accuse e arresto per il creator"))  # Allarga 17/12
        self.assertIsNotNone(RISK.search("Coinvolti minorenni"))
    def test_mix_and_reader_never_discard(self):
        self.assertTrue(mix_allows("game-tech", {"game-tech": 9}, NOW.date()))
        self.assertTrue(reader_relevant("Risultati finanziari per inserzionisti"))
    def test_focus_keyword_minimum(self):
        doc = {"title": "Marco Lume live", "sections": [{"text": "Marco canta dal vivo stasera"}]}
        self.assertTrue(prepare_focus_keyword(doc))

class CoverTests(unittest.TestCase):
    DOC = {"slug": "genzone-marco-lume-1234", "title": "Marco Lume annuncia Aurora",
           "category_slug": "musica", "photo_query": "Marco Lume"}
    def test_illustration_is_subject_pertinent_not_anonymous(self):
        self.assertEqual(subject_of(self.DOC), "Marco Lume")
        data = render(self.DOC)
        self.assertTrue(data.startswith(b"\xff\xd8\xff"))
        self.assertEqual(upload_payload(self.DOC)["media_kind"], "original_illustration")
    def test_ai_cover_declared_and_budgeted(self):
        from PIL import Image
        import random
        im = Image.new("RGB", (1200, 675))
        im.putdata([(random.randrange(256), random.randrange(256), random.randrange(256))
                    for _ in range(1200 * 675)])
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=92)
        payload = {"data": [{"b64_json": base64.b64encode(buf.getvalue()).decode()}]}
        class Resp:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, n): return json.dumps(payload).encode()
        client = Mock(); client.count = 5; client.max_requests = 16
        client.blocked_status = None; client.model_counts = {}
        env = {"GENZONE_AI_IMAGE_MODEL": "free-image-model",
               "FREELLMAPI_BASE_URL": "https://gateway.example/v1",
               "FREELLMAPI_API_KEY": "test-key"}
        with patch.dict(os.environ, env), \
             patch("genzone_ai_cover.build_opener") as opener:
            opener.return_value.open.return_value = Resp()
            fields = generate_ai_cover(client, self.DOC)
        self.assertEqual(fields["cover_kind"], "ai_illustration")
        self.assertEqual(fields["cover_ai_model"], "free-image-model")
        self.assertEqual(client.count, 6)  # one budget request
        self.assertIn("No real people", cover_prompt(self.DOC))
        self.assertIn("intelligenza artificiale", DISCLOSURE)
        up = upload_payload({**self.DOC, **fields})
        self.assertEqual(up["media_kind"], "ai_illustration")
    def test_ai_cover_unconfigured_never_invented(self):
        client = Mock(); client.count = 0; client.max_requests = 16
        client.blocked_status = None; client.model_counts = {}
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(generate_ai_cover(client, self.DOC))
        self.assertEqual(client.count, 0)
    def test_approved_graphic_single_secondary_and_ai(self):
        doc = {"approval_method": NEWS_GRAPHIC, "media_mode": GRAPHIC,
               "photo_specs": [], "cover_kind": "original_illustration",
               "sources": [{"name": "ANSA", "url": "https://ansa.it/notizie/x"}],
               "approval_evidence": {
                   "primary_url": "https://ansa.it/notizie/x",
                   "evidence_kind": "single_secondary_attributed",
                   "source_urls": ["https://ansa.it/notizie/x"],
                   "corroboration_hosts": ["ansa.it"],
                   "editorial_review": TRUTH}}
        self.assertTrue(approved_graphic(doc))
        doc["cover_kind"] = "ai_illustration"
        self.assertFalse(approved_graphic(doc))  # undeclared AI rejected

class PromoteSingleSecondaryTests(unittest.TestCase):
    def test_promote_single_secondary_illustration_cover(self):
        draft = {"category": "Musica", "title": "Marco Lume torna con Aurora live",
                 "excerpt": "Secondo ANSA, album e tour in arrivo.",
                 "sections": [{"type": "paragraph", "text": " ".join(["parola"] * 70)}
                              for _ in range(4)],
                 "sources": [{"name": "ANSA", "url": src("ansa.it")["url"],
                              "role": "secondary_candidate"}],
                 "photo_candidates": [], "photo_query": "Marco Lume",
                 "photo_queries": [], "social_candidates": [], "poll": None,
                 "product": None, "model_review": {"pass": True, "issues": []}}
        lead = {"id": "fix13test1", "source_title": "Marco Lume annuncia album Aurora"}
        evidence = {"secondary": src("ansa.it"), "primary_candidates": [],
                    "corroborating_candidates": [], "social_candidates": []}
        client = Mock(); client.count = 0; client.max_requests = 16
        client.vision_available = True
        client.generate.return_value = (TRUTH, "reviewer")
        with patch.dict(os.environ, {}, clear=True):
            doc = promote(client, draft, lead, evidence, set())
        self.assertIsNotNone(doc)
        self.assertEqual(doc["approval_evidence"]["evidence_kind"],
                         "single_secondary_attributed")
        self.assertEqual(doc["cover_kind"], "original_illustration")
        self.assertEqual(doc["media_mode"], GRAPHIC)

class MediaPresenceTests(unittest.TestCase):
    def test_relevant_photos_per_photo(self):
        review = {"relevant": [True, False],
                  "alt": ["Marco Lume sul palco illustrativa", "Foto generica illustrativa"]}
        self.assertEqual(relevant_photos(review, 2), [0])
    def test_product_named_exactly_in_body(self):
        # Definitive rule 18/12/2026 (Napoli case): the product name must
        # occur exactly and contiguously in the article BODY. Majority of
        # tokens / title-only mention is not a citation: no Amazon box.
        self.assertIsNone(validate_product(
            {"name": "Nintendo Switch OLED", "brand": "Nintendo"},
            "Nintendo Switch: novità", "La console Switch torna", []))
        out = validate_product({"name": "Nintendo Switch OLED", "brand": "Nintendo"},
                               "Nintendo Switch: novità",
                               "La Nintendo Switch OLED torna in offerta", [])
        self.assertIsNotNone(out)
        self.assertNotIn("price", out)
        self.assertIsNone(validate_product({"name": "Prodotto Inventato XYZ"},
                                           "Titolo", "testo senza prodotto", []))
    def test_social_reputable_evidence(self):
        cand = {"provider": "tiktok",
                "url": "https://www.tiktok.com/@marcolume/video/1234567890123456789",
                "evidence_url": "https://ansa.it/notizie/marco-lume",
                "official_account_verified": True, "story_match_verified": True,
                "public_post_verified": True, "title": "Video ufficiale Marco Lume"}
        out = promote_social_candidates([cand], [])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["account"], "@marcolume")

class ReserveAndFreshnessTests(unittest.TestCase):
    def test_reserve_quota_is_two(self):
        # Regime 22/12/2026: 8/day = ordinary news target 6 + evergreen
        # max 2. The quota now binds; below it reserves stay available.
        cfg = json.loads((ROOT / "config/editions.json").read_text())
        pol = cfg["publication"]["current_news_policy"]
        self.assertEqual(pol["maximum_evergreen_per_day"], 2)
        self.assertEqual(pol["ordinary_news_target"], 6)
        noon = NOW.replace(hour=12, minute=0)
        self.assertTrue(reserve_available(noon, 1))
        self.assertFalse(reserve_available(noon, 2))
        self.assertFalse(reserve_available(noon, 10))
    def test_verified_news_freshness_only(self):
        doc = {"approval_method": NEWS_GRAPHIC,
               "approval_evidence": {"primary_published_at": FRESH}}
        self.assertTrue(verified_news(doc, NOW))
        stale = (NOW - timedelta(hours=200)).isoformat()  # Allarga 17/12: 168h gate
        doc["approval_evidence"]["primary_published_at"] = stale
        self.assertFalse(verified_news(doc, NOW))

if __name__ == "__main__":
    unittest.main()
