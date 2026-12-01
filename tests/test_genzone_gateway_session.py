import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from genzone_gateway_session import wait_for_gateway


class GatewayStartupTests(unittest.TestCase):
    def test_waits_when_docker_resets_the_first_connection(self):
        opener = MagicMock()
        opener.open.side_effect = [ConnectionResetError(104, "reset"), MagicMock()]
        with patch("genzone_gateway_session.subprocess.check_output", return_value="running 0"), patch(
            "genzone_gateway_session.time.sleep"
        ) as sleep:
            wait_for_gateway(opener, "http://127.0.0.1:3001", "gateway")
        self.assertEqual(opener.open.call_count, 2)
        sleep.assert_called_once_with(1)

    def test_exited_container_reports_exit_code_without_dumping_config(self):
        opener = MagicMock()
        opener.open.side_effect = ConnectionRefusedError()
        with patch("genzone_gateway_session.subprocess.check_output", return_value="exited 1"):
            with self.assertRaisesRegex(SystemExit, "exited 1"):
                wait_for_gateway(opener, "http://127.0.0.1:3001", "gateway")
        opener.open.assert_called_once()
