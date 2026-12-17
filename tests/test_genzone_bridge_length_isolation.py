import pathlib, unittest
from genzone_publish_pilot import is_bridge_candidate_rejected, is_length_rejected, length_variant

class LengthIsolation(unittest.TestCase):
    def test_length_is_candidate(self):
        e=RuntimeError("HTTP 400 code=gzbr_length Length mismatch")
        self.assertTrue(is_length_rejected(e)); self.assertTrue(is_bridge_candidate_rejected(e))
    def test_other_gzbr400_candidate_duplicate409(self):
        self.assertTrue(is_bridge_candidate_rejected(RuntimeError("HTTP 400 gzbr_sections")))
        self.assertTrue(is_bridge_candidate_rejected(RuntimeError("HTTP 409 gzbr_duplicate")))
    def test_ambiguous_still_stops(self):
        for t in ("HTTP 500 gzbr_length","HTTP 400 gzbr_schedule_time","timeout gzbr_length"):
            self.assertFalse(is_bridge_candidate_rejected(RuntimeError(t)),t)
    def test_variant_adds_excerpt_lead_and_paragraphs(self):
        art={"excerpt":"Sommario reale dell articolo con parole vere qui",
             "sections":[{"type":"h2","text":"Titolo sezione"},
                         {"type":"paragraph","text":"Prima parte del testo. Seconda parte del testo qui."},
                         {"type":"h2","text":"Altra sezione"}]}
        v=length_variant(art)
        paras=[x for x in v["sections"] if x["type"]=="paragraph"]
        self.assertGreaterEqual(len(paras),2)
        self.assertIn("Sommario reale",paras[0]["text"])
        words=sum(len(x["text"].split()) for x in v["sections"])
        self.assertGreater(words,sum(len(x["text"].split()) for x in art["sections"]))
    def test_schedulers_skip_exit26(self):
        root=pathlib.Path(__file__).resolve().parents[1]
        for name in ("genzone_native_scheduler.py","genzone_daily_scheduler.py"):
            src=(root/"scripts"/name).read_text()
            self.assertIn("26",src); self.assertIn("BRIDGE_CANDIDATE_SKIP",src)
if __name__=="__main__":unittest.main()
