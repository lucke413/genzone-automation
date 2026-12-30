import os,sys,unittest
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','scripts'))
from datetime import datetime
from zoneinfo import ZoneInfo
import genzone_real_photo as rp
import genzone_instagram_publish as ig

DOC={"title":"Zucchero a Sassari, il concerto","category_slug":"musica",
     "sections":[{"type":"p","text":"Zucchero cantante in concerto a Sassari"}]}
class Identity30(unittest.TestCase):
    def test_single_stage_name_is_subject(self):
        self.assertIn("Zucchero",rp.person_queries(DOC))
    def test_gabbani_not_zucchero(self):
        row={"commons_title":"File:Francesco Gabbani live.jpg",
             "description":"Francesco Gabbani cantante in concerto","categories":"Francesco Gabbani"}
        self.assertFalse(rp.metadata_match(row,"Zucchero",DOC))
    def test_zucchero_exact(self):
        row={"commons_title":"File:Zucchero live 2023.jpg",
             "description":"Zucchero cantante in concerto","categories":"Zucchero (singer)"}
        self.assertTrue(rp.metadata_match(row,"Zucchero",DOC))
    def test_context_never_cover(self):
        src=open(os.path.join(os.path.dirname(__file__),'..','scripts','genzone_real_photo.py')).read()
        self.assertIn('role!="cover"',src)
class Pilot30(unittest.TestCase):
    def src(self):return open(os.path.join(os.path.dirname(__file__),'..','scripts','genzone_publish_pilot.py')).read()
    def test_inside_topup_min2(self):
        self.assertIn("while _inside_total<2",self.src())
    def test_hold_resolved_illustration(self):
        self.assertIn("COVER HOLD RESOLVED ILLUSTRATION",self.src())
    def test_wrong_person_spec(self):
        self.assertIn("IMAGE GATE SPEC WRONG PERSON",self.src())
class Instagram30(unittest.TestCase):
    def test_slots_rome(self):
        r=ZoneInfo("Europe/Rome")
        self.assertTrue(ig.in_slot(datetime(2026,12,30,8,10,tzinfo=r)))
        self.assertTrue(ig.in_slot(datetime(2026,12,30,19,40,tzinfo=r)))
        self.assertFalse(ig.in_slot(datetime(2026,12,30,7,10,tzinfo=r)))
    def test_pending_blocks(self):
        src=open(os.path.join(os.path.dirname(__file__),'..','scripts','genzone_instagram_publish.py')).read()
        self.assertIn('"pending"',src)
class Trigger30(unittest.TestCase):
    def test_cloudflare_regime8(self):
        src=open(os.path.join(os.path.dirname(__file__),'..','ops','cloudflare','social-recovery.mjs')).read()
        self.assertIn('limit:"8"',src);self.assertIn("genzone-instagram.yml",src)
        self.assertIn("360,720,1080",src)
    def test_wp_trigger_token_constant_only(self):
        src=open(os.path.join(os.path.dirname(__file__),'..','wordpress','mu-plugins','genzone-external-trigger.php')).read()
        self.assertIn("GENZONE_GITHUB_DISPATCH_TOKEN",src)
        self.assertIn("Europe/Rome",src)
if __name__=="__main__":unittest.main()
