import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path.home() / "workspace/genzone-fix/fix7/scripts"))
sys.path.append(str(Path.home() / "workspace/genzone-fix/repo/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import genzone_video_discovery as vd

DOC = {"title": "Nike presenta la nuova sneaker Air Zoom",
       "excerpt": "La sneaker Nike debutta oggi",
       "sections": [{"type": "paragraph", "text": "Nike annuncia la sneaker Air Zoom con nuove colorazioni."}],
       "sources": [{"name": "Nike", "url": "https://about.nike.com/en/newsroom/releases/air-zoom"}],
       "social_embeds": []}

def page(links, text="Nike sneaker Air Zoom presentazione ufficiale", title="Nike Air Zoom"):
    return lambda url, allowed: {"url": url, "title": title, "text": text, "links": links}

class Fix8Tests(unittest.TestCase):
    def test_instagram_post_and_profile_evidence(self):
        vd.read_page = page(["https://www.instagram.com/reel/AbC123xYz/",
                             "https://www.instagram.com/nike/"])
        out = vd.discover(dict(DOC))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["provider"], "instagram")
        self.assertEqual(out[0]["account"], "@nike")
        self.assertTrue(out[0]["official_account_verified"])

    def test_instagram_without_profile_rejected(self):
        vd.read_page = page(["https://www.instagram.com/reel/AbC123xYz/"])
        self.assertEqual(vd.discover(dict(DOC)), [])

    def test_instagram_story_mismatch_rejected(self):
        vd.read_page = page(["https://www.instagram.com/reel/AbC123xYz/",
                             "https://www.instagram.com/nike/"],
                            text="Ricette di cucina e giardinaggio domestico", title="Cucina domestica")
        self.assertEqual(vd.discover(dict(DOC)), [])

    def test_evil_instagram_host_rejected(self):
        self.assertEqual(vd.instagram_url("https://www.instagram.com.evil.example/reel/AbC123/"), "")
        self.assertEqual(vd.instagram_profile("https://www.instagram.com/explore/"), "")

if __name__ == "__main__":
    unittest.main()
