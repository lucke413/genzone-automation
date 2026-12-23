import pathlib,sys,unittest
sys.path.insert(0,"scripts")
from genzone_video_amazon_gate import category_for,subject_for
from genzone_video_search import search_embed
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Integration(unittest.TestCase):
    def test_categories_all(self):
        self.assertEqual(category_for("reality-talent","Grande Fratello puntata"),"reality")
        self.assertEqual(category_for("people-gossip","X intervista"),"gossip")
        self.assertEqual(category_for("musica","Album live"),"musica")
        self.assertEqual(category_for("cinema-tv","Nuovo film trailer"),"film")
        self.assertEqual(category_for("moda","Sfilata"),"moda_beauty")
    def test_subject_product_first(self):
        self.assertEqual(subject_for({"product":{"name":"Scream"},"title":"Altro"}),"Scream")
    def test_search_embed_absence_verified(self):
        def fetch(url): raise OSError("offline")
        embed,record=search_embed("Scream","film","Scream 30 anni",fetch=fetch)
        self.assertIsNone(embed);self.assertTrue(record["absence_verified"])
    def test_publisher_wiring(self):
        s=(ROOT/"scripts/genzone_publish_pilot.py").read_text()
        self.assertIn("source_texts)",s);self.assertIn("VIDEO_SEARCH_RESULT",s)
        self.assertIn("search_embed(subject_for(doc)",s)
    def test_php_inline_exact_name(self):
        s=(ROOT/"wordpress/mu-plugins/genzone-v18-3-amazon-engine.php").read_text()
        self.assertIn("gz-amazon-inline",s);self.assertIn("preg_quote((string)$spec['label']",s)
        self.assertIn("sponsored",s)
    def test_audit_live_wiring(self):
        s=(ROOT/"scripts/genzone_image_audit_live.py").read_text()
        self.assertIn("audit_video_amazon",s)
if __name__=="__main__":unittest.main()
