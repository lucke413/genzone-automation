<?php
define('ABSPATH', '/tmp/');
$GLOBALS['gz_test'] = array('host'=>'genzone.altervista.org', 'admin'=>false, 'feed'=>false, 'ajax'=>false, 'json'=>false, 'logged_in'=>false);
$GLOBALS['gz_actions'] = array();
function add_action($name, $callback, $priority=10) { $GLOBALS['gz_actions'][$name][] = array($callback, $priority); }
function is_admin() { return $GLOBALS['gz_test']['admin']; }
function is_feed() { return $GLOBALS['gz_test']['feed']; }
function wp_doing_ajax() { return $GLOBALS['gz_test']['ajax']; }
function wp_is_json_request() { return $GLOBALS['gz_test']['json']; }
function home_url($path) { return 'https://' . $GLOBALS['gz_test']['host'] . $path; }
function wp_parse_url($url, $component=-1) { return parse_url($url, $component); }
function current_user_can($capability) { throw new RuntimeException('Removal must not depend on administrator privileges'); }
// Reproduce a migrated MU plugin: this existing function must not disable the new module.
function gz18_assets() {}
require __DIR__ . '/../wordpress/altervista-suite/genzone-retired-community.php';
function same($actual, $expected, $message) {
    if ($actual !== $expected) { fwrite(STDERR, 'FAIL: ' . $message . "\n"); exit(1); }
}

// Exact original Popzine markup, with either its administrator hint or real buttons.
function old_box($location, $buttons=false) {
    $id='pz-social-follow-' . $location;
    $html='<section class="pz-follow-widget pz-follow-widget-' . $location . '" aria-labelledby="' . $id . '">';
    $html.='<div class="pz-follow-copy"><span class="pz-follow-eyebrow">✦ LA COMMUNITY GEN-ZONE</span><h2 id="' . $id . '">Entra nella Gen-Zone!</h2><p>News, quiz, video e nuove storie: seguici sui nostri canali.</p></div>';
    $html.=$buttons ? '<div class="pz-follow-links"><a class="pz-follow-link" href="https://www.instagram.com/genzone/" target="_blank" rel="noopener noreferrer" aria-label="Segui Gen-Zone su Instagram (nuova scheda)"><span aria-hidden="true">IG</span> Segui su Instagram</a></div>' : '<p class="pz-follow-admin-hint">Anteprima per amministratori: inserisci i link reali in Aspetto → Personalizza → Gen-Zone · Impostazioni. Nessun pulsante inattivo verrà mostrato ai lettori.</p>';
    return $html . '</section>';
}
$intro=old_box('intro');
$end=old_box('end', true);
$kept='<section class="gz18-follow-widget"><h2>Entra nel mondo GenZone!</h2><a href="https://t.me/genzoneitalia">Telegram</a></section>' .
    '<section class="gzbr-poll"><form><button>Vota</button></form></section>' .
    '<nav class="gz18-share"><a href="https://facebook.com/">Condividi</a></nav>' .
    '<section class="gz183-auto-affiliate"><a href="https://amazon.it/">Prodotto</a></section>' .
    '<figure><img src="copertina.jpg" alt="Foto"></figure><video src="clip.mp4"></video>' .
    '<iframe src="https://youtube.com/embed/official"></iframe><ins class="adsbygoogle" data-ad-slot="123"></ins>';
