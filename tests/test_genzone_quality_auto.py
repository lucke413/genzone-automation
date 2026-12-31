import sys, unittest
from datetime import datetime, timezone
sys.path.insert(0,"scripts")
from genzone_quality_auto import *

class T(unittest.TestCase):
 def test_duplicate_shai(self):
  old={"id":1149,"title":"Nike Shai Gilgeous Alexander lanciano Shai 002","date":"2026-12-31T10:15:00+01:00","status":"publish"}
  new={"id":1160,"title":"Nike lancia Shai 002 scarpa Shai Gilgeous Alexander","date":"2026-12-31T11:45:00+01:00"}
  self.assertEqual(duplicate_decision(new,[old])["action"],"hold_draft")
 def test_not_duplicate_old(self):
  old={"id":1,"title":"Nike Shai 002","date":"2026-12-20T10:00:00+01:00","status":"publish"}
  new={"id":2,"title":"Nike Shai 002","date":"2026-12-31T10:00:00+01:00"}
  self.assertEqual(duplicate_decision(new,[old])["action"],"publish")
 def test_cover_generic_hold(self):
  a={"subject":"Stefano Accorsi","cover":{"filename":"genzone-grafica.jpg","width":1280,"height":720},"internals":[]}
  self.assertFalse(media_decision(a)["shareable"])
 def test_cover_identity_ok(self):
  a={"subject":"Stefano Accorsi","cover":{"filename":"Stefano Accorsi.jpg","width":1280,"height":720},"internals":[{"filename":"Stefano Accorsi set.jpg","width":1200,"height":900}]}
  self.assertTrue(media_decision(a)["shareable"])
 def test_social_missed(self):
  self.assertEqual(social_decision(datetime(2026,12,31,8,30),0,False)["action"],"dispatch_instagram_recovery")
 def test_social_pending_no_duplicate(self):
  self.assertEqual(social_decision(datetime(2026,12,31,13,30),1,True)["action"],"reconcile_pending")
 def test_amazon_match(self):
  p={"creator":"Zucchero","name":"Baila","category":"CD"}
  self.assertEqual(amazon_preventive(p,["Baila Zucchero CD"])["action"],"box_inline")
 def test_amazon_mismatch_no_box(self):
  p={"creator":"Zucchero","name":"Baila","category":"CD"}
  self.assertEqual(amazon_preventive(p,["Stai ascoltando playlist"])["action"],"no_box_no_inline")
if __name__=="__main__": unittest.main()
