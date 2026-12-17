import json,sys,unittest,hashlib
from pathlib import Path
from datetime import datetime
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_media_policy import *
from genzone_graphic_cover import render,upload_payload
from genzone_publish_pilot import validate_pilot,choose_media,jpeg_dimensions
from genzone_facebook_publish import original_graphic_credit,photo_caption
from genzone_news_policy import verified_news,ROME
from genzone_auto_approval import promote
ROOT=Path(__file__).resolve().parents[1]
def fixture():
    doc=json.loads((ROOT/"editorial/pilot/samurai-jay-isobel-amici-26.json").read_text())
    doc.update(slug="genzone-fallback-test",title="Una notizia originale verificata per GENZONE",category_slug="people-gossip",photo_specs=[],media_mode=GRAPHIC,approval_method=NEWS_GRAPHIC)
    doc["sources"]=[{"name":"Fonte ufficiale","url":"https://www.wittytv.it/amici/nuova-puntata/"}]
    doc["approval_evidence"]={"primary_url":doc["sources"][0]["url"],"text_review":{"pass":True,"issues":[]},"editorial_review":{**{k:True for k in CORE},"current_news_angle":True,"issues":[]},"primary_published_at":datetime.now(ROME).isoformat(),"current_news_angle":True}
    return doc
class GraphicTests(unittest.TestCase):
    def test_independent_editorial_gate(self):
        doc=fixture()
        self.assertTrue(validate_pilot(doc))
        self.assertTrue(verified_news(doc,datetime.now(ROME)))
        with patch("genzone_publish_pilot.commons_file") as fetch,patch("genzone_real_photo.resolve_many",return_value=[]):
            mode,photos,blobs,ills=choose_media(doc,force_graphic=True)
            self.assertEqual((mode,photos,blobs),(GRAPHIC,[],[]))
            self.assertEqual(len(ills),2)  # 2-3 inside, illustration fallback
            fetch.assert_not_called()
        doc["approval_evidence"]["editorial_review"]["all_facts_supported"]=False
        with self.assertRaises(ValueError):validate_pilot(doc)
    def test_old_approved_photo_dossier_falls_back_without_inventing_license(self):
        doc=json.loads((ROOT/"editorial/pilot/samurai-jay-isobel-amici-26.json").read_text())
        from genzone_publish_pilot import RealCoverUnavailable
        with patch("genzone_publish_pilot.commons_file",side_effect=RuntimeError("remote photo missing")),patch("genzone_real_photo.resolve_many",return_value=[]):
            with self.assertRaises(RealCoverUnavailable):choose_media(doc)
            mode,photos,blobs,ills=choose_media(doc,force_graphic=True)
            self.assertEqual((mode,photos,blobs),(GRAPHIC,[],[]));self.assertEqual(len(ills),2)
        self.assertEqual(len(doc["photo_specs"]),2)
    def test_renderer_dimensions_and_unique_bytes(self):
        try:import PIL
        except ImportError:self.skipTest("Pillow installed in publisher")
        doc=fixture();raw=render(doc)
        self.assertEqual(jpeg_dimensions(raw),(1200,675))
        self.assertEqual(raw,render(doc))
        self.assertNotEqual(raw,render({**doc,"slug":"genzone-another-article"}))
        payload=upload_payload(doc)
        self.assertEqual(payload["sha256"],hashlib.sha256(raw).hexdigest())
        self.assertNotIn("license",payload)
    def test_social_credit_bound_to_article(self):
        doc=fixture();slug=doc["slug"]
        media={"source_url":"https://genzone.altervista.org/wp-content/uploads/2026/12/gz-cover-"+slug+"-abcdef123456.jpg","alt_text":"Grafica editoriale originale GENZONE - "+doc["title"]}
        content='<span class="gzbr-original-cover-credit">Grafica editoriale originale GENZONE (non fotografia dell’evento)</span>'
        credit=original_graphic_credit(content,media,slug)
        self.assertIsNotNone(credit)
        self.assertNotIn("licenza",photo_caption("Notizia",credit))
        self.assertIsNone(original_graphic_credit(content,media,"another-slug"))
        self.assertIsNone(original_graphic_credit("<p>Grafica</p>",media,slug))
    def test_promote_no_photo_with_independent_review(self):
        doc=fixture()
        source={"url":doc["sources"][0]["url"],"title":"Fonte ufficiale","text":"Fonte verificata","published_at":datetime.now(ROME).isoformat()}
        draft={"category":"People & Gossip","title":doc["title"],"excerpt":doc["excerpt"],"sections":[{"type":"paragraph","text":("Una notizia originale verificata per GENZONE. "*55)} for _ in range(4)],"sources":[{"role":"primary_candidate","url":source["url"]}],"photo_candidates":[],"model_review":{"pass":True,"issues":[]}}
        client=Mock();client.count=0;client.max_requests=3;client.vision_available=False
        client.generate.return_value=(doc["approval_evidence"]["editorial_review"],"text-model")
        with patch("genzone_focus_keyword.prepare_focus_keyword",return_value="notizia originale"):
            result=promote(client,draft,{"id":"abcdef12345678"},{"primary_candidates":[source]},set())
        self.assertIsNotNone(result)
        self.assertEqual(result["media_mode"],GRAPHIC)
        self.assertEqual(result["photo_specs"],[])
        self.assertEqual(client.generate.call_count,1)
        self.assertNotIn("extra_parts",client.generate.call_args.kwargs)
        # A fresh/changed dossier needs its own review. The previous checkpoint
        # deliberately avoids another model call for an unchanged verified story.
        client.generate.return_value=({"eligible":False,"issues":["Facts unsupported"]},"text-model")
        draft["excerpt"]="A different summary requiring an independent review."
        self.assertIsNone(promote(client,draft,{"id":"abcdef12345678"},{"primary_candidates":[source]},set()))
    def test_completed_text_survives_terminal_visual_quota_without_new_call(self):
        from genzone_news_review import checkpoint,checked_checkpoint
        from genzone_gemini import GeminiError
        doc=fixture()
        source={"url":doc["sources"][0]["url"],"title":"Fonte ufficiale","text":"Fonte verificata","published_at":datetime.now(ROME).isoformat()}
        title="Spotify presenta una nuova funzione per i fan"
        draft={"category":"People & Gossip","title":title,"excerpt":doc["excerpt"],"sections":[{"type":"paragraph","text":("Una notizia originale verificata per GENZONE. "*55)} for _ in range(4)],"sources":[{"role":"primary_candidate","url":source["url"]}],"photo_candidates":[{"commons_title":"File:Spotify app "+str(i)+".jpg","credit":"Autore "+str(i),"license":"CC BY 4.0","license_url":"https://creativecommons.org/licenses/by/4.0/","description":"Spotify"} for i in range(2)],"model_review":{"pass":True,"issues":[]}}
        review=doc["approval_evidence"]["editorial_review"]
        draft["independent_news_review"]=checkpoint(draft,source,review,"verified-text")
        self.assertIsNotNone(checked_checkpoint(draft,source))
        self.assertIsNone(checked_checkpoint(draft,{**source,"text":"Changed source"}))
        client=Mock();client.count=2;client.max_requests=3;client.vision_available=True
        client.generate.side_effect=GeminiError(429,"quota")
        with patch("genzone_auto_approval.commons_file",side_effect=[{"image_url":"https://upload.wikimedia.org/1.jpg","source_page":"https://commons.wikimedia.org/wiki/File:Spotify_app_0.jpg"},{"image_url":"https://upload.wikimedia.org/2.jpg","source_page":"https://commons.wikimedia.org/wiki/File:Spotify_app_1.jpg"}]),patch("genzone_auto_approval.download_photo",return_value=b"jpeg"),patch("genzone_auto_approval.ensure_unused"),patch("genzone_focus_keyword.prepare_focus_keyword",return_value="nuova funzione"):
            result=promote(client,draft,{"id":"abcdef12345678","source_title":title},{"primary_candidates":[source]},set())
        self.assertIsNotNone(result)
        self.assertEqual(result["media_mode"],GRAPHIC)
        self.assertEqual(result["approval_evidence"]["editorial_review"],review)
        self.assertEqual(result["approval_evidence"]["review_model"],"verified-text")
        self.assertEqual(client.generate.call_count,1)
        self.assertIn("extra_parts",client.generate.call_args.kwargs)
    def test_checkpoint_cannot_reuse_changed_article(self):
        from genzone_news_review import checkpoint,checked_checkpoint
        doc=fixture()
        source={"url":doc["sources"][0]["url"],"title":"Fonte","text":"Testo","published_at":datetime.now(ROME).isoformat()}
        review=doc["approval_evidence"]["editorial_review"]
        doc["independent_news_review"]=checkpoint(doc,source,review,"text")
        self.assertIsNotNone(checked_checkpoint(doc,source))
        self.assertIsNone(checked_checkpoint({**doc,"title":"Titolo modificato non verificato"},source))
        # Fix13: current-angle judgement never discards; truth flags do.
        self.assertIsNotNone(checkpoint(doc,source,{**review,"current_news_angle":False},"text"))
        self.assertIsNone(checkpoint(doc,source,{**review,"all_facts_supported":False},"text"))
if __name__=="__main__":unittest.main()
