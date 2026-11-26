import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_video_discovery import youtube_id,discover
from unittest.mock import patch
class VideoTests(unittest.TestCase):
    def test_exact_id(self):
        self.assertEqual(youtube_id("https://www.youtube.com/watch?v=Vhwp06fwk6k"),"Vhwp06fwk6k")
        self.assertEqual(youtube_id("https://evil.example/embed/Vhwp06fwk6k"),"")
        self.assertEqual(youtube_id("https://www.youtube.com/@netflix"),"")
    def test_source_and_author_gate(self):
        doc={"title":"Netflix Hunting Wives","excerpt":"Sophie Margo","sections":[{"text":"Hunting Wives Netflix"}],"sources":[{"url":"https://www.netflix.com/tudum/example"}]}
        page={"url":doc["sources"][0]["url"],"links":["https://www.youtube.com/watch?v=Vhwp06fwk6k"]}
        meta={"title":"The Hunting Wives Official Trailer Netflix","author_url":"https://www.youtube.com/@netflix"}
        with patch("genzone_video_discovery.read_page",return_value=page),patch("genzone_video_discovery.metadata",return_value=meta):
            self.assertEqual(len(discover(doc)),1)
            meta["author_url"]="https://www.youtube.com/@unverified"
            self.assertEqual(discover(doc),[])

    def test_italian_priority(self):
        from genzone_video_discovery import italian_priority,tiktok_url
        self.assertGreater(italian_priority("Trailer ufficiale","@netflixitalia"),italian_priority("Official trailer","@netflix"))
        self.assertGreater(italian_priority("Trailer in italiano","@netflix"),0)
        self.assertEqual(tiktok_url("https://www.tiktok.com/@creator/video/7551234567890123456?x=1"),"https://www.tiktok.com/@creator/video/7551234567890123456")
        self.assertEqual(tiktok_url("https://evil.example/@creator/video/7551234567890123456"),"")
