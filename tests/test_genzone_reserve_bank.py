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
