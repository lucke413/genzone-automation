<?php
/* Standalone smoke test (no WordPress install needed): check generated HTML. */
define('ABSPATH','/tmp/');
function wp_parse_url($url, $component=-1) {
    return $component===-1 ? parse_url($url) : parse_url($url,$component);
}
function home_url($path='/') { return 'http://genzone-test.local' . $path; }
function plugin_dir_url($file) { return 'http://genzone-test.local/wp-content/mu-plugins/'; }
function plugin_dir_path($file) { return dirname($file) . '/'; }
function add_action($hook,$function,$priority=10) {}
function add_filter($hook,$function,$priority=10) {}
function add_shortcode($name,$handler) {}
function esc_html($v) { return htmlspecialchars((string)$v,ENT_QUOTES,'UTF-8'); }
function esc_attr($v) { return htmlspecialchars((string)$v,ENT_QUOTES,'UTF-8'); }
function esc_url($v) { return htmlspecialchars((string)$v,ENT_QUOTES,'UTF-8'); }
function wp_json_encode($v) { return json_encode($v,JSON_UNESCAPED_UNICODE); }
function wp_unique_id($prefix='') { static $n=0; return $prefix.(++$n); }
function wp_nonce_field($action,$name,$referer=true,$echo=true) {
    return '<input type="hidden" name="'.$name.'" value="smoke">';
}
function admin_url($path) { return 'http://genzone-test.local/wp-admin/'.$path; }
function get_category_by_slug($slug) { return (object)array('slug'=>$slug); }
function is_wp_error($v) { return false; }
function get_category_link($cat) { return 'http://genzone-test.local/category/'.$cat->slug.'/'; }
function wp_date($fmt) { return date($fmt); }

require dirname(__DIR__).'/wordpress/mu-plugins/genzone-rubriche-v13.php';
$checks = array(
    'quiz' => array(gz13_quiz_shortcode(), 'gz13-quiz-form', 'Scopri il risultato'),
    'oroscopo' => array(gz13_astro_shortcode(), 'gz13-astro-form', 'Il tuo segno'),
    'compleanni' => array(gz13_birthdays_shortcode(), 'gz13-birthday', 'Miley Cyrus'),
    'posta' => array(gz13_letter_shortcode(), 'gz13-letter-form', 'admin-post.php'),
    'wallpaper' => array(gz13_wallpaper_shortcode(), 'gz13-wall-grid', 'gz13-poster-a4.png'),
);
foreach ($checks as $name=>$parts) {
    if (strpos($parts[0],$parts[1]) === false ||
        strpos($parts[0],$parts[2]) === false ||
        strpos($parts[0],'gz13-link-nav') === false) {
        fwrite(STDERR,"Smoke render failed for ".$name.PHP_EOL);
        exit(1);
    }
    echo 'OK '.$name.' HTML chars '.strlen($parts[0]).PHP_EOL;
}
if (count(gz13_zodiac_signs()) !== 12) {
    fwrite(STDERR,"Zodiac does not list twelve signs\n");
    exit(1);
}
if (count(gz13_quiz_bank()) !== 3) {
    fwrite(STDERR,"Quiz bank does not list three games\n");
    exit(1);
}
if (count(gz13_birthdays_data()) < 7) {
    fwrite(STDERR,"Birthday library too small for test\n");
    exit(1);
}
echo "ALL FIVE INTERACTIVE COMPONENTS RENDERED\n";
