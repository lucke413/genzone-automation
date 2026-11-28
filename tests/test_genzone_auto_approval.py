import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_auto_approval import exact_review,promote,editorial_poll
class AutoApprovalTests(unittest.TestCase):
    def test_incomplete_visual_review_never_passes(self):
        self.assertFalse(exact_review({"eligible":True,"issues":[]}))
    def test_all_checks_required(self):
        d={k:True for k in ("eligible","all_facts_supported","original","title_supported","both_images_relevant","images_distinct","no_person_identification","illustrations_not_event_claims")}
        d.update(issues=[],alt=["Console di gioco, immagine illustrativa","Controller, immagine illustrativa"])
        self.assertTrue(exact_review(d))
        d["images_distinct"]=False
        self.assertFalse(exact_review(d))
    def test_gossip_not_auto_approved(self):
        self.assertIsNone(promote(None,{"category":"People & Gossip"},{"source_url":"https://blog.it.playstation.com/a"},None,set()))
    def test_unofficial_source_not_auto_approved(self):
        self.assertIsNone(promote(None,{"category":"Game & Tech"},{"source_url":"https://example.com/a"},None,set()))

    def test_valid_poll_preserved(self):
        poll={"question":"Quale funzione vuoi provare?","options":["Audio","Video"]}
        self.assertEqual(editorial_poll({"poll":poll}),poll)
    def test_missing_or_invalid_poll_has_neutral_fallback(self):
        expected=editorial_poll({})
        self.assertEqual(len(expected["options"]),3)
        self.assertEqual(editorial_poll({"poll":{"question":"x"}}),expected)

    def test_expanded_nonpersonal_primary_scope(self):
        from genzone_auto_approval import allowed_primary,APPROVAL_CAPS
        self.assertTrue(allowed_primary("Musica","https://newsroom.spotify.com/2026/11/27/new-music-feature/"))
        self.assertTrue(allowed_primary("Cinema & TV","https://www.netflix.com/tudum/articles/new-series-release-date"))
        self.assertFalse(allowed_primary("People & Gossip","https://newsroom.spotify.com/2026/11/27/new-music-feature/"))
        self.assertFalse(allowed_primary("Cinema & TV","https://netflix.com/login"))
        self.assertFalse(allowed_primary("Musica","https://example.com/news/new-feature"))
        self.assertGreaterEqual(sum(APPROVAL_CAPS.values()),15)

    def test_new_official_sources_are_path_and_category_scoped(self):
        from genzone_auto_approval import allowed_primary
        self.assertTrue(allowed_primary("Game & Tech","https://www.apple.com/newsroom/2026/11/new-ipad/"))
        self.assertFalse(allowed_primary("Game & Tech","https://www.apple.com/shop/buy-iphone"))
        self.assertTrue(allowed_primary("Trend & Viral","https://blog.youtube/news-and-events/new-creator-feature/"))
        self.assertFalse(allowed_primary("People & Gossip","https://blog.youtube/news-and-events/new-creator-feature/"))
        self.assertFalse(allowed_primary("Trend & Viral","https://blog.youtube/about/"))
