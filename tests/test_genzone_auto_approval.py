import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_auto_approval import exact_review,promote
class AutoApprovalTests(unittest.TestCase):
    def test_incomplete_visual_review_never_passes(self):
        self.assertFalse(exact_review({"eligible":True,"issues":[]}))
    def test_all_checks_required(self):
        d={k:True for k in ("eligible","all_facts_supported","original","title_supported","both_images_relevant","images_distinct","no_person_identification","illustrations_not_event_claims")}
        d.update(issues=[],alt=["Console di gioco, immagine illustrativa","Controller, immagine illustrativa"])
        self.assertTrue(exact_review(d))
        d["images_distinct"]=False
        self.assertFalse(exact_review(d))
    def test_gossip_not_auto_approved(self):
        self.assertIsNone(promote(None,{"category":"People & Gossip"},{"source_url":"https://blog.it.playstation.com/a"},None,set()))
    def test_unofficial_source_not_auto_approved(self):
        self.assertIsNone(promote(None,{"category":"Game & Tech"},{"source_url":"https://example.com/a"},None,set()))
