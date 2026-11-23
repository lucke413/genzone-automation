import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from localwp_demo import create_demo, DEMO_FILES, DEMO_SLUG


class WP:
    root = "https://genzone-test.local/wp-json/wp/v2"

    def __init__(self, existing=None):
        self.existing = existing
        self.writes = []
        self.categories_checked = []

    def all_posts(self, params):
        self.assert_status = params.get("status")
        if self.existing:
            return [self.existing] if params.get("status") == self.existing["status"] else []
        return []

    def prepare_categories(self, names, offer_create=False):
        self.categories_checked.extend(names)
        if offer_create:
            raise AssertionError("No automatic category creation")

    def category_id(self, category):
        if category != "Lifestyle":
            raise AssertionError(category)
        return 39

    def request(self, route, params=None, payload=None):
        if route == "media" and payload is None:
            if params.get("context") != "edit":
                raise AssertionError("Demo lookup must be authenticated")
            return [], {"X-WP-TotalPages": "1"}
        if route.startswith("media/"):
            id = int(route[6:])
            kind = {101: "image", 102: "image", 103: "image",
                    104: "video", 105: "video", 106: "audio"}[id]
            suffix = {"image": "png", "video": "mp4", "audio": "wav"}[kind]
            return {"id": id, "media_type": kind,
                    "mime_type": {"image": "image/png", "video": "video/mp4",
                                  "audio": "audio/x-wav"}[kind],
                    "source_url": f"https://genzone-test.local/wp-content/uploads/demo-{id}.{suffix}"}, {}
        if route == "posts" and payload is None:
            if params.get("status") != "publish":
                raise AssertionError(params)
            return [], {}
        if route == "posts" and payload:
            if payload["status"] != "draft":
                raise AssertionError("Demo must not publish")
            self.writes.append(payload)
            return {"id": 320, "status": "draft"}, {}
        raise AssertionError(route)


