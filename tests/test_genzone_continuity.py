import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import genzone_facebook_publish as facebook
import genzone_gemini_editorial as newsroom


class ContinuityTests(unittest.TestCase):
    def test_missing_media_allows_link_only_after_public_confirmation(self):
        row = {"id":"23", "url":facebook.SITE + "/esempio/"}
        post = {"id":23, "status":"publish", "link":row["url"], "featured_media":0}
        with patch.object(facebook, "request_json", return_value=(post, {})):
            with self.assertRaises(facebook.MissingCover):
                facebook.prepare_photo(row)
        with patch.object(facebook, "request_json", return_value=({**post, "status":"draft"}, {})):
            with self.assertRaises(RuntimeError):
                facebook.prepare_photo(row)

    def test_redirect_uses_same_site_read_without_credentials(self):
        success=([{"id":23}],{})
        with patch.object(facebook,"request_json",side_effect=[facebook.RemoteError("WordPress",302),success]) as read:
            self.assertEqual(facebook.wordpress_json("posts","page=1"),success)
            self.assertEqual(read.call_args.args,(facebook.SITE+"/index.php?rest_route=%2Fwp%2Fv2%2Fposts&page=1",))
            self.assertEqual(read.call_args.kwargs,{})

    def test_search_index_never_supplies_final_license(self):
        rows = {"results":[
            {"license_version":"4.0", "foreign_landing_url":"https://other.example/wiki/File:Wrong.jpg"},
            {"license_version":"4.0", "foreign_landing_url":"https://commons.wikimedia.org/?curid=37"},
        ]}
        with patch.object(newsroom, "fetch_json", side_effect=[rows, {"query":{"pages":{}}}]) as fetch:
            self.assertEqual(newsroom.openverse_commons_pages("telaio"), {})
            query=fetch.call_args_list[-1].args[0]
            self.assertTrue(query.startswith("https://commons.wikimedia.org/"))
            self.assertIn("pageids=37",query)
            self.assertNotIn("Wrong",query)

    def test_official_index_uses_publication_date(self):
        base="https://www.wittytv.it/amici/"
        article=base+"un-episodio-di-prova/"
        now=datetime(2026,11,29,tzinfo=timezone.utc)
        html=f'<main><a href="{article}">Notizia</a></main>'.encode()
        page={"published_at":"2026-11-28T12:00:00Z","url":article,"title":"Una nuova puntata di Amici"}
        with patch.object(newsroom,"INDEX_PAGES",[("Reality & Talent",base)]), patch.object(newsroom,"robots_allowed",return_value=True), patch.object(newsroom,"get",return_value=(html,base,"text/html")), patch.object(newsroom,"read_page",return_value=page):
            self.assertEqual(len(newsroom.official_index_leads(now,set())),1)
            page["published_at"]=None
            self.assertEqual(newsroom.official_index_leads(now,set()),[])
