"""GENZONE media-first newsroom, copyright and quality regression tests."""
import unittest
import sys
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from v17_media_recon import MediaHTML, media_kind, inspect
from v17_media_gate import is_ready, choose
from newsroom import compile_queue
from v16_select_news import shortlist
from datetime import datetime,timezone

def approved_media():
    photo={"license_verified":True,"exact_subject_verified":True,
            "local_wp_media_id":123,"credit":"Author · CC BY","source_url":"https://commons.wikimedia.org/wiki/File:Artist.jpg"}
    video={"official_account_verified":True,"relevant_to_story":True,
           "embed_tested_on_localwp":True,"playable_inline":True,
           "url":"https://www.youtube.com/watch?v=abcdefghijk"}
    review={k:True for k in ("primary_sources_verified","original_text_approved",
        "media_rights_approved","facts_checked","editor_approved")}
    return {"cover":photo,"social":video,"review":review}

class MediaFirstV17Test(unittest.TestCase):
    def test_collect_more_candidates_without_changing_default(self):
        at=datetime(2026,11,22,12,0,tzinfo=timezone.utc)
        sources=[]
        categories=("People & Gossip","Cinema & TV","Musica","Trend & Viral","Moda","Game & Tech")
        topics=("fidanzati reality gossip","televisione fiction regista","album cantante musica",
                "tiktok influencer trend","moda stilista sfilata","videogioco console gaming")
        for ci,category in enumerate(categories):
            source={"name":category,"site_host":"example.com","default_category":category}
            entries=[{"title":f"{topics[ci]} notizia {hashlib.sha256(f'{ci}-{i}'.encode()).hexdigest()[:42]}",
                      "url":f"https://example.com/{ci}/{i}",
                      "date":"Sun, 22 Nov 2026 10:00:00 GMT"} for i in range(30)]
            sources.append((source,entries))
        default,_,_=compile_queue(sources,at=at)
        extended,_,_=compile_queue(sources,at=at,pool_limit=180,per_category_limit=30)
        self.assertEqual(len(default),24)
        self.assertGreater(len(extended),60)
        self.assertGreater(len(shortlist(extended)),18)
    def test_source_metadata_not_assumed_licensed(self):
        h=MediaHTML("https://example.com/post")
        h.feed('<meta property="og:image" content="https://example.com/photo.jpg">'
               '<a href="https://www.instagram.com/reel/ABC123/">Reel</a>')
        self.assertEqual(len(h.images),1)
        self.assertEqual(len(h.social),1)
        row={"id":"1","source_url":"https://example.com/post"}
        # Zero network allowed here; no candidates are approved automatically.
        result=inspect([row],{"example.com"},max_fetch=0)[0]["media_discovery"]
        self.assertFalse(result["release_ready"])
        self.assertFalse(result["image_rights_verified"])
    def test_official_post_url_shape_and_no_arbitrary_iframe(self):
        self.assertTrue(media_kind("https://www.instagram.com/reel/ABC123/"))
        self.assertTrue(media_kind("https://www.tiktok.com/@creator/video/1234567"))
        self.assertTrue(media_kind("https://www.youtube.com/watch?v=abcdefghijk"))
        self.assertFalse(media_kind("https://evil.example.com/reel/ABC123/"))
        self.assertFalse(media_kind("http://www.instagram.com/reel/ABC123/"))
        self.assertFalse(media_kind("https://www.youtube.com/watch?v=bad"))
    def test_no_media_no_publication(self):
        lead={"id":"foo","source_title":"Celebrity social report"}
        self.assertFalse(is_ready(lead,{}))
        selected,blocked=choose([lead],{})
        self.assertEqual(selected,[])
        self.assertEqual(len(blocked),1)
    def test_photo_and_real_inline_video_require_review(self):
        lead={"id":"foo"}
        dossier=approved_media()
        self.assertTrue(is_ready(lead,dossier))
        dossier["social"]["embed_tested_on_localwp"]=False
        self.assertFalse(is_ready(lead,dossier))
    def test_original_style_installed(self):
        css=(ROOT/"wordpress/mu-plugins/genzone-v17-magazine-style.php").read_text(encoding="utf-8")
        self.assertIn("text-decoration-color:var(--gzpop-fuchsia)",css)
        self.assertIn("var(--gzpop-lime)",css)
        self.assertIn("gz17-pop-magazine-css",css)
if __name__=="__main__":unittest.main()
