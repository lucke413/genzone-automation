import sys,unittest
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_reserve_bank import allowed_seed,trusted_run,valid_reserve,source_digest,topics
from genzone_auto_approval import allowed_primary
class ReserveTests(unittest.TestCase):
    def test_exact_seed_and_categories(self):
        for t in topics():self.assertTrue(allowed_seed(t["category"],t["url"]))
        self.assertFalse(allowed_seed("Moda","https://example.com/fashion"))
        self.assertGreaterEqual(len({t["category"] for t in topics()}),8)
    def test_no_fake_approval(self):
        self.assertFalse(valid_reserve({"approval_method":"automated_evergreen_text_and_visual_review"},date(2026,11,28)))
        self.assertNotEqual(source_digest("old"),source_digest("new"))
    def test_artifacts_only_from_completed_trusted_editorial_run(self):
        r={"head_branch":"main","path":".github/workflows/genzone-gemini-editorial.yml","status":"completed","head_repository":{"full_name":"a/b"},"repository":{"full_name":"a/b"}}
        self.assertTrue(trusted_run(r,"a/b"))
        self.assertFalse(trusted_run({**r,"head_branch":"fork"},"a/b"))
        self.assertFalse(trusted_run({**r,"status":"in_progress"},"a/b"))
    def test_official_pop_sources(self):
        self.assertTrue(allowed_primary("Reality & Talent","https://www.wittytv.it/amici/una-puntata/"))
        self.assertTrue(allowed_primary("Moda","https://newsroom.pinterest.com/en/news/fashion-trends/"))
        self.assertFalse(allowed_primary("People & Gossip","https://www.wittytv.it/login"))
        self.assertFalse(allowed_primary("Beauty","https://example.com/news/cosmetic/"))

    def test_seed_catalog_can_exceed_reserve_target(self):
        self.assertGreaterEqual(len({t['url'] for t in topics()}),40)


    def test_graphic_evergreen_requires_real_independent_review(self):
        from genzone_reserve_bank import evergreen_checkpoint,checked_evergreen_checkpoint
        from genzone_media_policy import CORE,RESERVE_GRAPHIC,approved_graphic
        source={"url":"https://example.com/guide","title":"Guida","text":"Testo della fonte"}
        article={"title":"Una guida utile per i lettori","excerpt":"Sommario","sections":[{"type":"paragraph","text":"Guida verificata"}]}
        review={**{k:True for k in CORE},"pass":True,"evergreen":True,"issues":[]}
        article["independent_evergreen_review"]=evergreen_checkpoint(article,source,review,"verified-model")
        self.assertIsNotNone(checked_evergreen_checkpoint(article,source))
        self.assertIsNone(checked_evergreen_checkpoint(article,{**source,"text":"Changed"}))
        # Fix13 reduced controls: the independent evergreen review is the
        # truth minimum only (the reviewer prompt no longer asks for an
        # "evergreen" flag; evergreen-ness comes from the seed/topic and
        # the validity window). A truth flag False still blocks both the
        # checkpoint and the graphic approval.
        self.assertIsNone(evergreen_checkpoint(article,source,{**review,"all_facts_supported":False},"verified-model"))
        self.assertIsNone(evergreen_checkpoint(article,source,{**review,"not_misleading":False},"verified-model"))
        doc={"approval_method":RESERVE_GRAPHIC,"media_mode":"editorial_graphic","photo_specs":[],"sources":[{"url":source["url"]}],"approval_evidence":{"primary_url":source["url"],"text_review":{"pass":True,"issues":[]},"editorial_review":article["independent_evergreen_review"]["review"]}}
        self.assertTrue(approved_graphic(doc))
        doc["approval_evidence"]["editorial_review"]["all_facts_supported"]=False
        self.assertFalse(approved_graphic(doc))
