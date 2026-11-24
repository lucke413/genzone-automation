"""GENZONE social embed / creator identity and news source radar checks."""
import json
import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
def read(path):return (R/path).read_text(encoding="utf8")

class GenZoneSocialTests(unittest.TestCase):
    def test_single_exact_account_post_per_story(self):
        p=json.loads(read("editorial/pilot/samurai-jay-isobel-amici-26.json"))
        embeds=p["social_embeds"]
        self.assertEqual(len(embeds),1)
        self.assertEqual(embeds[0]["account"],"@samuraijay")
        self.assertEqual(embeds[0]["url"],"https://www.instagram.com/p/DgC3NffiKGN/")
        self.assertIn("r101.it",embeds[0]["evidence_url"])
        self.assertTrue(embeds[0]["story_match_verified"])
        self.assertTrue(embeds[0]["public_post_verified"])
    def test_shortcodes_only_exact_official_posts_render_on_load(self):
        s=read("wordpress/genzone-secure-bridge/genzone-social-embeds.php")
        for t in ("genzone_social", "gzbr_social_parse(","gzbr_social_approved(",
                  "data-gz-url","data-gz-provider","official_account_verified",
                  "story_match_verified","public_post_verified","evidence_url",
                  "wp_http_validate_url","instagram-media","www.instagram.com/embed.js",
                  "www.tiktok.com/player/v1/","autoplay=0",
                  "document.addEventListener('DOMContentLoaded'","'@'.strtolower($tt_user)"):
            self.assertIn(t,s)
        self.assertIn("document.querySelectorAll('.gzbr-social-player').forEach(function(box)",s)
        self.assertNotIn("Carica il post Instagram qui",s)
        self.assertNotIn("gzbr-social-activate",s)
        self.assertIn("Apri il contenuto originale su",s)
    def test_photo_carousel_is_tall_enough_for_actual_native_embed(self):
        s=read("wordpress/genzone-secure-bridge/genzone-social-embeds.php")
        self.assertIn('data-gz-kind=',s)
        self.assertIn('height:clamp(760px,106vw,860px)!important',s)
        self.assertIn('min-height:clamp(760px,106vw,860px)!important',s)
        self.assertIn('gzbr_exact_story_social_hero',s)
        self.assertIn('Le foto originali della coppia',s)
        self.assertIn('DgC3NffiKGN',s)
        self.assertIn("if(seen[key]){box.remove();return;}",s)

    def test_approved_embeds_precede_draft_creation(self):
        s=read("wordpress/genzone-secure-bridge/genzone-publication.php")
        self.assertLess(s.index("$embeds = gzbr_social_approved"),s.index("$created = gzbr_create_draft"))
        self.assertIn("strpos($post_html,'</p>'",s)
        self.assertIn("[genzone_social provider=",s)
        self.assertIn("$post_html.$credits",s)
    def test_bridge_loads_module(self):
        s=read("wordpress/genzone-secure-bridge/genzone-secure-bridge.php")
        self.assertIn("require_once plugin_dir_path(__FILE__) . 'genzone-social-embeds.php'",s)
    def test_source_radar_all_prior_requests(self):
        j=json.loads(read("config/source_catalog.json"))
        sites=[x["site"] for x in j["additional_gossip_entertainment_watchlist"]]
        for host in ("dagospia.com","novella2000.it","leggo.it","caffeinamagazine.it",
                     "sorrisi.com","billboard.it","rollingstone.it"):
            self.assertTrue(any(host in site for site in sites))
        self.assertIn("article_social_media_first",j)
    def test_build_packages_module(self):
        y=read(".github/workflows/build-genzone-secure-bridge.yml")
        self.assertIn("genzone-social-embeds.php",y)
        self.assertIn("php -l wordpress/genzone-secure-bridge/genzone-social-embeds.php",y)

if __name__=="__main__":unittest.main()
