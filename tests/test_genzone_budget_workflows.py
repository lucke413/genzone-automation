import re,sys,unittest
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from genzone_editorial_clock import budget_for,ROME,DAILY_CAP
from genzone_gemini import Client,GeminiError
from unittest.mock import patch
from newsroom import deduplicate
class BudgetWorkflowTests(unittest.TestCase):
    def workflow(self,name):
        return (ROOT/".github/workflows"/(name+".yml")).read_text()
    def test_social_polling_consolidated(self):
        for name in ("genzone-facebook-publish","genzone-telegram-publish"):
            source=self.workflow(name)
            self.assertNotRegex(source,r"(?m)^  schedule:")
            self.assertIn("group: genzone-social-delivery",source)
        batch=self.workflow("genzone-social-batch")
        self.assertIn("group: genzone-social-delivery",batch)
        self.assertIn("social-facebook-state",batch)
        self.assertIn("social-telegram-state",batch)
        self.assertIn("vars.TELEGRAM_ENABLED == 'true'",batch)
        # Regime 22/12/2026: social cron cut to 2/day (13:53, 20:53 Rome)
        # in a single schedule entry to save free Actions minutes.
        self.assertEqual(len(re.findall(r"(?m)^\s+timezone: Europe/Rome$",batch)),1)
        self.assertIn("cron: '53 13,20 * * *'",batch)
    def test_three_sessions_no_extra_budget(self):
        prior=[]
        for hour in (6,12,18):
            session,cap=budget_for(datetime(2026,11,28,hour,17,tzinfo=ROME),prior)
            prior.append({"session":session,"budget":cap})
        self.assertEqual(sum(r["budget"] for r in prior),DAILY_CAP)
        self.assertEqual(budget_for(datetime(2026,11,28,21,tzinfo=ROME),prior),(None,0))
    def test_primary_leads_win_duplicate_selection(self):
        one={"score":9,"id":"secondary","source_title":"Titolo identico","url_key":"s"}
        two={"score":1,"id":"primary","source_title":"Titolo identico","url_key":"p","primary_source_candidate":True}
        self.assertEqual(deduplicate([one,two],set(),prefer_primary=True)[0]["id"],"primary")
        self.assertEqual(deduplicate([one,two],set())[0]["id"],"secondary")
    def test_no_retry_on_provider_outage_in_economy_mode(self):
        c=Client("fake",models=["gemini-3.5-flash-lite"],min_interval=0,rounds=1,retry_transient=False)
        with patch("genzone_gemini.api",side_effect=GeminiError(503,"unavailable")) as api:
            with self.assertRaises(GeminiError):c.generate("test")
            self.assertEqual(api.call_count,1)
