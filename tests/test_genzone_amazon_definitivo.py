import sys, unittest
sys.path.insert(0, "scripts")
from genzone_video_amazon_gate import (product_eligible, inject_inline_link,
    inject_mid_article_box, audit_article, amazon_search_url)

P = {"name": "Vivian", "creator": "Alex Fontana", "category": "singolo",
     "relevance": "cited_in_source",
     "source_evidence": "Il brano Vivian di Alex Fontana uscito il 20 novembre",
     "description": "Vivian è il singolo di Alex Fontana citato nell'articolo, uscito con Atlantic Records Italy."}
BODY = ("<p>Alex Fontana ha annunciato il tour.</p>"
        "<p>Il brano Vivian ha raggiunto la Top Singoli FIMI.</p>"
        "<p>Le date sono sei in tutta Italia.</p>"
        "<p>Prevendita su Ticketone.</p>")

class AmazonDefinitivo(unittest.TestCase):
    def test_precise_query(self):
        self.assertIn("Alex+Fontana+Vivian+singolo",
                      amazon_search_url("Vivian", "tag-21", "Alex Fontana", "singolo"))
    def test_eligible(self):
        self.assertTrue(product_eligible(P, "Tour Alex Fontana", BODY,
                                         ["Vivian di Alex Fontana"]))
    def test_tangential_spotify_rejected(self):
        bad = {"name": "Stai ascoltando", "creator": "Spotify", "category": "singolo",
               "relevance": "cited_in_source", "source_evidence": "x"*30}
        self.assertFalse(product_eligible(bad, "Coda Spotify",
                         "<p>Guida.</p><p>Stai ascoltando il brano.</p>"))
    def test_no_creator_category_rejected(self):
        self.assertFalse(product_eligible({"name": "Vivian"}, "t", BODY))
    def test_final_paragraph_only_rejected(self):
        self.assertFalse(product_eligible(P, "Tour",
                         "<p>Tour.</p><p>Date.</p><p>Compra Vivian.</p>",
                         ["Vivian di Alex Fontana"]))
    def test_inline_first_exact(self):
        html, ok = inject_inline_link(BODY, P, "tag-21", "Tour",
                                      ["Vivian di Alex Fontana"])
        self.assertTrue(ok); self.assertIn("gz-amazon-inline", html)
        self.assertIn("sponsored", html); self.assertIn("link affiliato", html)
    def test_box_mid_article_described(self):
        html, ok = inject_mid_article_box(BODY, P, "tag-21", "Tour",
                                          ["Vivian di Alex Fontana"])
        self.assertTrue(ok); self.assertIn("IL PRODOTTO CITATO", html)
        self.assertIn("Alex Fontana — Vivian", html)
        pos = html.index("gz-amazon-box") / len(html)
        self.assertTrue(0.1 < pos < 0.9)
        self.assertLess(html.index("gz-amazon-box"), html.index("Prevendita"))
    def test_audit_blocks_generic_sidebar(self):
        r = audit_article(BODY + "<aside>Crea la tua Moda</aside>", P, "Tour",
                          ["Vivian di Alex Fontana"])
        self.assertIn("amazon_generic_sidebar_present", r["problems"])
        self.assertFalse(r["shareable"])
    def test_audit_ok_box_inline(self):
        html, _ = inject_inline_link(BODY, P, "tag-21", "Tour", ["Vivian di Alex Fontana"])
        html, _ = inject_mid_article_box(html, P, "tag-21", "Tour", ["Vivian di Alex Fontana"])
        r = audit_article(html, P, "Tour", ["Vivian di Alex Fontana"])
        self.assertEqual(r["problems"], [], r)
        self.assertTrue(r["shareable"])

if __name__ == "__main__":
    unittest.main()