$before="<!doctype html>\n<section id='article-wrapper'><p>Prima &amp; dopo</p>\n";
$after="\n<section id='related'><h2>Altre notizie</h2></section></section>\n";
same(gzav_retired_community_strip($before.$intro.$kept.$end.$after), $before.$kept.$after, 'Two real boxes removed; wrapper, social, polls, media, ads and bytes preserved');
same(gzav_retired_community_strip($before.$kept.$after), $before.$kept.$after, 'No box means identical output');
same(gzav_retired_community_strip('<section class="pz-follow-widget"><section><p>Dentro</p></section></section>'.$kept), $kept, 'Nested section is balanced');
same(gzav_retired_community_strip('<section class="pz-follow-widget">'.$intro.'</section>'.$kept), $kept, 'Nested target ranges do not duplicate or consume neighbours');
$similar='<section class="gz18-follow-widget">A</section><section class="pz-follow-widget-extra">B</section><div class="pz-follow-widget">C</div><section data-copy="class=\'pz-follow-widget\'">D</section>';
same(gzav_retired_community_strip($similar), $similar, 'Exact section class token only');
same(gzav_retired_community_strip('<SECTION data-note="a > b" CLASS=\'other pz-follow-widget pz-follow-widget-end\'><p>Box</p></SECTION>'.$kept), $kept, 'Case-insensitive tag and attribute, quoted > and mixed classes');
same(gzav_retired_community_strip('<section class=pz-follow-widget>Box</section>'.$kept), $kept, 'Unquoted exact class');
same(gzav_retired_community_strip('<section class="pz-follow&#45;widget">Box</section>'.$kept), $kept, 'Entity-decoded class token');
$data_only='<section data-class="pz-follow-widget">Keep</section><pre>&lt;section class="pz-follow-widget"&gt;Example&lt;/section&gt;</pre>';
same(gzav_retired_community_strip($data_only), $data_only, 'Data attribute and escaped code remain byte-identical');
foreach (array("\v", "\0") as $non_html_space) {
    $different_class='<section class="'.$non_html_space.'pz-follow-widget">KEEP</section>';
    same(gzav_retired_community_strip($different_class), $different_class, 'Vertical tab and NUL are not HTML class whitespace');
}
$literal='<!-- '.$intro.' --><script>const text = '.json_encode($intro).';</script><style>/* '.$end.' */</style><textarea>'.$intro.'</textarea><title>'.$end.'</title><![CDATA['.$intro.']]>';
same(gzav_retired_community_strip($literal.$intro.$kept), $literal.$kept, 'Comments, scripts, styles, text areas, titles and CDATA are untouched');
$malformed=array('<section class="pz-follow-widget"><p>Unclosed', '<section id="wrapper">'.$intro, '<section class="pz-follow-widget" data-x="unterminated><p>Keep</p></section>', '<section class="pz-follow-widget"/>'.$kept, '<!-- '.$intro, '<script>const a = '.$intro);
foreach ($malformed as $bad) same(gzav_retired_community_strip($bad), $bad, 'Incomplete or ambiguous markup fails open');
$duplicate='<section class="keep" class="pz-follow-widget">Keep</section>';
same(gzav_retired_community_strip($duplicate), $duplicate, 'First duplicate class attribute wins');

same(gzav_retired_community_html_response(array('Content-Type: text/html; charset=UTF-8')), true, 'HTML response accepted');
foreach (array('application/json','text/plain','text/xml','application/rss+xml','image/svg+xml') as $type) {
    same(gzav_retired_community_html_response(array('Content-Type: '.$type)), false, 'Non-HTML response skipped');
}
same(gzav_retired_community_html_response(array('Content-Type: text/html', 'Content-Type: application/json')), false, 'Ambiguous response type fails open');
foreach (array('admin','feed','ajax','json') as $flag) {
    $GLOBALS['gz_test'][$flag]=true;
    same(gzav_retired_community_frontend(), false, 'Non-frontend request skipped: '.$flag);
    $GLOBALS['gz_test'][$flag]=false;
}
foreach (array('elsewhere.example','genzone.altervista.org.evil.example') as $host) {
    $GLOBALS['gz_test']['host']=$host;
    same(gzav_retired_community_frontend(), false, 'Other host skipped');
}
$GLOBALS['gz_test']['host']='genzone-test.local';
same(gzav_retired_community_frontend(), true, 'Local test site allowed');
$GLOBALS['gz_test']['host']='genzone.altervista.org';
foreach (array(false,true) as $logged_in) {
    $GLOBALS['gz_test']['logged_in']=$logged_in;
    same(gzav_retired_community_frontend(), true, 'Frontend unaffected by login');
    same(gzav_retired_community_filter($intro.$kept.$end), $kept, 'Logged-in and anonymous output match');
}
ob_start(); gzav_retired_community_style(); $style=ob_get_clean();
same($style, '<style id="gzav-retired-community" data-version="18.10.16">section.pz-follow-widget{display:none!important}</style>'."\n", 'Exact CSS fallback and public version marker');
same($GLOBALS['gz_actions']['template_redirect'][0], array('gzav_retired_community_start',0), 'Independent frontend hook registered despite existing MU function');
ob_start();
$base=ob_get_level();
gzav_retired_community_start();
same(ob_get_level(),$base+1,'Output filter started');
gzav_retired_community_start();
same(ob_get_level(),$base+1,'Output filter started only once');
echo $intro.$kept.$end;
ob_end_flush();
$filtered=ob_get_clean();
same($filtered,$kept,'Actual output buffering removes both boxes');
define('REST_REQUEST',true);
same(gzav_retired_community_frontend(),false,'REST request skipped');
echo "GENZONE retired community: PASS\n";
