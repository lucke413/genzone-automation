import sys,unittest,json,tempfile
from pathlib import Path
from datetime import date
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_photo_relevance import subject_queries,metadata_relevant
from genzone_topic_mix import ordered_news,mix_allows,inventory_counts,reader_relevant
from genzone_gemini_editorial import collect_story_photos,Page
from genzone_auto_approval import allowed_primary
class MediaAndMixTests(unittest.TestCase):
    def test_spotify_wrong_wrapped_search(self):
        title="Spotify Wrapped 2026: nuove classifiche"
        self.assertEqual(subject_queries(title,title,["Wrapped","Spotify Wrapped 2026"])[0],"Spotify")
        for file in ("File:Eight windows wrapped in plastic.jpg","File:KAR WRAPPED CLOCK TOWER 02.jpg"):
            self.assertFalse(metadata_relevant({"commons_title":file},title))
        self.assertTrue(metadata_relevant({"commons_title":"File:Spotify app playing music.jpg"},title))
        bad={"commons_title":"File:Eight windows wrapped in plastic.jpg"}
        good={"commons_title":"File:Spotify app playing music.jpg"}
        good2={"commons_title":"File:Spotify at festival.jpg"}
        # Fix7 archive pass legitimately searches more queries until 4
        # candidates; exhausting the scripted rows must yield no photo,
        # not StopIteration. Relevance gates still filter every row.
        rows=iter([[bad],[good],[good2],[bad]])
        with patch("genzone_gemini_editorial.search_photos",side_effect=lambda *a,**k:next(rows,[])) as search:
            found=collect_story_photos({"title":title,"photo_query":"Wrapped","photo_queries":["Spotify Wrapped 2026"]},{"source_title":title},set(),[bad])
        self.assertEqual(found,[good,good2])
        self.assertEqual(search.call_args_list[0].args[0],"Spotify")
    def test_no_trade_articles(self):
        # Fix13: audience taste is ordering only, never a discard gate.
        from genzone_topic_mix import reader_rank
        self.assertTrue(reader_relevant("Spotify Wrapped: nuove metriche per artisti, autori e inserzionisti"))
        self.assertEqual(reader_rank("Spotify Wrapped: nuove metriche per artisti, autori e inserzionisti"),1)
        self.assertEqual(reader_rank("Spotify Wrapped: le canzoni più ascoltate dai fan"),0)
    def test_core_before_optional_and_hard_cap(self):
        day=date(2026,12,3)
        rows=[{"c":"musica","rank":0},{"c":"moda","rank":9},{"c":"people-gossip","rank":5},{"c":"reality-talent","rank":6},{"c":"game-tech","rank":1}]
        result=ordered_news(rows,day,lambda x:x["c"],lambda x:x["rank"])
        self.assertEqual([x["c"] for x in result[:3]],["people-gossip","reality-talent","moda"])
        # Fix13: category mix orders, never holds an approved article.
        self.assertTrue(mix_allows("game-tech",{"musica":1},day))
        self.assertTrue(mix_allows("game-tech",{"game-tech":1},day))
        self.assertTrue(mix_allows("people-gossip",{"people-gossip":4},day))
        self.assertTrue(mix_allows("people-gossip",{"people-gossip":6},day))
        self.assertTrue(mix_allows("reality-talent",{"musica":1,"reality-talent":2},day))
    def test_real_inventory_includes_missing_manifest_public_post(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/"a.json").write_text(json.dumps({"category_slug":"moda"}))
            rows=[{"slug":"fashion","status":"future"},{"slug":"spotify","status":"publish"}]
            queue=[{"slug":"fashion","manifest":"a.json"}]
            counts=inventory_counts(rows,queue,root,lambda missing:{"spotify":"musica"})
            self.assertEqual(dict(counts),{"moda":1,"musica":1})
            self.assertTrue(mix_allows("game-tech",counts,date(2026,12,3)))
            with self.assertRaises(ValueError):inventory_counts(rows,queue,root)
    def test_official_broadcaster_scope_and_structured_date(self):
        good="https://mediasetinfinity.mediaset.it/news/mediasetinfinity/grandefratellovip/ok-il-prezzo-e-giusto-ilary-blasi-annuncio-megan-ria-grande-fratello-vip_SE000000000024_t4vS2WgkOznWhIiSZUofbTV"
        self.assertTrue(allowed_primary("Reality & Talent",good))
        self.assertFalse(allowed_primary("Moda",good))
        self.assertFalse(allowed_primary("Reality & Talent","https://mediasetinfinity.mediaset.it/news/mediasetinfinity/politica/un-articolo_SE123_abc"))
        page=Page();page.feed('<script type="application/ld+json">{"@graph":[{"@type":"NewsArticle","datePublished":"2026-12-02T18:00:00+01:00"}]}</script>')
        self.assertEqual(page.published_at,"2026-12-02T18:00:00+01:00")
if __name__=="__main__":unittest.main()
