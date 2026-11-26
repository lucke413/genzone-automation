<?php
define('ABSPATH','/tmp/');
function add_filter(...$args){}
function add_action(...$args){}
function wp_parse_url($url,$component=-1){return parse_url($url,$component);}
function home_url($path){return 'https://genzone.altervista.org'.$path;}
function esc_attr($s){return htmlspecialchars($s,ENT_QUOTES,'UTF-8');}
function is_singular($type){return $type==='post';}
require __DIR__.'/../wordpress/altervista-suite/genzone-consent-editorial.php';
function yes($ok,$message){if(!$ok){fwrite(STDERR,$message."\n");exit(1);}}
$attrs=gz189_gate_inline(array('id'=>'gzbr-social-script-js-after'));
yes($attrs['type']==='text/plain' && $attrs['data-iub-purposes']==='3,5','Bridge code must not execute without Iubenda');
yes(gz189_gate_inline(array('id'=>'other'))===array('id'=>'other'),'Unrelated script altered');
$tag=gz189_gate_media_tag('<script type="text/javascript" src="https://genzone.altervista.org/media.js" id="gzmedia-script-js"></script>','gzmedia-script','https://genzone.altervista.org/media.js');
yes(strpos($tag,' type="text/plain"')!==false && strpos($tag,' src=')===false && strpos($tag,'data-suppressedsrc=')!==false,'Media script loads before consent');
$frame=gz189_gate_iframes('<iframe src="https://www.tiktok.com/player/v1/123" title="video"></iframe>');
yes(strpos($frame,' src="about:blank"')!==false && strpos($frame,' src="https://')===false && strpos($frame,'data-suppressedsrc=')!==false,'Provider iframe active before consent');
yes(gz189_gate_iframes('<iframe src="https://example.org/local"></iframe>')==='<iframe src="https://example.org/local"></iframe>','Unrelated iframe altered');
yes(gz189_category_slugs('grande-fratello-vip-2026')===array('reality-talent'),'Reality category not matched');
yes(gz189_category_slugs('tiktok-live-fest-2026-creator')===array('creator-social'),'Creator category not matched');
yes(gz189_category_slugs('consigli-per-amici')===array(),'Generic friends incorrectly classified');
echo "GENZONE consent and editorial repair: PASS\n";

yes(gz189_category_slugs('moda-leggere-etichette-lavaggio-capi-preferiti')===array('moda'),'Fashion category not matched');
yes(gz189_category_slugs('cozy-chic-inverno-2026-outfit-capi-gia-nell-armadio')===array('moda'),'Existing fashion not matched');
