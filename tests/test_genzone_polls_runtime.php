<?php
/** Minimal offline tests of first-party GENZONE polls and data minimization. */
define('ABSPATH','/tmp/');
define('DAY_IN_SECONDS',86400);
$GLOBALS['metadata']=array();$GLOBALS['transient']=array();
function add_filter($hook,$call,$priority=10) {}
function add_action($hook,$call) {}
function register_rest_route($ns,$path,$params) {}
function wp_json_encode($s,$flags=0){return json_encode($s,$flags);}
function wp_slash($s){return addslashes($s);}
function sanitize_text_field($s){return trim(strip_tags($s));}
function esc_html($s){return htmlspecialchars((string)$s,ENT_QUOTES,'UTF-8');}
function esc_attr($s){return htmlspecialchars((string)$s,ENT_QUOTES,'UTF-8');}
function esc_url($s){return htmlspecialchars((string)$s,ENT_QUOTES,'UTF-8');}
function rest_url($p){return 'https://genzone.altervista.org/wp-json/'.$p;}
function wp_create_nonce($s){return 'test-nonce-'.$s;}
function wp_verify_nonce($token,$action){return $token===wp_create_nonce($action);}
function wp_salt($scope){return str_repeat('secret',12);}
function get_post_status($id){return in_array($id,array(1001,1002),true)?'publish':'draft';}
function get_post(){return (object)array('ID'=>1001);}
function is_singular($s){return $s==='post';}
function in_the_loop(){return true;}
function is_main_query(){return true;}
function add_post_meta($id,$key,$value,$unique){if(isset($GLOBALS['metadata'][$id][$key]))return false;$GLOBALS['metadata'][$id][$key]=stripslashes($value);return true;}
function get_post_meta($id,$key,$single){if(in_array($id,array(1001,1002),true)&&$key==='_gzbr_editorial_release')return 'approved-hmac';return $GLOBALS['metadata'][$id][$key]??'';}
function get_transient($key){return $GLOBALS['transient'][$key]??false;}
function set_transient($key,$value,$ttl){$GLOBALS['transient'][$key]=$value;return true;}
function delete_transient($key){unset($GLOBALS['transient'][$key]);}
function wp_cache_delete($key,$group){return true;}
function nocache_headers(){}
function rest_ensure_response($data){return $data;}
class WP_Error {public function __construct(public $code,public $message,public $data){}}
class WP_REST_Request {
 public function __construct(private $data){}
 public function get_json_params(){return $this->data;}
 public function get_param($key){return $this->data[$key]??null;}
}
class FakeWpdb {
 public $postmeta='postmeta';public $queryCount=0;
 public function prepare($sql,...$args) {return sprintf(str_replace(['%d','%s'],['%d',"'%s'"],$sql),...$args);}
 public function query($sql) {
   if(!preg_match("/post_id = (\\d+) AND meta_key = '([^']+)'/", $sql,$m))return false;
   $id=(int)$m[1];$key=$m[2];
   if(!isset($GLOBALS['metadata'][$id][$key]))return 0;
   $GLOBALS['metadata'][$id][$key]=(string)((int)$GLOBALS['metadata'][$id][$key]+1);
   $this->queryCount++;return 1;
 }
}
$GLOBALS['wpdb']=new FakeWpdb();
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-polls.php';
function insist($yes,$msg){if(!$yes){fwrite(STDERR,$msg."\n");exit(1);}}
$poll=array('question'=>'Quale contenuto di Amici vorresti leggere?', 'options'=>array('Backstage e curiosità','Musica e performance','Storie dei protagonisti'));
insist(gzbr_poll_validate($poll)!==false,'Valid editorial poll rejected');
insist(gzbr_poll_validate(array('question'=>'Una domanda abbastanza lunga','options'=>array('Ripetuta','Ripetuta')) )===false,'Duplicate answers accepted');
insist(gzbr_poll_validate(array('question'=>'Una domanda abbastanza lunga','options'=>array('<img src=x>','Buona')) )===false,'HTML injection accepted');
insist(gzbr_poll_install(1001,$poll),'Approved poll not stored');
insist(gzbr_poll_data(1001)===$poll,'Unicode round trip through real WordPress unslashing failed');
insist(!gzbr_poll_install(1001,$poll),'Double poll initialization accepted');
$out=gzbr_poll_in_article('<p>Articolo originale e verificato.</p>');
insist(strpos($out,'SONDAGGIO DELLA COMMUNITY')!==false,'Poll not embedded in article');
insist(strpos($out,'data-poll-counts=')!==false,'Poll count not presented');
insist(gzbr_poll_in_article($out)===$out,'Duplicate poll rendered');
$vote=new WP_REST_Request(array('post_id'=>1001,'choice'=>1,'ballot'=>str_repeat('b',32),'nonce'=>'test-nonce-gzbr_poll_1001'));
$fresh=gzbr_poll_state(new WP_REST_Request(array('post_id'=>1001)));
insist($fresh['ok']===true && count($fresh['counts'])===3 && $fresh['nonce']==='test-nonce-gzbr_poll_1001','Cached poll page refresh endpoint unavailable');
$first=gzbr_poll_vote($vote);
insist($first['ok']===true&&$first['counts'][1]===1&&!$first['already_voted'],'Valid vote failed');
$again=gzbr_poll_vote($vote);
insist($again['already_voted']===true&&$again['counts'][1]===1,'Duplicate ballot counted twice');
insist($GLOBALS['wpdb']->queryCount===1,'Unexpected database update count');
insist(gzbr_poll_install(1002,$poll),'Second independent poll not stored');
$other=new WP_REST_Request(array('post_id'=>1002,'choice'=>0,'ballot'=>str_repeat('b',32),'nonce'=>'test-nonce-gzbr_poll_1002'));
$second=gzbr_poll_vote($other);
insist($second['ok']===true&&$second['post_id']===1002&&!$second['already_voted']&&$second['counts'][0]===1,'Same browser cannot vote in different poll');
insist(gzbr_poll_vote($other)['already_voted']===true,'Second poll duplicate accepted');
insist(gzbr_poll_counts(1001,$poll['options'])===array(0,1,0),'Second poll contaminated first counts');
insist($GLOBALS['wpdb']->queryCount===2,'Independent ballots did not update exactly twice');
insist(strpos($out,'Sondaggio di intrattenimento')===false,'Unrequested poll disclaimer still present');
insist(gzbr_poll_state(new WP_REST_Request(array('post_id'=>1002)))['post_id']===1002,'Wrong poll identity in state response');
insist(gzbr_poll_markup(1001,$poll)!==gzbr_poll_markup(1001,$poll),'Radio groups collide across instances');
$bad=gzbr_poll_vote(new WP_REST_Request(array('post_id'=>1001,'choice'=>0,'ballot'=>str_repeat('b',32),'nonce'=>'wrong')));
insist($bad instanceof WP_Error,'Missing nonce accepted');
echo "GENZONE first-party polls: validation, rendering, stored votes, deduplication PASS\n";
