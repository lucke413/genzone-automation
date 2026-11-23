"""Safety and packaging contracts for premium POP modules."""
import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
class PopExperienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pop=(R/"wordpress/mu-plugins/genzone-pop-experience-v14.php").read_text(encoding="utf-8")
        cls.css=(R/"wordpress/mu-plugins/genzone-v13-assets/pop-experience.css").read_text(encoding="utf-8")
        cls.v13=(R/"wordpress/mu-plugins/genzone-rubriche-v13.php").read_text(encoding="utf-8")
        cls.poll=(R/"wordpress/mu-plugins/genzone-local-interactions.php").read_text(encoding="utf-8")
        cls.workflow=(R/".github/workflows/build-genzone-rubriche-v13.yml").read_text(encoding="utf-8")
        cls.installer=(R/"tools/installa-genzone-rubriche-v13.ps1").read_text(encoding="utf-8")
    def test_shortcodes(self):
        for tag in ("gz_pop_love","gz_pop_battle","gz_love_match","gz_ad_slot"):
            self.assertIn("add_shortcode('"+tag+"'",self.pop)
    def test_publication_is_not_fabricated(self):
        self.assertIn("'post_status'=>'publish'",self.pop)
        self.assertIn("get_posts($args)",self.pop)
        self.assertNotIn("wp_insert_post(",self.pop)
        self.assertNotIn("wp_update_post(",self.pop)
    def test_ads_are_empty_until_configured(self):
        self.assertIn("apply_filters('gzpop_ad_markup', '', $position)",self.pop)
        self.assertIn("trim($code) === ''",self.pop)
        self.assertIn("Pubblicità",self.pop)
    def test_votes_preserved(self):
        for pollid in ("magazine","serie","gaming","beauty","battle_music","battle_screen","battle_pop"):
            self.assertIn("'"+pollid+"' => array(",self.poll)
        self.assertIn("genzone_poll_shortcode",self.pop)
    def test_responsive_accessible(self):
        self.assertIn("prefers-reduced-motion",self.css)
        self.assertIn("@media(max-width:700px)",self.css)
        self.assertIn("aria-live",self.pop)
    def test_homepage_and_retired_navigation(self):
        self.assertIn("add_action('loop_start','gzpop_home_loop_start'",self.pop)
        self.assertIn("add_filter('wp_nav_menu_objects','gzpop_remove_retired_letter_menu'",self.pop)
        self.assertIn("add_shortcode('gz_pop_home'",self.pop)
    def test_verified_media_only(self):
        self.assertIn("'_genzone_verified_video_url'",self.pop)
        self.assertIn("'_genzone_verified_video_source'",self.pop)
        self.assertIn("wp_oembed_get",self.pop)
        self.assertIn("youtube.com",self.pop)
        self.assertIn("vimeo.com",self.pop)
    def test_ad_injection_is_opt_in(self):
        self.assertIn("gzpop_post_ad_positions",self.pop)
        self.assertIn("if (!$ad) { return $content; }",self.pop)

    def test_packaged(self):
        for source in (self.installer,self.workflow):
            self.assertIn("genzone-pop-experience-v14.php",source)
            self.assertIn("pop-experience.css",source)
            self.assertIn("genzone-local-interactions.php",source)
        self.assertIn("do_shortcode('[gz_pop_battle]')",self.v13)
        self.assertIn("do_shortcode('[gz_love_match]')",self.v13)
if __name__=="__main__":unittest.main()
