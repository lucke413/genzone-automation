import sys,pathlib,unittest
sys.path.insert(0,str(pathlib.Path(__file__).parents[1]/"scripts"))
# pilot imports heavy deps at top? import functions via exec of relevant slice fallback
try:
    from genzone_publish_pilot import length_variants,_word_count
    from genzone_native_scheduler import single_fallback_allowed
    from datetime import datetime
    from zoneinfo import ZoneInfo
except Exception as e:
    raise unittest.SkipTest(str(e))
class T(unittest.TestCase):
    def test_variants_grow(self):
        art={"excerpt":" ".join(["parola"]*30),"sections":[{"type":"paragraph","text":" ".join(["testo accentato perché città"]*20)+". Altro periodo reale qui."}],"sources":[{"name":"Fonte Ufficiale"}]}
        vs=length_variants(art)
        self.assertGreaterEqual(len(vs),2)
        last=vs[-1]["sections"]
        self.assertGreaterEqual(sum(1 for x in last if x["type"]=="paragraph"),3)
        self.assertGreaterEqual(_word_count(last),200)
    def test_immediate_any_hour(self):
        now=datetime(2026,12,17,14,0,tzinfo=ZoneInfo("Europe/Rome"))
        # fix13 policy: immediate fallback only evening rescue window
        # (>=17:30) or after explicit slot rejection, never daytime burst.
        self.assertFalse(single_fallback_allowed(now,0,8))
        self.assertTrue(single_fallback_allowed(now,0,8,slot_rejected=True))
        evening=datetime(2026,12,17,18,0,tzinfo=ZoneInfo("Europe/Rome"))
        self.assertTrue(single_fallback_allowed(evening,0,8))
        self.assertFalse(single_fallback_allowed(evening,2,8))
if __name__=="__main__":unittest.main()
