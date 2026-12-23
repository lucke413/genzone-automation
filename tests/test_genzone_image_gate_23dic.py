import sys,unittest
sys.path.insert(0,"scripts")
from genzone_image_gate import identity_evidence,mention_only,cover_shareable,audit_article
from genzone_real_photo import person_queries,metadata_match
DOC={"title":"I 10 film di Natale con Christian De Sica","category_slug":"people-gossip",
     "sections":[{"text":"attore Christian De Sica con Massimo Boldi e Claudio Amendola"}]}
class ImageGate23Dic(unittest.TestCase):
    def test_particle_name_extracted(self):
        self.assertIn("Christian De Sica",person_queries(DOC))
    def test_exact_file_no_role_word_passes(self):
        row={"commons_title":"File:Christian De Sica.jpg","description":"Christian De Sica",
             "categories":"Christian De Sica"}
        self.assertTrue(identity_evidence(row,"Christian De Sica"))
        self.assertTrue(metadata_match(row,"Christian De Sica",DOC))
    def test_cast_mention_is_not_identity(self):
        row={"commons_title":"File:Francesco Masssaro 1991.jpg",
             "description":"Il regista Francesco Massaro sul set, mini-serie con Claudio Amendola attore."}
        self.assertFalse(identity_evidence(row,"Claudio Amendola"))
        self.assertTrue(mention_only(row,"Claudio Amendola"))
        self.assertFalse(metadata_match(row,"Claudio Amendola",DOC))
    def test_generic_cover_not_shareable(self):
        self.assertFalse(cover_shareable("Illustrazione editoriale originale GENZONE"))
        self.assertTrue(cover_shareable("Foto di repertorio: Christian De Sica"))
    def test_audit_flags_today_article(self):
        post={"id":1012,"date":"2026-12-23T08:30:00","link":"https://genzone.altervista.org/x/",
              "title":{"rendered":"De Sica"},
              "content":{"rendered":'<figure class="gzbr-inside-illustration"></figure>'
              '<img alt="Foto di repertorio: Claudio Amendola (x)">'
              '<a href="https://commons.wikimedia.org/wiki/File:Francesco_Masssaro_1991.jpg">c</a>'
              '<p>Copertina: Illustrazione editoriale originale GENZONE</p>'}}
        r=audit_article(post);self.assertFalse(r["shareable"]);self.assertEqual(len(r["issues"]),3)
    def test_original_graphic_banned(self):
        from genzone_media_policy import approved_graphic
        doc={"media_mode":"editorial_graphic","photo_specs":[],"cover_kind":"original_illustration",
             "approval_method":"automated_first_party_text_and_graphic_review",
             "approval_evidence":{"primary_url":"https://example.com/a",
             "editorial_review":{"pass":True,"all_facts_supported":True,"title_supported":True,
             "non_sensitive":True,"not_misleading":True}},
             "sources":[{"url":"https://example.com/a"}]}
        self.assertFalse(approved_graphic(doc))
if __name__=="__main__":unittest.main()
