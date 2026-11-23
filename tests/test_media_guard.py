"""Prevent new editorial updates from accidentally dropping already saved media."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from localwp_publish import refuse_media_regression


class GuardTests(unittest.TestCase):
    def test_old_cover_must_not_be_zeroed(self):
        with self.assertRaisesRegex(RuntimeError, "copertina"):
            refuse_media_regression(
                {"featured_media": 177, "content": {"raw":"<p>Testo</p>"}},
                "<p>Testo</p>", 0)

    def test_existing_real_video_audio_photos_cannot_disappear(self):
        old = {"featured_media": 200, "content": {
            "raw": ('<p>Originale</p><img src="foto.jpg">'
                    '<video src="clip.mp4" controls></video>'
                    '<audio src="clip.wav" controls></audio>')}}
        with self.assertRaisesRegex(RuntimeError, "img"):
            refuse_media_regression(old, "<p>Originale</p>", 200)
        with self.assertRaisesRegex(RuntimeError, "video"):
            refuse_media_regression(old, '<p>Originale</p><img src="foto.jpg">', 200)
        with self.assertRaisesRegex(RuntimeError, "audio"):
            refuse_media_regression(old,
                '<p>Originale</p><img src="foto.jpg"><video></video>', 200)

    def test_safe_additions_and_new_post_are_allowed(self):
        old = {"featured_media": 200, "content": {"raw":'<p>Testo</p><img src="x.jpg">'}}
        refuse_media_regression(old, '<p>Testo</p><img src="x.jpg"><video></video>', 200)
        refuse_media_regression(None, '<p>Nuovo</p>', 0)

    def test_social_player_is_preserved(self):
        previous = {"featured_media":0, "content": {"raw":
            '<p>Testo</p><!-- genzone-social-player-instagram-X -->'}}
        with self.assertRaisesRegex(RuntimeError, "player social"):
            refuse_media_regression(previous, '<p>Testo</p>', 0)


if __name__ == "__main__":
    unittest.main()
