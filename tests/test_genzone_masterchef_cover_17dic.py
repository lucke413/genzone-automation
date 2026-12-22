"""Regression MasterChef 17/12: a car must never cover a cooking show."""
import pathlib, sys, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
DOC={'slug':'genzone-2be39745ec475091bf9d','title':'MasterChef Italia 2027: episodi 3 e 4 in onda stasera su Sky e NOW','category_slug':'reality-talent','focus_keyword':'MasterChef Italia','sections':[{'text':'Bruno Barbieri Antonino Cannavacciuolo Giorgio Locatelli Chiara Pavan cucina Live Cooking Golden Pass Shock Test'}]}
class MasterChefCoverTest(unittest.TestCase):
    def test_context_terms_semantic_never_year_country_format(self):
        from genzone_real_photo import context_terms
        terms=context_terms(DOC)
        self.assertTrue(any('kitchen' in t for t in terms),terms)
        for t in terms:
            self.assertNotRegex(t,r'\b(?:2027|italia|italy|episodi|stagione|sky|now)\b')
            self.assertGreaterEqual(len(t.split()),2)
    def test_car_model_year_rejected_everywhere(self):
        from genzone_real_photo import context_match,metadata_match,negative_domain
        car={'commons_title':'File:2027 Example SUV automobile.jpg','description':'A 2027 model year car, automotive vehicle in Italia'}
        self.assertTrue(negative_domain(car,DOC))
        self.assertFalse(context_match(car,'2027',DOC))
        self.assertFalse(context_match(car,'professional kitchen chefs',DOC))
        self.assertFalse(metadata_match(car,'MasterChef Italia',DOC))
    def test_one_generic_token_is_not_pertinence(self):
        from genzone_real_photo import context_match
        row={'commons_title':'File:Kitchen table.jpg','description':'A kitchen table'}
        self.assertFalse(context_match(row,'professional kitchen chefs',DOC))
        good={'commons_title':'File:French Laundry - Kitchen.jpg','description':'Professional kitchen, chefs cooking during service'}
        self.assertTrue(context_match(good,'professional kitchen chefs',DOC))
    def test_judges_are_exact_subject_queries(self):
        from genzone_real_photo import search_terms
        terms=search_terms(DOC)
        self.assertIn('Bruno Barbieri',terms);self.assertIn('Giorgio Locatelli',terms)
    def test_backfill_flags_generic_context_cover(self):
        import genzone_backfill_covers_inside as bf
        post={'id':1,'slug':DOC['slug'],'link':'https://example.invalid/x','featured_media':9,
              'title':{'rendered':DOC['title']},'content':{'rendered':''},
              '_embedded':{'wp:featuredmedia':[{'alt_text':'Foto di repertorio illustrativa di contesto: 2027 (non raffigura necessariamente il soggetto)','caption':{'rendered':''}}],
                           'wp:term':[[{'slug':'reality-talent'}]]}}
        info=bf.audit(post)
        self.assertTrue(info['wrong_context_cover']);self.assertTrue(info['graphic_or_missing_cover'])
    def test_bridge_wrong_cover_scope_static(self):
        php=(ROOT/'wordpress/genzone-secure-bridge/genzone-real-cover.php').read_text()
        # Real bridge endpoint is replace-original-cover (signed HMAC);
        # generic-context detection lives in the backfill audit script.
        self.assertIn('replace-original-cover',php)
        self.assertIn('_gzbr_original_cover_backup',php)
        self.assertIn('gzbr_validate_signature',php)
if __name__=='__main__':unittest.main()
