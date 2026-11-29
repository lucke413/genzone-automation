<?php
define('ABSPATH',__DIR__);
function add_action(...$args){}
function add_filter(...$args){}
function get_post($id){return (object)['post_type'=>'post','post_status'=>$id===10?'draft':'publish','post_password'=>''];}
function wp_parse_url($url){return parse_url($url);}
function home_url($path){return 'https://genzone.altervista.org'.$path;}
class WP_Error {public function __construct(public $code,$message,$data){}}
class Reply {public function __construct(public $data){} public function header($key,$value){}}
function rest_ensure_response($data){return new Reply($data);}
class Db {public $options='options',$last_error='',$n=0;function prepare($q,...$args){return $q;}function query($q){$this->n++;return 1;}function get_var($q){return $this->n;}}
class Req extends ArrayObject {public $method='GET',$origin='https://genzone.altervista.org';function get_method(){return $this->method;}function get_header($key){return $key==='origin'?$this->origin:'1';}}
require __DIR__.'/../wordpress/altervista-suite/genzone-article-readings.php';
function expect($value){if (!$value) exit(1);}
$wpdb=new Db();$r=new Req(['id'=>2]);
expect(gzav_readings_request($r)->data['count']===0);
$r->method='POST';expect(gzav_readings_request($r)->data['count']===1);
$r->origin='https://example.org';expect(gzav_readings_request($r)->code==='origin');
$r['id']=10;expect(gzav_readings_request($r)->code==='missing');
$card='<div class="pz-sidebar-panel"><span class="pz-sidebar-tag">POP FACT ✦</span><h2>Non perderti il meglio.</h2><p>Musica, look, creator, quiz e tutte le novità del momento.</p></div>';
expect(gzav_remove_pop_fact('before'.$card.'after')==='beforeafter');
$other=str_replace('Non perderti il meglio.','Ultime notizie',$card);
expect(gzav_remove_pop_fact($other)===$other);
