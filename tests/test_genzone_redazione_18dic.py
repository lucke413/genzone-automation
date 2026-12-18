"""Redazione 18/12/2026 regression.

Run #94: 260 candidates, 7 attempts, 0 approved, 23/28 API spent
(format x3, duplicate_title, no_eligible_source, model_review,
verbatim). The session must keep trying candidates until the approved
target, the request budget, the deadline or the candidate pool is
exhausted -- never stop silently at 7 with budget and candidates left.
Format/verbatim/model-review are repaired or skipped per candidate;
only truth/safety blocks. Budget 60/day unchanged.
"""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

WORDS = ("sole luna mare vento fiume monte lago bosco stella nuvola pioggia neve "
         "estate inverno autunno primavera alba tramonto isola deserto valle "
         "collina pianura costa porto faro ponte torre castello giardino").split()


def lead(i):
    title = f"{WORDS[i % len(WORDS)]} {WORDS[(i // 7) % len(WORDS)]} numero{i} storia{i} evento{i}"
    return {"id": f"lead{i}", "source_title": title, "source_name": "fanpage.it",
            "category": "People & Gossip",
            "source_url": f"https://www.fanpage.it/storia-{i}/",
            "published_at": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
            "score": 5}


def good_doc(title="Un titolo originale di prova"):
    return {"status": "draft", "title": title,
            "excerpt": "Un sommario editoriale originale e completo.",
            "sections": [{"type": "paragraph", "text": "parola " * 70} for _ in range(4)],
            "photo_query": "soggetto prova", "photo_queries": ["soggetto"],
            "poll": None, "product": None, "primary_evidence_used": ["P1"]}


class RepairTests(unittest.TestCase):
    def test_format_repair_local_no_ai(self):
        from genzone_gemini_editorial import repair_doc, article_valid
        doc = {"title": "Titolo valido di prova qui", "extra_key": 1,
               "sections": [" ".join(["fatto"] * 90) + ". " + " ".join(["dettaglio"] * 90) + "."],
               "primary_evidence_used": "P1", "product": {"name": "x", "price": "9"},
               "poll": "nope"}
        fixed = repair_doc(doc, lead(1), {"P1"})
        self.assertIsNotNone(fixed)
        self.assertTrue(article_valid(fixed))
        self.assertEqual(fixed["primary_evidence_used"], ["P1"])
        self.assertIsNone(fixed["product"])  # invalid optional extra dropped
        self.assertGreaterEqual(len(fixed["excerpt"]), 15)  # from own text

    def test_format_repair_never_invents_short_text(self):
        from genzone_gemini_editorial import repair_doc
        self.assertIsNone(repair_doc({"title": "Titolo valido di prova",
                                      "sections": [{"type": "paragraph", "text": "troppo corto"}]},
                                     lead(1), {"P1"}))

    def test_verbatim_repair_drops_copied_sentences(self):
        from genzone_gemini_editorial import verbatim_repair, overlap
        copied = " ".join(f"copiata{i}" for i in range(30)) + "."
        original = " ".join(f"originale{i}" for i in range(160)) + "."
        doc = good_doc()
        doc["sections"] = [{"type": "paragraph", "text": copied + " " + original},
                           {"type": "paragraph", "text": " ".join(["altro"] * 60) + "."}]
        evidence = {"secondary": {"text": copied}, "primary_candidates": [],
                    "corroborating_candidates": []}
        self.assertTrue(overlap(doc, evidence))
        fixed = verbatim_repair(doc, evidence)
        self.assertIsNotNone(fixed)
        self.assertFalse(overlap(fixed, evidence))
        self.assertNotIn("copiata0", fixed["sections"][0]["text"])

    def test_defer_topic_duplicates_keeps_fallbacks(self):
        from genzone_gemini_editorial import defer_topic_duplicates
        a = {**lead(1), "source_title": "Lazza annuncia il nuovo tour negli stadi italiani"}
        b = {**lead(2), "source_title": "Lazza annuncia nuovo tour stadi italiani date"}
        c = {**lead(3), "source_title": "Sinner vince la finale del torneo di tennis"}
        kept, deferred = defer_topic_duplicates([a, b, c])
        self.assertEqual([x["id"] for x in kept], [a["id"], c["id"]])
        self.assertEqual([x["id"] for x in deferred], [b["id"]])  # deferred, not discarded


