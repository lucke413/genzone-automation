<?php
define('ABSPATH',__DIR__);
define('GZBR_HOST','genzone.altervista.org');
function add_action(...$a){}
function wp_get_attachment_url($id){return 'https://genzone.altervista.org/wp-content/uploads/cover.jpg';}
function wp_parse_url($u,$part=-1){return parse_url($u,$part);}
function get_post_type($id){return 'attachment';}
function get_post_mime_type($id){return 'image/jpeg';}
function wp_attachment_is_image($id){return true;}
function sanitize_text_field($v){return trim($v);}
$GLOBALS['meta']=array('_gzbr_graphic_slug'=>'genzone-12345678','_gzbr_graphic_title'=>'Titolo editoriale originale di prova','_gzbr_graphic_category'=>'moda','_gzbr_graphic_sha256'=>str_repeat('a',64),'_gzbr_media_verified'=>'yes');
function get_post_meta($id,$k,$single){return $GLOBALS['meta'][$k]??'';}
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-original-graphic.php';
function yes($x,$msg){if(!$x)throw new Exception($msg);}
$p=array('media_kind'=>'editorial_graphic','slug'=>'genzone-12345678','title'=>'Titolo editoriale originale di prova','category_slug'=>'moda','sha256'=>str_repeat('a',64));
yes(gzbr_graphic_identity($p),'valid identity');
yes(!gzbr_graphic_identity(array_merge($p,array('category_slug'=>'unknown'))),'category rejected');
yes(!gzbr_graphic_identity(array_merge($p,array('slug'=>'../bad'))),'bad slug rejected');
yes(gzbr_graphic_bytes(array_merge($p,array('content_base64'=>base64_encode('not jpeg'))))===false,'invalid image rejected');
$cover=array('media_id'=>12,'media_kind'=>'editorial_graphic','sha256'=>$p['sha256']);
yes(gzbr_graphic_ready($cover,$p),'matching stored graphic');
yes(!gzbr_graphic_ready($cover,array_merge($p,array('slug'=>'another-story'))),'cross article graphic rejected');
$GLOBALS['meta']['_gzbr_commons_source']='https://commons.wikimedia.org/wiki/File:Example.jpg';
yes(!gzbr_graphic_ready($cover,$p),'cannot label Commons as own graphic');
echo "GENZONE ORIGINAL GRAPHIC SECURITY TESTS PASSED\n";
