"""Regression 19/12: MasterChef Army cover + lizard inside; Bola good.

Freedom to find pertinent photos (subject/judges/cast/programme,
recent-first, concrete context, declared illustration last resort)
must never become absurdity: out-of-domain animals/military blocked
in every tier, anonymous/generic context never accepted.
"""
import pathlib, re, sys, types, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
try:
    import genzone_real_photo as m
except Exception:
    # Standalone package: stub sibling modules with faithful semantics.
    rel = types.ModuleType('genzone_photo_relevance')
    def _norm(x): return re.sub(r'[^a-zà-öø-ÿ0-9 ]', ' ', (x or '').casefold())
    rel.has_phrase = lambda text, phrase: (' ' + ' '.join(_norm(phrase).split()) + ' ') in (' ' + ' '.join(_norm(text).split()) + ' ')
    rel.tokens = lambda v: {x for x in _norm(v).split() if len(x) >= 4 and not x.isdecimal()}
    rel.metadata_relevant = lambda row, title, src='', q='': bool(q) and rel.has_phrase(row.get('commons_title','') + ' ' + row.get('description',''), q)
    rel.archive_queries = lambda title, src, base, cat='': list(base)
    sys.modules['genzone_photo_relevance'] = rel
    audit = types.ModuleType('genzone_image_audit')
    audit.source_key = lambda t: (t or '').casefold()
    sys.modules['genzone_image_audit'] = audit
    import genzone_real_photo as m

MASTERCHEF = {'slug': 'masterchef-x', 'title': 'MasterChef Italia: episodi in onda stasera su Sky e NOW',
              'category_slug': 'reality-talent', 'focus_keyword': 'MasterChef Italia',
              'sections': [{'text': 'Bruno Barbieri e Antonino Cannavacciuolo giudicano i piatti: '
                                    'pollo, battaglia ai fornelli, cucina e grembiule per i concorrenti. '
                                    'Giorgio Locatelli e Chiara Pavan osservano la prova.'}]}
BOLA = {'slug': 'bola-x', 'title': 'Carlos Gonzalez e il nuovo film presentato al festival',
        'category_slug': 'cinema-tv', 'focus_keyword': 'Carlos Gonzalez',
        'sections': [{'text': "L'attore Carlos Gonzalez presenta il film, tra cast e regia."}]}