class MakeDraftTests(unittest.TestCase):
    def _evidence(self):
        source = {"url": "https://www.fanpage.it/storia-1/", "title": "fonte",
                  "text": "testo fonte " * 40,
                  "published_at": datetime.now(timezone.utc).isoformat()}
        return {"secondary": source, "primary_candidates": [source],
                "corroborating_candidates": [], "social_candidates": []}

    def test_duplicate_title_retitled_before_review(self):
        from genzone_gemini_editorial import make_draft
        client = Mock(); client.count = 0; client.max_requests = 28
        client.generate.side_effect = [(good_doc("Titolo gia pubblicato ieri"),
                                        "model"),
                                       ({"pass": True, "issues": []}, "model")]
        with patch("genzone_gemini_editorial.collect_story_photos", return_value=[]):
            result, reason = make_draft(
                client, lead(1), self._evidence(), set(), release_only=True,
                known_titles=["Titolo gia pubblicato ieri"])
        self.assertEqual(reason, "ok")
        self.assertNotEqual(result["title"], "Titolo gia pubblicato ieri")
        self.assertEqual(client.generate.call_count, 2)  # draft + review only

    def test_format_slip_repaired_without_second_request(self):
        from genzone_gemini_editorial import make_draft
        doc = good_doc(); doc["sections"] = [s["text"] for s in doc["sections"]]
        doc["unknown"] = True; del doc["excerpt"]
        client = Mock(); client.count = 0; client.max_requests = 28
        client.generate.side_effect = [(doc, "model"),
                                       ({"pass": True, "issues": []}, "model")]
        with patch("genzone_gemini_editorial.collect_story_photos", return_value=[]):
            result, reason = make_draft(client, lead(1), self._evidence(), set(),
                                        release_only=True)
        self.assertEqual(reason, "ok")
        self.assertEqual(client.generate.call_count, 2)

    def test_paid_repair_retry_preserves_budget(self):
        from genzone_gemini_editorial import make_draft
        client = Mock(); client.count = 25; client.max_requests = 28  # 3 left
        client.generate.return_value = ({"status": "draft", "title": "x"}, "model")
        result, reason = make_draft(client, lead(1), self._evidence(), set(),
                                    release_only=True)
        self.assertEqual((result, reason), (None, "format"))
        self.assertEqual(client.generate.call_count, 1)  # no repair burn


class RouterTests(unittest.TestCase):
    def _client(self):
        import os
        env = {"FREELLMAPI_BASE_URL": "https://gateway.example/v1",
               "FREELLMAPI_API_KEY": "test", "FREELLMAPI_TEXT_MODEL": "text-a",
               "FREELLMAPI_VISION_MODEL": "vision-a",
               "FREELLMAPI_TEXT_FALLBACK_MODEL": "text-b"}
        with patch.dict(os.environ, env, clear=False):
            from genzone_freellmapi import RouterClient
            return RouterClient(28)

    def test_parse_answer_extracts_object(self):
        from genzone_freellmapi import parse_answer
        self.assertEqual(parse_answer('Ecco: {"pass": true, "issues": [],} fine'),
                         {"pass": True, "issues": []})
        with self.assertRaises(ValueError):
            parse_answer('{"pass": true')  # partial never completed

    def test_format_failure_does_not_disable_models(self):
        from genzone_gemini import GeminiError
        client = self._client()
        client._generate_model = Mock(side_effect=[GeminiError(0, "bad json"),
                                                   ({"pass": True}, "text-b")])
        doc, _ = client.generate("prompt")
        self.assertEqual(doc, {"pass": True})
        self.assertTrue(client.text_available)  # both models still alive
        self.assertEqual(client.unavailable, {})

    def test_transient_cooldown_revives(self):
        from genzone_gemini import GeminiError
        client = self._client()
        client._generate_model = Mock(side_effect=[GeminiError(503, "x"),
                                                   GeminiError(503, "x")])
        with self.assertRaises(GeminiError):
            client.generate("prompt")
        self.assertFalse(client.text_available)
        wait = client.text_revive_in()
        self.assertIsNotNone(wait)
        self.assertLessEqual(wait, 90)  # cooldown, not session death


