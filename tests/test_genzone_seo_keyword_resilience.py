import json,os,sys,unittest
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,"scripts"))
from genzone_focus_keyword import valid_keyword,prepare_focus_keyword,keyword_candidates,article_text
class SeoKeyword(unittest.TestCase):
 def test_title_only_rejected(self):
  self.assertFalse(valid_keyword("Sanremo 77 i 25","Sanremo 77, i 25 Big sono ufficiali","I Big di Sanremo sono ufficiali"))
  self.assertFalse(valid_keyword("MasterChef Italia 16","MasterChef Italia 16, domani","MasterChef Italia torna domani"))
 def test_both_accepted(self):
  self.assertTrue(valid_keyword("MasterChef Italia","MasterChef Italia 16","MasterChef Italia torna"))
 def test_supplied_invalid_replaced(self):
  d={"title":"Sanremo 77, i 25 Big: Achille Lauro","focus_keyword":"Sanremo 77 i 25","sections":[{"text":"Achille Lauro è tra i Big di Sanremo."}]}
  self.assertEqual(prepare_focus_keyword(d),"Achille Lauro")
 def test_variants_all_title_and_body(self):
  title="Djokovic riparte da Adelaide prima degli Australian Open";body="Djokovic sarà ad Adelaide. Gli Australian Open seguono."
  for kw in keyword_candidates(title,body):self.assertTrue(valid_keyword(kw,title,body),kw)
 def test_dossiers(self):
  import glob
  files=glob.glob(os.path.join(ROOT,"editorial/pilot/edition-2026-12-16/*.json"))
  # Dossiers live in the repo edition, not in every local assembly:
  # validate every present dossier; count is edition data, not code.
  if not files:self.skipTest("edition dossiers not in this checkout")
  for f in files:
   d=json.load(open(f));kw=d.get("focus_keyword") or prepare_focus_keyword(d);self.assertTrue(valid_keyword(kw,d["title"],article_text(d)),f)
 def test_publisher_retry_and_skip(self):
  s=open(os.path.join(ROOT,"scripts/genzone_publish_pilot.py")).read()
  self.assertIn("gzbr_seo_keyword",s);self.assertIn("variants+[None]",s);self.assertIn("sys.exit(25)",s)
  for n in ("genzone_native_scheduler.py","genzone_daily_scheduler.py"):
   src=open(os.path.join(ROOT,"scripts",n)).read(); self.assertTrue("(24,25,26)" in src or "(21,24,25,26)" in src)  # 26 = bridge duplicate skip
if __name__=="__main__":unittest.main()
