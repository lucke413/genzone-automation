"""GENZONE single-article public pilot: offline regression checks."""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
f=ROOT/"scripts/genzone_publish_pilot.py"
spec=importlib.util.spec_from_file_location("genzone_publish_pilot",f)
# The pilot imports genzone_bridge from scripts; add only known local path.
import sys
sys.path.insert(0,str(f.parent))
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class PilotChecks(unittest.TestCase):
    def sample(self):
        doc=json.loads((ROOT/"editorial/pilot/samurai-jay-isobel-amici-26.json").read_text(encoding="utf8"))
        # The historical dossier predates per-photo visual approval. The
        # approved fixture adds a complete exact visual review in memory;
        # the repository dossier itself is not rewritten with a claimed
        # approval it never received.
        doc["approval_evidence"]={"visual_review":{
            "eligible":True,"all_facts_supported":True,"original":True,
            "title_supported":True,"no_person_identification":True,
            "illustrations_not_event_claims":True,"both_images_relevant":True,
            "images_distinct":True,"issues":[],
            "alt":["Fotografia di repertorio dei protagonisti in studio televisivo",
                   "Seconda fotografia distinta dei protagonisti durante la trasmissione"]}}
        return doc
    def test_legacy_photo_dossier_without_visual_approval_rejected(self):
        doc=json.loads((ROOT/"editorial/pilot/samurai-jay-isobel-amici-26.json").read_text(encoding="utf8"))
        with self.assertRaisesRegex(ValueError,"independent visual approval"):
            m.validate_pilot(doc)
    def test_approved_original_copy_and_photos(self):
        doc=self.sample()
        self.assertTrue(m.validate_pilot(doc))
        self.assertEqual(len(doc["photo_specs"]),2)
        self.assertEqual(doc["category_slug"],"people-gossip")
    def test_all_three_primary_sources_are_https(self):
        doc=self.sample()
        self.assertGreaterEqual(len(doc["sources"]),3)
        for source in doc["sources"]:
            self.assertTrue(source["url"].startswith("https://"))
    def test_reject_generic_event_photos(self):
        from genzone_image_audit import ensure_editorial_relevance
        p=ROOT/"editorial/pilot/edition-2026-11-26/amici-26-senza-cri-incontro-allievi-25-novembre.json"
        with self.assertRaises(ValueError):ensure_editorial_relevance(json.loads(p.read_text()))
        self.assertTrue(ensure_editorial_relevance(self.sample()))
    def test_poll_text_encoding_and_question(self):
        self.assertTrue(m.validate_poll_text({"question":"Quale attività preferisci di più?", "options":["Musica","Cinema"]}))
        for q in ("Che cosa preferisci di piu00f9?", "Che cosa preferisci di pi\\u00f9?", "Quale attività preferisci", "Quale attivit� preferisci?"):
            with self.assertRaises(ValueError):m.validate_poll_text({"question":q,"options":["Musica","Cinema"]})
        with self.assertRaises(ValueError):m.validate_poll_text({"question":"Quale attività preferisci?", "options":["Musica","musica"]})
    def test_wrong_site_rejected(self):
        doc=self.sample()
        doc["site"]="https://example.com"
        with self.assertRaises(ValueError):m.validate_pilot(doc)
    def test_unverified_text_rejected(self):
        doc=self.sample()
        doc["review"]["editor_approved"]=False
        with self.assertRaises(ValueError):m.validate_pilot(doc)
    def test_photo_wrong_count_rejected(self):
        doc=self.sample()
        doc["photo_specs"]=doc["photo_specs"][:1]
        with self.assertRaises(ValueError):m.validate_pilot(doc)
    def test_php_publish_endpoint_requires_approved_two_photo_dossier(self):
        path=ROOT/"wordpress/genzone-secure-bridge/genzone-publication.php"
        s=path.read_text(encoding="utf8")
        for token in (
            "gzbr_commons_upload(", "gzbr_publish_approved(",
            "gzbr_create_draft($request)","get_post_status($id)!=='publish'",
            "get_post_meta($id,'_gzbr_commons_source'",
            "publication_authorized","gzbr_attribution(",
            "'post_status'=>'publish'",
            "register_rest_route('genzone-bridge/v1','/publish-approved'",
            "register_rest_route('genzone-bridge/v1','/upload-commons-photo'",
        ):
            self.assertIn(token,s)
        self.assertIn('esc_html((string)$text)',s)
    def test_bridge_php_main_limits_large_uploads(self):
        php=(ROOT/"wordpress/genzone-secure-bridge/genzone-secure-bridge.php").read_text(encoding="utf8")
        self.assertIn("5000000 : 150000",php)
        self.assertIn("require_once plugin_dir_path(__FILE__) . 'genzone-publication.php'",php)
    def test_not_scheduled_to_publish(self):
        yml=(ROOT/".github/workflows/genzone-publish-pilot.yml").read_text(encoding="utf8")
        self.assertIn("  workflow_dispatch:",yml)
        self.assertNotIn("  schedule:",yml)
        self.assertIn("PUBBLICA-UN-ARTICOLO",yml)

if __name__=="__main__": unittest.main()
