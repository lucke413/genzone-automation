"""GENZONE Altervista draft transport safety tests; no real site requests."""
import importlib.util
import unittest
from pathlib import Path

SCRIPT=Path(__file__).resolve().parents[1]/"scripts"/"altervista_draft.py"
spec=importlib.util.spec_from_file_location("altervista_draft",SCRIPT)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def sample():
    image={"media_id":123,"rights_verified":True,
           "exact_subject_verified":True,"credit":"Autrice verificata",
           "source_page":"https://commons.wikimedia.org/wiki/File:example.jpg",
           "license":"CC BY 4.0","alt":"Un cantante sul palco"}
    return {"site":"https://genzone.altervista.org","slug":"notizia-test-verificata",
      "title":"Un fatto verificato sul mondo musicale: aggiornamento",
      "excerpt":"Una notizia editoriale verificata, con fonti originali e immagini autorizzate.",
      "review":{key:True for key in (
        "facts_checked","primary_sources_verified","original_text_approved",
        "media_rights_approved","title_checked","editor_approved")},
      "sources":[{"url":"https://example.org/news","name":"Fonte primaria"}],
      "sections":[{"type":"h2","text":"Che cosa è accaduto"}]+
           [{"type":"paragraph","text":" ".join(["Fatto concreto verificabile e pertinente."]*17)}
            for _ in range(4)],
      "cover":dict(image),"inside_photo":dict(image,media_id=124)}


class AltervistaDraftTests(unittest.TestCase):
    def test_valid_dossier(self):
        self.assertEqual(mod.validate_document(sample())["slug"],"notizia-test-verificata")

    def test_no_licensed_photo_no_draft(self):
        doc=sample()
        doc["cover"]["rights_verified"]=False
        with self.assertRaises(ValueError):mod.validate_document(doc)

    def test_no_unverified_subject(self):
        doc=sample()
        doc["inside_photo"]["exact_subject_verified"]=False
        with self.assertRaises(ValueError):mod.validate_document(doc)

    def test_no_editor_approval(self):
        doc=sample()
        doc["review"]["editor_approved"]=False
        with self.assertRaises(ValueError):mod.validate_document(doc)

    def test_requires_original_length(self):
        doc=sample()
        doc["sections"][1]["text"]="Poco testo."
        doc["sections"][2]["text"]="Poco testo."
        with self.assertRaises(ValueError):mod.validate_document(doc)

    def test_no_social_only_drafts_without_playable_renderer(self):
        doc=sample()
        del doc["inside_photo"]
        doc["social"]={"url":"https://www.youtube.com/watch?v=example",
            "official_account_verified":True,"story_match_verified":True,
            "tested_playable_on_altervista":True,"inline_embed_tested":True}
        with self.assertRaisesRegex(ValueError,"Social-only multimedia drafts"):
            mod.validate_document(doc)

    def test_injected_html_escaped(self):
        blocks=mod.render_blocks([
            {"type":"h2","text":"<script>alert(1)</script>"},
            {"type":"paragraph","text":"<&Danger!>"},
            {"type":"paragraph","text":"Paragraph"},
        ],{"media_id":21})
        self.assertNotIn("<script>",blocks)
        self.assertIn("&lt;script&gt;",blocks)
        self.assertIn('data-gz-licensed="1"',blocks)

    def test_existing_post_blocks_write(self):
        wp=object.__new__(mod.WordPressClient)
        called=[]
        def request(route,body=None):
            called.append((route,body))
            return [{"id":202}] if body is None else {"id":203,"status":"draft"}
        wp.request=request
        with self.assertRaisesRegex(ValueError,"already exists"):
            wp.create_draft(sample(),"<p>Ready</p>")
        self.assertEqual(len(called),1)
        self.assertIsNone(called[0][1])

    def test_draft_status_hardcoded(self):
        wp=object.__new__(mod.WordPressClient)
        called=[]
        def request(route,body=None):
            called.append((route,body))
            return [] if body is None else {"id":222,"status":"draft","slug":"notizia-test-verificata"}
        wp.request=request
        item=wp.create_draft(sample(),"<p>Ready</p>")
        self.assertEqual(item["status"],"draft")
        self.assertEqual(called[1][1]["status"],"draft")

    def test_url_host_and_path_guard(self):
        self.assertFalse(mod.valid_url("http://genzone.altervista.org/foo"))
        self.assertFalse(mod.valid_url("https://example.com:8080/photo"))
        self.assertFalse(mod.valid_url("https://person@host.example.com/x"))
        self.assertTrue(mod.valid_url("https://commons.wikimedia.org/wiki/File:photo"))
        self.assertFalse(mod.SLUG.fullmatch("../bad"))

if __name__ == "__main__":unittest.main()
