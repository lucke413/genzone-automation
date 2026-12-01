import sys,unittest
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import genzone_telegram_publish as tg
from genzone_social_preview import ROME
class TelegramTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,11,27,12,tzinfo=ROME)
        self.state={"activated_at":(self.now-timedelta(hours=2)).isoformat(),"entries":{}}
    def row(self,n,age):
        return {"id":str(n),"date":(self.now-timedelta(hours=age)).isoformat(),"url":f"https://genzone.altervista.org/article-{n}/"}
    def test_only_new_unshared(self):
        rows=[self.row(1,3),self.row(2,1),self.row(3,-1),self.row(2,1)]
        self.assertEqual(tg.candidates(rows,self.state,self.now),[rows[1]])
        self.state["entries"]["2"]={"url":rows[1]["url"],"status":"sent"}
        self.assertEqual(tg.candidates(rows,self.state,self.now),[])
    def test_pending_blocks_retries(self):
        self.state["entries"]["2"]={"url":self.row(2,1)["url"],"status":"pending"}
        self.assertEqual(tg.candidates([self.row(2,1),self.row(3,1)],self.state,self.now),[self.row(3,1)])
    def test_recovery_batch_bounded_and_reserved_entries_excluded(self):
        rows=[self.row(i,1) for i in range(1,21)]
        self.state["entries"]["1"]={"url":rows[0]["url"],"status":"uncertain"}
        result=tg.candidates(rows,self.state,self.now,99)
        self.assertEqual(len(result),15)
        self.assertEqual(result[0]["id"],"2")
    def test_disabled_no_network(self):
        with patch.object(tg,"api",side_effect=AssertionError):
            tg.run("","","disabled","")
    def test_check_does_not_send(self):
        with patch.object(tg,"api",side_effect=[{"is_bot":True,"id":2},{"type":"channel","id":-100123456},{"status":"administrator","can_post_messages":True}]) as api:
            tg.run("unused","@GenZoneTest","check","")
            self.assertEqual([x.args[1] for x in api.call_args_list],["getMe","getChat","getChatMember"])
    def test_group_rejected(self):
        with patch.object(tg,"api",side_effect=[{"is_bot":True,"id":2},{"type":"group","id":-100123456}]):
            with self.assertRaises(tg.TelegramError):tg.verify_channel("unused","@GenZoneTest")
    def test_permissions_required(self):
        with patch.object(tg,"api",side_effect=[{"is_bot":True,"id":2},{"type":"channel","id":-100123456},{"status":"administrator","can_post_messages":False}]):
            with self.assertRaises(tg.TelegramError):tg.verify_channel("unused","@GenZoneTest")

    def test_wrong_channel_username_rejected(self):
        with patch.dict(tg.os.environ,{"TELEGRAM_EXPECTED_USERNAME":"genzoneitalia"}), patch.object(tg,"api",side_effect=[{"is_bot":True,"id":2},{"type":"channel","id":-100123456,"username":"otherchannel"}]):
            with self.assertRaises(tg.TelegramError):tg.verify_channel("unused","@GenZoneTest")
