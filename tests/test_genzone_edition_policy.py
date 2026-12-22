import sys,unittest
from datetime import date,datetime
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_edition_policy import (daily_target,edition_slots,daily_request_cap,bridge_slots,
    schedulable_slots,unaccepted_desired_slots,validate_schedule_rome,UnsafeScheduleSlot)
from genzone_daily_scheduler import due_slot,elapsed_slots,ROME
from genzone_topic_mix import edition_topics
class EditionPolicyTests(unittest.TestCase):
    def test_cutover_preserves_december_first(self):
        old=date(2026,12,1);new=date(2026,12,2)
        self.assertEqual(daily_target(old),15)
        self.assertEqual(daily_target(new),8)  # Luca 22/12: 8/day within model + Actions free limits
        self.assertEqual(daily_request_cap(old),88)
        self.assertEqual(daily_request_cap(new),60)
        self.assertEqual(edition_slots(new)[0],"09:30")
        self.assertEqual(edition_slots(new)[-1],"22:30")  # desired evening catch-up slots
        self.assertEqual(elapsed_slots(datetime(2026,12,1,21,55,tzinfo=ROME)),15)
        self.assertEqual(elapsed_slots(datetime(2026,12,2,21,55,tzinfo=ROME)),8)  # pacing capped at 8/day target
        # Pacing follows ACCEPTED slots only (installed bridge, legacy 15).
        for slot in schedulable_slots(new):
            h,m=map(int,slot.split(":"))
            self.assertEqual(due_slot(datetime(2026,12,2,h,m,tzinfo=ROME)),slot)
    def test_desired_vs_installed_bridge_allowlist(self):
        # Autonomia 17/12: repo PHP advertises the desired 26 once installed;
        # until ping announces them, only the installed 15 may be sent.
        import re
        php=(Path(__file__).resolve().parents[1]/"wordpress/genzone-secure-bridge/genzone-scheduling.php").read_text()
        block=re.search(r"function gzbr_rome_slots\(\)\s*\{\s*return array\(([^)]+)\)",php)
        self.assertIsNotNone(block)
        self.assertEqual(tuple(re.findall(r"\d\d:\d\d",block.group(1))),edition_slots(date(2026,12,17)))
        self.assertEqual(len(bridge_slots()),15)
        self.assertEqual(schedulable_slots(date(2026,12,17)),bridge_slots())
        self.assertEqual(unaccepted_desired_slots(date(2026,12,17)),
            ("17:50","18:10","18:50","19:10","19:50","20:10","20:50","21:10","21:50","22:10","22:30"))
        for day in (date(2026,12,17),date(2027,7,1)):
            now=datetime.combine(day,datetime.min.time(),ROME).replace(hour=7)
            for slot in schedulable_slots(day):
                self.assertEqual(validate_schedule_rome(f"{day}T{slot}:00",now).date(),day)
            for slot in unaccepted_desired_slots(day):
                with self.assertRaises(UnsafeScheduleSlot):
                    validate_schedule_rome(f"{day}T{slot}:00",now)
            # Once the updated bridge advertises the 26, they become usable.
            advertised=list(edition_slots(day))
            self.assertEqual(schedulable_slots(day,advertised),edition_slots(day))
            self.assertEqual(validate_schedule_rome(f"{day}T17:50:00",now,advertised).date(),day)
            with self.assertRaises(UnsafeScheduleSlot):
                validate_schedule_rome(f"{day}T10:30:00",now)
            with self.assertRaises(UnsafeScheduleSlot):
                validate_schedule_rome(f"{day}T09:30:00",now.replace(hour=9,minute=29))
    def test_priorities(self):
        counts=Counter(edition_topics(date(2026,12,2)))
        self.assertEqual(sum(counts.values()),10)
        self.assertEqual(counts["people-gossip"],4)
        self.assertEqual(counts["reality-talent"],3)
        self.assertEqual(counts["moda"],2)
if __name__=="__main__":unittest.main()
