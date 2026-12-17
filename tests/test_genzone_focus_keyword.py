import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_focus_keyword import derive_keyword,prepare_focus_keyword,valid_keyword

class FocusKeywordTests(unittest.TestCase):
    def test_title_and_body_grounded(self):
        title="MasterChef Italia 15: che cosa cambia nella nuova edizione"
        body="MasterChef Italia 15 presenta tre novità. MasterChef Italia 15 torna in TV."
        phrase=derive_keyword(title,body)
        self.assertEqual(phrase,"MasterChef Italia")  # bare trailing number stripped, bridge-safe
        self.assertTrue(valid_keyword(phrase,title,body))
    def test_italian_and_short_proper_name(self):
        self.assertTrue(valid_keyword("X Factor","X Factor: le novità","L'edizione di X Factor."))
        self.assertTrue(valid_keyword("Città di Kyoto","Città di Kyoto: i manga","La città di Kyoto ospita un museo."))
    def test_missing_and_invalid_are_not_published(self):
        # Fix13 law: SEO never discards a truthful article; unsupported
        # supplied keyword is replaced by a verified title+body phrase.
        doc={"title":"MasterChef Italia","sections":[{"text":"MasterChef Italia"}],"focus_keyword":"Grande Fratello"}
        self.assertEqual(prepare_focus_keyword(doc),"MasterChef Italia")
        doc2={"title":"Come fare una cosa","sections":[{"text":"Un contenuto senza argomenti condivisi."}]}
        self.assertTrue(prepare_focus_keyword(doc2))
    def test_derivation_without_model(self):
        doc={"title":"Game Boy Camera: il ritratto","sections":[{"text":"La Game Boy Camera permette un ritratto."}]}
        self.assertEqual(prepare_focus_keyword(doc),"Game Boy Camera")
        self.assertEqual(doc["focus_keyword"],"Game Boy Camera")

if __name__=="__main__":unittest.main()
