"""GENZONE migration check: stageable plugin and exact host compatibility."""
import unittest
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
    def test_no_automatically_publish_post(self):
        code=(ROOT/"wordpress/altervista-suite/genzone-altervista-suite.php").read_text(encoding="utf-8")
        self.assertNotIn("wp_insert_post(",code)
        self.assertNotIn("wp_remote_get(",code)
        self.assertNotIn("wp_delete_post(",code)

if __name__=="__main__": unittest.main()
