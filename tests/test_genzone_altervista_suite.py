"""GENZONE migration check: stageable plugin and exact host compatibility."""
import unittest
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MU = ROOT / "wordpress" / "mu-plugins"
HOST = "genzone.altervista.org"
MODULES = (
    "genzone-local-interactions.php",
    "genzone-rubriche-v13.php",
    "genzone-pop-experience-v14.php",
    "genzone-media-editor-v15.php",
    "genzone-v16-amazon.php",
    "genzone-v17-magazine-style.php",
    "genzone-v18-polish.php",
    "genzone-v18-legal-setup.php",
    "genzone-v18-8-legal-finalize.php",
    "genzone-v18-3-amazon-engine.php",
)

class AltervistaMigrationTest(unittest.TestCase):
    def test_suite_present_and_dashboard_installable(self):
        plugin=(ROOT/"wordpress/altervista-suite/genzone-altervista-suite.php").read_text(encoding="utf-8")
        self.assertIn("Plugin Name: GENZONE",plugin)
        self.assertIn("add_management_page(",plugin)
        self.assertIn("add_action('plugins_loaded','gzav_boot_modules'",plugin)
        self.assertIn("function_exists('gz13_style_scripts')",plugin)
        self.assertIn("genzone.altervista.org",plugin)
        self.assertIn("genzone-test.local",plugin)
    def test_ascii_wordpress_plugin_header(self):
        main=(ROOT/"wordpress/altervista-suite/genzone-altervista-suite.php").read_bytes()
        self.assertTrue(main.startswith(b"<?php\n/**\n * Plugin Name: GENZONE Suite Altervista\n"))
        self.assertIn(b" * Text Domain: genzone-altervista-suite",main[:1024])
        self.assertRegex(main[:1024],rb"(?m)^ \* Version: [0-9]+\.[0-9]+\.[0-9]+$")
        self.assertEqual(main[:1024].count(b" * Plugin Name:"),1)

    def test_packager_includes_all_plugin_modules(self):
        """Regression: all loaded modules must be in both copy stage and ZIP manifest."""
        workflow=(ROOT/".github/workflows/build-genzone-altervista-suite.yml").read_text(encoding="utf-8")
        packager=(ROOT/"scripts/build_altervista_plugin.py").read_text(encoding="utf-8")
        plugin=(ROOT/"wordpress/altervista-suite/genzone-altervista-suite.php").read_text(encoding="utf-8")
        for name in MODULES:
            with self.subTest(name=name):
                self.assertIn("'"+name+"'",plugin)
                self.assertIn("wordpress/mu-plugins/"+name,workflow)
                self.assertIn('"' + name + '"',packager)
        version = re.search(r"(?m)^ \* Version: (\d+\.\d+\.\d+)$",plugin[:1024])
        self.assertIsNotNone(version)
        release = version.group(1)
        archive = "genzone-altervista-suite-v"+release.replace(".","-")+".zip"
        self.assertIn("unzip -Z1 ../"+archive,workflow)
        self.assertIn("zip -qr ../"+archive,workflow)
        self.assertIn("path: build/"+archive,workflow)
        self.assertIn("genzone-altervista-suite/modules/genzone-v18-8-legal-finalize.php",workflow)
        self.assertIn("Version: "+release,workflow)

    def test_module_files_present(self):
        for name in MODULES:
            with self.subTest(name=name):
                self.assertTrue((MU/name).is_file())
    def test_local_guard_extended_to_exact_altervista_host(self):
        for name in MODULES:
            if name=="genzone-local-interactions.php":
                continue
            with self.subTest(name=name):
                s=(MU/name).read_text(encoding="utf-8")
                self.assertIn("'genzone-test.local'",s)
                self.assertIn("'genzone.altervista.org'",s)
                self.assertNotIn("!== 'genzone-test.local') { return; }",s)
    def test_shared_assets_used_by_suite_exist(self):
        assets=MU/"genzone-v13-assets"
        for asset in ("article-media.css","article-media.js","rubriche.css",
                      "rubriche.js","pop-experience.css","category-rubric.php"):
            with self.subTest(asset=asset):
                self.assertTrue((assets/asset).is_file())
    def test_setup_pages_categories_navigation_widgets(self):
        source=(ROOT/"wordpress/altervista-suite/genzone-site-setup.php").read_text(encoding="utf-8")
        for slug in ("genzone-home","ultime-notizie","gossip-vip","reality-talent",
                     "creator-social","musica-pop","tv-serie","trend-virali",
                     "moda-beauty","gaming-tech","cuori-consigli","community-genzone",
                     "pop-love","quiz-del-giorno",
                     "oroscopo","sondaggi-pop",
                     "chi-siamo","contatti","privacy-policy","cookie-policy","note-legali"):
            self.assertIn("'"+slug+"'",source)
        for shortcode in ("gzav_home","gzav_latest","gzav_topic","gzav_contact",
                          "gzav_widget_area"):
            self.assertIn("add_shortcode('"+shortcode+"'",source)
        self.assertIn("function gzav_setup_navigation",source)
        self.assertIn("register_widget('GZAV_Magazine_Widget')",source)
        self.assertIn("wp_set_sidebars_widgets($areas)",source)
        self.assertIn("check_admin_referer('gzav_site_setup'",source)
        self.assertIn("if ($existing)",source)
        self.assertIn("'privacy-policy' => array(",source)
        self.assertIn(" 'draft')",source)
        self.assertIn("get_privacy_policy_url()",source)
        self.assertIn("get_option('gzav_contact_enabled')",source)
    def test_suite_loads_site_setup_once(self):
        source=(ROOT/"wordpress/altervista-suite/genzone-altervista-suite.php").read_text(encoding="utf-8")
        self.assertIn("require_once plugin_dir_path(__FILE__).'genzone-site-setup.php'",source)

    def test_adsense_verification_only(self):
        code=(ROOT/"wordpress/altervista-suite/genzone-altervista-suite.php").read_text(encoding="utf-8")
        self.assertIn('name="google-adsense-account" content="ca-pub-7248850124367665"',code)
        self.assertEqual(code.count('name="google-adsense-account"'),1)
        self.assertIn("add_action('wp_head','gzav_adsense_verification_meta',1)",code)
        self.assertIn("wp_parse_url(home_url('/'), PHP_URL_HOST) !== 'genzone.altervista.org'",code)
        self.assertNotIn("adsbygoogle.js",code)

    def test_no_automatically_publish_post(self):
        code=(ROOT/"wordpress/altervista-suite/genzone-altervista-suite.php").read_text(encoding="utf-8")
        self.assertNotIn("wp_insert_post(",code)
        self.assertNotIn("wp_remote_get(",code)
        self.assertNotIn("wp_delete_post(",code)

if __name__=="__main__": unittest.main()
