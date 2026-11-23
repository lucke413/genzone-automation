<?php
/* Standalone WordPress mock: render POP components without altering a site. */
define('ABSPATH','/tmp/');
function wp_parse_url($u,$component=-1) { return $component===-1 ? parse_url($u) : parse_url($u,$component); }
function home_url($path='/') { return 'http://genzone-test.local' . $path; }
function plugin_dir_url($file) { return 'http://genzone-test.local/wp-content/mu-plugins/'; }
function add_action($name,$callback,$priority=10) {}
function add_filter($name,$callback,$priority=10) {}
function add_shortcode($tag,$callback) {}
function wp_enqueue_style($name,$src,$deps=array(),$version='') {}
function shortcode_atts($defaults,$atts,$shortcode='') { return array_merge($defaults,$atts); }
function get_category_by_slug($slug) { return (object)array('slug'=>$slug,'term_id'=>5); }
function is_wp_error($v) { return false; }
function get_posts($args) { return array(); }
function esc_html($v) { return htmlspecialchars((string)$v,ENT_QUOTES,'UTF-8'); }
function esc_attr($v) { return esc_html($v); }
function esc_url($v) { return esc_html($v); }
function esc_url_raw($v,$allowed=array()) { return (string)$v; }
function sanitize_key($v) { return preg_replace('/[^a-z0-9_\\-]/','',strtolower((string)$v)); }
function is_active_sidebar($id) { return false; }
function apply_filters($name,$default,$position) { return $default; }
function get_category_link($term) { return '/category/' . $term->slug . '/'; }
function do_shortcode($text) { return $text; }
// Simulated WordPress authentication for ad-placement visibility tests.
$GLOBALS['gzpop_mock_logged_in'] = false;
$GLOBALS['gzpop_mock_admin'] = false;
function is_user_logged_in() { return $GLOBALS['gzpop_mock_logged_in']; }
function current_user_can($capability) { return $capability === 'manage_options' && $GLOBALS['gzpop_mock_admin']; }
function wp_kses_post($markup) { return $markup; }

require dirname(__DIR__).'/wordpress/mu-plugins/genzone-pop-experience-v14.php';

$checks = array(
  'love' => array(gzpop_love_shortcode(), 'POP LOVE', 'Nessuna notizia'),
  'battle' => array(gzpop_battle_shortcode(), 'POP BATTLE', 'LA SFIDA'),
  'match' => array(gzpop_love_match_shortcode(), 'LOVE MATCH', 'gzpop-match-btn'),
  'home' => array(gzpop_home_showcase(), 'gz_pop_love', 'gz_pop_battle'),
);
foreach ($checks as $label=>$parts) {
  if (strpos($parts[0],$parts[1])===false || strpos($parts[0],$parts[2])===false) {
    fwrite(STDERR,'Failed POP component: '.$label.PHP_EOL);
    exit(1);
  }
  echo 'OK '.$label.PHP_EOL;
}
if (gzpop_ad_shortcode(array('position'=>'top')) !== '') {
  fwrite(STDERR,"Empty ads should not render\n"); exit(1);
}
if (gzpop_verified_video_url('https://notyoutube.com/watch?v=abc') !== '' ||
    gzpop_verified_video_url('http://www.youtube.com/watch?v=abc') !== '' ||
    gzpop_verified_video_url('https://www.youtube.com/watch?v=abc') === '') {
  fwrite(STDERR,"Video URL allowlist failure\n"); exit(1);
}
// Visitors and non-admin accounts never see empty advertising placeholders.
$GLOBALS['gzpop_mock_logged_in'] = true;
if (gzpop_ad_shortcode(array('position'=>'top')) !== '') {
  fwrite(STDERR, "Non-admin must not see advertising placeholders\n"); exit(1);
}
// Admins see the explicit preview, not an invented advertisement.
$GLOBALS['gzpop_mock_admin'] = true;
$preview = gzpop_ad_shortcode(array('position'=>'top'));
if (strpos($preview,'ANTEPRIMA REDAZIONE') === false ||
    strpos($preview,'Leaderboard / testata') === false) {
  fwrite(STDERR,"Admin ad preview not rendered\n"); exit(1);
}
echo "POP COMPONENTS RENDERED, AD ACCESS CHECKS PASS, VIDEOS ALLOWLISTED\n";
