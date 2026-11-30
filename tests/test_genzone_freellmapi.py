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

    def test_invalid_review_counts_attempt(self):
        client = RouterClient(1)
        with patch.object(client.opener, "open", return_value=io.BytesIO(b'{}')):
            with self.assertRaises(GeminiError):
                client.generate("review")
        self.assertEqual(client.count, 1)
