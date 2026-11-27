import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_site_audit import ArticleMarkers,google_seller_rows
class GrowthAuditTest(unittest.TestCase):
    def test_real_elements_only(self):
        p=ArticleMarkers()
        p.feed('<head><meta name="robots" content="index,follow"><link rel="canonical" href="https://genzone.altervista.org/test/"></head><script>var x="gzbr-poll-form";</script><section class="gz-box gz-poll"></section><form class="gzbr-poll-form" data-poll-id="42"></form><aside class="gz183-auto-affiliate"><a class="gz183-context-link" href="https://www.amazon.it/s?k=x&amp;tag=lavocdelweb-21">x</a></aside>')
        self.assertEqual(p.article_polls,1)
        self.assertEqual(p.poll_ids,["42"])
        self.assertEqual(p.community_polls,1)
        self.assertEqual(p.affiliate_boxes,1)
        self.assertEqual(p.context_links,1)
        self.assertEqual(p.amazon_tags,["lavocdelweb-21"])
        self.assertFalse(p.noindex)
    def test_seller_parser(self):
        rows=google_seller_rows("google.com, pub-7248850124367665, DIRECT, f08c47fec0942fa0\n# google.com, pub-1234567890123456, DIRECT\nfakegoogle.com, pub-1234567890123456, DIRECT\ngoogle.com, pub-1234567890123456, INVALID")
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0][1],"pub-7248850124367665")
    def test_noindex(self):
        p=ArticleMarkers();p.feed('<head><meta name="googlebot" content="noindex,follow"></head>')
        self.assertTrue(p.noindex)
