"""Safe signed bridge client and WordPress transport regression checks."""
import hashlib
import hmac
import importlib.util
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
f=ROOT/"scripts/genzone_bridge.py"
spec=importlib.util.spec_from_file_location("genzone_bridge",f)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class BridgeTests(unittest.TestCase):
    def test_hmac_matches_manual_vector(self):
        key="01"*32
        body=b'{"ping":true}'
        stamp="1780000000"
        nonce="Abcd1234Abcd1234Abcd1234Abcd1234"
        expected="sha256="+hmac.new(
            key.encode(),stamp.encode()+b"\n"+nonce.encode()+b"\n"+body,
            hashlib.sha256).hexdigest()
        self.assertEqual(m.sign(body,key,stamp,nonce),expected)

    def test_empty_key_denied(self):
        with self.assertRaises(ValueError):
            m.sign(b"{}","","1780000000","safe-nonce-with-adequate-length")

    def test_unexpected_endpoint_denied_before_network(self):
        with self.assertRaises(ValueError):
            m.request("publish",{}, "00"*32)

    def test_php_bridge_draft_only_and_hmac(self):
        php=(ROOT/"wordpress/genzone-secure-bridge/genzone-secure-bridge.php").read_text(encoding="utf8")
        for required in ("hash_equals(", "hash_hmac('sha256'", "get_transient(", "set_transient(",
                         "wp_insert_post(", "'post_status'=>'draft'","get_post_status($post_id) !== 'draft'",
                         "'rights_verified'","'exact_subject_verified'",
                         "set_post_thumbnail(", "check_admin_referer("):
            self.assertIn(required,php)
        self.assertNotIn("'post_status'=>'publish'",php)
        self.assertNotIn("$_GET['secret']",php)
        self.assertIn("Plugin Name: GENZONE Secure Bridge",php[:300])

    def test_wordpress_draft_client_bridge_available(self):
        py=(ROOT/"scripts/altervista_draft.py").read_text(encoding="utf8")
        self.assertIn('os.getenv("GENZONE_BRIDGE_SECRET"',py)
        self.assertIn('signed_bridge_request("create-draft", doc, bridge_key)',py)

if __name__=="__main__":
    unittest.main()