class SourceTests(unittest.TestCase):
    def test_widened_secondary_single_attributed(self):
        from genzone_auto_approval import single_secondary, SECONDARY_SOURCES
        self.assertIn("dilei.it", SECONDARY_SOURCES)
        source = {"url": "https://www.dilei.it/storia/", "title": "Una storia",
                  "text": "testo " * 30,
                  "published_at": datetime.now(timezone.utc).isoformat()}
        self.assertEqual(single_secondary("People & Gossip", source), [source])


class LoopContinuationTests(unittest.TestCase):
    def test_loop_continues_past_seven_until_budget(self):
        """260 candidates, first 7 fail like run #94 (3 API each = 21),
        then successes: loop must continue until <2 budget remains."""
        import genzone_gemini_editorial as ed

        class FakeClient:
            def __init__(self, budget):
                self.count = 0; self.max_requests = budget
                self.model_counts = {}; self.error_counts = {}
                self.blocked_status = None
            @property
            def text_available(self): return True
            @property
            def vision_available(self): return False

        holder = {}
        reasons = ["format", "format", "format", "duplicate_title_before_review",
                   "no_eligible_source_before_ai", "model_review_rejected",
                   "verbatim_overlap"]
        calls = {"n": 0}

        def fake_make_draft(client, lead_, evidence, used, release_only=False,
                            known_titles=()):
            calls["n"] += 1
            if calls["n"] <= 7:
                client.count += 3
                return None, reasons[calls["n"] - 1]
            client.count += 2
            return ({"id": lead_["id"], "category": lead_["category"],
                     "title": lead_["source_title"], "photo_candidates": [],
                     "social_candidates": []}, "ok")

        def fake_promote(client, draft, lead_, evidence, used):
            return {"slug": "genzone-" + draft["id"], "title": draft["title"],
                    "sources": [{"url": lead_["source_url"]}],
                    "photo_specs": [], "media_mode": "editorial_graphic"}

        def fake_evidence(lead_, pool, primary_only=False, discovery=None,
                          excluded_urls=()):
            source = {"url": lead_["source_url"], "title": lead_["source_title"],
                      "text": "testo " * 60,
                      "published_at": lead_["published_at"]}
            return {"secondary": source, "primary_candidates": [],
                    "corroborating_candidates": [source], "social_candidates": []}

        # single_secondary needs a reputable host: fanpage.it is secondary,
        # but evidence primary is empty and corroborating=secondary itself;
        # make the pre-AI gate pass via single_secondary on corroborating.
        with tempfile.TemporaryDirectory() as tmp:
            queue = Path(tmp) / "queue.json"
            queue.write_text(json.dumps([lead(i) for i in range(260)]))
            out = Path(tmp) / "out"
            argv = ["prog", "--input", str(queue), "--output", str(out),
                    "--limit", "15", "--mode", "daily"]
            env = {"GENZONE_PRIMARY_ONLY": "1", "GENZONE_REQUEST_BUDGET": "28",
                   "GENZONE_EDITORIAL_SECONDS": "600"}
            with patch.dict("os.environ", env), \
                 patch.object(sys, "argv", argv), \
                 patch.object(ed, "archives", return_value=([], set(), set())), \
                 patch.object(ed, "official_index_leads", return_value=[]), \
                 patch.object(ed, "RouterClient",
                              lambda budget: holder.setdefault("c", FakeClient(budget))), \
                 patch.object(ed, "evidence_with_primary_recovery", fake_evidence), \
                 patch.object(ed, "make_draft", fake_make_draft), \
                 patch("genzone_auto_approval.promote", fake_promote), \
                 patch("genzone_reserve_bank.load_bank", return_value=[]), \
                 patch("genzone_reserve_bank.prune_bank", return_value=[]), \
                 patch("genzone_reserve_bank.save_bank", return_value=None):
                ed.main()
            report = json.loads((out / "report.json").read_text())
        self.assertEqual(report["candidates"], 260)
        self.assertGreater(report["attempted"], 7)  # did not stop at 7
        self.assertGreaterEqual(report["approved"], 3)
        self.assertEqual(report["stop_reason"], "budget_exhausted")
        self.assertLessEqual(report["api_requests"], 28)
        self.assertEqual(report["remaining_budget"],
                         28 - report["api_requests"])


if __name__ == "__main__":
    unittest.main()
