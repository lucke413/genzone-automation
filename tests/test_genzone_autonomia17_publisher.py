import json,sys,unittest
from datetime import date,datetime
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from genzone_edition_policy import accepted_slots,schedulable_slots,unaccepted_desired_slots,edition_slots
from genzone_native_scheduler import plan_future_slots,single_fallback_allowed,ROME
from genzone_publish_pilot import is_schedule_time_rejected
from genzone_reserve_bank import audit_reserve_queue

def at(h,m):return datetime(2026,12,17,h,m,tzinfo=ROME)

class SlotNegotiationTests(unittest.TestCase):
    def test_no_advertised_slots_means_installed_15(self):
        self.assertEqual(len(accepted_slots(None)),15)
        self.assertEqual(accepted_slots("garbage"),accepted_slots(None))
        self.assertEqual(accepted_slots(["25:99"]),accepted_slots(None))
        self.assertEqual(schedulable_slots(date(2026,12,17))[-1],"21:30")
        self.assertIn("17:50",unaccepted_desired_slots(date(2026,12,17)))
    def test_advertised_26_unlocks_evening(self):
        adv=list(edition_slots(date(2026,12,17)))
        self.assertEqual(schedulable_slots(date(2026,12,17),adv),edition_slots(date(2026,12,17)))
        self.assertEqual(accepted_slots(",".join(adv)),tuple(adv))
    def test_evening_plan_uses_only_accepted(self):
        # 18:40 start, 3 already today (2 published + 21:30 future taken):
        # accepted future = 19:30,20:30 (+catch-up immediate), never 18:50 etc.
        planned=schedulable_slots(date(2026,12,17))
        times=[at(9,30),at(10,15),at(21,30)]
        slots=plan_future_slots("2026-12-17",planned,{"21:30"},times,at(18,40),15,3,2)
        self.assertEqual([s.strftime("%H:%M") if s else None for s in slots],[None,"19:30","20:30"])
    def test_morning_plan_full_day(self):
        planned=schedulable_slots(date(2026,12,17))
        slots=plan_future_slots("2026-12-17",planned,set(),[],at(8,0),15,0,0)
        self.assertEqual(len(slots),15)
        self.assertEqual(slots[0].strftime("%H:%M"),"09:30")
        self.assertEqual(slots[-1].strftime("%H:%M"),"21:30")
    def test_single_fallback_gates(self):
        self.assertFalse(single_fallback_allowed(at(12,0),0,5))            # no daytime burst
        self.assertTrue(single_fallback_allowed(at(12,0),0,5,slot_rejected=True))
        self.assertFalse(single_fallback_allowed(at(19,0),2,5))            # accepted slots first
        self.assertTrue(single_fallback_allowed(at(19,0),0,5))             # evening rescue
        self.assertTrue(single_fallback_allowed(at(22,30),0,1))
        self.assertFalse(single_fallback_allowed(at(22,31),0,1))           # hard stop
        self.assertFalse(single_fallback_allowed(at(19,0),0,0))            # cap reached
    def test_schedule_time_rejection_variants(self):
        self.assertTrue(is_schedule_time_rejected(RuntimeError("GENZONE Bridge HTTP 400, WordPress code=gzbr_schedule_time")))
        self.assertTrue(is_schedule_time_rejected(RuntimeError("GENZONE Bridge HTTP 400, WordPress code=genzone_bridge_schedule_time")))
        self.assertFalse(is_schedule_time_rejected(RuntimeError("GENZONE Bridge HTTP 409, WordPress code=gzbr_schedule_elapsed")))
        self.assertFalse(is_schedule_time_rejected(RuntimeError("GENZONE Bridge HTTP 400, WordPress code=gzbr_seo_keyword")))
    def test_native_loop_retries_same_article_and_falls_back(self):
        src=(ROOT/"scripts/genzone_native_scheduler.py").read_text()
        self.assertIn("SLOT REJECTED BY BRIDGE (learned, same article retried)",src)
        self.assertIn("SINGLE FALLBACK: no accepted slot left",src)
        self.assertIn("GENZONE_BRIDGE_SLOTS",src)
        self.assertNotIn("continuing with next approved item",src)

class ReserveAuditTests(unittest.TestCase):
    def entry(self,manifest,**kw):
        d={"manifest":manifest,"priority":1,"valid_from":"2026-12-01","valid_until":"2027-02-28","type":"evergreen"}
        d.update(kw);return d
    def test_missing_and_malformed_removed_with_reasons(self):
        obj={"articles":[self.entry("editorial/pilot/non-esiste.json"),
                         self.entry("editorial/pilot/x.json",valid_until="2026-12-10"),
                         {"manifest":"editorial/pilot/y.json"}]}
        kept,removed=audit_reserve_queue(obj,root=ROOT,day=date(2026,12,17))
        self.assertEqual(kept,[])
        self.assertEqual([r[1] for r in removed],
                         ["missing_manifest","outside_validity","malformed_entry"])
    def test_already_used_and_duplicate_removed_valid_kept(self):
        import tempfile,os
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"editorial/pilot").mkdir(parents=True)
            for slug in ("usata","valida"):
                (root/f"editorial/pilot/{slug}.json").write_text(json.dumps({"slug":slug}))
            obj={"articles":[self.entry("editorial/pilot/usata.json"),
                             self.entry("editorial/pilot/valida.json"),
                             self.entry("editorial/pilot/valida.json")]}
            with patch("genzone_publish_pilot.validate_pilot",return_value=True):
                kept,removed=audit_reserve_queue(obj,root=root,day=date(2026,12,17),used_slugs={"usata"})
            self.assertEqual([k["manifest"] for k in kept],["editorial/pilot/valida.json"])
            self.assertEqual([r[1] for r in removed],["already_used","duplicate_slug"])
    def test_shipped_reserve_queue_is_clean(self):
        obj=json.loads((ROOT/"editorial/approved/reserve.json").read_text())
        kept,removed=audit_reserve_queue(obj,root=ROOT,day=date(2026,12,17))
        self.assertEqual(removed,[])
        self.assertEqual(kept,obj["articles"])
if __name__=="__main__":unittest.main()
