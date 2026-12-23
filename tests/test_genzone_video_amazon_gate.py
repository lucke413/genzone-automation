import json, sys, unittest
sys.path.insert(0, "scripts")
from genzone_video_amazon_gate import (build_queries, verify_video,
    inject_inline_link, audit_article, product_eligible)
from genzone_video_search import search_official_video

class VideoCategories(unittest.TestCase):
    def test_queries_all_categories(self):
        for cat in ("film","serie_tv","reality","gossip","musica","creator","moda_beauty","eventi"):
            self.assertTrue(build_queries("MasterChef Italia", cat))
    def test_official_reality_clip_accepted(self):
        c={"url":"https://www.youtube.com/watch?v=abcdefghijk","title":"MasterChef Italia 16 clip ufficiale concorrenti","author_name":"Sky Italia","author_url":"https://www.youtube.com/@skyitalia"}
        self.assertIsNotNone(verify_video(c,"MasterChef Italia 2027: i concorrenti"))
    def test_fan_video_rejected(self):
        c={"url":"https://www.youtube.com/watch?v=abcdefghijk","title":"MasterChef Italia clip","author_name":"FanChannel99","author_url":"https://www.youtube.com/@fanchannel99"}
        self.assertIsNone(verify_video(c,"MasterChef Italia 2027"))
    def test_official_but_unrelated_rejected(self):
        c={"url":"https://www.youtube.com/watch?v=abcdefghijk","title":"Cucina veloce ricette","author_name":"Sky Italia","author_url":"https://www.youtube.com/@skyitalia"}
        self.assertIsNone(verify_video(c,"MasterChef Italia 2027 concorrenti"))
    def test_search_verifies_author(self):
        def fetch(url):
            if "results" in url:
                return '{"videoId":"abcdefghijk"}{"videoId":"lmnopqrstuv"}'
            if "abcdefghijk" in url:
                return json.dumps({"type":"video","title":"Uomini e Donne clip Giovanni tronista","author_name":"WittyTV","author_url":"https://www.youtube.com/@wittytv"})
            return json.dumps({"type":"video","title":"altro","author_name":"Fan","author_url":"https://www.youtube.com/@fan"})
        v=search_official_video("Uomini e Donne Giovanni","reality","Giovanni nuovo tronista Uomini e Donne",fetch=fetch)
        self.assertEqual(v["author_name"],"WittyTV")

class AmazonInline(unittest.TestCase):
    BODY="<p>Il film Scream torna in catalogo.</p><p>Altro testo su Scream qui.</p>"
    PROD={"name":"Scream","relevance":"subject_work"}
    def test_first_occurrence_only_with_rel_disclosure(self):
        html,ok=inject_inline_link(self.BODY,self.PROD,"tag-esistente-21",title="Scream compie 30 anni")
        self.assertTrue(ok); self.assertEqual(html.count("amazon.it"),1)
        self.assertIn('rel="sponsored nofollow noopener"',html)
        self.assertIn("link affiliato Amazon",html)
        self.assertIn("tag=tag-esistente-21",html)
    def test_tangential_rejected(self):
        self.assertFalse(product_eligible({"name":"Libro Coach"},"Napoli in ritiro","testo Libro Coach finale",()))
        html,ok=inject_inline_link("<p>Libro Coach</p>",{"name":"Libro Coach"},"t-21",title="Napoli")
        self.assertFalse(ok)
    def test_no_tag_no_link(self):
        html,ok=inject_inline_link(self.BODY,self.PROD,"",title="Scream")
        self.assertFalse(ok)
    def test_no_duplicate(self):
        html,_=inject_inline_link(self.BODY,self.PROD,"t-21",title="Scream")
        html2,ok=inject_inline_link(html,self.PROD,"t-21",title="Scream")
        self.assertFalse(ok); self.assertEqual(html2.count("amazon.it"),1)
    def test_audit_flags_missing(self):
        a=audit_article("<p>Scream</p>",self.PROD,title="Scream 30 anni")
        self.assertIn("amazon_missing_for_cited_product",a["problems"])
    def test_audit_ok_after_inject(self):
        html,_=inject_inline_link(self.BODY,self.PROD,"t-21",title="Scream")
        a=audit_article(html,self.PROD,title="Scream")
        self.assertTrue(a["ok"],a)

if __name__=="__main__":
    unittest.main()
