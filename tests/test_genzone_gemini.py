"""Offline tests of secret-safe Gemini API transport and local request limits."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from io import BytesIO
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from genzone_gemini import Client, GeminiError, api

class GeminiTests(unittest.TestCase):
    def test_401_reason_is_safe(self):
        raw=b'{"error":{"status":"UNAUTHENTICATED","message":"secret-value","details":[{"reason":"ACCESS_TOKEN_TYPE_UNSUPPORTED","metadata":{"key":"secret-value"}}]}}'
        err=HTTPError("https://generativelanguage.googleapis.com",401,"Unauthorized",None,BytesIO(raw))
        with patch("genzone_gemini.urlopen",side_effect=err):
            with self.assertRaises(GeminiError) as cm:api("secret-value","models")
        self.assertIn("ACCESS_TOKEN_TYPE_UNSUPPORTED",str(cm.exception))
        self.assertNotIn("secret-value",str(cm.exception))
    def test_fallback_only_allowlisted_lite(self):
        models=["gemini-3.5-flash-lite","gemini-3.1-flash-lite","gemini-3.8-flash"]
        client=Client("dummy",max_requests=2,models=models,min_interval=0)
        result={"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":'{"ok":true}'}]}}]}
        with patch("genzone_gemini.api",side_effect=[GeminiError(429,"QUOTA_EXCEEDED"),result]) as call:
            data,model=client.generate("test")
            self.assertEqual(data,{"ok":True})
            self.assertEqual(model,"gemini-3.1-flash-lite")
            self.assertEqual(call.call_count,2)
            self.assertNotIn("tools",call.call_args.args[2])
            with self.assertRaises(GeminiError):client.generate("test")
    def test_transient_retry_same_model_within_budget(self):
        client=Client("dummy",max_requests=2,models=["gemini-3.5-flash-lite"],min_interval=0)
        result={"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":'{"ok":true}'}]}}]}
        with patch("genzone_gemini.time.sleep"),patch("genzone_gemini.api",side_effect=[GeminiError(503,"UNAVAILABLE"),result]) as call:
            data,model=client.generate("test")
            self.assertEqual(model,"gemini-3.5-flash-lite")
            self.assertEqual(data,{"ok":True})
            self.assertEqual(call.call_count,2)
            self.assertEqual(client.count,2)
    def test_gemma_uses_plain_text_json_fallback(self):
        client=Client("dummy",max_requests=2,models=["gemini-3.5-flash-lite","gemma-4-26b-a4b-it"],min_interval=0)
        result={"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":'{"ok":true}'}]}}]}
        with patch("genzone_gemini.time.sleep"),patch("genzone_gemini.api",side_effect=[GeminiError(429,"QUOTA_EXCEEDED"),result]) as call:
            data,model=client.generate("test")
            self.assertEqual(model,"gemma-4-26b-a4b-it")
            self.assertEqual(data,{"ok":True})
            self.assertNotIn("systemInstruction",call.call_args.args[2])
            self.assertNotIn("responseMimeType",call.call_args.args[2]["generationConfig"])
    def test_rotation_retries_temporarily_unavailable_models(self):
        client=Client("dummy",max_requests=3,models=["gemini-3.5-flash-lite"],min_interval=0,rounds=2)
        result={"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":'{"ok":true}'}]}}]}
        with patch("genzone_gemini.time.sleep"),patch("genzone_gemini.api",side_effect=[GeminiError(503,"UNAVAILABLE"),GeminiError(503,"UNAVAILABLE"),result]) as call:
            self.assertEqual(client.generate("test")[0],{"ok":True})
            self.assertEqual(call.call_count,3)
    def test_invalid_json_falls_through(self):
        client=Client("dummy",max_requests=2,models=["gemini-3.5-flash-lite","gemini-3.8-flash"],min_interval=0)
        bad={"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":"not JSON"}]}}]}
        good={"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":'{"ok":true}'}]}}]}
        with patch("genzone_gemini.api",side_effect=[bad,good]):
            self.assertEqual(client.generate("test")[1],"gemini-3.8-flash")
    def test_invalid_credentials_no_model_cascade(self):
        client=Client("dummy",models=["gemini-3.5-flash-lite","gemini-3.1-flash-lite"],min_interval=0)
        with patch("genzone_gemini.api",side_effect=GeminiError(401,"UNAUTHENTICATED")) as call:
            with self.assertRaises(GeminiError):client.generate("test")
            self.assertEqual(call.call_count,1)
    def test_alternative_prefers_second_lite_over_gemma(self):
        client=Client("dummy",max_requests=1,models=["gemini-3.5-flash-lite","gemini-3.1-flash-lite","gemma-4-26b-a4b-it"],min_interval=0)
        client.last_good="gemini-3.5-flash-lite"
        good={"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":'{"ok":true}'}]}}]}
        with patch("genzone_gemini.api",return_value=good):
            self.assertEqual(client.generate("test",prefer_alternative=True)[1],"gemini-3.1-flash-lite")
if __name__=="__main__":unittest.main()
