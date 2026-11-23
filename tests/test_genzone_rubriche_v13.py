"""Regression contract for pre-existing WordPress GENZONE magazine rubrics."""
import re
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PLUGIN=ROOT/"wordpress/mu-plugins/genzone-rubriche-v13.php"
VIEW=ROOT/"wordpress/mu-plugins/genzone-v13-assets/category-rubric.php"
CSS=ROOT/"wordpress/mu-plugins/genzone-v13-assets/rubriche.css"
JS=ROOT/"wordpress/mu-plugins/genzone-v13-assets/rubriche.js"
RENDER=ROOT/"tools/render_genzone_wallpapers_v13.py"

class RubricTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plugin=PLUGIN.read_text(encoding="utf-8")
        cls.view=VIEW.read_text(encoding="utf-8")
        cls.css=CSS.read_text(encoding="utf-8")
        cls.js=JS.read_text(encoding="utf-8")
        cls.renderer=RENDER.read_text(encoding="utf-8")

    def test_existing_taxonomy_routes_no_new_terms(self):
        for slug in ("oroscopo","quiz-curiosita","quiz","posta-del-cuore",
                     "genzone-amore-vita-posta-del-cuore","poster-wallpaper",
                     "compleanni"):
            self.assertIn("'"+slug+"'",self.plugin)
            self.assertIn("'"+slug+"'",self.view)
        self.assertNotIn("wp_insert_term",self.plugin)
        self.assertNotIn("wp_create_category",self.plugin)
        self.assertIn("template_include",self.plugin)
        self.assertIn("get_header()",self.view)
        self.assertIn("get_footer()",self.view)

    def test_shortcode_for_each_actual_feature(self):
        tags=("gz_quiz_del_giorno","gz_oroscopo","gz_posta_del_cuore",
              "gz_poster_wallpaper","gz_compleanni")
        for tag in tags:
            self.assertIn("add_shortcode('"+tag+"'",self.plugin)
            self.assertIn("["+tag+"]",self.view)

    def test_daily_quiz_is_original_and_does_not_store_answers(self):
        self.assertIn("gz13_quiz_bank",self.plugin)
        self.assertIn("DateTimeZone('Europe/Rome')",self.plugin)
        self.assertIn("data-results=",self.plugin)
        self.assertNotIn("ajax",self.js.lower())
        self.assertNotIn("fetch(",self.js)
        self.assertIn("aria-live",self.plugin)

    def test_horoscope_entertainment_not_scientific(self):
        self.assertIn("non una previsione scientifica",self.plugin)
        self.assertIn("'Scuola'",self.plugin)
        self.assertIn("'Amicizia'",self.plugin)
        self.assertIn("'Lavoro'",self.plugin)
        self.assertIn("monday this week",self.plugin)
        self.assertIn("gz13-astro-form",self.js)

    def test_letter_is_private_anonymous_moderated(self):
        self.assertIn("'public'=>false",self.plugin)
        self.assertIn("wp_verify_nonce(",self.plugin)
        self.assertIn("sanitize_textarea_field(",self.plugin)
        self.assertIn("post_author'=>0",self.plugin)
        self.assertIn("gz13-honeypot",self.plugin)
        self.assertNotIn("wp_mail(",self.plugin)

    def test_letter_covers_nine_editorial_topics_and_admin_reading(self):
        for topic in ("amicizia", "crush", "relazioni", "gelosia", "rotture",
                      "flirt", "famiglia", "autostima", "scuola"):
            self.assertIn("value=\\\"" + topic + "\\\"", self.plugin)
        self.assertIn("manage_gz13_letter_posts_columns", self.plugin)
        self.assertIn("manage_gz13_letter_posts_custom_column", self.plugin)

    def test_nickname_and_fail_closed_moderation(self):
        self.assertIn('name="nickname"',self.plugin)
        self.assertIn('gz13_moderation_status',self.plugin)
        self.assertIn('gz13_public_letters_html',self.plugin)
        self.assertIn("return 'hold';",self.plugin)

    def test_original_wallpaper_files_have_consistent_names(self):
        names=re.findall(r'''\(["']gz13-[a-z0-9-]+\.png["']''',self.renderer)
        self.assertEqual(len(names),5)
        for name in ("neon-phone","cosmic-phone","lime-phone",
                     "neon-desktop","poster-a4"):
            self.assertIn(name,self.renderer)
            self.assertIn(name,self.plugin)
        self.assertIn("300,300",self.renderer)

    def test_valid_birthdays_have_direct_sources(self):
        self.assertIn("Hailey Bieber",self.plugin)
        self.assertIn("Miley Cyrus",self.plugin)
        self.assertIn("Avani Gregg",self.plugin)
        self.assertIn("Rita Ora",self.plugin)
        self.assertIn("Chadwick Boseman",self.plugin)
        self.assertIn("Verifica la data",self.plugin)
        self.assertIn("non abbiamo ancora compleanni verificati",self.plugin)

    def test_no_change_to_existing_polls_or_articles(self):
        for dangerous in ("wp_update_post(","wp_delete_post(","wp_delete_term("):
            self.assertNotIn(dangerous,self.plugin)
        self.assertNotIn("genzone_poll_local_",self.plugin)
        self.assertNotIn("genzone-v12-original-visual",self.plugin)

if __name__=="__main__":
    unittest.main()
