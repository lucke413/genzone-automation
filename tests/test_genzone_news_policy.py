import json,sys,tempfile,unittest
from datetime import datetime,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_news_policy import ROME,fresh_source,verified_news,news_queue,reserve_count,reserve_available,reserve_slot_allowed
from genzone_gemini_editorial import primary_snapshot

class NewsPolicyTests(unittest.TestCase):
    def setUp(self):self.now=datetime(2026,12,3,17,30,tzinfo=ROME)
    def test_date_gate(self):
        self.assertTrue(fresh_source((self.now-timedelta(hours=47)).isoformat(),self.now))
        for value in (None,"yesterday",(self.now-timedelta(hours=169)).isoformat(),(self.now+timedelta(minutes=1)).isoformat()):
            self.assertFalse(fresh_source(value,self.now))
    def test_source_time_not_overwritten(self):
        p={"url":"https://example.com/a","title":"A","text":"B","published_at":"2020-01-01"}
        lead={"source_url":p["url"],"published_at":self.now.isoformat()}
        self.assertEqual(primary_snapshot(p,lead)["published_at"],"2020-01-01")
        self.assertEqual(primary_snapshot({**p,"published_at":None},lead)["published_at"],self.now.isoformat())
        self.assertIsNone(primary_snapshot({**p,"published_at":None},{**lead,"source_url":"https://example.com/b"})["published_at"])
    def test_news_not_just_freshly_dated(self):
        d={"approval_method":"automated_first_party_text_and_visual_review","approval_evidence":{"primary_published_at":self.now.isoformat(),"current_news_angle":True,"visual_review":{"current_news_angle":True}}}
        self.assertTrue(verified_news(d,self.now))
        d["approval_evidence"]["visual_review"]["current_news_angle"]=False
        # Fix13: fresh source date is the gate; angle judgement alone
        # does not discard a fresh truthful article.
        self.assertTrue(verified_news(d,self.now))
        d["approval_evidence"]["primary_published_at"]=(self.now-timedelta(hours=169)).isoformat()  # Allarga 17/12: 168h gate
        self.assertFalse(verified_news(d,self.now))
    def test_reserve_limit_and_late_slots(self):
        self.assertTrue(reserve_available(self.now.replace(hour=8),0))  # Allarga 17/12: reserves from 06:00
        self.assertTrue(reserve_available(self.now,1))
        # Regime 22/12/2026: maximum_evergreen_per_day=2 (ordinary news
        # target 6 of 8/day), so 2 already used closes the reserve.
        self.assertFalse(reserve_available(self.now,2))
        self.assertFalse(reserve_available(self.now,4))
        self.assertFalse(reserve_available(self.now,15))
        self.assertTrue(reserve_slot_allowed(self.now.replace(hour=8),self.now))  # Allarga 17/12
        self.assertTrue(reserve_slot_allowed(self.now,self.now))
        self.assertTrue(reserve_slot_allowed(self.now.replace(hour=18),self.now))
        self.assertEqual(reserve_count([{"slug":"news","status":"publish"},{"slug":"reserve","status":"future"},{"slug":"unknown","status":"publish"},{"slug":"extra","kind":"breaking","status":"publish"}],{"news"},{"reserve"}),2)
    def test_daily_queue_does_not_promote_reserve_or_stale(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            good={"review":{"current_news_angle":True},"news_published_at":self.now.isoformat()}
            for slug,doc in (("current",good),("reserve",good),("old",{**good,"news_published_at":"2020-01-01"}),("undated",{})):
                (root/(slug+".json")).write_text(json.dumps(doc))
            entries=[{"slug":x,"manifest":x+".json"} for x in ("current","reserve","old","undated")]
            self.assertEqual(news_queue(entries,[{"slug":"reserve"}],self.now,root),entries[:1])


class MorningEmergencyReserveTests(unittest.TestCase):
    def test_empty_edition_one_reserve_after_first_slot(self):
        from genzone_news_policy import morning_emergency_reserve
        at=datetime(2026,12,5,9,50,tzinfo=ROME)
        self.assertTrue(morning_emergency_reserve(at,0,0,True))
        self.assertFalse(morning_emergency_reserve(at.replace(minute=40),0,0,True))
        self.assertFalse(morning_emergency_reserve(at,1,0,True))
        self.assertFalse(morning_emergency_reserve(at,0,1,True))
        self.assertFalse(morning_emergency_reserve(at,0,0,False))

if __name__=="__main__":unittest.main()
