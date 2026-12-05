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
    def test_translated_primary_report_detected_despite_different_copy(self):
        def report(locale):
            return '<section class="gzbr-editorial-sources"><a href="https://newsroom.pinterest.com/'+locale+'news/beauty-trend-report-2026/">Report</a></section>'
        rows=analyse([post(1,"<p>Come leggere i dati.</p>"+report("en-gb/")),
                      post(2,"<p>Come applicare il colore.</p>"+report(""))],{})
        self.assertIn("same_lead_reference:2",rows[0]["flags"])
        self.assertIn("same_lead_reference:1",rows[1]["flags"])

    def test_visible_placeholder_and_formatting_are_triage_only(self):
        rows=analyse([post(1,"<p>La community GENZONE sta arrivando. **Testo**</p>")],{})
        self.assertIn("visible_editorial_placeholder",rows[0]["flags"])
        self.assertIn("visible_raw_formatting",rows[0]["flags"])
        self.assertEqual(rows[0]["editorial_value"],"requires_human_review")
    def test_invisible_widget_placeholders_not_body_signals(self):
        rows=analyse([post(1,'<p>Testo vero.</p><aside>La community GENZONE sta arrivando.</aside>')],{})
        self.assertNotIn("visible_editorial_placeholder",rows[0]["flags"])
