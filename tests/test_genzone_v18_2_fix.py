"""GENZONE V18.2 safety and responsive UI regression contracts."""
import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
class V182Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v=(R/"wordpress/mu-plugins/genzone-v18-polish.php").read_text(encoding="utf-8")
        cls.legal=(R/"wordpress/mu-plugins/genzone-v18-legal-setup.php").read_text(encoding="utf-8")
        cls.suite=(R/"wordpress/altervista-suite/genzone-altervista-suite.php").read_text(encoding="utf-8")
        cls.build=(R/".github/workflows/build-genzone-altervista-suite.yml").read_text(encoding="utf-8")
    def test_remove_exact_poster_theme_card_not_pop_love(self):
        self.assertIn(".pz-playful-row > a.pz-rubric-poster",self.v)
        self.assertIn("oldPoster.remove()",self.v)
        self.assertIn("repeat(3,minmax(0,1fr))",self.v)
        self.assertNotIn("document.querySelector('body.home .pz-rubric-heart').remove()",self.v)
    def test_fill_actual_popzine_article_aside(self):
        for value in ("gz18_article_aside_template","gz18_article_aside_html",
                      ".pz-article-columns > .pz-article-aside","gz18-article-aside-ready",
                      "gz18_latest_html(4,(int)$post_id,false)",
                      'genzone_poll id="magazine"',
                      "gz18_social_widget()"):
            self.assertIn(value,self.v)
        self.assertIn("strpos($ad,'gzpop-ad-preview')===false",self.v)
        self.assertIn("body.single-post .pz-article-columns",self.v)
        self.assertNotIn("do_shortcode('[gz_ad_slot position=",self.v)
    def test_four_related_on_posts_and_editorial_pages(self):
        self.assertIn("gz18_latest_html(4,$id,true)",self.v)
        self.assertIn("gz18_latest_html(4,0,true)",self.v)
        self.assertIn("'moda-beauty','gaming-tech'",self.v)
    def test_legal_release_only_after_owner_reviews_real_values(self):
        for value in ("current_user_can('manage_options')","check_admin_referer(",
                      "gz18_legal_complete($data)","gz18_confirm_legal","gz18_publish_legal",
                      "get_page_by_path($slug","_gzav_managed_page",
                      "post_status","wp_page_for_privacy_policy","wp_safe_redirect"):
            self.assertIn(value,self.legal)
        self.assertIn("$publish?",self.legal)
        self.assertIn("get_post_meta($page->ID,'_gz18_legal_generated'",self.legal)
        self.assertNotIn("add_action('init','gz18_legal_save')",self.legal)
    def test_suite_contains_legal_wizard(self):
        self.assertIn("genzone-v18-legal-setup.php",self.suite)
        self.assertIn("genzone-v18-legal-setup.php",self.build)
        self.assertIn("18.2.0",self.suite)
if __name__=="__main__":unittest.main()
