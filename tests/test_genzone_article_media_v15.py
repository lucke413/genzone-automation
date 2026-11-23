"""Regression checks for factual photos and official post/video integration."""
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class ArticleMediaUX(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.php=(ROOT/"wordpress/mu-plugins/genzone-media-editor-v15.php").read_text(encoding="utf-8")
        cls.css=(ROOT/"wordpress/mu-plugins/genzone-v13-assets/article-media.css").read_text(encoding="utf-8")
        cls.js=(ROOT/"wordpress/mu-plugins/genzone-v13-assets/article-media.js").read_text(encoding="utf-8")
        cls.installer=(ROOT/"tools/installa-genzone-rubriche-v13.ps1").read_text(encoding="utf-8")
        cls.workflow=(ROOT/".github/workflows/build-genzone-rubriche-v13.yml").read_text(encoding="utf-8")
    def test_no_unapproved_photo_replacement(self):
        self.assertIn("gzmedia_approved($post_id)",self.php)
        self.assertIn("wp_attachment_is_image",self.php)
        self.assertIn("set_post_thumbnail($post_id,$cover)",self.php)
        self.assertIn("gzmedia_valid_attachment",self.php)
        self.assertIn("'_gzmedia_source'",self.php)
        self.assertIn("'_gzmedia_license'",self.php)
    def test_exact_platform_urls_only(self):
        self.assertIn("gzmedia_safe_official_url",self.php)
        for name in ("youtube.com","youtu.be","instagram.com","tiktok.com","vimeo.com"):
            self.assertIn(name,self.php)
        self.assertIn("youtube-nocookie.com",self.js)
        self.assertIn("button.gzmedia-play",self.js)
        self.assertIn("instagram.com",self.js)
        self.assertIn("tiktok.com",self.js)
        self.assertIn("addEventListener('click'",self.js)
    def test_editor_can_select_from_media_library(self):
        self.assertIn("wp_enqueue_media",self.php)
        self.assertIn("wp.media",self.php)
        self.assertIn("wp_nonce_field",self.php)
    def test_audit_and_visual(self):
        self.assertIn("add_management_page",self.php)
        self.assertIn("gzmedia_audit_page",self.php)
        self.assertIn("PREG_SPLIT_DELIM_CAPTURE",self.php)
        self.assertIn("++$count===2",self.php)
        self.assertIn("data-gzmedia-inline",self.php)
        self.assertIn("@media",self.css) if "@media" in self.css else self.assertIn("max-width",self.css)
    def test_audit_detects_legacy_wordpress_media_and_exports_csv(self):
        for requirement in ("function gzmedia_inventory_item($post)",
                            "get_post_thumbnail_id($id)",
                            "$post->post_content",
                            "Immagine presente · diritti da verificare",
                            "Embed presente · pertinenza da verificare",
                            "Link social presente · da verificare",
                            "function gzmedia_export_inventory()",
                            "check_admin_referer('gzmedia_export_inventory')",
                            "admin_post_gzmedia_export_inventory",
                            "post_id','slug','titolo",
                            "Test / demo", "Articolo editoriale"):
            self.assertIn(requirement,self.php)
    def test_authenticated_media_automation(self):
        self.assertIn("register_rest_route('genzone/v1'",self.php)
        self.assertIn("current_user_can('edit_post'",self.php)
        self.assertIn("gzmedia_rest_apply",self.php)
        self.assertIn("update_post_meta($id,'_gzmedia_approved','yes')",self.php)
    def test_official_video_without_cleared_cover(self):
        self.assertIn("get_post_meta($id,'_gzmedia_approved',true)!=='yes'",self.php)
        self.assertIn("($cover || $inline) && (!$source || !$license || !$alt)",self.php)
    def test_v15_files_installed(self):
        for source in (self.installer,self.workflow):
            for name in ("genzone-media-editor-v15.php","article-media.js","article-media.css"):
                self.assertIn(name,source)
if __name__ == "__main__":unittest.main()
