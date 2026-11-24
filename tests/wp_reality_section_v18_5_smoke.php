<?php
/** Safe PHP runtime regression: Reality & Talent draws only already-published relevant posts. */
define('ABSPATH',__DIR__);
class WP_Widget {}
function add_action(){return true;}
function add_shortcode(){return true;}
function add_filter(){return true;}
function sanitize_title($s){return trim(strtolower(preg_replace('/[^a-z0-9-]+/i','-',(string)$s)),'-');}
function shortcode_atts($defaults,$atts,$shortcode=''){return array_merge($defaults,(array)$atts);}
function get_category_by_slug($slug){return isset($GLOBALS['categories'][$slug])?(object)array('term_id'=>$GLOBALS['categories'][$slug]):false;}
function get_posts($args){
    if(isset($args['category__in']))return $GLOBALS['categorized_posts'];
    return $GLOBALS['all_posts'];
}
function esc_html($x){return htmlspecialchars((string)$x,ENT_QUOTES,'UTF-8');}
function esc_attr($x){return esc_html($x);}
function esc_url($x){return esc_html($x);}
function get_permalink($post){return 'https://genzone.altervista.org/'.$post->post_name.'/';}
function has_post_thumbnail($post){return false;}
function human_time_diff($a,$b){return '1 ora';}
function get_post_time($mode,$gmt,$post){return time()-3600;}
function current_time($type,$gmt=false){return time();}
function get_the_date($format,$post){return '2026-11-24T21:00:00+01:00';}
function get_the_title($post){return $post->post_title;}
function story($id,$slug,$date){
    return (object)array('ID'=>$id,'post_name'=>$slug,'post_status'=>'publish',
         'post_type'=>'post','post_date_gmt'=>$date,'post_title'=>$slug);
}
function yes($ok,$why){if(!$ok){fwrite(STDERR,"FAILED: $why\n");exit(1);}echo "PASS $why\n";}
require_once __DIR__.'/../wordpress/altervista-suite/genzone-site-setup.php';
$GLOBALS['categories']=array('reality-talent'=>3,'people-gossip'=>1);
$GLOBALS['all_posts']=array(
    story(40,'grande-fratello-vip-2026-valeria-marini-eliminata-televoto','2026-11-24 18:00:00'),
    story(41,'sanremo-giovani-2026-sei-finalisti-sara-sanremo-11-dicembre','2026-11-24 17:00:00'),
    story(42,'elodie-amici-ricordo-social-due-album-2027-tappe-tour','2026-11-24 16:00:00'),
    story(43,'ghosting-crush-non-risponde-messaggi-cosa-fare-consigli','2026-11-24 15:00:00'),
    story(44,'amici-di-scuola-consigli-amicizia','2026-11-24 14:00:00')
);
$GLOBALS['categorized_posts']=array();
$reality=gzav_topic_shortcode(array('category'=>'reality-talent'));
yes(substr_count($reality,'class="gzav-story"')===3,'3 cross-category verified Reality / talent stories displayed');
yes(strpos($reality,'grande-fratello')!==false && strpos($reality,'sanremo-giovani')!==false &&
    strpos($reality,'elodie-amici')!==false,'correct names included');
yes(strpos($reality,'ghosting-crush')===false && strpos($reality,'amici-di-scuola')===false,
    'unrelated gossip or ordinary friendship is not shown as Reality');
$GLOBALS['categorized_posts']=array($GLOBALS['all_posts'][0]);
$with_category=gzav_topic_shortcode(array('category'=>'reality-talent'));
yes(substr_count($with_category,'class="gzav-story"')===3,'same story not duplicated if correctly categorized');
$limit=gzav_topic_shortcode(array('category'=>'reality-talent','count'=>2));
yes(substr_count($limit,'class="gzav-story"')===2,'count is respected');
$GLOBALS['categorized_posts']=array($GLOBALS['all_posts'][3]);
$other=gzav_topic_shortcode(array('category'=>'people-gossip'));
yes(substr_count($other,'class="gzav-story"')===1 && strpos($other,'ghosting-crush')!==false,
    'other categories retain original behavior');
echo "REALITY SECTION SAFE RUNTIME TESTS ALL PASS\n";
