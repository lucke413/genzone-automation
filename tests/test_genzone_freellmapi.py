import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from genzone_freellmapi import RouterClient, GeminiError


class RouterTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, FREELLMAPI_BASE_URL="http://127.0.0.1:31415/v1",
                         FREELLMAPI_TEXT_MODEL="text", FREELLMAPI_VISION_MODEL="vision",
                         FREELLMAPI_API_KEY="test-only")
        env.start()
        self.addCleanup(env.stop)

    def test_text_and_both_review_images_share_one_budget(self):
        client = RouterClient(2)
        reply = b'{"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}'
        with patch.object(client.opener, "open", side_effect=lambda *a, **kw: io.BytesIO(reply)) as send:
            self.assertEqual(client.generate("draft"), ({}, "text"))
            images = [{"inlineData": {"mimeType": "image/jpeg", "data": data}} for data in ("YWJj", "ZGVm")]
            self.assertEqual(client.generate("review", extra_parts=images), ({}, "vision"))
            req = send.call_args.args[0]
            self.assertEqual(req.full_url, "http://127.0.0.1:31415/v1/chat/completions")
            content = json.loads(req.data)["messages"][1]["content"]
            self.assertEqual([x["image_url"]["url"] for x in content[1:]],
                             ["data:image/jpeg;base64,YWJj", "data:image/jpeg;base64,ZGVm"])
            with self.assertRaises(GeminiError):
                client.generate("over budget")
            self.assertEqual(send.call_count, 2)

    def test_visual_fallback_counts_attempts_and_stops_on_quota(self):
        from urllib.error import HTTPError
        with patch.dict(os.environ,FREELLMAPI_VISION_FALLBACK_MODEL="vision-alt"):
            client=RouterClient(2)
            reply=b'{"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}'
            images=[{"inlineData":{"mimeType":"image/jpeg","data":"YWJj"}}]
            failed=HTTPError("http://127.0.0.1",502,"upstream",{},None)
            with patch.object(client.opener,"open",side_effect=[failed,io.BytesIO(reply)]) as send:
                self.assertEqual(client.generate("review",extra_parts=images),({},"vision-alt"))
                self.assertEqual(client.count,2)
                self.assertEqual(client.model_counts,{"vision":1,"vision-alt":1})
                self.assertEqual(send.call_count,2)
            client=RouterClient(2)
            quota=HTTPError("http://127.0.0.1",429,"quota",{},None)
            with patch.object(client.opener,"open",side_effect=quota) as send:
                with self.assertRaises(GeminiError):client.generate("review",extra_parts=images)
                self.assertEqual(send.call_count,1)
    def test_invalid_review_counts_attempt(self):
        client = RouterClient(1)
        with patch.object(client.opener, "open", return_value=io.BytesIO(b'{}')):
            with self.assertRaises(GeminiError):
                client.generate("review")
        self.assertEqual(client.count, 1)

    def test_strict_complete_fence_and_invalid_json(self):
        from genzone_freellmapi import parse_answer
        self.assertEqual(parse_answer("\x60\x60\x60json\n{\"pass\":true,\"issues\":[]}\n\x60\x60\x60"),{"pass":True,"issues":[]})
        # Format repair (18/12): a complete JSON object embedded in prose
        # is extracted; duplicate keys, NaN, partial objects and non-objects
        # stay rejected, schema/truth validation remains downstream.
        self.assertEqual(parse_answer('prefix {"pass":true}'),{"pass":True})
        for bad in ('{"pass":true,"pass":false}','{"value":NaN}','{"pass":true','[]'):
            with self.assertRaises(ValueError):parse_answer(bad)
    def test_text_fallback_for_502_and_json_error(self):
        from urllib.error import HTTPError
        with patch.dict(os.environ,FREELLMAPI_TEXT_FALLBACK_MODEL="text-alt"):
            # 502 cools the primary down so the next call stays on the
            # fallback; invalid JSON (format) never disables a model, so
            # the next call returns to the primary (18/12 anti-disable fix).
            cases=((HTTPError("http://127.0.0.1",502,"upstream",{},None),"text-alt",{"text":1,"text-alt":2}),
                          (io.BytesIO(b'{"choices":[{"finish_reason":"stop","message":{"content":"not JSON"}}]}'),"text",{"text":2,"text-alt":1}))
            for bad,next_model,counts in cases:
                c=RouterClient(3)
                with patch.object(c.opener,"open",side_effect=[bad,io.BytesIO(b'{"choices":[{"finish_reason":"stop","message":{"content":"{\\"pass\\":true}"}}]}'),io.BytesIO(b'{"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}')]) as send:
                    self.assertEqual(c.generate("review"),({"pass":True},"text-alt"))
                    self.assertEqual(c.generate("next"),({},next_model))
                    self.assertEqual(c.count,3)
                    self.assertEqual(c.model_counts,counts)
                    self.assertEqual(send.call_count,3)
    def test_no_retry_on_wrapped_quota_or_payment(self):
        from urllib.error import HTTPError
        with patch.dict(os.environ,FREELLMAPI_TEXT_FALLBACK_MODEL="text-alt"):
            for message,status in ((b'{"error":{"code":"insufficient_quota"}}',429),(b'{"error":{"message":"billing required"}}',402),(b'{"error":{"message":"invalid API key"}}',403)):
                c=RouterClient(5)
                e=HTTPError("http://127.0.0.1",502,"upstream",{},io.BytesIO(message))
                with patch.object(c.opener,"open",side_effect=e) as send:
                    for _ in range(2):
                        with self.assertRaises(GeminiError) as err:c.generate("review")
                        self.assertEqual(err.exception.status,status)
                    self.assertEqual(send.call_count,1)
    def test_vision_reserves_text_request(self):
        from urllib.error import HTTPError
        with patch.dict(os.environ,FREELLMAPI_VISION_FALLBACK_MODEL="vision-alt"):
            c=RouterClient(2)
            e=HTTPError("http://127.0.0.1",502,"upstream",{},None)
            good=io.BytesIO(b'{"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}')
            with patch.object(c.opener,"open",side_effect=[e,good]) as send:
                with self.assertRaises(GeminiError):c.generate("review",extra_parts=[{"inlineData":{"mimeType":"image/jpeg","data":"YWJj"}}],reserve_requests=1)
                self.assertEqual(c.count,1)
                self.assertEqual(c.generate("text review"),({},"text"))
                self.assertEqual(send.call_count,2)
    def test_truncated_response_cannot_be_approved(self):
        c=RouterClient(1)
        with patch.object(c.opener,"open",return_value=io.BytesIO(b'{"choices":[{"finish_reason":"length","message":{"content":"{\\"pass\\":true}"}}]}')):
            with self.assertRaises(GeminiError):c.generate("review")

    def test_independent_free_groq_fallback_after_429(self):
        from urllib.error import HTTPError
        with patch.dict(os.environ,GENZONE_MULTI_AI_FREE_CONFIRMED="true",GENZONE_GROQ_ENABLED="true",GROQ_API_KEY="independent-test-key"):
            c=RouterClient(3)
            error=HTTPError("http://127.0.0.1",429,"quota",{},io.BytesIO(b""))
            good=b'{"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}'
            with patch.object(c.opener,"open",side_effect=[error,io.BytesIO(good),io.BytesIO(good)]) as send:
                self.assertEqual(c.generate("draft"),({},"groq/openai/gpt-oss-120b"))
                self.assertEqual(c.generate("review"),({},"groq/openai/gpt-oss-120b"))
                self.assertFalse(c.vision_available)
                self.assertEqual(send.call_count,3)
                self.assertEqual(c.count,3)
                first,second,third=[call.args[0] for call in send.call_args_list]
                self.assertEqual(first.full_url,"http://127.0.0.1:31415/v1/chat/completions")
                self.assertEqual(first.get_header("Authorization"),"Bearer test-only")
                for req in (second,third):
                    self.assertEqual(req.full_url,"https://api.groq.com/openai/v1/chat/completions")
                    self.assertEqual(req.get_header("Authorization"),"Bearer independent-test-key")
                    payload=json.loads(req.data)
                    self.assertEqual(payload["model"],"openai/gpt-oss-120b")
                    self.assertNotIn("response_format",payload)
                    self.assertNotIn("include_reasoning",payload)
                    self.assertEqual(req.get_header("Accept"),"application/json")
                    self.assertIn("max_completion_tokens",payload)
    def test_no_independent_fallback_without_both_flags(self):
        from urllib.error import HTTPError
        with patch.dict(os.environ,GENZONE_MULTI_AI_FREE_CONFIRMED="false",GENZONE_GROQ_ENABLED="true",GROQ_API_KEY="test-only"):
            c=RouterClient(5)
            with patch.object(c.opener,"open",side_effect=HTTPError("http://127.0.0.1",429,"quota",{},None)) as send:
                with self.assertRaises(GeminiError):c.generate("review")
                self.assertEqual(send.call_count,1)
    def test_no_independent_fallback_for_billing_or_auth(self):
        from urllib.error import HTTPError
        with patch.dict(os.environ,GENZONE_MULTI_AI_FREE_CONFIRMED="true",GENZONE_GROQ_ENABLED="true",GROQ_API_KEY="test-only"):
            for status in (401,402,403):
                c=RouterClient(5)
                with patch.object(c.opener,"open",side_effect=HTTPError("http://127.0.0.1",status,"stop",{},None)) as send:
                    with self.assertRaises(GeminiError):c.generate("review")
                    self.assertEqual(send.call_count,1)

    def test_preferred_groq_uses_same_reserved_budget_and_no_cloudflare_text(self):
        with patch.dict(os.environ,GENZONE_MULTI_AI_FREE_CONFIRMED="true",GENZONE_GROQ_ENABLED="true",GENZONE_GROQ_PREFER_TEXT="1",GROQ_API_KEY="independent-test-key"):
            c=RouterClient(1)
            with patch.object(c.opener,"open",return_value=io.BytesIO(b'{"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}')) as send:
                self.assertEqual(c.generate("draft"),({},"groq/openai/gpt-oss-120b"))
                self.assertEqual(send.call_args.args[0].full_url,"https://api.groq.com/openai/v1/chat/completions")
                self.assertNotIn("include_reasoning",json.loads(send.call_args.args[0].data))
                with self.assertRaises(GeminiError):c.generate("review")
                self.assertEqual(send.call_count,1)
    def test_preferred_groq_stops_on_billing(self):
        from urllib.error import HTTPError
        with patch.dict(os.environ,GENZONE_MULTI_AI_FREE_CONFIRMED="true",GENZONE_GROQ_ENABLED="true",GENZONE_GROQ_PREFER_TEXT="1",GROQ_API_KEY="independent-test-key"):
            c=RouterClient(3)
            with patch.object(c.opener,"open",side_effect=HTTPError("https://api.groq.com",402,"billing",{},None)) as send:
                with self.assertRaises(GeminiError):c.generate("draft")
                self.assertEqual(send.call_count,1)

    def test_groq_pacing_respects_estimated_token_window(self):
        from unittest.mock import patch
        with patch.dict(os.environ,GENZONE_MULTI_AI_FREE_CONFIRMED="true",GENZONE_GROQ_ENABLED="true",GROQ_API_KEY="test-only"):
            c=RouterClient(3)
            payload={"messages":[{"role":"user","content":"a"*4500}],"max_completion_tokens":2600}
            with patch("genzone_freellmapi.time.monotonic",side_effect=[0,0,1,61,61]),patch("genzone_freellmapi.time.sleep") as sleep:
                c._groq_pace(payload)
                c._groq_pace(payload)
                self.assertEqual(sleep.call_count,1)
