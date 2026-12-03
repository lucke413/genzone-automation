import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_photo_licenses import LICENSES,matches_license
from genzone_real_photo import metadata_match,curated,search_terms
class RealCoverTests(unittest.TestCase):
    def test_license_urls_exact(self):
        for label,url in LICENSES.items():self.assertTrue(matches_license(label,url))
        self.assertTrue(matches_license("CC0","http://creativecommons.org/publicdomain/zero/1.0/deed.en"))
        self.assertFalse(matches_license("CC BY-NC 4.0","https://creativecommons.org/licenses/by-nc/4.0/"))
        self.assertFalse(matches_license("CC BY 4.0","https://evil.example/licenses/by/4.0/"))
        self.assertFalse(matches_license("CC BY 4.0","https://creativecommons.org/licenses/by-sa/4.0/"))
    def test_wrapped_and_logo_rejected(self):
        doc={"title":"Spotify Wrapped 2026: le novità"}
        self.assertFalse(metadata_match({"commons_title":"File:Wrapped tower.jpg","description":"Wrapped tower"},"spotify",doc))
        self.assertFalse(metadata_match({"commons_title":"File:Spotify logo.jpg","description":"Spotify logo"},"spotify",doc))
        self.assertTrue(metadata_match({"commons_title":"File:Spotify on phone.jpg","description":"Spotify application displayed on a smartphone"},"spotify",doc))
    def test_homonyms_not_approved(self):
        doc={"title":"Andreas Müller dopo il GF Vip"}
        self.assertFalse(metadata_match({"commons_title":"File:Andreas Müller KSC.jpg","description":"Footballer Andreas Müller Karlsruher SC"},"Andreas Müller",doc))
    def test_brand_not_exact_model(self):
        doc={"title":"Nike Air Bakin High SP: nuova uscita"}
        self.assertFalse(metadata_match({"commons_title":"File:Nike shop.jpg","description":"Nike shop"},"nike",doc))
    def test_bank_explicit_archive_context(self):
        self.assertIn("non del modello Wedge OG",next(curated({"title":"PUMA Speedcat Wedge OG","sections":[]}))["alt"])

    def test_single_photo_review_requires_actual_flags(self):
        from genzone_auto_approval import exact_review
        flags=("eligible","all_facts_supported","original","title_supported","no_person_identification","illustrations_not_event_claims","image_relevant","real_photograph","source_description_matches")
        review={**{k:True for k in flags},"alt":["Fotografia di repertorio pertinente"],"issues":[]}
        self.assertTrue(exact_review(review,1))
        self.assertFalse(exact_review(review,2))
        self.assertFalse(exact_review({**review,"real_photograph":False},1))

    def test_people_name_and_profession_required(self):
        doc={"title":"Andreas Müller dopo il GF Vip","category_slug":"reality-talent","sections":[{"text":"Il ballerino ha vinto il reality."}]}
        self.assertIn("Andreas Müller",search_terms(doc))
        self.assertTrue(metadata_match({"commons_title":"File:Andreas Müller photo.jpg","description":"Andreas Müller, Italian dancer at a public event"},"Andreas Müller",doc))
        self.assertFalse(metadata_match({"commons_title":"File:Andreas Müller photo.jpg","description":"Andreas Müller, German comedian"},"Andreas Müller",doc))
        self.assertFalse(metadata_match({"commons_title":"File:Andreas Müller photo.jpg","description":"Andreas Müller"},"Andreas Müller",doc))

    def test_curated_music_program_archive_is_labeled(self):
        doc={"title":"Amici 26, nuova classifica di canto: cosa recuperare","sections":[]}
        files=list(curated(doc))
        self.assertTrue(any("Marco Vito" in x["title"] and "non i concorrenti attuali" in x["alt"] for x in files))

    def test_program_name_is_not_artwork_subject(self):
        doc={"title":"Uomini e Donne, Lara e Andrea si confrontano"}
        self.assertFalse(metadata_match({"commons_title":"File:Pittore di Acheloo, Uomini e donne alla fontana, 530-510 a.C., hydria attica da Vulci -FG.jpg","description":"Uomini e donne alla fontana, hydria attica da Vulci"},"Uomini e Donne",doc))
        self.assertFalse(metadata_match({"commons_title":"File:Uomini e Donne.jpg","description":"Uomini e Donne in the street"},"Uomini e Donne",doc))
        self.assertTrue(metadata_match({"commons_title":"File:Uomini e Donne studio.jpg","description":"Uomini e Donne, programma televisivo di Canale 5"},"Uomini e Donne",doc))
