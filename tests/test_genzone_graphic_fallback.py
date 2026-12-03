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
        with patch("genzone_publish_pilot.commons_file") as fetch:
            self.assertEqual(choose_media(doc),(GRAPHIC,[],[]))
            fetch.assert_not_called()
        doc["approval_evidence"]["editorial_review"]["all_facts_supported"]=False
        with self.assertRaises(ValueError):validate_pilot(doc)
    def test_old_approved_photo_dossier_falls_back_without_inventing_license(self):
        doc=json.loads((ROOT/"editorial/pilot/samurai-jay-isobel-amici-26.json").read_text())
        with patch("genzone_publish_pilot.commons_file",side_effect=RuntimeError("remote photo missing")):
            self.assertEqual(choose_media(doc),(GRAPHIC,[],[]))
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
        client.generate.return_value=({"eligible":False,"issues":["Facts unsupported"]},"text-model")
        self.assertIsNone(promote(client,draft,{"id":"abcdef12345678"},{"primary_candidates":[source]},set()))
if __name__=="__main__":unittest.main()
