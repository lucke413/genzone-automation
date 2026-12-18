"""Napoli Amazon rule (Luca, 18/12/2026).

Live case: "Napoli in ritiro dopo la Coppa Italia..." (18/12) carried
an Amazon box for the coach's book, cited only in a final paragraph
added to create the box -- not inherent to the news. The 16/12
Napoli-Fiorentina article cites no product at all and must carry no
article box (only the generic fashion sidebar rode on it).

Rule: no box unless the product is cited exactly (contiguous name)
in the article body AND has relevance evidence (title, source text,
or dossier-asserted subject_work/cited_in_source). Never insert a
product paragraph solely to create a box.
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from genzone_media_enrichment import derive_product, validate_product

NAPOLI_TITLE = ("Napoli in ritiro dopo la Coppa Italia: De Laurentiis "
                "chiude la squadra in hotel, Allegri si gioca tutto a Bergamo")
NAPOLI_BODY = (
    "Il Napoli va in ritiro dopo l'eliminazione ai rigori con la "
    "Fiorentina. Domenica a Bergamo contro l'Atalanta e un incrocio "
    "capitale per la panchina di Massimiliano Allegri. "
    "Per rileggere il modo di intendere il calcio del tecnico c'e "
    "E molto semplice, il libro in cui Massimiliano Allegri racconta "
    "la sua idea di gioco.")
NAPOLI_PRODUCT = {"name": "È molto semplice", "brand": "Massimiliano Allegri",
                  "model": "È molto semplice libro", "category": "libro di sport"}


class NapoliRule(unittest.TestCase):
    def test_tangential_final_paragraph_product_rejected(self):
        self.assertIsNone(derive_product(
            NAPOLI_PRODUCT, NAPOLI_TITLE, NAPOLI_BODY))

    def test_tangential_product_rejected_even_with_sources(self):
        self.assertIsNone(derive_product(
            NAPOLI_PRODUCT, NAPOLI_TITLE, NAPOLI_BODY,
            ["Il Napoli va in ritiro fino alla partenza per Bergamo."]))

    def test_no_product_no_box_16dic(self):
        self.assertIsNone(derive_product(
            None,
            "Napoli-Fiorentina stasera in Coppa Italia: Allegri senza "
            "De Bruyne e Beukema, i 22 convocati",
            "Stasera Napoli e Fiorentina si affrontano al Maradona. "
            "Non ci saranno Kevin De Bruyne e Sam Beukema."))

    def test_exact_contiguous_body_citation_required(self):
        # Majority of tokens scattered is not a citation.
        self.assertIsNone(validate_product(
            {"name": "È molto semplice", "brand": "Massimiliano Allegri",
             "category": "libro"},
            NAPOLI_TITLE,
            "E molto difficile, semplice non sara la trasferta di Bergamo."))

    def test_title_only_mention_is_not_a_citation(self):
        self.assertIsNone(validate_product(
            {"name": "Grand Theft Auto VI", "brand": "Rockstar",
             "category": "videogioco"},
            "Grand Theft Auto VI lancio record",
            "Il lancio ha battuto ogni record di vendite."))

    def test_subject_work_with_relevance_evidence_accepted(self):
        out = derive_product(
            {"name": "Emily in Paris: The Official Cookbook",
             "brand": "Kim Laidlaw", "category": "libro",
             "relevance": "subject_work"},
            "Emily in Paris 6 e la stagione finale",
            "La serie chiude con la sesta stagione. "
            "Emily in Paris: The Official Cookbook raccoglie le ricette.")
        self.assertIsNotNone(out)
        self.assertIn("Emily in Paris", out["search_term"])

    def test_product_in_title_and_body_accepted(self):
        out = derive_product(
            {"name": "Grand Theft Auto VI", "brand": "Rockstar",
             "category": "videogioco"},
            "Grand Theft Auto VI lancio record USA",
            "Grand Theft Auto VI ha battuto ogni record al lancio.")
        self.assertIsNotNone(out)

    def test_product_in_source_and_body_accepted(self):
        out = derive_product(
            {"name": "Amateur", "brand": "Cesare Cremonini",
             "category": "album"},
            "Cesare Cremonini svela le date del tour",
            "Nel corpo e citato l'album Amateur di Cesare Cremonini.",
            ["Il nuovo album Amateur di Cesare Cremonini e uscito."])
        self.assertIsNotNone(out)
        self.assertEqual(out["search_term"],
                         "Cesare Cremonini Amateur album")

    def test_php_no_contextual_fallback_no_sidebar_offtopic(self):
        php = (pathlib.Path(__file__).resolve().parents[1] /
               "wordpress/mu-plugins/genzone-v18-3-amazon-engine.php"
               ).read_text()
        self.assertIn("Version: 18.9.0", php)
        self.assertIn("NO box when no", php)
        # gz183_for_post must not call the contextual fallback anymore.
        for_post = php.split("function gz183_for_post")[1].split(
            "function gz183_disclosure")[0]
        self.assertNotIn("gz183_contextual_suggestions(", for_post)
        self.assertNotIn("gz183_suggestions(", for_post)
        # Lookbook suppressed on non-fashion/beauty single posts.
        self.assertIn("Napoli rule", php)


if __name__ == "__main__":
    unittest.main()
