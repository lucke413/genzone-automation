<?php
define('ABSPATH',__DIR__);
function add_action($a,$b){}
function add_filter($a,$b,$c=10){}
function get_post_thumbnail_id($id){return 11;}
function get_post_meta($id,$key,$single){return $GLOBALS['meta'][$id][$key]??'';}
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-real-cover.php';
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-publication.php';
$meta=array(10=>array('_gzbr_editorial_release'=>'approved-hmac','_gzbr_media_mode'=>'editorial_graphic'),11=>array('_gzbr_graphic_slug'=>'a-story','_gzbr_media_verified'=>'yes'));
$post=(object)array('ID'=>10,'post_type'=>'post','post_status'=>'future','post_name'=>'a-story');
if(gzbr_real_cover_target($post)!==11)throw new Exception('Original scheduled graphic not recognized');
$post->post_status='publish';
if(gzbr_real_cover_target($post)!==11)throw new Exception('Original published graphic not recognized');
$post->post_name='other';
if(gzbr_real_cover_target($post)!==false)throw new Exception('Cross-article graphic accepted');
$post->post_name='a-story';$post->post_status='draft';
if(gzbr_real_cover_target($post)!==false)throw new Exception('Draft outside scope accepted');
$lic=gzbr_photo_licenses();
if($lic['CC BY-SA 2.0']!=='https://creativecommons.org/licenses/by-sa/2.0/'||$lic['CC0']!=='https://creativecommons.org/publicdomain/zero/1.0/'||isset($lic['CC BY-NC 4.0']))throw new Exception('Invalid license expansion');
echo "REAL COVER SCOPE AND LICENSE TESTS OK\n";

$post=(object)array('ID'=>533,'post_type'=>'post','post_status'=>'publish','post_name'=>'uomini-donne-lara-andrea-fabio-puntata-2-dicembre');
if(gzbr_rejected_cover_scope($post,549)!==false)throw new Exception('Rejected-cover repair accepted a mismatching attachment');
