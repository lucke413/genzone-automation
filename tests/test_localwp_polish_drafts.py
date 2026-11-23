import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from localwp_publish import render, render_inline
from localwp_polish_drafts import cleared_featured_media, refresh


class PolishDraftsTests(unittest.TestCase):
    def setUp(self):
        self.article = {
            "id": "flirt-vip-social-rumor-verifica",
            "headline": "Titolo di prova & dubbi",
            "body": "# Occhiello\n\nTesto **molto importante**, ==evidenziato==, __sottolineato__.",
            "sources": [],
            "photo": {"status": "none"},
        }

    def test_render_inline_escapes_source_and_formats_editorial_emphasis(self):
        markup = render_inline("Ciao **prova** & <script>alert(1)</script> ==lime== __rosa__")
        self.assertIn("<strong ", markup)
        self.assertIn("prova</strong>", markup)
        self.assertIn("<mark ", markup)
        self.assertIn("lime</mark>", markup)
        self.assertIn("<u ", markup)
        self.assertIn("rosa</u>", markup)
        self.assertIn("&lt;script&gt;", markup)
        self.assertNotIn("<script>", markup)

    def test_render_uses_standfirst_and_subheadings_not_duplicate_h1(self):
        markup = render("# Occhiello\n\n## La storia\n\nPrima **frase**.\n\n**In sintesi:** Il punto.")
        self.assertNotIn("<h1>", markup)
        self.assertIn("<h2 ", markup)
        self.assertIn("<blockquote ", markup)
        self.assertIn("frase</strong>", markup)

    def test_uncleared_photo_is_not_reused(self):
        self.assertIsNone(cleared_featured_media(None, self.article))

    def test_cleared_photo_requires_metadata_and_local_image(self):
        self.article["photo"] = {"status": "cleared", "wp_media_id": 19}
        with self.assertRaisesRegex(RuntimeError, "lacks"):
            cleared_featured_media(None, self.article)

        self.article["photo"].update(
            source_page="https://commons.wikimedia.org/wiki/File:Test.jpg",
            licence="CC BY 4.0", credit="Fotografo", alt="Scena di concerto")
        class FakeWP:
            def request(self, route, params=None, payload=None):
                self_req = route
                if self_req != "media/19":
                    raise AssertionError(self_req)
                return {"id": 19, "media_type": "image"}, {}
        self.assertEqual(cleared_featured_media(FakeWP(), self.article), 19)

    class FakeWP:
        def __init__(self, title="Titolo di prova & dubbi", status="draft"):
            self.posts = {}
            self.updated = []
            self.current = {
                "id": 157,
                "slug": "flirt-vip-social-rumor-verifica",
                "title": {"raw": title},
                "status": status,
                "content": {"raw": "<p>Old plain body</p>"},
                "featured_media": 0,
                "modified_gmt": "2026-11-23T07:00:00",
            }

        def all_posts(self, params):
            assert params["status"] == "draft"
            assert params["context"] == "edit"
            return [{"id": 157}]

        def request(self, route, params=None, payload=None):
            if route != "posts/157":
                raise AssertionError(route)
            if payload is None:
                return dict(self.current), {}
            if payload.get("status") != "draft" or "title" in payload:
                raise AssertionError("Attempt to publish or overwrite a title")
            self.updated.append(payload)
            return {"id": 157, "status": "draft"}, {}

    def test_preview_no_update_even_if_matching(self):
        wp = self.FakeWP()
        with TemporaryDirectory() as temp:
            self.assertEqual(
                refresh(wp, [self.article], apply=False, backup_dir=temp), 0)
            self.assertEqual(wp.updated, [])
            self.assertEqual(list(Path(temp).glob("*.json")), [])

    def test_declined_confirmation_never_updates(self):
        wp = self.FakeWP()
        with TemporaryDirectory() as temp:
            self.assertEqual(
                refresh(wp, [self.article], apply=True, backup_dir=temp,
                        ask=lambda _: "n"), 0)
            self.assertEqual(wp.updated, [])
            self.assertEqual(list(Path(temp).glob("*.json")), [])

    def test_refresh_backup_first_then_only_existing_draft(self):
        wp = self.FakeWP()
        with TemporaryDirectory() as temp:
            self.assertEqual(
                refresh(wp, [self.article], apply=True, backup_dir=temp,
                        ask=lambda _: "s"), 1)
            self.assertEqual(len(wp.updated), 1)
            self.assertIn("molto importante</strong>", wp.updated[0]["content"])
            self.assertEqual(wp.updated[0]["status"], "draft")
            backups = list(Path(temp).glob("*.json"))
            self.assertEqual(len(backups), 1)
            restored = json.loads(backups[0].read_text(encoding="utf-8"))
            self.assertEqual(restored["posts"][0]["id"], 157)
            self.assertEqual(restored["posts"][0]["content"]["raw"], "<p>Old plain body</p>")

    def test_manual_title_edit_is_protected(self):
        wp = self.FakeWP(title="Titolo modificato a mano")
        with TemporaryDirectory() as temp:
            self.assertEqual(
                refresh(wp, [self.article], apply=True, backup_dir=temp,
                        ask=lambda _: "s"), 0)
            self.assertEqual(wp.updated, [])

    def test_published_post_is_protected(self):
        wp = self.FakeWP(status="publish")
        with TemporaryDirectory() as temp:
            with self.assertRaisesRegex(RuntimeError, "Draft status"):
                refresh(wp, [self.article], apply=True, backup_dir=temp,
                        ask=lambda _: "s")
            self.assertEqual(wp.updated, [])


if __name__ == "__main__":
    unittest.main()
