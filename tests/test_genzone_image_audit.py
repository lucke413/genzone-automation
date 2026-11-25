import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from genzone_image_audit import source_key,image_key,Content,ensure_unused,duplicate_groups
class ImageAuditTest(unittest.TestCase):
    def test_commons_identity_normalized(self):
        self.assertEqual(source_key("File:Some Photo.JPG"),source_key("https://commons.wikimedia.org/wiki/File:Some_Photo.JPG"))
    def test_wp_resize_identity(self):
        self.assertEqual(image_key("/wp-content/uploads/2026/11/pic-300x200.jpg"),image_key("/wp-content/uploads/2026/11/pic-scaled.jpg"))
    def test_only_article_images(self):
        p=Content();p.feed('<img class="emoji" src="/smile.png"><img src="/x.jpg"><a href="https://commons.wikimedia.org/wiki/File:X.jpg">credit</a>')
        self.assertEqual(len(p.images),1);self.assertEqual(p.sources,["x.jpg"])
    def test_reject_cross_article_and_same_article_duplicate(self):
        inv={"used":{"x.jpg":{"other"}}}
        with self.assertRaisesRegex(ValueError,"already used"):ensure_unused([{"commons_title":"File:X.jpg"},{"commons_title":"File:Y.jpg"}],"new",inv)
        with self.assertRaisesRegex(ValueError,"distinct"):ensure_unused([{"commons_title":"File:Y.jpg"},{"commons_title":"File:Y.jpg"}],"new",inv)
        self.assertTrue(ensure_unused([{"commons_title":"File:Y.jpg"},{"commons_title":"File:Z.jpg"}],"new",inv))
    def test_group_ignores_repeat_within_same_post(self):
        a={"slug":"a","role":"inside"};b={"slug":"b","role":"cover"}
        self.assertEqual(len(duplicate_groups({"used":{},"urls":{"a":[a,a],"b":[a,b]}})[1]),1)
