import sys, unittest
sys.path.insert(0, "scripts")
from genzone_media_policy import approved_graphic, GRAPHIC, NEWS_GRAPHIC
from genzone_real_photo import metadata_match

class CopertineProduzione(unittest.TestCase):
    def test_original_illustration_last_resort_with_exhausted_search(self):
        doc={"media_mode":GRAPHIC,"photo_specs":[],"cover_kind":"original_illustration",
             "photo_search_exhausted":{"attempted":3,"queries":["Dino Risi"]},
             "approval_method":NEWS_GRAPHIC,"sources":[{"url":"https://example.com/a"}],
             "approval_evidence":{"primary_url":"https://example.com/a",
               "editorial_review":{"all_facts_supported":True,"title_supported":True,"non_sensitive":True,"not_misleading":True}}}
        self.assertTrue(approved_graphic(doc))
    def test_original_without_exhausted_search_blocked(self):
        doc={"media_mode":GRAPHIC,"photo_specs":[],"cover_kind":"original_illustration",
             "approval_method":NEWS_GRAPHIC,"sources":[{"url":"https://example.com/a"}],
             "approval_evidence":{"primary_url":"https://example.com/a","editorial_review":{"pass":True}}}
        self.assertFalse(approved_graphic(doc))
    def test_exact_filename_no_description_passes(self):
        row={"commons_title":"File:Christian De Sica.jpg","description":"","categories":"Christian De Sica"}
        doc={"title":"Christian De Sica, i film di Natale","category_slug":"cinema-tv","sections":[]}
        self.assertTrue(metadata_match(row,"Christian De Sica",doc))
    def test_mention_only_still_blocked(self):
        row={"commons_title":"File:Francesco Massaro.jpg","description":"cast con Claudio Amendola","categories":""}
        doc={"title":"Claudio Amendola torna in tv","category_slug":"cinema-tv","sections":[]}
        self.assertFalse(metadata_match(row,"Claudio Amendola",doc))
if __name__=="__main__": unittest.main()
