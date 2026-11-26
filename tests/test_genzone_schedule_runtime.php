<?php
define('ABSPATH',__DIR__);
function add_action($a,$b){}
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-scheduling.php';
$now=new DateTimeImmutable('2026-11-26 08:40:00',new DateTimeZone('Europe/Rome'));
assert(count(gzbr_rome_slots())===15);
if(!gzbr_parse_slot('2026-11-26T09:30:00',$now))throw new Exception('Valid future slot rejected');
foreach(array('2026-11-25T09:30:00','2026-11-27T09:30:00','2026-11-26T09:31:00','2026-11-26T08:00:00','2026-11-26T09:30:00Z') as $bad)
    if(gzbr_parse_slot($bad,$now))throw new Exception('Invalid slot accepted');
$summer=new DateTimeImmutable('2027-07-01 08:40:00',new DateTimeZone('Europe/Rome'));
if(gzbr_parse_slot('2027-07-01T09:30:00',$summer)->setTimezone(new DateTimeZone('UTC'))->format('H:i')!=='07:30')throw new Exception('DST error');
echo "NATIVE SCHEDULE DATE TESTS OK\n";

$state='draft';$gmt='0000-00-00 00:00:00';$event=false;$saved_args=array();
class WP_Error {public function __construct(...$args){}}
function is_wp_error($o){return $o instanceof WP_Error;}
function get_post_status($id){return $GLOBALS['state'];}
function has_post_thumbnail($id){return true;}
function get_date_from_gmt($date){return $date;}
function wp_update_post($data,$err=false){
    $GLOBALS['saved_args']=$data;
    $GLOBALS['state']=$data['post_status'];
    if(isset($data['post_date_gmt']) && !empty($data['edit_date']))$GLOBALS['gmt']=$data['post_date_gmt'];
    return $data['ID'];
}
function get_post($id){return (object)array('ID'=>(string)$id,'post_status'=>$GLOBALS['state'],'post_date_gmt'=>$GLOBALS['gmt']);}
function wp_next_scheduled($hook,$args){if($args!==array('42'))throw new Exception('Wrong exact ID type');return $GLOBALS['event'];}
function wp_clear_scheduled_hook($h,$a){$GLOBALS['event']=false;}
function wp_schedule_single_event($time,$h,$a,$error=false){$GLOBALS['event']=$time;return true;}
$slot=gzbr_parse_slot('2026-11-26T09:30:00',$now);
if(gzbr_set_future(42,$slot)!==true||empty($saved_args['edit_date'])||$gmt!=='2026-11-26 08:30:00'||$event!==$slot->getTimestamp())throw new Exception('Draft date/cron regression');
echo "DRAFT TRANSITION AND EXACT CRON ARG TEST PASSED\n";
