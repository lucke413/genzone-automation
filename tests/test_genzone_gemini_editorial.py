import sys
import unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_gemini_editorial import social_url,host,article_valid,duplicate,Page,overlap,make_draft
class EditorialTests(unittest.TestCase):
    def test_exact_media_only(self):
        self.assertEqual(social_url("https://www.instagram.com/reel/Ab_23/?utm=x")["url"],"https://www.instagram.com/reel/Ab_23/")
        self.assertEqual(social_url("https://www.tiktok.com/@a/video/123456")["provider"],"tiktok")
        self.assertIsNone(social_url("https://www.instagram.com/profile/"))
        self.assertIsNone(social_url("https://evil.example/reel/Ab_23/"))
        self.assertIsNone(social_url("https://www.instagram.com.evil.example/reel/Ab_23/"))
        self.assertIsNone(social_url("https://x@www.instagram.com/reel/Ab_23/"))
        self.assertIsNone(social_url("https://www.instagram.com:123/reel/Ab_23/"))
    def test_extract_evidence_link(self):
        p=Page();p.feed('<article><p>'+'a '*50+'</p><blockquote data-instgrm-permalink="https://www.instagram.com/p/Ab1/"></blockquote></article>')
        self.assertTrue(p.paras[0][0]);self.assertIn("https://www.instagram.com/p/Ab1/",p.links)
    def test_draft_cannot_self_approve(self):
        self.assertFalse(article_valid({"status":"draft","publication_authorized":True}))
        self.assertFalse(article_valid({"status":"skip"}))
    def test_primary_ids_not_model_urls(self):
        lead={"id":"x","source_title":"Nuova uscita musicale","source_name":"test","category":"Musica"}
        evidence={"secondary":{"url":"https://source.example/story","title":"test","text":"fonte di prova"},"primary_candidates":[{"url":"https://official.example/announcement","title":"annuncio","text":"testo primario"}],"social_candidates":[]}
        doc={"status":"draft","title":"Un titolo originale di prova","excerpt":"Un sommario editoriale originale e completo.","sections":[{"type":"paragraph","text":"parola "*70} for _ in range(4)],"photo_query":"test","primary_evidence_used":["P1"]}
        from unittest.mock import Mock
        client=Mock()
        client.generate.side_effect=[({**doc,"primary_evidence_used":["https://invented.example"]},"model"),(doc,"model"),({"pass":True,"issues":[]},"model")]
        with patch("genzone_gemini_editorial.search_photos",return_value=[]):
            result,reason=make_draft(client,lead,evidence,set())
        self.assertEqual(reason,"ok")
        self.assertEqual(result["sources"][1]["url"],"https://official.example/announcement")
        self.assertFalse(result["publication_authorized"])
        self.assertEqual(client.generate.call_count,3)
    def test_duplicate_title(self):
        self.assertTrue(duplicate("Nuova canzone di artista: arriva venerdì",["Nuova canzone di artista arriva venerdi"]))
    def test_verbatim_overlap_block(self):
        phrase="uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici"
        self.assertTrue(overlap({"sections":[{"text":phrase}]},{"secondary":{"text":phrase},"primary_candidates":[]}))
if __name__=="__main__":unittest.main()
