<?php
define('ABSPATH',__DIR__);
define('WPSEO_VERSION','test');
function add_action(...$args){}
function remove_accents($s){return strtr($s,array('à'=>'a','è'=>'e','é'=>'e','ì'=>'i','ò'=>'o','ù'=>'u','À'=>'A','È'=>'E'));}
function strip_shortcodes($s){return $s;}
function wp_slash($s){return $s;}
$meta=array();
function get_post_meta($id,$key,$single=false){$v=$GLOBALS['meta'][$id][$key]??array();return $single?($v[0]??''):$v;}
function add_post_meta($id,$key,$value,$unique=false){if($unique&&isset($GLOBALS['meta'][$id][$key]))return false;$GLOBALS['meta'][$id][$key][]=$value;return true;}
function update_post_meta($id,$key,$value,$previous=''){$GLOBALS['meta'][$id][$key]=array($value);return true;}
function get_post($id){return (object)array('ID'=>$id,'post_type'=>'post','post_title'=>'MasterChef Italia 15: le novità','post_content'=>'<p>MasterChef Italia 15 torna. MasterChef Italia 15 in TV.</p>');}
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-focus-keywords.php';
function require_true($v,$msg){if(!$v)throw new Exception($msg);}
$p=gzbr_focus_provider();require_true($p['meta']==='_yoast_wpseo_focuskw','Wrong provider field');
$k=gzbr_focus_derive('MasterChef Italia 15: le novità','MasterChef Italia 15 torna. MasterChef Italia 15 in TV.');
require_true($k==='MasterChef Italia 15','Wrong deterministic keyword');
require_true(gzbr_focus_valid('X Factor','X Factor: novità','X Factor torna.'),'Short proper name denied');
require_true(!gzbr_focus_valid('Grande Fratello','MasterChef Italia','MasterChef Italia torna.'),'Unrelated keyword accepted');
require_true(!gzbr_focus_valid('come fare','Come fare una cosa','come fare'),'Generic phrase accepted');
require_true(gzbr_focus_store_missing(1,$k,$p),'Initial write not verified');
require_true(gzbr_focus_post_ready(1),'Stored keyword not verified');
require_true(!gzbr_focus_store_missing(1,'MasterChef Italia',$p),'Existing keyword overwritten');
require_true(gzbr_focus_existing(1,$p)===$k,'Existing keyword lost');
$GLOBALS['meta'][2][$p['meta']]=array('');
require_true(gzbr_focus_store_missing(2,$k,$p),'Empty metadata not repaired');
echo "SEO FOCUS PHP RUNTIME TESTS PASSED\n";
