"""Deterministic tests for LocalWP-only, approved licensed media imports."""
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

PATH=Path(__file__).resolve().parents[1]/"tools/enrich_localwp_media_v15.py"
spec=importlib.util.spec_from_file_location("enrich_localwp_media_v15",PATH)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class MediaImporterTests(unittest.TestCase):
    def test_never_accepts_live_domain(self):
        for site in ("https://webboh.it","https://genzone-test.local.evil.test",
                     "https://genzone-test.local/news","http://example.com"):
            with self.assertRaises(ValueError):
                module.local_site(site)
        self.assertEqual(module.local_site("http://genzone-test.local"),
                         "http://genzone-test.local")
    def test_cc_attribution_and_exact_subject(self):
        record={"commons_title":"File:Olivia Rodrigo stage.jpg",
                "license":"CC0 1.0","credit":"Commons photographer",
                "license_url":"https://creativecommons.org/publicdomain/zero/1.0/"}
        info={"query":{"pages":{"1":{"imageinfo":[{
          "url":"https://upload.wikimedia.org/wikipedia/commons/a/a0/Olivia_Rodrigo_stage.jpg",
          "width":2000,"height":2500,
          "extmetadata":{"LicenseShortName":{"value":"CC0"},
             "ImageDescription":{"value":"Olivia Rodrigo live"}}}]}}}}
        with patch.object(module,"request",return_value=json.dumps(info).encode()):
            url,_=module.commons_photo(record,"Olivia Rodrigo")
            self.assertTrue(url.startswith("https://upload.wikimedia.org"))
            with self.assertRaises(ValueError):
                module.commons_photo(record,"Taylor Swift")
            bad={**record,"license":"CC BY 4.0"}
            with self.assertRaises(ValueError):
                module.commons_photo(bad,"Olivia Rodrigo")
    def test_code_requires_explicit_approved_media_and_local_post(self):
        text=PATH.read_text(encoding="utf-8")
        for needle in ('entry.get("approved") is not True',
                       'subject.casefold() not in title.casefold()',
                       '"genzone/v1/article-media/"', '"--confirm-local"'):
            self.assertIn(needle,text)

if __name__=="__main__":
    unittest.main()
