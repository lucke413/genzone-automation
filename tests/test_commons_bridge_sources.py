"""Regression cases for paths rejected by the installed WordPress media endpoint."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from genzone_publish_pilot import bridge_commons_source, commons_file, jpeg_dimensions


class CommonsBridgeTests(unittest.TestCase):
    def test_decoded_path_must_be_supported(self):
        for title in ('File:Duet A & B.jpg', 'File:Concert – "Live".jpeg', 'File:Disc….jpg'):
            with self.subTest(title=title):
                self.assertIsNone(bridge_commons_source(title))
        self.assertIsNotNone(bridge_commons_source("File:Città d'Italia (2026).JPG"))

    def test_real_dimensions_after_app_segment(self):
        image = bytes.fromhex("ffd8 ffe0 0004 1122 ffc2 000b 08 0190 0266 01 011100")
        self.assertEqual(jpeg_dimensions(image), (614, 400))
        with self.assertRaises(ValueError):
            jpeg_dimensions(image[:-3])

    def test_institutional_attribution_without_artist(self):
        spec = dict(commons_title="File:Zoetrope (museum).jpg", credit="Auckland Museum",
                    license="CC BY 4.0", license_url="https://creativecommons.org/licenses/by/4.0/",
                    alt="Zootropio a tamburo", filename="zootropio-museo.jpg")
        info = dict(mime="image/jpeg", width=1280, height=800, url="https://upload.wikimedia.org/example.jpg",
                    extmetadata={"Attribution": {"value": "Auckland Museum"}, "LicenseShortName": {"value": "CC BY 4.0"}, "LicenseUrl":{"value":"https://creativecommons.org/licenses/by/4.0/"}})
        with patch("genzone_publish_pilot.fetch_json", return_value={"query":{"pages":{"1":{"imageinfo":[info]}}}}):
            self.assertEqual(commons_file(spec)["credit"], "Auckland Museum")
            info["height"] = 299
            with self.assertRaises(ValueError):
                commons_file(spec)


if __name__ == "__main__":
    unittest.main()
