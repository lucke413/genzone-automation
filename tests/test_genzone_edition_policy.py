import sys,unittest
from datetime import date,datetime
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_edition_policy import daily_target,edition_slots,daily_request_cap
from genzone_daily_scheduler import due_slot,elapsed_slots,ROME
from genzone_topic_mix import edition_topics
class EditionPolicyTests(unittest.TestCase):
    def test_cutover_preserves_december_first(self):
        old=date(2026,12,1);new=date(2026,12,2)
        self.assertEqual(daily_target(old),15)
        self.assertEqual(daily_target(new),10)
        self.assertEqual(daily_request_cap(old),88)
        self.assertEqual(daily_request_cap(new),60)
        self.assertEqual(edition_slots(new)[0],"09:30")
        self.assertEqual(edition_slots(new)[-1],"21:30")
        self.assertEqual(elapsed_slots(datetime(2026,12,1,21,55,tzinfo=ROME)),15)
        self.assertEqual(elapsed_slots(datetime(2026,12,2,21,55,tzinfo=ROME)),10)
        for slot in edition_slots(new):
            h,m=map(int,slot.split(":"))
            self.assertEqual(due_slot(datetime(2026,12,2,h,m,tzinfo=ROME)),slot)
    def test_priorities(self):
        counts=Counter(edition_topics(date(2026,12,2)))
        self.assertEqual(sum(counts.values()),10)
        self.assertEqual(counts["people-gossip"],4)
        self.assertEqual(counts["reality-talent"],3)
        self.assertEqual(counts["moda"],2)
