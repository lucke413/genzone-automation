import sys
import unittest
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_facebook_publish import article_rows, select_rows, normalize_url, START, METRICOOL_TEST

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
    def test_links(self):
        self.assertEqual(normalize_url("https://genzone.altervista.org/prova?utm_source=facebook"),"https://genzone.altervista.org/prova/")
        self.assertIsNone(normalize_url("https://example.org/prova/"))
