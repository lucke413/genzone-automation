import sys, unittest
from datetime import datetime, timezone
sys.path.insert(0, "scripts")
import genzone_editorial_watchdog as w
import genzone_instagram_publish as ig

def run(created, status="completed", conclusion="success"):
    return {"head_branch":"main","path":".github/workflows/genzone-gemini-editorial.yml",
            "head_repository":{"full_name":"o/r"},"created_at":created,
            "updated_at":created,"status":status,"conclusion":conclusion}

class Watchdog(unittest.TestCase):
    def test_late_evening_recovery_window(self):
        now = datetime(2026,12,29,22,30,tzinfo=timezone.utc)  # 23:30 Rome
        plan = w.recovery_plan(now,"o/r",{w.WORKFLOW:[],w.PUBLISHER:[],w.SOCIAL:[]},edition_count=0)
        self.assertTrue(plan)
    def test_full_edition_no_dispatch(self):
        now = datetime(2026,12,29,10,0,tzinfo=timezone.utc)
        self.assertEqual(w.recovery_plan(now,"o/r",{},edition_count=8),[])

class Instagram(unittest.TestCase):
    def post(self, alt="Foto di repertorio: Irama"):
        return {"id":1,"date":"2026-12-29T10:00:00","link":"https://x/1",
                "title":{"rendered":"Irama"},"excerpt":{"rendered":"News"},
                "content":{"rendered":""},
                "_embedded":{"wp:featuredmedia":[{"source_url":"https://x/a.jpg","alt_text":alt,"caption":{"rendered":""}}]}}
    def test_eligible_and_dedupe(self):
        self.assertTrue(ig.eligible(self.post(), set()))
        self.assertFalse(ig.eligible(self.post(), {1}))
    def test_generic_rejected(self):
        self.assertFalse(ig.eligible(self.post("Illustrazione editoriale originale"), set()))
    def test_evening_completion(self):
        now = datetime(2026,12,29,19,30,tzinfo=ig.ROME)
        need, done = ig.needed_today({"posts":[{"date":"2026-12-29"}]}, now)
        self.assertEqual((need,done),(2,1))
    def test_caption_link_in_bio(self):
        self.assertIn("link in bio", ig.caption(self.post()))

if __name__ == "__main__":
    unittest.main()
