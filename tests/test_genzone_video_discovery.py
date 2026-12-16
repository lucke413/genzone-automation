"""Video discovery, legge Luca 16/12/2026: TikTok/Instagram/YouTube are
searched in EVERY category (reality-talent included), never invented.
Authenticity gates unchanged: evidence page on a first-party/reputable
host must link the exact post (and the TikTok/Instagram profile), the
platform oEmbed must confirm the author, and the video title must match
the story. An unverifiable candidate is dropped, not promoted.
"""
import pathlib
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import genzone_video_discovery as vd

SRC = "https://endemolshine.it/news/masterchef-italia-nasce-la-nuova-masterclass/"
DOC = {
    "slug": "masterchef-italia-16-shock-test-17-dicembre",
    "category_slug": "reality-talent",
    "title": "MasterChef Italia 16, domani si completa la Masterclass: Golden Pass e Shock Test",
    "excerpt": "Ultimi grembiuli bianchi su Sky Uno e NOW.",
    "sections": [{"type": "paragraph",
                  "text": "MasterChef Italia assegna gli ultimi grembiuli bianchi "
                          "con Golden Pass e Shock Test in Masterclass."}],
    "sources": [{"name": "Endemol Shine Italy", "url": SRC}],
    "social_candidates": [],
    "social_embeds": [],
}
YT = "https://www.youtube.com/watch?v=MT7AjcftDPc"
TT = "https://www.tiktok.com/@masterchefitalia/video/1234567890123456789"
IG = "https://www.instagram.com/reel/ABC123xyz-_/"

def page(links, text="MasterChef Italia Masterclass Golden Pass Shock Test"):
    return {"url": SRC, "title": "MasterChef Italia", "text": text, "links": links}

class RealityTalentVideoSearchTests(unittest.TestCase):
    """Replaces test_non_news_categories_are_not_searched_for_video:
    reality-talent IS searched now; verification decides, not category."""

    def discover(self, links, yt_meta=None, tt_meta=None, text=None):
        with mock.patch.object(vd, "read_page",
                               return_value=page(links, text or page([])["text"])), \
             mock.patch.object(vd, "metadata", return_value=yt_meta or {
                 "title": "MasterChef Italia 16: Golden Pass e Shock Test",
                 "author_name": "MasterChef Italia",
                 "author_url": "https://www.youtube.com/@masterchefitalia"}), \
             mock.patch.object(vd, "tiktok_metadata", return_value=tt_meta or {
                 "title": "MasterChef Italia Shock Test",
                 "author_url": "https://www.tiktok.com/@masterchefitalia"}):
            return vd.discover(dict(DOC))

    def test_reality_talent_youtube_searched_and_verified(self):
        out = self.discover([YT])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["provider"], "youtube")
        self.assertTrue(out[0]["official_account_verified"])
        self.assertTrue(out[0]["story_match_verified"])
        self.assertEqual(out[0]["evidence_url"], SRC)

    def test_reality_talent_tiktok_searched_profile_and_oembed(self):
        out = self.discover(["https://www.tiktok.com/@masterchefitalia", TT])
        self.assertEqual([x["provider"] for x in out], ["tiktok"])
        self.assertEqual(out[0]["account"], "@masterchefitalia")

    def test_reality_talent_instagram_searched_exact_post_and_profile(self):
        out = self.discover(["https://www.instagram.com/masterchefitalia/", IG])
        self.assertEqual([x["provider"] for x in out], ["instagram"])
        self.assertEqual(out[0]["account"], "@masterchefitalia")

    def test_unverified_candidates_still_dropped(self):
        # TikTok without profile link on the evidence page: dropped.
        self.assertEqual(self.discover([TT]), [])
        # YouTube whose oEmbed title does not match the story: dropped.
        self.assertEqual(self.discover([YT], yt_meta={
            "title": "Ricette veloci per cena", "author_name": "Altro",
            "author_url": "https://www.youtube.com/@altro"}), [])
        # TikTok oEmbed author different from linked account: dropped.
        self.assertEqual(self.discover(
            ["https://www.tiktok.com/@masterchefitalia", TT], tt_meta={
                "title": "MasterChef Italia Shock Test",
                "author_url": "https://www.tiktok.com/@impostore"}), [])

    def test_unknown_evidence_host_never_searched(self):
        doc = dict(DOC, sources=[{"name": "Ignoto",
                                  "url": "https://unknown.example/post"}])
        with mock.patch.object(vd, "read_page",
                               return_value=page([YT])) as read:
            self.assertEqual(vd.discover(doc), [])
            read.assert_not_called()

if __name__ == "__main__":
    unittest.main()
