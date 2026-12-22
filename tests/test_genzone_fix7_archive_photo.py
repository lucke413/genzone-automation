import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_photo_relevance import archive_queries,metadata_relevant
from genzone_gemini_editorial import collect_story_photos,licensed_candidates

OLD={"commons_title":"File:Eros Ramazzotti live 2010.jpg","credit":"Example","license":"CC BY 4.0",
     "license_url":"https://creativecommons.org/licenses/by/4.0/",
     "description":"Eros Ramazzotti performing live in concert in 2010","thumbnail":"https://upload.wikimedia.org/x.jpg",
     "subject_match_verified":False}
GENERIC={**OLD,"commons_title":"File:Generic concert crowd.jpg","description":"Anonymous concert crowd with lights"}
LEAD={"id":"x","source_title":"Eros Ramazzotti concerto San Siro in TV","category":"Musica"}
DOC={"title":"Eros Ramazzotti in TV: il concerto di San Siro","photo_query":"Eros Ramazzotti","photo_queries":[]}

class ArchivePhotoTests(unittest.TestCase):
    def test_archive_queries_anchor_subject_and_context(self):
        q=archive_queries(DOC["title"],LEAD["source_title"],["Eros Ramazzotti"],"Musica")
        self.assertEqual(q[0],"Eros Ramazzotti")
        self.assertTrue(any("live concert" in x for x in q))
    def test_old_fitting_archive_photo_accepted_before_graphic(self):
        def fake(query,used,**kw):
            return [OLD] if "live concert" in query else []
        with patch("genzone_gemini_editorial.search_photos",side_effect=fake), \
             patch("genzone_gemini_editorial.openverse_commons_pages",return_value={}):
            found=collect_story_photos(DOC,LEAD,set())
        self.assertEqual([p["commons_title"] for p in found],[OLD["commons_title"]])
    def test_generic_unfitting_photo_rejected(self):
        self.assertFalse(metadata_relevant(GENERIC,DOC["title"],LEAD["source_title"],"concert"))
        with patch("genzone_gemini_editorial.search_photos",return_value=[GENERIC]), \
             patch("genzone_gemini_editorial.openverse_commons_pages",return_value={}):
            self.assertEqual(collect_story_photos(DOC,LEAD,set()),[])
    def test_no_photo_means_graphic_last_resort_path(self):
        with patch("genzone_gemini_editorial.search_photos",return_value=[]), \
             patch("genzone_gemini_editorial.openverse_commons_pages",return_value={}):
            self.assertEqual(collect_story_photos(DOC,LEAD,set()),[])
    def test_unlicensed_old_photo_rejected_license_gate(self):
        info={"mime":"image/jpeg","width":900,"height":700,"url":"https://upload.wikimedia.org/old.jpg",
              "extmetadata":{"LicenseShortName":{"value":"Unknown"},"Artist":{"value":"Example"},
                             "ImageDescription":{"value":"Eros Ramazzotti live 2005"}}}
        pages={"1":{"title":"File:Eros Ramazzotti old.jpg","imageinfo":[info]}}
        self.assertEqual(licensed_candidates(pages,set()),[])
    def test_licensed_old_photo_passes_license_gate(self):
        info={"mime":"image/jpeg","width":900,"height":700,"url":"https://upload.wikimedia.org/old.jpg",
              "extmetadata":{"LicenseShortName":{"value":"CC BY 4.0"},
                             "LicenseUrl":{"value":"https://creativecommons.org/licenses/by/4.0/"},
                             "Artist":{"value":"Example"},
                             "ImageDescription":{"value":"Eros Ramazzotti live 2005"}}}
        pages={"1":{"title":"File:Eros Ramazzotti old.jpg","imageinfo":[info]}}
        found=licensed_candidates(pages,set())
        self.assertEqual(len(found),1)
if __name__=="__main__":unittest.main()
