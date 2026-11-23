import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from article_media import (
    media_issues, photo_issues, supported_provider_url, media_blocks,
    place_media_in_body,
)
from localwp_publish import build_content, render_inline
from daily_issue import approval, check, load, ROOT


def valid_audio():
    return {
        "type": "audio_interview", "status": "cleared", "wp_media_id": 42,
        "title": "Dietro le quinte", "interviewer": "Redazione Gen-Zone",
        "interviewee": "Artista", "transcript": "Domanda: ciao\nRisposta: bene",
        "consent_recorded": True, "source_page": "https://example.org/licenza",
        "licence": "diritti concessi per questa intervista", "credit": "Gen-Zone",
    }


class MediaTests(unittest.TestCase):
    def test_real_drafts_still_pass_structural_check(self):
        rules = load(ROOT / "config/content_policy.json")
        for path in sorted((ROOT / "content/drafts").glob("*.json")):
            with self.subTest(path=path.name):
                article = load(path)
                self.assertEqual(check(article, rules), [])
                self.assertFalse(approval(article, rules)[0])

    def test_sources_are_internal_by_default(self):
        article = {
            "body": "# Apertura\n\nRai ha dichiarato i risultati.",
            "sources": [{"name": "Rai", "url": "https://www.rai.it/news", "role": "primary"}],
            "photo": {"status": "none"}, "media": [],
        }
        html = build_content(article)
        self.assertNotIn("<h2>Fonti", html)
        self.assertNotIn("https://www.rai.it/news", html)
        article["body"] += " Secondo [[source:0|la nota ufficiale Rai]]."
        html = build_content(article)
        self.assertIn('href="https://www.rai.it/news"', html)
        self.assertIn(">la nota ufficiale Rai</a>", html)
        self.assertNotIn("<h2>Fonti", html)

    def test_source_label_cannot_inject_html_and_invalid_index_fails(self):
        links = [{"url": "https://example.org/article"}]
        rendered = render_inline("[[source:0|<script>x</script>]]", links)
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        with self.assertRaisesRegex(RuntimeError, "missing source"):
            render_inline("[[source:1|out of range]]", links)

    def test_official_urls_are_restricted_to_actual_posts(self):
        self.assertTrue(supported_provider_url("youtube", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"))
        self.assertTrue(supported_provider_url("youtube", "https://youtu.be/dQw4w9WgXcQ"))
        self.assertTrue(supported_provider_url("spotify", "https://open.spotify.com/episode/2iIAu7ukFOeqS9Z3HhQ5gZ"))
        self.assertFalse(supported_provider_url("youtube", "https://youtube.com.evil.tld/watch?v=dQw4w9WgXcQ"))
        self.assertFalse(supported_provider_url("youtube", "https://www.youtube.com/"))
        self.assertFalse(supported_provider_url("youtube", "http://www.youtube.com/watch?v=dQw4w9WgXcQ"))

    def test_audio_interview_requires_consent_and_transcript(self):
        a = valid_audio()
        self.assertEqual(media_issues([a]), [])
        a["consent_recorded"] = False
        self.assertIn("missing interview consent", " ".join(media_issues([a])))
        a["consent_recorded"] = True
        del a["transcript"]
        self.assertIn("missing transcript", " ".join(media_issues([a])))

    def test_cleared_inline_image_requires_rights_alt_local_id(self):
        photo = {"status": "cleared", "wp_media_id": 6,
                 "licence": "CC BY", "credit": "Autore",
                 "source_page": "https://commons.wikimedia.org/wiki/File:X", "alt": "Test"}
        self.assertEqual(photo_issues(photo), [])
        inline = {**photo, "type": "inline_image", "placement": "after_paragraph_2"}
        self.assertEqual(media_issues([inline]), [])
        inline["alt"] = ""
        self.assertTrue(media_issues([inline]))

    def test_pending_media_blocks_publication_not_draft(self):
        article = load(ROOT / "content/drafts/playlist-concerto-preparazione.json")
        rules = load(ROOT / "config/content_policy.json")
        article["media"] = [{"type": "inline_image", "status": "review_needed"}]
        self.assertEqual(check(article, rules), [])
        article["publication"]["status"] = "approved"
        article["review"] = {key: True for key in
                             ("facts_checked","originality_checked","rights_checked",
                              "title_checked","editor_approved")}
        approved, errors = approval(article, rules)
        self.assertFalse(approved)
        self.assertIn("media awaiting rights/editorial review", errors)

    class FakeWP:
        root = "https://genzone-test.local/wp-json/wp/v2"
        def request(self, route, params=None, payload=None):
            names = {"media/5": "image", "media/42": "audio", "media/7": "video"}
            if route not in names:
                raise AssertionError(route)
            ident = int(route.partition("/")[2])
            ext = {"image": "jpg", "audio": "mp3", "video": "mp4"}[names[route]]
            return {
                "id": ident, "media_type": names[route],
                "source_url": f"https://genzone-test.local/wp-content/uploads/2026/11/{ident}.{ext}",
            }, {}

    def test_render_mixed_images_audio_video_without_autoplay_or_external_iframes(self):
        base = {
            "body": "# Test\n\nTesto primo.\n\nTesto secondo.",
            "sources": [], "photo": {"status": "none"},
            "media": [
                {"type": "inline_image", "status": "cleared", "wp_media_id": 5,
                 "credit": "Fotografa", "licence": "CC BY 4.0",
                 "source_page": "https://example.org/photo",
                 "alt": "Scena", "placement": "after_paragraph_2"},
                valid_audio(),
                {"type": "video_file", "status": "cleared", "wp_media_id": 7,
                 "title": "Clip originale", "credit": "Gen-Zone",
                 "licence": "Tutti i diritti concessi",
                 "source_page": "https://example.org/video"},
                {"type": "official_video", "status": "reviewed",
                 "title": "Intervista ufficiale", "provider": "youtube",
                 "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                 "official_account_confirmed": True},
            ],
        }
        html = build_content(base, self.FakeWP())
        self.assertIn("genzone-photo", html)
        self.assertIn('alt="Scena"', html)
        self.assertIn('after', str(base["media"]))  # verify source placement definition
        self.assertIn("<audio controls preload=", html)
        self.assertIn("<video controls preload=", html)
        self.assertIn("trascrizione dell’intervista", html)
        self.assertIn('rel="noopener noreferrer"', html)
        self.assertNotIn("<iframe", html)
        self.assertNotIn("autoplay", html)
        self.assertLess(html.index("Testo secondo"), html.index("genzone-photo"))

    def test_media_url_must_be_on_same_local_site(self):
        class EvilWP(self.FakeWP):
            def request(self, route, params=None, payload=None):
                result, headers = super().request(route, params=params, payload=payload)
                result["source_url"] = "https://evil.example.com/wp-content/uploads/x.mp3"
                return result, headers
        with self.assertRaisesRegex(RuntimeError, "outside the local"):
            build_content({"body": "Ciao", "sources": [],
                           "photo": {"status": "none"}, "media": [valid_audio()]},
                          EvilWP())


if __name__ == "__main__":
    unittest.main()
