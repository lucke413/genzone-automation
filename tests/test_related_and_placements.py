import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from article_media import media_issues, place_media_in_body, click_to_load_player
from article_recommendations import validate_recommendations, recommendation_cards
from localwp_publish import build_content


class FakeWP:
    root = "https://genzone-test.local/wp-json/wp/v2"
    def category_id(self, name):
        if name != "Musica":
            raise AssertionError(name)
        return 14

    def request(self, route, params=None, payload=None):
        if route == "posts":
            if params.get("slug") == "scelta-della-redazione":
                return [self.post(88, "scelta-della-redazione", "Da guardare oggi")], {}
            if params.get("slug") == "gia-letta":
                return [self.post(89, "gia-letta", "Gia letta")], {}
            if params.get("slug") == "bozza-riservata":
                return [self.post(90, "bozza-riservata", "NON PUBBLICARE", "draft")], {}
            if params.get("status") == "publish" and params.get("categories") == 14:
                return [self.post(88, "scelta-della-redazione", "Da guardare oggi"),
                        self.post(19, "news-in-tema", "News &lt;dal&gt; palco"),
                        self.post(90, "bozza-riservata", "Bozza riservata", "draft"),
                        self.post(33, "fuori", "Fuori", link="https://evil.example.com/post")], {}
            return [], {}
        if route == "media/5":
            return {"id": 5, "media_type": "image",
                    "source_url": "https://genzone-test.local/wp-content/uploads/2026/11/5.png"}, {}
        if route == "media/7":
            return {"id": 7, "media_type": "video",
                    "source_url": "https://genzone-test.local/wp-content/uploads/2026/11/7.mp4"}, {}
        raise AssertionError(route)

    @staticmethod
    def post(id, slug, title, status="publish", link=None):
        return {"id": id, "slug": slug, "status": status,
                "title": {"rendered": title},
                "link": link or "https://genzone-test.local/" + slug + "/"}


class RecommendationsTests(unittest.TestCase):
    def test_featured_and_related_only_public_and_same_host(self):
        article = {"id": "mio-articolo", "category": "Musica",
                   "recommendations": {
                       "highlight_slugs": ["scelta-della-redazione", "bozza-riservata"],
                       "related_slugs": ["gia-letta"],
                       "max_related": 3, "auto_same_category": True}}
        markup = recommendation_cards(FakeWP(), article)
        self.assertIn("Da non perdere", markup)
        self.assertIn("Leggi anche", markup)
        self.assertIn("Da guardare oggi", markup)
        self.assertIn("Gia letta", markup)
        self.assertIn("News &lt;dal&gt; palco", markup)
        self.assertEqual(markup.count("Da guardare oggi"), 1)
        self.assertNotIn("Bozza riservata", markup)
        self.assertNotIn("https://evil.example.com", markup)
        self.assertLess(markup.index("Da non perdere"), markup.index("Leggi anche"))

    def test_invalid_recommendations_fail_validation(self):
        self.assertTrue(validate_recommendations({"max_related": -1}))
        self.assertTrue(validate_recommendations({"highlight_slugs": ["https://evil.example"]}))
        self.assertTrue(validate_recommendations({"max_related": True}))
        self.assertFalse(validate_recommendations({"max_related": 0, "highlight_slugs": []}))

    def test_unpublished_only_causes_no_section(self):
        markup = recommendation_cards(FakeWP(), {"id": "mio-articolo",
             "recommendations": {"max_related": 0, "auto_same_category": False,
                                 "highlight_slugs": ["bozza-riservata"]}})
        self.assertEqual(markup, "")

    def test_recommendations_appended_to_article_bottom_after_media(self):
        wp = FakeWP()
        article = {"id": "mio-articolo", "category": "Musica", "body": "# Sottotitolo\n\nTesto",
                   "sources": [], "photo": {"status": "none"},
                   "media": [
                       {"type": "inline_image", "status": "cleared", "wp_media_id": 5,
                        "credit": "GENZONE", "licence": "Originale",
                        "source_page": "https://genzone-test.local",
                        "alt": "Scena colorata", "placement": "after_paragraph_1"}],
                   "recommendations": {"highlight_slugs": ["scelta-della-redazione"],
                                       "auto_same_category": True, "max_related": 3}}
        markup = build_content(article, wp)
        self.assertLess(markup.index("genzone-photo"), markup.index("Testo"))
        self.assertLess(markup.index("Testo"), markup.index("Da non perdere"))


class InlineMediaTests(unittest.TestCase):
    def test_multiple_photos_video_reel_and_official_post_in_body(self):
        image = {"type": "inline_image", "status": "cleared", "wp_media_id": 5,
                 "credit": "GENZONE", "licence": "Originale",
                 "source_page": "https://genzone-test.local", "alt": "Immagine"}
        video = {"type": "video_file", "status": "cleared", "wp_media_id": 7,
                 "title": "Reel GENZONE", "source_page": "https://genzone-test.local",
                 "credit": "GENZONE", "licence": "Originale",
                 "presentation": "reel", "placement": "after_paragraph_2"}
        reel = {"type": "official_video", "status": "reviewed", "title": "Reel pubblico",
                "provider": "instagram", "url": "https://www.instagram.com/reel/ABCDEFG/",
                "official_account_confirmed": True, "display": "embed",
                "presentation": "reel", "placement": "after_paragraph_3"}
        article = {"body": "# Intro\n\nPrimo.\n\nSecondo.\n\nTerzo.\n\nQuarto.",
                   "photo": {"status": "none"}, "sources": [],
                   "media": [
                       {**image, "placement": "after_paragraph_1"},
                       video, reel,
                       {**image, "caption": "Scatto due", "placement": "after_paragraph_4"}]}
        self.assertEqual(media_issues(article["media"]), [])
        content = build_content(article, FakeWP())
        self.assertEqual(content.count("genzone-photo"), 2)
        self.assertIn("genzone-reel", content)
        self.assertIn('srcdoc="', content)
        self.assertIn("Apri su instagram", content)
        self.assertLess(content.index("genzone-reel"), content.index("Secondo"))
        self.assertLess(content.index("genzone-click-to-load"), content.index("Terzo"))
        self.assertEqual(content.count("<img "), 2)
        self.assertNotIn("Scatto due", content)  # captions hidden unless explicitly requested
        self.assertNotIn('src="https://www.instagram.com', content)

    def test_refuses_invalid_inline_position(self):
        bad = {"type": "official_video", "status": "reviewed", "title": "Reel",
               "provider": "tiktok", "url": "https://www.tiktok.com/@sample/video/123456789",
               "official_account_confirmed": True,
               "placement": "after_paragraph_999"}
        self.assertTrue(media_issues([bad]))
        with self.assertRaisesRegex(RuntimeError, "Media placement beyond"):
            place_media_in_body("<p>Hello</p>", {3: ["oops"]}, [])

    def test_player_url_is_escaped_and_loads_only_after_click(self):
        card = click_to_load_player({"provider": "youtube",
               "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
               "title": 'Video "speciale"', "presentation": "landscape"})
        self.assertIn("youtube-nocookie.com/embed/", card)
        self.assertNotIn('iframe title="Video "speciale"', card)
        self.assertNotIn('src="https://www.youtube', card)
        self.assertIn("Tocca per riprodurre", card)


if __name__ == "__main__":
    unittest.main()
