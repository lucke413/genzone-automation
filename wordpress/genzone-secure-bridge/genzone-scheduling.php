<?php
/** GENZONE native future scheduling; no general-purpose editing. */
if (!defined('ABSPATH')) exit;
function gzbr_rome_slots() {
    return array('09:30','10:15','11:00','11:45','12:30','13:15','14:00','14:45','15:30','16:15','17:30','18:30','19:30','20:30','21:30');
}
function gzbr_parse_slot($value, $now = null) {
    if (!is_string($value) || !preg_match('/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:00$/D',$value)) return false;
    $zone=new DateTimeZone('Europe/Rome');
    $at=DateTimeImmutable::createFromFormat('!Y-m-d\TH:i:s',$value,$zone);
    if (!$at || $at->format('Y-m-d\TH:i:s')!==$value || !in_array($at->format('H:i'),gzbr_rome_slots(),true)) return false;
    $now=$now instanceof DateTimeImmutable?$now->setTimezone($zone):new DateTimeImmutable('now',$zone);
    if ($at->format('Y-m-d')!==$now->format('Y-m-d') || $at->getTimestamp()-$now->getTimestamp()<120) return false;
    return $at;
}
function gzbr_today_scheduling_posts() {
    $zone=new DateTimeZone('Europe/Rome');$utc=new DateTimeZone('UTC');
    $start=new DateTimeImmutable('today',$zone);$end=$start->modify('+1 day');
    return get_posts(array('post_type'=>'post','post_status'=>array('publish','future'),
      'posts_per_page'=>16,'no_found_rows'=>true,'suppress_filters'=>true,
      'date_query'=>array(array('column'=>'post_date_gmt','after'=>$start->setTimezone($utc)->format('Y-m-d H:i:s'),
      'before'=>$end->setTimezone($utc)->modify('-1 second')->format('Y-m-d H:i:s'),'inclusive'=>true))));
}
function gzbr_pending_photo_conflict($cover,$inside) {
    if (($cover['media_id']??0)===($inside['media_id']??0) || ($cover['source_page']??'')===($inside['source_page']??'')) return true;
    $pending=get_posts(array('post_type'=>'post','post_status'=>'future','posts_per_page'=>501,'suppress_filters'=>true));
    if (count($pending)>500) return true;
    foreach($pending as $post) {
        foreach(array($cover,$inside) as $p) {
            $media=(int)$p['media_id'];$url=wp_get_attachment_url($media);
            if ((int)get_post_thumbnail_id($post->ID)===$media || ($url && strpos($post->post_content,$url)!==false) ||
                strpos($post->post_content,esc_url($p['source_page']))!==false) return true;
        }
    }
    return false;
}
function gzbr_scheduling_inventory(WP_REST_Request $request) {
    $rows=array();
    $zone=new DateTimeZone('Europe/Rome');
    foreach(gzbr_today_scheduling_posts() as $post) {
        $stamp=new DateTimeImmutable($post->post_date_gmt,new DateTimeZone('UTC'));
        $rows[]=array('id'=>(int)$post->ID,'slug'=>$post->post_name,'status'=>$post->post_status,
            'rome'=>$stamp->setTimezone($zone)->format('Y-m-d\TH:i:s'),
            'cron_registered'=>($post->post_status==='future' ? (bool)wp_next_scheduled('publish_future_post',array((int)$post->ID)):null));
    }
    $future=get_posts(array('post_type'=>'post','post_status'=>'future','posts_per_page'=>501,'suppress_filters'=>true));
    if(count($future)>500)return new WP_Error('gzbr_too_many_future','Inventario troppo grande.',array('status'=>409));
    $reserved=array();
    foreach($future as $post){
        $sources=array();
        preg_match_all('~https://commons\.wikimedia\.org/wiki/File:[^"<>\s]+~',$post->post_content,$m);
        foreach($m[0] as $src)if(gzbr_commons_source(html_entity_decode($src)))$sources[]=html_entity_decode($src);
        $reserved[]=array('slug'=>$post->post_name,'sources'=>array_values(array_unique($sources)));
    }
    return rest_ensure_response(array('ok'=>true,'rows'=>$rows,'pending'=>$reserved));
}
function gzbr_schedule_approved(WP_REST_Request $request) {
    return gzbr_publish_approved($request);
}
add_action('rest_api_init',static function(){
    register_rest_route('genzone-bridge/v1','/schedule-approved',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_schedule_approved'));
    register_rest_route('genzone-bridge/v1','/schedule-inventory',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_scheduling_inventory'));
});
