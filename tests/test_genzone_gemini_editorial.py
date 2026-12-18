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
        # Redazione 18/12: invalid model URL id is repaired locally to the
        # unambiguous retrieved P1; no second draft request is burned.
        client.generate.side_effect=[({**doc,"primary_evidence_used":["https://invented.example"]},"model"),({"pass":True,"all_facts_supported":True,"title_supported":True,"non_sensitive":True,"not_misleading":True,"issues":[]},"model")]
        with patch("genzone_gemini_editorial.search_photos",return_value=[]):
            result,reason=make_draft(client,lead,evidence,set())
        self.assertEqual(reason,"ok")
        self.assertEqual(result["sources"][1]["url"],"https://official.example/announcement")
        self.assertFalse(result["publication_authorized"])
        self.assertEqual(client.generate.call_count,2)  # draft (repaired) + review
    def test_duplicate_title(self):
        self.assertTrue(duplicate("Nuova canzone di artista: arriva venerdì",["Nuova canzone di artista arriva venerdi"]))
    def test_verbatim_overlap_block(self):
        # Fix13: short quotes/names pass; substantial copying blocks.
        phrase="uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici"
        self.assertFalse(overlap({"sections":[{"text":phrase}]},{"secondary":{"text":phrase},"primary_candidates":[]}))
        long=" ".join(f"parola{i}" for i in range(40))
        self.assertTrue(overlap({"sections":[{"text":long}]},{"secondary":{"text":long},"primary_candidates":[]}))
    def test_release_missing_photos_preserves_reviewed_draft(self):
        from unittest.mock import Mock
        lead={"id":"x","source_title":"Nuovo dispositivo di prova","source_name":"test","category":"Game & Tech"}
        evidence={"secondary":{"url":"https://source.example/story","title":"test","text":"fonte di prova"},"primary_candidates":[{"url":"https://official.example/announcement","title":"annuncio","text":"testo primario"}],"social_candidates":[]}
        doc={"status":"draft","title":"Un titolo originale di prova","excerpt":"Un sommario editoriale originale e completo.","sections":[{"type":"paragraph","text":"parola "*70} for _ in range(4)],"photo_query":"test","photo_queries":["device test","device model"],"primary_evidence_used":["P1"]}
        client=Mock()
        client.generate.side_effect=[(doc,"model"),({"pass":True,"all_facts_supported":True,"title_supported":True,"non_sensitive":True,"not_misleading":True,"issues":[]},"model")]
        with patch("genzone_gemini_editorial.search_photos",return_value=[]) as search:
            result,reason=make_draft(client,lead,evidence,set(),release_only=True)
        self.assertIsNotNone(result)
        self.assertEqual(reason,"ok")
        self.assertEqual(result["photo_candidates"],[])
        self.assertEqual(result["model_review"],{"pass":True,"issues":[]})
        self.assertFalse(result["publication_authorized"])
        self.assertEqual(client.generate.call_count,2)
        self.assertLessEqual(search.call_count,4)
    def test_commons_original_url_fallback_keeps_license_gate(self):
        from genzone_gemini_editorial import search_photos
        info={"mime":"image/jpeg","width":900,"height":700,"url":"https://upload.wikimedia.org/example.jpg","extmetadata":{"LicenseShortName":{"value":"CC BY 4.0"},"LicenseUrl":{"value":"https://creativecommons.org/licenses/by/4.0/"},"Artist":{"value":"Example author"}}}
        pages={"1":{"title":"File:Example.jpg","imageinfo":[info]},"2":{"title":"File:Bad.jpg","imageinfo":[{**info,"extmetadata":{"LicenseShortName":{"value":"Unknown"},"Artist":{"value":"Example author"}}}]}}
        with patch("genzone_gemini_editorial.fetch_json",return_value={"query":{"pages":pages}}):
            found=search_photos("example object",set())
            self.assertEqual(len(found),1)
            self.assertEqual(found[0]["commons_title"],"File:Example.jpg")
            self.assertFalse(found[0]["subject_match_verified"])
    def test_release_explicit_skip_uses_one_call(self):
        from unittest.mock import Mock
        lead={"id":"x","source_title":"Nuovo dispositivo di prova","source_name":"test","category":"Game & Tech"}
        source={"url":"https://official.example/announcement","title":"annuncio","text":"testo primario"}
        evidence={"secondary":source,"primary_candidates":[source],"social_candidates":[]}
        client=Mock()
        client.generate.return_value=({"status":"skip","reason":"insufficient evidence"},"model")
        result,reason=make_draft(client,lead,evidence,set(),release_only=True)
        self.assertIsNone(result)
        self.assertEqual(reason,"insufficient_evidence")
        self.assertEqual(client.generate.call_count,1)
        import json
        prompt=json.loads(client.generate.call_args.args[0])
        self.assertEqual(set(prompt["sources"]),{"primary_candidates"})
        self.assertEqual(prompt["sources"]["primary_candidates"][0]["id"],"P1")
    def test_release_without_primary_never_calls_model(self):
        from unittest.mock import Mock
        lead={"id":"x","source_title":"Notizia di prova","source_name":"test","category":"Game & Tech"}
        evidence={"secondary":{"url":"https://source.example/story","title":"test","text":"testo"},"primary_candidates":[],"social_candidates":[]}
        client=Mock()
        self.assertEqual(make_draft(client,lead,evidence,set(),release_only=True),(None,"no_eligible_source"))
        client.generate.assert_not_called()
    def test_blocked_secondary_recovers_only_public_matching_official_rss(self):
        from genzone_gemini_editorial import evidence_with_primary_recovery
        from datetime import datetime,timezone
        now=datetime.now(timezone.utc).isoformat()
        lead={"id":"secondary","source_url":"https://example.com/blocked","source_title":"Infinity Nikki versione 3 nuove città","category":"Game & Tech","published_at":now}
        official={"id":"official","source_url":"https://blog.it.playstation.com/2026/11/28/infinity-nikki-versione-3/","source_title":"Infinity Nikki versione 3 esplora nuove città","category":"Game & Tech","published_at":now}
        page={"url":official["source_url"],"title":official["source_title"],"text":"testo ufficiale verificato","links":[]}
        with patch("genzone_gemini_editorial.evidence_for",side_effect=ValueError("public access not verified")),patch("genzone_gemini_editorial.read_page",return_value=page) as read:
            e=evidence_with_primary_recovery(lead,[official],primary_only=True)
            self.assertEqual(e["primary_candidates"][0]["url"],official["source_url"])
            self.assertEqual(e["secondary"]["url"],official["source_url"])
            read.assert_called_once_with(official["source_url"],{"blog.it.playstation.com"})
    def test_recovery_does_not_reuse_archived_or_unrelated_sources(self):
        from genzone_gemini_editorial import evidence_with_primary_recovery
        from datetime import datetime,timezone
        now=datetime.now(timezone.utc).isoformat()
        lead={"source_url":"https://example.com/blocked","source_title":"Infinity Nikki versione 3 nuove città","category":"Game & Tech","published_at":now}
        url="https://blog.it.playstation.com/2026/11/28/infinity-nikki-versione-3/"
        official={**lead,"source_url":url}
        unrelated={**official,"source_url":"https://blog.it.playstation.com/2026/11/28/altro-gioco/","source_title":"Annuncio nuovo gioco sportivo"}
        with patch("genzone_gemini_editorial.evidence_for",side_effect=ValueError("public access not verified")),patch("genzone_gemini_editorial.read_page") as read:
            with self.assertRaisesRegex(ValueError,"public access not verified"):
                evidence_with_primary_recovery(lead,[official,unrelated],primary_only=True,excluded_urls={url})
            read.assert_not_called()
    def test_private_research_keeps_existing_access_gate(self):
        from genzone_gemini_editorial import evidence_with_primary_recovery
        with patch("genzone_gemini_editorial.evidence_for",side_effect=ValueError("public access not verified")),patch("genzone_gemini_editorial.read_page") as read:
            with self.assertRaisesRegex(ValueError,"public access not verified"):
                evidence_with_primary_recovery({},[],primary_only=False)
            read.assert_not_called()
    def test_primary_category_fallback_requires_official_path(self):
        from genzone_gemini_editorial import category
        lead={"source_title":"A new game arrives","category":"Lifestyle","source_default_category":"Game & Tech","primary_source_candidate":True,"source_url":"https://news.xbox.com/en-us/2026/11/27/new-game-release/"}
        self.assertEqual(category(lead),"Game & Tech")
        self.assertEqual(category({**lead,"source_url":"https://example.com/new-game-release/"}),"Lifestyle")
        self.assertEqual(category({**lead,"category":"People & Gossip"}),"People & Gossip")
    def test_current_news_cutoff_and_breaking_window(self):
        from genzone_gemini_editorial import candidate_age_ok,primary_rank
        from datetime import datetime,timezone,timedelta
        now=datetime.now(timezone.utc)
        lead={"id":"official","source_title":"New game announcement","category":"Game & Tech","source_url":"https://news.xbox.com/en-us/2026/11/25/new-game/","primary_source_candidate":True,"published_at":(now-timedelta(hours=60)).isoformat()}
        self.assertTrue(candidate_age_ok(lead,now,"daily",True))
        self.assertTrue(candidate_age_ok({**lead,"published_at":(now-timedelta(hours=73)).isoformat()},now,"daily",True))  # Allarga 17/12: 168h
        self.assertFalse(candidate_age_ok({**lead,"published_at":(now-timedelta(hours=169)).isoformat()},now,"daily",True))
        self.assertTrue(candidate_age_ok({**lead,"published_at":(now-timedelta(hours=47)).isoformat()},now,"daily",True))
        self.assertFalse(candidate_age_ok(lead,now,"breaking",True))
        self.assertTrue(candidate_age_ok({**lead,"source_url":"https://example.com/new-game"},now,"daily",True))
        self.assertTrue(candidate_age_ok(lead,now,"daily",False))
        fresh={**lead,"id":"fresh","published_at":(now-timedelta(hours=2)).isoformat()}
        self.assertLess(primary_rank(fresh,now),primary_rank(lead,now))
if __name__=="__main__":unittest.main()
