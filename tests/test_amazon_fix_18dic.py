"""Regression 18/12: Amazon specific box, mangled query, audit scope.

Live failure (17/12, post Cesare Cremonini / tour "Amatour"): body
quotes the album "Amateur"; derive_product stored name=Amateur with
search_term=Amateur (category dropped, creator never attached) and
the PHP engine rendered Amazon k=Amateur. The audit meanwhile found
"gz183-auto-affiliate" in the inline CSS present on every page and
counted sidebar links/disclosure as the article box.

Definitive rules under test:
- cited product -> specific box: creator/brand + name + category;
- never a query derived from a mangled/title-only name;
- disclosure + rel sponsored scoped to the article box;
- existing affiliate tag never exposed (audit output, PHP source);
- audit counts ONLY the real article <aside> specific box.
Offline; fake tag values only.
"""
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from genzone_media_enrichment import derive_product, validate_product
import genzone_media_audit as audit

CREMONINI_TITLE = 'Cesare Cremonini svela le date del tour “Amatour” 2027'
CREMONINI_BODY = (
    "Secondo Sky TG24, Cesare Cremonini ha comunicato le nuove date "
    "del tour. Ha condiviso sui social una foto con Salmo, ricordando "
    "la collaborazione per la title track dell'album \"Amateur\", che "
    "ha raggiunto il primo posto nella classifica settimanale FIMI.")


class DeriveSpecificTests(unittest.TestCase):
    def test_cremonini_amateur_gets_creator_and_category(self):
        out = derive_product(None, CREMONINI_TITLE, CREMONINI_BODY)
        self.assertEqual(out["name"], "Amateur")
        self.assertEqual(out["brand"], "Cesare Cremonini")
        self.assertEqual(out["search_term"],
                         "Cesare Cremonini Amateur album")

    def test_one_word_work_without_creator_is_rejected(self):
        self.assertIsNone(derive_product(
            None, "Novità musicali",
            'Esce questa settimana il nuovo album "Amateur".'))

    def test_title_quote_is_not_a_product(self):
        # Tour name quoted only in the title: no product, no query.
        self.assertIsNone(derive_product(
            None, CREMONINI_TITLE,
            "Cesare Cremonini ha comunicato le date del tour 2027 "
            "e le tappe nei palasport italiani."))

    def test_quoted_work_type_after_quote_with_author(self):
        out = derive_product(
            None, "Eros torna in TV",
            "«Una Storia Importante», il nuovo album di Eros Ramazzotti.")
        self.assertEqual(out["search_term"],
                         "Eros Ramazzotti Una Storia Importante album")

    def test_explicit_product_brand_category(self):
        out = validate_product(
            {"name": "Amateur", "brand": "Cesare Cremonini",
             "category": "album"}, CREMONINI_TITLE, CREMONINI_BODY)
        self.assertEqual(out["search_term"],
                         "Cesare Cremonini Amateur album")
        self.assertIsNone(validate_product(
            {"name": "Amateur", "category": "album"},
            CREMONINI_TITLE, CREMONINI_BODY))

    def test_brand_model_still_specific(self):
        out = derive_product(None, "Apple iPhone 17 Pro, ecco le novità",
                             "L'Apple iPhone 17 Pro arriva in Italia.")
        self.assertEqual(out["search_term"], "Apple iPhone 17 Pro")
        self.assertIsNone(derive_product(
            None, "Nintendo annuncia novità",
            "Nintendo annuncia nuovi giochi."))


CSS = ("<style>.gz183-auto-affiliate,.gz183-lookbook-shopping{color:#fff}"
       ".gz183-auto-affiliate h2{margin:0}</style>")
OG = '<meta property="og:image" content="https://example.org/c.jpg">'
PLAYER = ('<section class="gzbr-social-player" '
          'data-gz-provider="instagram"></section>')
SIDEBAR = ('<section class="gz183-lookbook-shopping"><h2>Crea la tua Moda</h2>'
           '<a href="https://www.amazon.it/s?k=sneakers+streetwear+donna'
           '&amp;tag=FAKETAG-21" rel="nofollow sponsored noopener">x</a>'
           '<p>' + audit.DISCLOSURE + '</p></section>')


def box(query, specific=True, disclosure=True, rel=True):
    marker = (' data-gz183-box="specific"' if specific
              else ' data-gz183-box="contextual"')
    reason = ("Il prodotto specifico citato nell’articolo" if specific
              else "Per confrontare modelli nello stile trattato")
    return ('<aside class="gz183-auto-affiliate"' + marker + '>'
            + ('<p class="gz183-disclosure">' + audit.DISCLOSURE + '</p>'
               if disclosure else '')
            + '<a href="https://www.amazon.it/s?k=' + query
            + '&amp;tag=FAKETAG-21"'
            + (' rel="nofollow sponsored noopener noreferrer"' if rel else '')
            + '><small>' + reason + '</small></a></aside>')


