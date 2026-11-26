import sys,unittest
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_social_preview import build_preview

class PreviewTests(unittest.TestCase):
    def test_public_today_only_and_deduplication(self):
        now=datetime(2026,11,26,14,tzinfo=ZoneInfo("Europe/Rome"))
        p={"id":7,"status":"publish","link":"https://genzone.altervista.org/prova-social/","date_gmt":"2026-11-26T10:00:00","title":{"rendered":"Novità &amp; musica"},"excerpt":{"rendered":"<p>Un articolo.</p>"}}
        rows=build_preview([p,p,dict(p,id=8,status="future"),dict(p,id=9,date_gmt="2026-11-25T10:00:00"),dict(p,id=10,link="https://example.org/prova/"),dict(p,id=11,date_gmt="2026-11-26T20:00:00")],now.date(),now)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["title"],"Novità & musica")
        self.assertEqual(rows[0]["facebook"]["key"],"facebook:7")
        self.assertIn(p["link"],rows[0]["telegram"]["text"])
        self.assertEqual(rows[0]["mode"],"preview_only")
if __name__=="__main__":unittest.main()
