<?php
/** Minimal WordPress function stubs for actual GENZONE social renderer unit test. */
define('ABSPATH','/tmp/');
function wp_parse_url($s,$component=-1){return $component<0?parse_url($s):parse_url($s,$component);}
function add_shortcode($tag,$fn){}
function add_action($hook,$callback){}
function add_filter($hook,$callback,$priority=10){}
function shortcode_atts($defaults,$atts,$tag){return array_merge($defaults,$atts);}
function sanitize_text_field($s){return strip_tags($s);}
function esc_attr($s){return htmlspecialchars((string)$s,ENT_QUOTES,'UTF-8');}
function esc_html($s){return htmlspecialchars((string)$s,ENT_QUOTES,'UTF-8');}
function esc_url($s){return htmlspecialchars((string)$s,ENT_QUOTES,'UTF-8');}
function is_singular($type){return $type==='post';}
function in_the_loop(){return true;}
function is_main_query(){return true;}
function get_queried_object_id(){return 61;}
function get_post(){return (object)array('ID'=>61);}
function get_post_meta($id,$name,$single){
    if ($id!==61) return '';
    if ($name==='_gzbr_editorial_release') return 'approved-hmac';
    if ($name==='_gzbr_social_canonical') return json_encode(array(
        array('provider'=>'instagram','url'=>'https://www.instagram.com/p/DgC3NffiKGN/',
            'title'=>'Foto ufficiali pubblicate da Samurai Jay')
    ));
    return '';
}
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-social-embeds.php';
function insist($condition,$why){if(!$condition){fwrite(STDERR,$why."\n");exit(1);}}
$a=gzbr_social_parse('instagram','https://www.instagram.com/p/DgC3NffiKGN/');
insist(is_array($a)&&$a['id']==='DgC3NffiKGN','Instagram parser failed on exact post');
$b=gzbr_social_parse('tiktok','https://www.tiktok.com/@creator.official/video/7551234567890123456');
insist(is_array($b)&&$b['id']==='7551234567890123456','TikTok native video parser failed');
insist(gzbr_social_parse('instagram','https://evil.example.com/p/DgC3NffiKGN/')===false,'Wrong Instagram domain accepted');
$rendered=gzbr_social_shortcode(array('provider'=>'instagram','url'=>'https://www.instagram.com/p/DgC3NffiKGN/','title'=>'Foto della coppia Samurai Jay e Isobel'));
insist(strpos($rendered,'data-gz-id="DgC3NffiKGN"')!==false,'Missing original Instagram post ID in HTML');
insist(strpos($rendered,'gzbr-social-stage')!==false,'Missing inline Instagram container');
insist(strpos($rendered,'Carica il post Instagram qui')===false,'Unexpected click-to-load consent button');
$html='<p>Primo paragrafo</p><p>Secondo paragrafo</p><p>Terzo paragrafo</p><p>Ultimo paragrafo</p>';
$added=gzbr_social_from_signed_meta($html);
insist(strpos($added,'data-gz-id="DgC3NffiKGN"')!==false,'Missing Instagram markup injected from verified metadata');
insist(strpos($added,'gzbr-social-stage')!==false,'Missing automatic inline player container');
insist(gzbr_social_from_signed_meta($added)===$added,'Duplicate player on repeated the_content filtering');
$hero=gzbr_exact_story_social_hero('<img src="archive.jpg">',61);
insist(strpos($hero,'gzbr-social-hero')!==false,'Official couple post not promoted to hero');
insist(strpos($hero,'data-gz-id="DgC3NffiKGN"')!==false,'Hero lacks exact Instagram post');
insist(strpos($hero,'archive.jpg')===false,'Archive photo was not replaced in article hero');
insist(gzbr_exact_story_social_hero('<img src="unrelated.jpg">',62)==='<img src="unrelated.jpg">','Other articles modified');
insist(gzbr_social_from_signed_meta($html)===$html,'Double Instagram embed after hero rendering');
$oldNote='<h2>Le immagini di questo articolo</h2><p>Le fotografie presenti in questa pagina ritraggono Samurai Jay durante il Festival di Sanremo 2026, alcuni mesi prima. <strong>Non sono immagini di Samurai Jay insieme a Isobel</strong>.</p>';
$updatedNote=gzbr_pilot_media_explanation($oldNote);
insist(strpos($updatedNote,'Le fotografie presenti in questa pagina')===false,'Outdated explanation not replaced');
insist(strpos($updatedNote,'Le immagini autentiche della coppia')!==false,'Original couple photography explanation missing');
insist(strpos($updatedNote,'Foto originali e immagini di repertorio')!==false,'Editorial section title not updated');
echo "GENZONE Instagram and TikTok official renderer runtime: PASS\n";

$yt=gzbr_social_parse('youtube','https://www.youtube.com/watch?v=bCKEJrYKkFs');
insist(is_array($yt)&&$yt['id']==='bCKEJrYKkFs','YouTube exact video accepted');
insist(gzbr_social_parse('youtube','https://www.youtube.com/watch?v=bCKEJrYKkFs&other=1')===false,'Unexpected query rejected');
