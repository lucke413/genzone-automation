import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
from daily_issue import load, check, approval, plan_issue, markdown

class EditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules=load(ROOT/"config/content_policy.json")
        cls.editions=load(ROOT/"config/editions.json")
        cls.drafts=[load(p) for p in (ROOT/"content/drafts").glob("*.json")]

    def test_six_original_drafts_are_valid(self):
        self.assertGreaterEqual(len(self.drafts),6)
        for article in self.drafts:
            self.assertEqual(check(article,self.rules),[],article["id"])
            self.assertGreater(len(article["body"]),1500)

    def test_none_is_auto_approved(self):
        self.assertTrue(all(not approval(a,self.rules)[0] for a in self.drafts))

    def test_approved_requires_editorial_review(self):
        a=copy.deepcopy(next(x for x in self.drafts if x["photo"]["status"]=="none"))
        a["publication"]["status"]="approved"
        self.assertFalse(approval(a,self.rules)[0])
        for key in ("facts_checked","originality_checked","rights_checked","title_checked","editor_approved"):
            a["review"][key]=True
        self.assertTrue(approval(a,self.rules)[0])

    def test_media_rights_block_publication(self):
        a=copy.deepcopy(self.drafts[0])
        a["publication"]["status"]="approved"
        a["review"]={k:True for k in ("facts_checked","originality_checked","rights_checked","title_checked","editor_approved")}
        if a["photo"]["status"]=="review_needed":
            self.assertFalse(approval(a,self.rules)[0])
            a["photo"]["status"]="cleared"
            a["photo"]["credit"]=""
            self.assertFalse(approval(a,self.rules)[0])

    def test_daily_plan_contains_backup_without_publishing(self):
        plan=plan_issue(self.drafts,[],self.editions,self.rules,"2026-11-22")
        self.assertFalse(plan["ready_to_publish"])
        self.assertFalse(plan["wordpress_sync"])
        self.assertEqual(plan["published"],0)
        self.assertEqual(len(plan["slots"]),4)
        self.assertTrue(any(x["backups"] for x in plan["slots"]))
        self.assertIn("NON PUBBLICATA",markdown(plan))

    def test_unverified_gossip_not_promoted(self):
        leads=[{"source_title":"Dicono che due creator si frequentino",
                "category":"People & Gossip","source_url":"https://example.com/rumour"}]
        plan=plan_issue(self.drafts,leads,self.editions,self.rules,"2026-11-22")
        self.assertEqual(plan["research_leads"][0]["status"],"research_only")
        self.assertTrue(plan["slots"][0]["needs_editor"])

if __name__=="__main__":
    unittest.main()
