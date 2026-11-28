import sys,unittest,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_adsense_archive import Body, analyse
from genzone_editorial_source_index import fingerprint

def post(i,html):
    return {"id":i,"slug":"test-"+str(i),"link":"https://genzone.altervista.org/test-"+str(i)+"/","title":{"rendered":"Titolo"},"content":{"rendered":html},"featured_media":1}

class ArchiveTests(unittest.TestCase):
    def test_widget_not_counted(self):
        p=Body();p.feed('<p>Testo <b>vero</b>.</p><aside><p>Pubblicità</p></aside><section class="gzbr-editorial-sources"><h2>Riferimenti</h2><a href="https://example.com/a">Fonte</a></section>')
        self.assertEqual(p.blocks,[("p","Testo vero.")])
        self.assertEqual(p.refs,["https://example.com/a"])
    def test_matching_archive_and_short_flags(self):
        body="<p>Testo vero.</p><h2>Contesto</h2><p>Secondo.</p><p>Terzo.</p>"
        sections=[{"type":"paragraph","text":"Testo vero."},{"type":"h2","text":"Contesto"},{"type":"paragraph","text":"Secondo."},{"type":"paragraph","text":"Terzo."}]
        rows=analyse([post(1,body)],{"test-1":{"fingerprint":fingerprint(sections),"sources":[{"name":"Fonte","url":"https://example.com/a"}]}})
        self.assertTrue(rows[0]["exact_rendered_match"])
        self.assertIn("short_body_internal_threshold",rows[0]["flags"])
        self.assertEqual(rows[0]["editorial_value"],"requires_human_review")
    def test_duplicate_paragraph(self):
        body="<p>"+" ".join("parola"+str(i) for i in range(100))+"</p>"
        rows=analyse([post(1,body),post(2,body)],{})
        self.assertTrue(all("repeated_substantial_paragraph" in r["flags"] for r in rows))
