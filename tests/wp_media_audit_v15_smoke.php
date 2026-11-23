<?php
/* Runtime smoke audit: distinguish old WordPress media from genuinely absent media. */
define('ABSPATH','/tmp/');
function wp_parse_url($url,$comp=-1) { return $comp===-1 ? parse_url($url) : parse_url($url,$comp); }
function home_url($path='/') { return 'http://genzone-test.local'.$path; }
function plugin_dir_url($file) { return home_url('/wp-content/mu-plugins/'); }
function add_action($hook,$fn,$prio=10) {}
function add_filter($hook,$fn,$prio=10,$accepted=1) {}
function get_post_meta($id,$key,$single=true) { return $GLOBALS['meta'][$id][$key] ?? ''; }
function get_post_thumbnail_id($id) { return $GLOBALS['covers'][$id] ?? 0; }
function get_the_title($post) { return $post->post_title; }
function get_the_date($fmt,$id) { return '2026-11-23'; }
function wp_attachment_is_image($id) { return in_array($id,array(100,101),true); }
function wp_get_attachment_url($id) { return 'http://genzone-test.local/wp-content/uploads/2026/11/'.$id.'.jpg'; }
function wp_get_upload_dir() { return array('baseurl'=>'http://genzone-test.local/wp-content/uploads'); }
function esc_url_raw($url,$allow=array()) { return $url; }
require dirname(__DIR__).'/wordpress/mu-plugins/genzone-media-editor-v15.php';

function article($id,$body) {
    return (object)array('ID'=>$id,'post_title'=>'Article '.$id,'post_name'=>'post-'.$id,
        'post_status'=>'publish','post_content'=>$body);
}
$cases=array(
    array(article(1,'<p>Solo testo</p>'),0,'Assente','Assente','Assente'),
    array(article(2,'<p>Testo</p><img src="legacy.jpg"><iframe src="https://www.youtube.com/embed/xyz"></iframe>'),50,
        'Esistente · diritti da verificare','Immagine presente · diritti da verificare',
        'Embed presente · pertinenza da verificare'),
    array(article(3,'<p>Vedi https://www.instagram.com/reel/example/</p>'),0,
        'Assente','Assente','Link social presente · da verificare'),
);
foreach ($cases as $case) {
    $GLOBALS['covers'][$case[0]->ID]=$case[1];
    $result=gzmedia_inventory_item($case[0]);
    foreach (array('cover','inline','video') as $i=>$key) {
        if ($result[$key]!==$case[$i+2]) {
            fwrite(STDERR,$key.' unexpected: '.$result[$key].PHP_EOL);
            exit(1);
        }
    }
}
$GLOBALS['meta'][4]=array(
    '_gzmedia_approved'=>'yes',
    '_gzmedia_source'=>'Photographer',
    '_gzmedia_license'=>'CC BY 4.0',
    '_gzmedia_alt'=>'Artist on stage',
    '_gzmedia_cover'=>100,
    '_gzmedia_inline'=>101,
    '_gzmedia_social'=>'https://www.instagram.com/p/example/',
    '_gzmedia_social_source'=>'Official artist post',
);
$GLOBALS['covers'][4]=100;
$result=gzmedia_inventory_item(article(4,'<p>Articolo</p>'));
foreach (array('cover'=>'Verificata V15','inline'=>'Verificata V15','video'=>'Verificato V15') as $key=>$expected) {
    if ($result[$key]!==$expected) {
        fwrite(STDERR,$key.' approved media not recognized'.PHP_EOL);
        exit(1);
    }
}
if (gzmedia_csv_safe('=HYPERLINK("danger")')[0] !== "'") {
    fwrite(STDERR,"CSV formula injection guard missing".PHP_EOL);
    exit(1);
}
echo "GENZONE V15 AUDIT: absent, old WordPress media, social links and approved media PASS".PHP_EOL;
