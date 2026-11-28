import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import genzone_multi_ai as m
from genzone_gemini import Client,GeminiError

ENV={"GENZONE_MULTI_AI_FREE_CONFIRMED":"true","GENZONE_GROQ_ENABLED":"true","GROQ_API_KEY":"fake","CLOUDFLARE_API_TOKEN":"fake","CLOUDFLARE_ACCOUNT_ID":"a"*32,"TAVILY_API_KEY":"fake"}
OK={"choices":[{"finish_reason":"stop","message":{"content":"{\"status\":\"draft\"}"}}]}

class RouterTests(unittest.TestCase):
    def client(self,budget=8):
        return m.MultiClient("dummy",models=["gemini-3.1-flash-lite"],max_requests=budget,min_interval=0)
    def test_disabled_default(self):
        with patch.dict("os.environ",{**ENV,"GENZONE_MULTI_AI_FREE_CONFIRMED":""},clear=True):
            self.assertEqual(self.client().external,[])
            with patch.object(m,"post_json") as post:
                self.assertEqual(m.TavilyDiscovery().search("title",{"example.com"}),[])
                post.assert_not_called()
    def test_groq_quarantined_default(self):
        with patch.dict("os.environ",{**ENV,"GENZONE_GROQ_ENABLED":""},clear=True),patch.object(m,"post_json",return_value=OK) as post:
            c=self.client()
            self.assertEqual([x[0] for x in c.external],["cloudflare"])
            self.assertEqual(c.generate_draft("{}")[1],"cloudflare:"+m.CF_MODEL)
            self.assertEqual(post.call_count,1)
    def test_groq_drafts_only(self):
        with patch.dict("os.environ",ENV,clear=True),patch.object(m,"post_json",return_value=OK) as post,patch.object(Client,"generate",return_value=({"pass":True},"gemini")) as review:
            c=self.client()
            self.assertEqual(c.generate_draft("{}",system="JSON")[1],"groq:"+m.GROQ_MODEL)
            self.assertEqual(c.count,1)
            self.assertEqual(c.generate("review",extra_parts=[{"inlineData":{}}])[1],"gemini")
            review.assert_called_once()
            self.assertEqual(post.call_count,1)
    def test_rate_limit_fallback_counts_and_disables(self):
        with patch.dict("os.environ",ENV,clear=True),patch.object(m,"post_json",side_effect=[GeminiError(429,"limited"),OK,OK]) as post:
            c=self.client()
            self.assertEqual(c.generate_draft("{}")[1],"cloudflare:"+m.CF_MODEL)
            self.assertEqual(c.generate_draft("{}")[1],"cloudflare:"+m.CF_MODEL)
            self.assertEqual(c.count,3)
            self.assertEqual(post.call_count,3)
    def test_preserve_review_budget(self):
        with patch.dict("os.environ",ENV,clear=True),patch.object(m,"post_json") as post:
            with self.assertRaises(GeminiError):self.client(2).generate_draft("{}")
            post.assert_not_called()
    def test_tavily_metadata_only_bounded(self):
        with patch.dict("os.environ",ENV,clear=True),patch.object(m,"post_json",return_value={"results":[{"url":"https://example.com/a","title":"Official announcement","published_date":"2026-11-28","content":"untrusted"}]}) as post:
            t=m.TavilyDiscovery()
            for _ in range(m.TAVILY_CAP):
                self.assertEqual(t.search("title",{"example.com"})[0],{"url":"https://example.com/a","title":"Official announcement","published_date":"2026-11-28"})
            self.assertEqual(t.search("title",{"example.com"}),[])
            self.assertEqual(post.call_count,m.TAVILY_CAP)
            self.assertEqual(post.call_args.args[2]["search_depth"],"basic")
            self.assertFalse(post.call_args.args[2]["auto_parameters"])
    def test_tavily_stops_on_quota(self):
        with patch.dict("os.environ",ENV,clear=True),patch.object(m,"post_json",side_effect=GeminiError(429,"limited")) as post:
            t=m.TavilyDiscovery()
            self.assertEqual(t.search("title",{"example.com"}),[])
            self.assertEqual(t.search("title",{"example.com"}),[])
            post.assert_called_once()

if __name__=="__main__":unittest.main()