class CopertineLibertaTest(unittest.TestCase):
    def test_us_army_cooking_competition_blocked_everywhere(self):
        army = {'commons_title': 'File:U.S. Army culinary competition.jpg',
                'description': 'Soldiers in a cooking competition kitchen, professional chefs at work',
                'credit': 'U.S. Army'}
        self.assertTrue(m.negative_domain(army, MASTERCHEF))
        self.assertFalse(m.context_match(army, 'cooking competition kitchen', MASTERCHEF))
        self.assertFalse(m.context_match(army, 'professional kitchen chefs', MASTERCHEF))
        self.assertFalse(m.metadata_match(army, 'MasterChef Italia', MASTERCHEF))

    def test_army_only_in_credit_still_blocked(self):
        row = {'commons_title': 'File:Culinary specialists cooking.jpg',
               'description': 'Professional kitchen chefs cooking during a competition',
               'credit': 'U.S. Army photo by Sgt. Example'}
        self.assertTrue(m.negative_domain(row, MASTERCHEF))
        self.assertFalse(m.context_match(row, 'professional kitchen chefs', MASTERCHEF))

    def test_lizard_blocked_inside_and_cover(self):
        lizard = {'commons_title': 'File:Common wall lizard on a wall.jpg',
                  'description': 'A lizard, reptile species in the sun'}
        self.assertTrue(m.negative_domain(lizard, MASTERCHEF))
        self.assertFalse(m.context_match(lizard, 'professional kitchen chefs', MASTERCHEF))
        self.assertFalse(m.metadata_match(lizard, 'Bruno Barbieri', MASTERCHEF))
        italian = {'commons_title': 'File:Lucertola muraiola.jpg', 'description': 'Una lucertola, rettile'}
        self.assertTrue(m.negative_domain(italian, MASTERCHEF))

    def test_body_ingredient_does_not_unblock_animals(self):
        # "pollo" as ingredient / "battaglia" metaphor in the body must
        # not make animal/military photos pertinent to MasterChef.
        self.assertTrue(m.negative_domain(
            {'commons_title': 'File:Chicken in a yard.jpg', 'description': 'A chicken animal'}, MASTERCHEF))

    def test_genuine_animal_and_military_articles_still_pass(self):
        dog = {'title': 'Il cane eroe salvato dai vigili', 'category_slug': 'lifestyle',
               'sections': [{'text': 'Il cane e stato ritrovato.'}]}
        row = {'commons_title': 'File:Dog portrait.jpg', 'description': 'A dog animal portrait'}
        self.assertFalse(m.negative_domain(row, dog))
        army_doc = {'title': "Esercito: esercitazione dei soldati in Italia", 'category_slug': 'lifestyle',
                    'sections': [{'text': "L'esercito e i militari in esercitazione."}]}
        self.assertFalse(m.negative_domain(
            {'commons_title': 'File:Soldiers training.jpg', 'description': 'Soldiers of the army'}, army_doc))

    def test_bola_tiff2026_recent_exact_person_is_good(self):
        row = {'commons_title': 'File:Carlos Gonzalez TIFF 2026.jpg',
               'description': 'Carlos Gonzalez at the Toronto International Film Festival premiere, red carpet photocall 2026'}
        self.assertFalse(m.negative_domain(row, BOLA))
        self.assertTrue(m.metadata_match(row, 'Carlos Gonzalez', BOLA))
        older = {'commons_title': 'File:Carlos Gonzalez 2019.jpg', 'description': 'Carlos Gonzalez actor 2019'}
        self.assertEqual([m.photo_recency_key(r) for r in m.recent_first([older, row])], [2026, 2019])

    def test_freedom_judges_and_cast_are_queries(self):
        terms = m.search_terms(MASTERCHEF)
        for name in ('Bruno Barbieri', 'Giorgio Locatelli', 'Antonino Cannavacciuolo', 'Chiara Pavan'):
            self.assertIn(name, terms)
        self.assertIn('MasterChef Italia', terms)
        # People/programme come before generic hints/focus.
        self.assertLess(terms.index('Bruno Barbieri'), terms.index('MasterChef Italia'))

    def test_freedom_cast_named_only_in_body(self):
        doc = {'title': 'La nuova serie in arrivo in streaming', 'category_slug': 'cinema-tv',
               'sections': [{'text': 'Nel cast Elena Rossi e Marco Bianchi. Elena Rossi interpreta la protagonista.'}]}
        self.assertIn('Elena Rossi', m.person_queries(doc))

    def test_concrete_context_synonyms_but_not_generic(self):
        good = {'commons_title': 'File:Restaurant kitchen.jpg',
                'description': 'A professional culinary kitchen, a cook at the stove'}
        self.assertTrue(m.context_match(good, 'professional kitchen chefs', MASTERCHEF))
        generic = {'commons_title': 'File:Kitchen table 2027 Italia.jpg', 'description': 'A kitchen table in Italia'}
        self.assertFalse(m.context_match(generic, 'professional kitchen chefs', MASTERCHEF))
        self.assertFalse(m.context_match(generic, '2027', MASTERCHEF))
        car = {'commons_title': 'File:2027 SUV automobile.jpg', 'description': '2027 model year car'}
        self.assertTrue(m.negative_domain(car, MASTERCHEF))

    def test_context_terms_never_anonymous_or_generic(self):
        for term in m.context_terms(MASTERCHEF):
            self.assertNotRegex(term, r'\b(?:2027|italia|italy|episodi|stagione|sky|now|data|young|people)\b')
            self.assertGreaterEqual(len(term.split()), 2)

    def test_nato_italian_born_is_not_military(self):
        row = {'commons_title': 'File:Bruno Barbieri portrait.jpg',
               'description': 'Bruno Barbieri, chef nato a Medicina, giudice MasterChef'}
        self.assertFalse(m.negative_domain(row, MASTERCHEF))

if __name__ == '__main__':
    unittest.main()