class AuditScopeTests(unittest.TestCase):
    def test_css_and_sidebar_only_is_not_article_box(self):
        rep = audit.audit_page(CSS + OG + PLAYER + SIDEBAR, "Titolo normale")
        self.assertFalse(rep["amazon_box_article"])
        self.assertFalse(rep["amazon_box_specific"])
        self.assertTrue(rep["amazon_sidebar_lookbook_only"])
        self.assertEqual(rep["amazon_sidebar_links"], 1)
        self.assertEqual(rep["amazon_links_total"], 0)
        self.assertIn(("warn", "box_amazon_articolo_assente_solo_sidebar"),
                      rep["problems"])
        self.assertNotIn("FAKETAG", json.dumps(rep))

    def test_live_cremonini_mangled_query_is_error_not_specific(self):
        page = CSS + OG + PLAYER + box("Amateur") + SIDEBAR
        rep = audit.audit_page(page, CREMONINI_TITLE)
        self.assertTrue(rep["amazon_box_article"])
        self.assertFalse(rep["amazon_box_specific"])
        self.assertTrue(rep["amazon_query_mangled"])
        self.assertEqual(rep["amazon_box_queries"], ["Amateur"])
        self.assertIn(("error", "box_specifico_query_storpiata"),
                      rep["problems"])
        self.assertIn(("warn", "box_amazon_non_specifico"), rep["problems"])

    def test_specific_box_full_query_ok(self):
        page = (CSS + OG + PLAYER
                + box("Cesare+Cremonini+Amateur+album") + SIDEBAR)
        rep = audit.audit_page(page, CREMONINI_TITLE)
        self.assertTrue(rep["amazon_box_specific"])
        self.assertEqual(rep["amazon_box_queries"],
                         ["Cesare Cremonini Amateur album"])
        self.assertEqual([p for p in rep["problems"] if p[0] == "error"], [])
        self.assertNotIn("FAKETAG", json.dumps(rep))

    def test_contextual_box_never_satisfies_specific(self):
        page = CSS + OG + PLAYER + box("jeans+denim+moda", specific=False)
        rep = audit.audit_page(page, "Jeans protagonisti")
        self.assertTrue(rep["amazon_box_contextual"])
        self.assertFalse(rep["amazon_box_specific"])
        self.assertIn(("warn", "box_amazon_non_specifico"), rep["problems"])

    def test_sidebar_disclosure_and_rel_do_not_cover_box(self):
        page = (CSS + OG + PLAYER
                + box("Cesare+Cremonini+Amateur+album",
                      disclosure=False, rel=False)
                + SIDEBAR)
        rep = audit.audit_page(page, CREMONINI_TITLE)
        codes = {c for s, c in rep["problems"] if s == "error"}
        self.assertIn("link_amazon_senza_disclosure", codes)
        self.assertIn("link_amazon_senza_rel_sponsored", codes)


class PhpEngineStaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.php = (ROOT / "wordpress" / "mu-plugins"
                   / "genzone-v18-3-amazon-engine.php").read_text(
                       encoding="utf-8")

    def test_specific_gate_rules_present(self):
        for needle in ("function gz183_specific_spec",
                       "count($name_tokens)===1 && count($term_tokens)<3",
                       "gz183_name_in_text($name,wp_strip_all_tags",
                       "return $spec ? array($spec) : array();",
                       "data-gz183-box="):
            self.assertIn(needle, self.php)

    def test_disclosure_and_sponsored_rel_on_every_link_path(self):
        self.assertGreaterEqual(
            self.php.count('rel="nofollow sponsored noopener noreferrer"'), 3)
        self.assertIn("gz183_disclosure()", self.php)
        self.assertIn("In qualità di Affiliato Amazon", self.php)

    def test_existing_tag_never_hardcoded_or_echoed(self):
        tags = set(re.findall(r"[a-z0-9][a-z0-9-]{2,35}-21", self.php))
        # Only the denied AlterVista test tag and the placeholder example.
        self.assertLessEqual(tags, {"gz-blog-21", "esempio-21"})
        self.assertIn('name="gz183_tag" value=""', self.php)
        self.assertNotIn("esc_attr($tag)", self.php)


if __name__ == "__main__":
    unittest.main()
