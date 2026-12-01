import sys
import unittest
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_facebook_publish import article_rows, select_rows, normalize_url, START, METRICOOL_TEST, cover_credit, valid_media_url, photo_caption, recent_candidates

class FacebookTests(unittest.TestCase):
    def test_inventory(self):
        now=datetime(2026,11,26,15,tzinfo=ZoneInfo("Europe/Rome"))
        p={"id":7,"status":"publish","link":"https://genzone.altervista.org/prova/","date_gmt":"2026-11-26T10:00:00","title":{"rendered":"Novità &amp; musica"},"excerpt":{"rendered":"<p>Un articolo.</p>"}}
        result=article_rows([p,p,dict(p,id=8,status="future"),dict(p,id=9,date_gmt="2026-11-25T10:00:00"),dict(p,id=10,link="https://example.org/prova/"),dict(p,id=11,date_gmt="2026-11-26T20:00:00")],START,now)
        self.assertEqual(len(result),1)
        self.assertIn("Novità & musica",result[0]["message"])
        self.assertIn(p["link"],result[0]["message"])
    def test_dedup_and_pilot(self):
        rows=[{"id":str(i),"url":"https://genzone.altervista.org/articolo-"+str(i)+"/"} for i in range(1,7)]
        rows.append({"id":"7","url":METRICOOL_TEST})
        entries={"1":{"status":"sent","url":rows[0]["url"]},"2":{"status":"pending","url":rows[1]["url"]}}
        remote={rows[2]["url"]:"fb123"}
        self.assertEqual([x["id"] for x in select_rows(rows,entries,remote,False)],["6"])
        self.assertEqual([x["id"] for x in select_rows(rows,entries,remote,True)],["4","5","6"])
    def test_recovery_batch_bounded_and_reserved_entries_excluded(self):
        rows=[{"id":str(i),"url":f"https://genzone.altervista.org/article-{i}/"} for i in range(1,21)]
        entries={"1":{"status":"sent","url":rows[0]["url"]},"2":{"status":"uncertain","url":rows[1]["url"]}}
        result=select_rows(rows,entries,{rows[2]["url"]:"fb"},True,99)
        self.assertEqual(len(result),15)
        self.assertEqual(result[0]["id"],"4")
        self.assertEqual(len(select_rows(rows,entries,{},False,15)),1)
    def test_links(self):
        self.assertEqual(normalize_url("https://genzone.altervista.org/prova?utm_source=facebook"),"https://genzone.altervista.org/prova/")
        self.assertIsNone(normalize_url("https://example.org/prova/"))

    def test_cover_credit(self):
        html='<details class="gzbr-photo-credits"><p>Copertina: <a href="https://commons.wikimedia.org/wiki/File:Example.jpg">Autore A</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · Immagine interna: <a href="https://commons.wikimedia.org/wiki/File:Other.jpg">Autore B</a></p></details>'
        credit=cover_credit(html)
        self.assertIn("Autore A",credit)
        self.assertIn("https://creativecommons.org/licenses/by/4.0/",credit)
        self.assertNotIn("Autore B",credit)
        self.assertIsNone(cover_credit("<p>Foto senza licenza</p>"))
    def test_cover_url(self):
        self.assertTrue(valid_media_url("https://genzone.altervista.org/wp-content/uploads/2026/11/photo.jpg"))
        self.assertFalse(valid_media_url("https://other.example/wp-content/uploads/photo.jpg"))
        self.assertFalse(valid_media_url("https://genzone.altervista.org/other.jpg"))

    def test_compact_caption(self):
        credit="Foto: Autore · CC BY 4.0\nhttps://commons.wikimedia.org/wiki/File:Example.jpg\nhttps://creativecommons.org/licenses/by/4.0/"
        caption=photo_caption("Notizia",credit)
        self.assertIn("Autore · CC BY 4.0",caption)
        self.assertNotIn("commons.wikimedia.org",caption)

    def test_recent_candidates(self):
        now=datetime(2026,11,27,9,tzinfo=ZoneInfo("Europe/Rome"))
        rows=[{"date":"2026-11-26T08:00:00+01:00"},{"date":"2026-11-26T10:00:00+01:00"},{"date":"2026-11-27T10:00:00+01:00"}]
        self.assertEqual(recent_candidates(rows,now),[rows[1]])
