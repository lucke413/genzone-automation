import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import genzone_whatsapp_publish as wa


class WhatsAppTests(unittest.TestCase):
    now = datetime(2026, 11, 29, 14, tzinfo=wa.ROME)
    url = "https://genzone.altervista.org/test-articolo/"

    def test_budget_counts_failed_attempts_and_expires_old_dates(self):
        ledger = object.__new__(wa.ChannelLedger)
        ledger.data = {"requests": {"2026-10-29": 1, "2026-10-30": 1}}
        ledger.save = Mock()
        ledger.reserve_request(self.now, 2)
        with self.assertRaises(RuntimeError):
            ledger.reserve_request(self.now, 2)
        self.assertEqual(ledger.data["requests"], {"2026-10-30": 1, "2026-11-29": 1})

    def test_uncertain_pilot_matches_channel_history_without_second_send(self):
        ledger = Mock()
        ledger.data = {"activated_at": self.now.isoformat(), "entries": {"3": {"url": self.url, "status": "pending"}}}
        api = Mock(return_value={"messages": [{"id": "post-1", "link_preview": {"body": "Novità\n" + self.url}}]})
        with patch.object(wa, "public_articles", return_value=[]):
            wa.distribute(ledger, "123@newsletter", self.now, True, api)
        api.assert_called_once()
        ledger.set.assert_called_once_with({"id": "3", "url": self.url}, "confirmed", message_id="post-1")

    def test_no_provider_calls_when_empty(self):
        ledger = Mock()
        ledger.data = {"activated_at": self.now.isoformat(), "entries": {}}
        api = Mock()
        with patch.object(wa, "public_articles", return_value=[]):
            wa.distribute(ledger, "123@newsletter", self.now, False, api)
        api.assert_not_called()
