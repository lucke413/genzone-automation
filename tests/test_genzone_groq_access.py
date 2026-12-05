import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_groq_access import probe,error_detail,URL

class GroqAccessTests(unittest.TestCase):
    def test_metadata_only(self):
        opener=MagicMock()
        opener.open.return_value.__enter__.return_value.read.return_value=b'{"data":[{"id":"openai/gpt-oss-120b"}]}'
        result=probe("test-secret",opener)
        self.assertTrue(result["target_listed"])
        self.assertFalse(result["generation_tested"])
        req=opener.open.call_args.args[0]
        self.assertEqual(req.full_url,URL)
        self.assertEqual(req.get_method(),"GET")
        self.assertNotIn("test-secret",json.dumps(result))
    def test_documented_permission_code_without_message(self):
        e=HTTPError(URL,403,"Forbidden",{},io.BytesIO(b'{"error":{"code":"model_permission_blocked_project","type":"permissions_error","message":"secret detail"}}'))
        self.assertEqual(error_detail(e),{"code":"model_permission_blocked_project","type":"permissions_error","format":"json"})
    def test_unrecognized_fields_not_logged(self):
        e=HTTPError(URL,403,"Forbidden",{},io.BytesIO(b'{"error":{"code":"secret","type":"secret","message":"secret"}}'))
        self.assertNotIn("secret",json.dumps(error_detail(e)))
    def test_html_error_not_logged(self):
        e=HTTPError(URL,403,"Forbidden",{},io.BytesIO(b'<html>secret</html>'))
        self.assertEqual(error_detail(e)["format"],"non_json_or_unavailable")
