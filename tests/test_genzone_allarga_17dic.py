"""Allarga 17/12/2026 regression: wider search, fewer restrictions.

Luca 17/12 11:30: widen searches further, reduce restrictions further,
articles published immediately. Discards only truth / substantial copy /
duplicate topic / media license. Budget 60/day unchanged, news first.
"""
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def doc(words=150, title="Titolo di prova abbastanza lungo"):
    chunks = [" ".join(["parola"] * min(200, words - i))
              for i in range(0, words, 200)]
    return {"status": "draft", "title": title,
            "excerpt": "Estratto di prova sufficientemente lungo.",
            "sections": [{"type": "paragraph", "text": c} for c in chunks] +
                        [{"type": "paragraph", "text": "Chiusura."}],
            "primary_evidence_used": ["S1"]}


class AllargaTests(unittest.TestCase):
    def test_format_wide(self):
        from genzone_gemini_editorial import article_valid
        self.assertTrue(article_valid(doc(130)))   # was <180 rejected
        self.assertTrue(article_valid(doc(1000)))  # was >900 rejected
        self.assertFalse(article_valid(doc(60)))   # truth/format floor stays

    def test_risk_narrow_safety_only(self):
        from genzone_gemini_editorial import RISK
        self.assertIsNone(RISK.search("Indiscrezioni sul presunto ritorno"))
        self.assertIsNone(RISK.search("Arresto riportato dalla testata"))
        self.assertIsNotNone(RISK.search("Coinvolti minorenni"))
        self.assertIsNotNone(RISK.search("Secondo una fonte anonima"))

    def test_duplicate_topic_yesterday(self):
        from genzone_gemini_editorial import duplicate
        yesterday = ["Lazza annuncia il tour negli stadi nel 2027 date biglietti"]
        self.assertTrue(duplicate(
            "Lazza tour stadi 2027 biglietti e prevendite", yesterday))
        self.assertFalse(duplicate(
            "Lazza pubblica un nuovo album con ospiti internazionali",
            yesterday))

    def test_caps_never_discard(self):
        from genzone_gemini_editorial import CAPS
        from genzone_auto_approval import APPROVAL_CAPS
        self.assertTrue(all(v == 15 for v in CAPS.values()))
        self.assertTrue(all(v == 15 for v in APPROVAL_CAPS.values()))

    def test_secondary_widened_and_minimums(self):
        from genzone_auto_approval import SECONDARY_SOURCES, single_secondary
        for host in ("ilpost.it", "rockol.it", "rtl.it", "leggo.it",
                     "movieplayer.it", "lapresse.it"):
            self.assertIn(host, SECONDARY_SOURCES)
        now = datetime.now(timezone.utc)
        src = {"url": "https://www.ilpost.it/2026/12/17/notizia-prova/",
               "title": "Notizia di prova",
               "published_at": (now - timedelta(hours=100)).isoformat(),
               "text": "x" * 200}
        # 100h old: fresh under 168h gate, text 200 >= 180 minimum.
        self.assertEqual(single_secondary("Musica", src, now), [src])
        stale = {**src, "published_at": (now - timedelta(hours=200)).isoformat()}
        self.assertEqual(single_secondary("Musica", stale, now), [])

    def test_config_freshness_and_reserve_hour(self):
        cfg = json.loads((ROOT / "config/editions.json").read_text())
        text = json.dumps(cfg)
        self.assertIn('"maximum_source_age_hours": 168', text)
        self.assertIn('"reserve_earliest_rome": "06:00"', text)

    def test_news_first_budget_source(self):
        src = (ROOT / "scripts/genzone_gemini_editorial.py").read_text()
        self.assertIn("vision_allowance=0", src)
        self.assertIn("reserve_allowance=0", src)
        self.assertIn("NEWS FIRST", src)
        # A model skip must not burn a retry call.
        self.assertIn('return None,"insufficient_evidence"', src)

    def test_verbatim_substantial_only(self):
        from genzone_gemini_editorial import overlap
        source_words = [f"w{i}" for i in range(200)]
        evidence = {"secondary": {"text": " ".join(source_words)},
                    "primary_candidates": [], "corroborating_candidates": []}
        short = doc(150)
        short["sections"] = [{"type": "paragraph",
                              "text": " ".join(source_words[:20]) + " " +
                              " ".join(["proprio"] * 130)}]
        self.assertFalse(overlap(short, evidence))  # 20-token quote ok
        copied = doc(150)
        copied["sections"] = [{"type": "paragraph",
                               "text": " ".join(source_words[:80]) + " " +
                               " ".join(["proprio"] * 80)}]
        self.assertTrue(overlap(copied, evidence))  # substantial copy blocks


if __name__ == "__main__":
    unittest.main()
