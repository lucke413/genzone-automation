"""GENZONE V18.2 safety and responsive UI regression contracts."""
import unittest
import re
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
        self.assertNotIn("do_shortcode('[gz_ad_slot",self.v)
        self.assertIn("body.single-post .pz-article-columns",self.v)
        self.assertNotIn("do_shortcode('[gz_ad_slot position=",self.v)
    def test_automatic_ads_keep_provider_nodes_intact(self):
        self.assertIn("function hasAdvertisingInfrastructure(node)",self.v)
        self.assertIn("aside.appendChild(source.content.cloneNode(true))",self.v)
        self.assertNotIn("aside.replaceChildren(source.content.cloneNode(true))",self.v)
        self.assertIn("!hasAdvertisingInfrastructure(target)",self.v)
        self.assertIn("!hasAdvertisingInfrastructure(old)",self.v)
        self.assertIn("minmax(0,320px)",self.v)
        self.assertIn("max-width:1099px",self.v)
        self.assertIn("gzpop-ad-preview[aria-label=",self.v)
        self.assertNotIn("document.querySelectorAll('.widget,.pz-widget,.sidebar-widget,.sidebar-box,.gzpop-ad-preview')",self.v)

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
    def test_single_owner_tagged_fashion_widget_only(self):
        lookbook=self.v.split("function gz18_lookbook() {",1)[1].split("add_shortcode('gz18_lookbook'",1)[0]
        self.assertIn("gz18-lookbook-single",lookbook)
        self.assertIn("apply_filters('gz18_lookbook_extra','')",lookbook)
        self.assertNotIn("gz18-look-grid",lookbook)
        self.assertNotIn("gz18-inspo-grid",lookbook)
        self.assertNotIn("GENZONE / STYLE",lookbook)
        self.assertIn("Crea la tua Moda",lookbook)
        engine=(R/"wordpress/mu-plugins/genzone-v18-3-amazon-engine.php").read_text(encoding="utf-8")
        shop=engine.split("function gz183_widget_lookbook(",1)[1].split("add_filter('gz18_lookbook_extra'",1)[0]
        self.assertIn("if (gz183_tag()!=='lavocdelweb-21') return '';",shop)
        self.assertIn("Crea la tua Moda",shop)
        self.assertNotIn("SHOP THE LOOK",shop)
        self.assertIn("gz183_link($spec,'gz183-look-item')",shop)

    def test_private_blogger_has_optional_postal_address(self):
        self.assertIn("if ($key==='address') continue;",self.legal)
        self.assertIn("($key==='address'?'':' required')",self.legal)
        self.assertIn("Il sito non è una testata giornalistica registrata.",self.legal)
        self.assertIn("$address_suffix",self.legal)
        self.assertIn("gz18_legal_complete($data)",self.legal)
        self.assertIn("gz18_confirm_legal",self.legal)

    def test_publication_cannot_overwrite_note_legali(self):
        self.assertIn("if ($page->post_status==='publish')",self.legal)
        new=(R/"wordpress/mu-plugins/genzone-v18-8-legal-finalize.php").read_text(encoding="utf-8")
        self.assertIn("function gz188_legal_publish()",new)
        self.assertIn("check_admin_referer('gz188_legal_publish'",new)
        self.assertIn("wp_update_post(",new)
        self.assertIn("array('privacy-policy','cookie-policy')",new)
        publishing=new.split("function gz188_legal_publish() {",1)[1].split("add_action('admin_post_gz188_legal_publish'",1)[0]
        self.assertIn("foreach (array('privacy-policy','cookie-policy') as $slug)",publishing)
        self.assertNotIn("array('privacy-policy','cookie-policy','note-legali')",publishing)
        self.assertIn("wp_page_for_privacy_policy",new)

    def test_suite_contains_legal_wizard(self):
        self.assertIn("genzone-v18-legal-setup.php",self.suite)
        self.assertIn("genzone-v18-legal-setup.php",self.build)
        version = re.search(r"(?m)^ \* Version: (\d+)\.(\d+)\.(\d+)\s*$", self.suite)
        self.assertIsNotNone(version, "WordPress suite version header missing")
        self.assertGreaterEqual(tuple(map(int, version.groups())), (18, 8, 1))
    def test_scoped_article_community_banner_and_title(self):
        js=self.v.split("function removeArticleCommunityBanners(){",1)[1].split("function init(){",1)[0]
        self.assertIn("entra nella gen-zone!",js)
        self.assertIn("la community gen-zone",js)
        self.assertIn("news, quiz, video e nuove storie",js)
        self.assertIn(".pz-article-aside",js)
        self.assertIn(".gz18-follow-widget",js)
        self.assertIn(".gzbr-poll",js)
        self.assertIn("box.remove()",js)
        self.assertIn("if(single){\n   removeArticleCommunityBanners();",self.v)
        self.assertNotIn("body.single-post h1.gz1817-article-title",self.v)
        self.assertIn(".gz1819-brand-wordmark",self.v)
        self.assertIn("function styleSiteWordmark()",self.v)
        self.assertIn("function movePhotoCredits()",self.v)
        self.assertIn("target.after(details)",self.v)
        credits=self.v.split("function movePhotoCredits(){",1)[1].split("function init(){",1)[0]
        self.assertIn("summary.textContent='ⓘ'",credits)
        self.assertNotIn("summary.textContent='Crediti immagini'",credits)
        self.assertIn("details.removeAttribute('open')",credits)
        self.assertIn("section.gzbr-photo-credits",credits)
        self.assertIn("while(block.firstChild)details.appendChild(block.firstChild)",credits)
        self.assertIn("Autori, fonti e licenze delle fotografie",credits)
        self.assertIn("font-style:italic!important",self.v)
if __name__=="__main__":unittest.main()