class DemoTests(unittest.TestCase):
    def assets(self, tmp):
        for _, name, _ in DEMO_FILES:
            (Path(tmp) / name).write_bytes(b"x")

    def test_preview_or_decline_makes_no_changes(self):
        with TemporaryDirectory() as tmp:
            self.assets(tmp)
            wp = WP()
            self.assertIsNone(create_demo(wp, tmp, apply=False))
            self.assertIsNone(create_demo(wp, tmp, apply=True, ask=lambda _: "n"))
            self.assertEqual(wp.writes, [])

    def test_existing_demo_is_not_recreated(self):
        wp = WP(existing={"id": 311, "status": "draft", "slug": DEMO_SLUG})
        with TemporaryDirectory() as tmp:
            self.assertEqual(create_demo(wp, tmp, apply=True, ask=lambda _: "s"), 311)
            self.assertEqual(wp.writes, [])

    def test_real_demo_contains_original_assets_and_no_publishing(self):
        with TemporaryDirectory() as tmp:
            self.assets(tmp)
            wp = WP()
            with patch("localwp_demo.upload_demo_file",
                       side_effect=[101, 102, 103, 104, 105, 106]) as mocked:
                result = create_demo(wp, tmp, apply=True, ask=lambda _: "s")
            self.assertEqual(mocked.call_count, 6)
            self.assertEqual(result, 320)
            self.assertEqual(len(wp.writes), 1)
            payload = wp.writes[0]
            self.assertEqual(payload["status"], "draft")
            self.assertEqual(payload["featured_media"], 101)
            self.assertEqual(payload["categories"], [39])
            self.assertEqual(payload["slug"], DEMO_SLUG)
            self.assertEqual(payload["content"].count("genzone-photo"), 2)
            self.assertIn("genzone-reel", payload["content"])
            self.assertIn("genzone-video", payload["content"])
            self.assertIn("genzone-audio-clip", payload["content"])
            self.assertNotIn("<h2>Fonti</h2>", payload["content"])

    def test_resumes_existing_images_and_unconfirmed_mp4_file_record(self):
        """An MP4 can be saved as media_type=file with MIME video/mp4."""
        from localwp_demo import verify_demo_media
        from article_media import checked_wp_media_url
        names = {176: "genzone-demo-cover.png",
                 177: "genzone-demo-photo1.png",
                 178: "genzone-demo-photo2.png",
                 179: "genzone-demo-video.mp4"}
        kinds = {176: "image", 177: "image", 178: "image", 179: "video"}

        class WPReused(WP):
            def media(self, id):
                kind = kinds.get(id, "video" if id == 104 or id == 105 else "audio")
                name = names.get(id, "genzone-demo-reel.mp4" if id == 104
                                 else "genzone-demo-audio.wav")
                return {"id": id, "media_type": "file" if id == 179 else kind,
                        "mime_type": "video/mp4" if kind == "video" else
                                     "image/png" if kind == "image" else "audio/x-wav",
                        "source_url": "https://genzone-test.local/wp-content/uploads/2026/11/" + name}

            def request(self, route, params=None, payload=None):
                if route == "media":
                    candidates = [self.media(i) for i in names]
                    return [m for m in candidates if "search" not in params or
                            params["search"] in m["source_url"]], {"X-WP-TotalPages": "1"}
                if route.startswith("media/"):
                    return self.media(int(route.split("/")[1])), {}
                return super().request(route, params=params, payload=payload)

        with TemporaryDirectory() as tmp:
            self.assets(tmp)
            wp = WPReused()
            with patch("localwp_demo.upload_demo_file", side_effect=[104, 106]) as mocked:
                new_post = create_demo(wp, tmp, apply=True, ask=lambda _: "s")
            self.assertEqual(new_post, 320)
            self.assertEqual(mocked.call_count, 2)
            self.assertEqual(wp.writes[0]["featured_media"], 176)
            self.assertIn("genzone-reel", wp.writes[0]["content"])
            self.assertIn("genzone-video", wp.writes[0]["content"])

    def test_incorrect_saved_mime_reports_details_without_silent_reupload(self):
        from localwp_demo import verify_demo_media
        wp = WP()
        with TemporaryDirectory() as tmp:
            filename = Path(tmp) / "genzone-demo-video.mp4"
            result = {"id": 179, "media_type": "file",
                      "mime_type": "application/octet-stream",
                      "source_url": "https://genzone-test.local/wp-content/uploads/2026/11/genzone-demo-video.mp4"}
            with self.assertRaisesRegex(RuntimeError, "mime_type='application/octet-stream'"):
                verify_demo_media(wp, result, filename, "video")

    def test_mp4_generic_file_is_safe_for_real_article_renderer(self):
        from article_media import checked_wp_media_url
        wp = WP()
        data = {"id": 179, "media_type": "file", "mime_type": "video/mp4",
                "source_url": "https://genzone-test.local/wp-content/uploads/2026/11/genzone-demo-video.mp4"}
        self.assertEqual(checked_wp_media_url(wp, data, "video"),
                         data["source_url"])
        with self.assertRaisesRegex(RuntimeError, "outside"):
            checked_wp_media_url(wp, {**data, "source_url": "https://example.com/video.mp4"},
                                 "video")

    def test_unindexed_original_filename_falls_back_to_media_library(self):
        from localwp_demo import find_demo_media
        class WPSearch(WP):
            def __init__(self):
                super().__init__()
                self.search_calls = 0
                self.list_calls = 0

            def request(self, route, params=None, payload=None):
                if route == "media":
                    if "search" in params:
                        self.search_calls += 1
                        return [], {"X-WP-TotalPages": "1"}
                    self.list_calls += 1
                    return [{"id": 179, "media_type": "file",
                             "mime_type": "video/mp4",
                             "source_url": "https://genzone-test.local/wp-content/uploads/2026/11/genzone-demo-video.mp4"}], {"X-WP-TotalPages": "1"}
                if route == "media/179":
                    return {"id": 179, "media_type": "file",
                            "mime_type": "video/mp4",
                            "source_url": "https://genzone-test.local/wp-content/uploads/2026/11/genzone-demo-video.mp4"}, {}
                return super().request(route, params=params, payload=payload)

        wp = WPSearch()
        self.assertEqual(find_demo_media(wp, Path("genzone-demo-video.mp4"), "video"), 179)
        self.assertEqual(wp.search_calls, 1)
        self.assertEqual(wp.list_calls, 1)


if __name__ == "__main__":
    unittest.main()
