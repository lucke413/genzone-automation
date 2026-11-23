"""Test offline della pipeline RSS Gen-Zone: non usa Internet né WordPress."""
import copy
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from newsroom import (parse_rss, canonical_url, category_for, compile_queue,
                      deduplicate, safe_http_url)


SOURCE = {"name": "Artribune — Musica", "url": "https://www.artribune.com/tag/lamusica/feed",
          "site_host": "artribune.com", "default_category": "Musica",
          "country": "IT", "max_items": 20}
AT = datetime(2026, 11, 22, 12, 0, tzinfo=timezone.utc)
RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel><title>Test</title>
<item><title>Nuovo album musicale di un artista</title><link>https://www.artribune.com/2026/11/disco/?utm_source=x</link><pubDate>Sun, 22 Nov 2026 10:00:00 GMT</pubDate><description>Testo che non deve essere usato</description></item>
<item><title>Nuovo album musicale di un artista</title><link>https://www.artribune.com/2026/11/disco/?utm_source=y</link><pubDate>Sun, 22 Nov 2026 10:00:00 GMT</pubDate></item>
<item><title>Album storico di 20 anni fa</title><link>https://www.artribune.com/vecchio</link><pubDate>Sun, 08 Nov 2026 10:00:00 GMT</pubDate></item>
</channel></rss>"""
ATOM = b"""<feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>Nuovo film italiano</title><link rel="alternate" href="https://www.rainews.it/film" /><updated>2026-11-22T11:00:00Z</updated></entry>
</feed>"""


class NewsroomTest(unittest.TestCase):
    def test_rss_extracts_only_safe_metadata(self):
        entries = parse_rss(RSS, SOURCE)
        self.assertEqual(len(entries), 3)
        self.assertNotIn("description", entries[0])

    def test_atom_feed(self):
        rows = parse_rss(ATOM, {**SOURCE, "max_items": 10})
        self.assertEqual(rows[0]["url"], "https://www.rainews.it/film")

    def test_safe_url_rejects_bad_hosts_and_schemes(self):
        self.assertFalse(safe_http_url("http://www.artribune.com/a", "artribune.com"))
        self.assertFalse(safe_http_url("https://artribune.com.evil.test", "artribune.com"))
        self.assertTrue(safe_http_url("https://www.artribune.com/a", "artribune.com"))

    def test_canonical_removes_tracking(self):
        a = canonical_url("https://www.artribune.com/a/?utm_source=x&fbclid=1")
        b = canonical_url("https://artribune.com/a")
        self.assertEqual(a, b)

    def test_classify(self):
        self.assertEqual(category_for("Nuovo album e tour", None)[0], "Musica")
        self.assertEqual(category_for("Nuovo romanzo a fumetti", None)[0], "Manga & Libri")
        self.assertEqual(category_for("Nessuna parola pertinente", None)[0], None)

    def test_regression_false_positive_game_tech(self):
        # In v0.2 "app" matched MappaMondi e "aggrappava".
        self.assertEqual(category_for(
            "La guerra ibrida, come si combatte senza sparare un colpo. L'approfondimento a MappaMondi", None)[0], None)
        self.assertEqual(category_for(
            'Bimba di due anni scompare nel deserto in Arizona, anziano la trova: "Si aggrappava a me fortissimo"', None)[0], None)
        self.assertEqual(category_for("Sanremo Giovani, ecco i sei finalisti", None)[0], "Musica")

    def test_real_tech_story_and_word_roots(self):
        self.assertEqual(category_for("Nuova app per smartphone", None)[0], "Game & Tech")
        self.assertEqual(category_for("Un videogioco su console", None)[0], "Game & Tech")
        self.assertEqual(category_for("I due fidanzati nella stessa classe", None)[0], "People & Gossip")

    def test_magazine_topic_classification(self):
        self.assertEqual(category_for(
            "Il trucco degli interior designer per arredare il soggiorno", None)[0], "Lifestyle")
        self.assertEqual(category_for(
            "Intergalactic è giocabile: il nuovo gioco su console", None)[0], "Game & Tech")
        self.assertEqual(category_for(
            "Ghosting e dating: come affrontare un primo appuntamento", None)[0], "Amore & Vita")
        self.assertEqual(category_for(
            "Nuovi profumi e manicure di stagione", None)[0], "Beauty")
        self.assertEqual(category_for(
            "Nuovo quiz di curiosità e indovinelli", None)[0], "Quiz & Curiosità")

    def test_generic_program_segments_not_selected(self):
        source = {**SOURCE, "site_host": "rainews.it", "default_category": None}
        queue, _, report = compile_queue([(source, [
            {"title": "TG1 Libri del 22/11/2026",
             "url": "https://www.rainews.it/rubriche/tg1libri/video/2026/11/abc.html",
             "date": "Sun, 22 Nov 2026 10:00:00 GMT"}
        ])], at=AT)
        self.assertEqual(len(queue), 0)
        self.assertEqual(report["dropped"]["generic_program"], 1)

    def test_dedupe_and_history(self):
        parsed = parse_rss(RSS, SOURCE)
        queue, state, report = compile_queue([(SOURCE, parsed)], at=AT)
        self.assertEqual(len(queue), 1)
        self.assertEqual(report["selected"], 1)
        self.assertNotIn("body", queue[0])
        self.assertEqual(queue[0]["editorial_status"], "requires_human_review")
        second, _, rep2 = compile_queue([(SOURCE, parsed)], state, at=AT)
        self.assertEqual(second, [])
        self.assertEqual(rep2["dropped"]["already_seen"], 2)

    def test_research_mode_keeps_unpublished_leads_even_if_previously_seen(self):
        parsed = parse_rss(RSS, SOURCE)
        initial, history, _ = compile_queue([(SOURCE, parsed)], at=AT)
        self.assertEqual(len(initial), 1)
        repeated, newer_history, report = compile_queue(
            [(SOURCE, parsed)], history, at=AT,
            research_mode=True, pool_limit=180, per_category_limit=30)
        self.assertEqual(len(repeated), 1)
        self.assertEqual(report["dropped"]["already_seen"], 0)
        self.assertTrue(report["research_mode"])
        self.assertEqual(history["seen"], newer_history["seen"])
        fresh, research_history, _ = compile_queue(
            [(SOURCE, parsed)], at=AT, research_mode=True)
        self.assertEqual(len(fresh), 1)
        self.assertFalse(research_history["seen"])

    def test_cross_domain_entry_dropped(self):
        entries = [{"title": "Nuovo album", "url": "https://evil.example/album",
                    "date": "Sun, 22 Nov 2026 10:00:00 GMT"}]
        queue, _, report = compile_queue([(SOURCE, entries)], at=AT)
        self.assertEqual(len(queue), 0)
        self.assertEqual(report["dropped"]["invalid_link"], 1)

    def test_selection_rotates_across_all_available_categories(self):
        from newsroom import TOPICS, MAX_SELECTION
        words = ("falcone", "girasole", "tartaruga", "coccodrillo", "lampone")
        sources = []
        for category in TOPICS:
            source = {"name": "Test " + category, "site_host": "example.com",
                      "default_category": category, "max_items": 30}
            entries = [{"title": category + " approfondimento " + words[i],
                        "url": f"https://example.com/{len(sources)}/{i}",
                        "date": "Sun, 22 Nov 2026 10:00:00 GMT"}
                       for i in range(5)]
            sources.append((source, entries))
        queue, _, _ = compile_queue(sources, at=AT)
        self.assertEqual(len(queue), MAX_SELECTION)
        self.assertEqual({item["category"] for item in queue}, set(TOPICS))

    def test_no_source_does_not_crash(self):
        queue, _, report = compile_queue([], at=AT)
        self.assertEqual(queue, [])
        self.assertEqual(report["fetched_sources"], 0)


if __name__ == "__main__":
    unittest.main()
