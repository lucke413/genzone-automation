import sys, unittest
sys.path.insert(0, "scripts")
from genzone_video_amazon_gate import *

BODY = "<p>Nike presenta le Shai 002.</p><p>Design scolpito.</p><p>Uscita futura.</p>"
PRODUCT = {"creator":"Nike","brand":"Nike","name":"Shai 002","category":"scarpe da basket",
 "generic_category":"scarpe","exact_available":False,"relevance":"subject_work",
 "source_evidence":"Comunicato Nike sul lancio Shai 002 citato nelle fonti"}

class NikeAmazon(unittest.TestCase):
    def test_generic_fallback_query(self):
        self.assertEqual(effective_query(PRODUCT), "scarpe Nike")
    def test_box_only_advertising_heading(self):
        html, ok = inject_mid_article_box(BODY, PRODUCT, "tag-21", "Nike Shai 002")
        self.assertTrue(ok); self.assertIn("Pubblicità", html)
        self.assertIn("k=scarpe+Nike", html)
        for forbidden in ("Box a metà", "IL PRODOTTO CITATO", "prodotto citato"):
            self.assertNotIn(forbidden, html)
    def test_inline_generic_brand(self):
        html, ok = inject_inline_link(BODY, PRODUCT, "tag-21", "Nike Shai 002")
        self.assertTrue(ok); self.assertIn(">Nike</a>", html); self.assertIn("k=scarpe+Nike", html)
    def test_exact_when_available(self):
        p={**PRODUCT,"exact_available":True}
        self.assertEqual(effective_query(p), "Nike Shai 002 scarpe da basket")
    def test_search_titles_mismatch_fallback(self):
        p={**PRODUCT,"exact_available":True,"search_titles":["Scarpe Nike Air"]}
        self.assertEqual(effective_query(p), "scarpe Nike")
    def test_audit_rejects_internal_text(self):
        html,_=inject_mid_article_box(BODY,PRODUCT,"tag-21","Nike Shai 002")
        self.assertIn("amazon_box_internal_text_visible", audit_article(html+"Box a metà articolo",PRODUCT,"Nike Shai 002")["problems"])

if __name__=="__main__": unittest.main()
