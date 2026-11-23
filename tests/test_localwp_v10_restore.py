"""LocalWP v10 regression tests: media recovery never rewrites article copy."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from localwp_v10_restore import (
    safe_local_src, sourced_social_embeds, insert_social_near_source,
    insert_at_paragraph, historical_cover, inline_exact_photos,
    make_plan, restore,
)
from localwp_live_showcase import media_filename
from daily_issue import ROOT, load


class WP:
    root = "http://genzone-test.local/wp-json/wp/v2"
    def __init__(self):
        self.writes = []
        self.media = {}

    def request(self, route, params=None, payload=None):
        if payload is not None:
            self.writes.append((route, payload))
            raise AssertionError("Tests must not write to WordPress")
        if route == "settings":
            return {"url": "http://genzone-test.local"}, {}
        if route == "media":
            return list(self.media.values()), {"X-WP-TotalPages": "1"}
        if route.startswith("media/"):
            return self.media[int(route.split("/")[1])], {}
        if route.endswith("/revisions"):
            return [], {}
        raise AssertionError("Unexpected WordPress route " + route)

    def all_posts(self, params):
        return []


class RestoreTests(unittest.TestCase):
    def test_only_local_upload_urls_allowed(self):
        wp = WP()
        self.assertTrue(safe_local_src(wp, "http://genzone-test.local/wp-content/uploads/2026/11/image.jpg"))
        self.assertFalse(safe_local_src(wp, "https://evil.example/wp-content/uploads/image.jpg"))
        self.assertFalse(safe_local_src(wp, "http://genzone-test.local.evil.example/wp-content/uploads/image.jpg"))
        self.assertFalse(safe_local_src(wp, "http://genzone-test.local/wp-content/uploads/a.jpg?foo=1"))

    def test_social_embed_reuses_exact_existing_post_url(self):
        html = '<p>Guarda</p><aside class="genzone-media genzone-official-link"><a href="https://www.instagram.com/p/Df2VpF-CraN/">Apri post</a></aside>'
        article = {
            "media": [
                {"provider": "instagram", "status": "reviewed",
                 "official_account_confirmed": True,
                 "url": "https://www.instagram.com/p/Df2VpF-CraN/",
                 "title": "Fotografia di Isobel"},
                {"provider": "instagram", "status": "reviewed",
                 "official_account_confirmed": True,
                 "url": "https://www.instagram.com/p/WRONGPOST/",
                 "title": "Post estraneo"},
            ]
        }
        embeds = sourced_social_embeds({}, html, article)
        self.assertEqual(len(embeds), 1)
        self.assertEqual(embeds[0]["id"], "Df2VpF-CraN")
        fixed = insert_social_near_source(html, embeds[0])
        self.assertIn('[genzone_media_embed platform="instagram"', fixed)
        self.assertIn("Fotografia di Isobel", fixed)
        self.assertIn("https://www.instagram.com/p/Df2VpF-CraN/", fixed)
        self.assertNotIn("WRONGPOST", fixed)
        self.assertEqual(sourced_social_embeds({}, fixed, article), [])

    def test_inserts_after_paragraph_preserving_text(self):
        original = "<h1>Notizia</h1><p>Primo.</p><p>Secondo.</p>"
        out = insert_at_paragraph(original, "after_paragraph_1", "<figure>foto</figure>")
        self.assertIn("<p>Primo.</p>\n<figure>foto</figure>", out)
        self.assertIn("<p>Secondo.</p>", out)

    def test_cover_matches_only_exact_manifest_photo(self):
        wp = WP()
        manifest = load(ROOT / "config/localwp_real_media_2026-11-23.json")
        slug = "samurai-jay-isobel-amici-coppia-maria-2026"
        image = manifest["photos"][slug][0]
        filename = media_filename(slug, image)
        wp.media[200] = {"id": 200, "media_type": "image", "mime_type": "image/jpeg",
                         "source_url": "http://genzone-test.local/wp-content/uploads/2026/11/" + filename}
        wp.media[201] = {"id": 201, "media_type": "image", "mime_type": "image/jpeg",
                         "source_url": "http://genzone-test.local/wp-content/uploads/2026/11/unrelated.jpg"}
        post = {"id": 160, "slug": slug, "featured_media": 0}
        cover = historical_cover(wp, post, manifest["photos"][slug], wp.media, [])
        self.assertEqual(cover["wp_media_id"], 200)
        no = historical_cover(wp, post, manifest["photos"]["the-body-top10-netflix-novembre-2026"], wp.media, [])
        self.assertIsNone(no)

    def test_empty_library_creates_no_changes(self):
        wp = WP()
        with patch("localwp_v10_restore.old_snapshots", return_value=[]):
            self.assertEqual(restore(wp, apply=False), 0)
            self.assertEqual(wp.writes, [])

    def test_unauthorized_or_demo_audio_never_restored(self):
        from localwp_v10_restore import trusted_native_blocks
        wp = WP()
        block = ('<aside class="genzone-media genzone-audio-clip">'
                 '<audio controls src="http://genzone-test.local/wp-content/uploads/'
                 'genzone-demo-audio.wav"></audio><p>Crediti: Demo - origine e licenza</p></aside>')
        previous = {"content": {"raw": block}}
        by_path = {
            "/wp-content/uploads/genzone-demo-audio.wav": {
                "id": 700, "media_type": "audio", "mime_type": "audio/x-wav",
                "source_url": "http://genzone-test.local/wp-content/uploads/genzone-demo-audio.wav"
            }
        }
        self.assertEqual(trusted_native_blocks(wp, {"content": {"raw": ""}},
                                               [("backup", previous)], by_path), [])

if __name__ == "__main__":
    unittest.main()
