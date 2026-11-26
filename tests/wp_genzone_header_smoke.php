<?php
define('ABSPATH','/tmp/');
$GLOBALS['opts']=array();
function wp_parse_url($url,$component=-1){return $component<0?parse_url($url):parse_url($url,$component);}
function home_url($path){return 'https://genzone.altervista.org'.$path;}
function add_action(...$args){}
function add_filter(...$args){}
function add_shortcode(...$args){}
function get_option($key,$default=''){return $GLOBALS['opts'][$key]??$default;}
function esc_url_raw($url,$protocols=null){return $url;}
function esc_url($url){return htmlspecialchars($url,ENT_QUOTES,'UTF-8');}
function esc_html($str){return htmlspecialchars($str,ENT_QUOTES,'UTF-8');}
function esc_attr($str){return htmlspecialchars($str,ENT_QUOTES,'UTF-8');}
require __DIR__.'/../wordpress/mu-plugins/genzone-v18-polish.php';
function yes($ok,$why){if(!$ok){fwrite(STDERR,$why."\n");exit(1);}}
$all=gz18_social_links(true);
yes(substr_count($all,'<svg ')===5,'Must have exactly five icons');
yes(substr_count($all,'gz18-social-pending')===5 && strpos($all,'<a ')===false,'Unconfigured profiles must not be fake links');
$GLOBALS['opts']['genzone_instagram_official_url']='https://www.instagram.com/genzone/';
$GLOBALS['opts']['genzone_whatsapp_official_url']='https://whatsapp.com/channel/Example123';
$all=gz18_social_links(true);
yes(substr_count($all,'<svg ')===5 && substr_count($all,'<a ')===2,'Configured URLs must replace placeholders');
yes(strpos($all,'https://www.instagram.com/genzone/')!==false,'Configured Instagram missing');
yes(gz18_validate_social_url('facebook','https://evil.example/facebook')==='','Unsafe domain accepted');
yes(gz18_validate_social_url('whatsapp','https://whatsapp.com/send?phone=123')==='','Personal WhatsApp link accepted');
yes(gz18_validate_social_url('telegram','https://t.me/genzone')==='https://t.me/genzone','Telegram link rejected');
echo "GENZONE header social links: PASS\n";

yes(gz1811_social_compact_shortcode()===gz18_social_links(true),'Widget does not use central social configuration');

function get_permalink($id){return 'https://genzone.altervista.org/test-article/';}
function get_the_title($id){return 'Test article';}
$share=gz18_share_html(123);
yes(substr_count($share,'data-platform="Instagram"')===1 && substr_count($share,'data-platform="TikTok"')===1,'Separate Instagram and TikTok links missing');
yes(strpos($share,'Copia link per Instagram / TikTok')===false,'Combined share button remains');
yes(strpos($share,'href="https://www.instagram.com/"')!==false && strpos($share,'href="https://www.tiktok.com/"')!==false,'Social destination missing');
