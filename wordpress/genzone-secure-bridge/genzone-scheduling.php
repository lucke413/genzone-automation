<?php
/** GENZONE native future scheduling; no general-purpose editing. */
if (!defined('ABSPATH')) exit;
// Finale 16/12/2026: evening slots every 20 minutes, mirroring
// config/editions.json legacy_daily_slots_rome exactly. Daily ordinary
// cap stays 15 (gzbr_ordinary_count); slots are placements only.
function gzbr_rome_slots() {
    return array('09:30','10:15','11:00','11:45','12:30','13:15','14:00','14:45','15:30','16:15','17:30','17:50','18:10','18:30','18:50','19:10','19:30','19:50','20:10','20:30','20:50','21:10','21:30','21:50','22:10','22:30');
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
/** wp_update_post clears the zero GMT draft date unless edit_date is true.
 * The event uses the exact WP_Post ID argument, not a guessed serialization type. */
function gzbr_set_future($id,$at) {
    if (get_post_status($id)!=='draft'||!has_post_thumbnail($id))return new WP_Error('gzbr_schedule_not_ready','Bozza incompleta.',array('status'=>409));
    $gmt=$at->setTimezone(new DateTimeZone('UTC'))->format('Y-m-d H:i:s');
    $updated=wp_update_post(array('ID'=>$id,'post_status'=>'future','post_date_gmt'=>$gmt,
        'post_date'=>get_date_from_gmt($gmt),'edit_date'=>true),true);
    $post=get_post($id);
    if (is_wp_error($updated)||!$post||$post->post_status!=='future'||$post->post_date_gmt!==$gmt||!has_post_thumbnail($id)) {
        wp_update_post(array('ID'=>$id,'post_status'=>'draft'),true);
        return new WP_Error('gzbr_schedule_state','Stato/data non confermati: bozza preservata.',array('status'=>500,'post_id'=>$id));
    }
    $args=array($post->ID);$due=$at->getTimestamp();
    if ((int)wp_next_scheduled('publish_future_post',$args)!==$due) {
        wp_clear_scheduled_hook('publish_future_post',$args);
        $event=wp_schedule_single_event($due,'publish_future_post',$args,true);
        if (is_wp_error($event)||$event!==true||(int)wp_next_scheduled('publish_future_post',$args)!==$due) {
            wp_update_post(array('ID'=>$id,'post_status'=>'draft'),true);
            return new WP_Error('gzbr_schedule_cron','Evento cron non confermato: bozza preservata.',array('status'=>500,'post_id'=>$id));
        }
    }
    return true;
}
function gzbr_today_scheduling_posts() {
    $zone=new DateTimeZone('Europe/Rome');$utc=new DateTimeZone('UTC');
    $start=new DateTimeImmutable('today',$zone);$end=$start->modify('+1 day');
    return get_posts(array('post_type'=>'post','post_status'=>array('publish','future'),
      'posts_per_page'=>19,'no_found_rows'=>true,'suppress_filters'=>true,
      'date_query'=>array(array('column'=>'post_date_gmt','after'=>$start->setTimezone($utc)->format('Y-m-d H:i:s'),
      'before'=>$end->setTimezone($utc)->modify('-1 second')->format('Y-m-d H:i:s'),'inclusive'=>true))));
}
function gzbr_ordinary_count($posts) {
    return count(array_filter($posts,static function($post){return get_post_meta($post->ID,'_gzbr_publication_kind',true)!=='breaking';}));
}
function gzbr_pending_photo_conflict($cover,$inside) {
    if(!is_array($cover)||($inside!==null&&!is_array($inside)))return true;
    if($inside!==null && (($cover['media_id']??0)===($inside['media_id']??0) || (isset($cover['source_page'],$inside['source_page']) && $cover['source_page']===$inside['source_page'])))return true;
    $pending=get_posts(array('post_type'=>'post','post_status'=>'future','posts_per_page'=>501,'suppress_filters'=>true));
    if (count($pending)>500) return true;
    foreach($pending as $post) {
        foreach(array_filter(array($cover,$inside),'is_array') as $p) {
            $media=(int)$p['media_id'];$url=wp_get_attachment_url($media);
            if ((int)get_post_thumbnail_id($post->ID)===$media || ($url && strpos($post->post_content,$url)!==false) ||
                (!empty($p['source_page']) && strpos($post->post_content,esc_url($p['source_page']))!==false)) return true;
        }
    }
    return false;
}
function gzbr_scheduling_inventory(WP_REST_Request $request) {
    $rows=array();
    $zone=new DateTimeZone('Europe/Rome');
    foreach(gzbr_today_scheduling_posts() as $post) {
        $stamp=new DateTimeImmutable($post->post_date_gmt,new DateTimeZone('UTC'));
        $rows[]=array('id'=>(int)$post->ID,'slug'=>$post->post_name,'title'=>$post->post_title,'status'=>$post->post_status,'kind'=>get_post_meta($post->ID,'_gzbr_publication_kind',true)==='breaking'?'breaking':'ordinary',
            'rome'=>$stamp->setTimezone($zone)->format('Y-m-d\TH:i:s'),
            'cron_registered'=>($post->post_status==='future' ? (bool)wp_next_scheduled('publish_future_post',array($post->ID)):null));
    }
    $future=get_posts(array('post_type'=>'post','post_status'=>'future','posts_per_page'=>501,'suppress_filters'=>true));
    if(count($future)>500)return new WP_Error('gzbr_too_many_future','Inventario troppo grande.',array('status'=>409));
    $reserved=array();
    foreach($future as $post){
        $sources=array();
        preg_match_all('~https://commons\.wikimedia\.org/wiki/File:[^"<>\s]+~',$post->post_content,$m);
        foreach($m[0] as $src)if(gzbr_commons_source(html_entity_decode($src)))$sources[]=html_entity_decode($src);
        $reserved[]=array('id'=>(int)$post->ID,'slug'=>$post->post_name,'title'=>$post->post_title,'status'=>'future','sources'=>array_values(array_unique($sources)));
    }
    return rest_ensure_response(array('ok'=>true,'rows'=>$rows,'pending'=>$reserved));
}
/** Exact recovery of the already-created, signed X Factor dossier.
 * Never insert, delete, or rewrite an article. Reject any mismatched text/media. */
function gzbr_recover_xfactor(WP_REST_Request $request) {
    $d=$request->get_json_params();
    $slug='x-factor-2026-semifinale-26-novembre-sayf-quattro-finalisti';
    if (($d['slug']??'')!==$slug||($d['publication_authorized']??false)!==true||
        (new DateTimeImmutable('now',new DateTimeZone('Europe/Rome')))->format('Y-m-d')!=='2026-11-26')
        return new WP_Error('gzbr_recover_scope','Recupero fuori perimetro.',array('status'=>400));
    $matches=get_posts(array('name'=>$slug,'post_type'=>'post','post_status'=>array('draft','future','publish'),
        'posts_per_page'=>2,'suppress_filters'=>true));
    if(count($matches)!==1)return new WP_Error('gzbr_recover_count','Articolo non univoco.',array('status'=>409));
    $post=$matches[0];$id=(int)$post->ID;
    if($post->post_status==='publish')return rest_ensure_response(array('ok'=>true,'id'=>$id,'status'=>'publish','url'=>get_permalink($id)));
    if($post->post_status!=='draft'||get_post_meta($id,'_gzbr_signed_dossier',true)!=='1'||
        (int)$post->post_author!==(int)get_option('gzbr_author_id',0)||
        $post->post_title!==sanitize_text_field($d['title']??'')||
        $post->post_excerpt!==sanitize_textarea_field($d['excerpt']??'')||
        (int)get_post_thumbnail_id($id)!==245||
        get_post_meta(245,'_gzbr_commons_source',true)!=='https://commons.wikimedia.org/wiki/File:Studio_di_X_Factor_2020.jpg'||
        get_post_meta(246,'_gzbr_commons_source',true)!=='https://commons.wikimedia.org/wiki/File:Gooseneck_microphone_on_podium_with_stage_bokeh_lights_01.jpg'||
        get_post_meta(245,'_gzbr_media_verified',true)!=='yes'||get_post_meta(246,'_gzbr_media_verified',true)!=='yes')
        return new WP_Error('gzbr_recover_identity','Bozza o allegati non corrispondenti.',array('status'=>409));
    $inside=wp_get_attachment_url(246);
    if(!$inside||substr_count($post->post_content,$inside)!==1||strpos($post->post_content,'gzbr-photo-credits')===false)
        return new WP_Error('gzbr_recover_content','Foto o attribuzioni mancanti.',array('status'=>409));
    $expected='';
    foreach(($d['sections']??array()) as $block) {
        $tag=($block['type']??'')==='paragraph'?'p':($block['type']??'');
        if(!in_array($tag,array('p','h2','h3'),true))return new WP_Error('gzbr_recover_blocks','Blocchi non validi.',array('status'=>400));
        $expected.='<'.$tag.'>'.gzbr_inline_emphasis($block['text']).'</'.$tag.'>';
    }
    $actual=preg_replace('~<figure\b[^>]*class="[^"]*genzone-licensed-photo[^"]*"[^>]*>.*?</figure>~s','',$post->post_content,1);
    $actual=preg_replace('~<details\b[^>]*class="gzbr-photo-credits"[^>]*>.*?</details>~s','',$actual,1);
    $plain=static function($value){return trim(preg_replace('/\s+/u',' ',html_entity_decode(wp_strip_all_tags($value),ENT_QUOTES,'UTF-8')));};
    // Reconcile only this uniquely identified signed draft, using the approved dossier.
    // Never change a published post, duplicate it, or replace a different poll.
    $poll=gzbr_poll_validate($d['poll']??null);
    $stored=json_decode(get_post_meta($id,'_gzbr_poll',true),true);
    if(!$poll || $poll!==$stored)
        return new WP_Error('gzbr_recover_poll','Sondaggio non corrispondente.',array('status'=>409));
    if($plain($actual)!==$plain($expected)){
        foreach(array('facts_checked','primary_sources_verified','original_text_approved','media_rights_approved','title_checked','editor_approved') as $flag)
            if(($d['review'][$flag]??false)!==true)return new WP_Error('gzbr_recover_review','Verifica mancante.',array('status'=>409));
        if(!preg_match('~<figure\\b[^>]*class="[^"]*genzone-licensed-photo[^"]*"[^>]*>.*?</figure>~s',$post->post_content,$figure) ||
           !preg_match('~<details\\b[^>]*class="gzbr-photo-credits"[^>]*>.*?</details>~s',$post->post_content,$credits))
            return new WP_Error('gzbr_recover_markup','Markup originale non verificato.',array('status'=>409));
        $first=strpos($expected,'</p>');$second=$first===false?false:strpos($expected,'</p>',$first+4);
        if($second===false)return new WP_Error('gzbr_recover_blocks','Paragrafi mancanti.',array('status'=>409));
        $new=substr_replace($expected,$figure[0],$second+4,0).$credits[0];
        $saved=wp_update_post(array('ID'=>$id,'post_content'=>wp_slash(wp_kses_post($new))),true);
        if(is_wp_error($saved)||get_post_status($id)!=='draft')return new WP_Error('gzbr_recover_save','Ripristino non confermato.',array('status'=>500));
        $stored_content=get_post($id)->post_content;
        $stored_content=str_replace(array($figure[0],$credits[0]),'', $stored_content);
        if($plain($stored_content)!==$plain($expected))return new WP_Error('gzbr_recover_text','Testo ripristinato non verificato; bozza conservata.',array('status'=>409));
    }
    $cat=get_category_by_slug('reality-talent');
    if(!$cat||!has_category((int)$cat->term_id,$id))return new WP_Error('gzbr_recover_category','Categoria non corrispondente.',array('status'=>409));
    if(gzbr_ordinary_count(gzbr_today_scheduling_posts())>=15)return new WP_Error('gzbr_daily_limit','Limite quotidiano raggiunto.',array('status'=>409));
    update_post_meta($id,'_gzbr_editorial_release','approved-hmac');
    update_post_meta($id,'_gzbr_social_canonical','[]');
    $local=current_time('mysql');$utc=current_time('mysql',true);
    $ok=wp_update_post(array('ID'=>$id,'post_status'=>'publish','post_date'=>$local,'post_date_gmt'=>$utc,'edit_date'=>true),true);
    if(is_wp_error($ok)||get_post_status($id)!=='publish')return new WP_Error('gzbr_recover_release','Pubblicazione non confermata.',array('status'=>500));
    return rest_ensure_response(array('ok'=>true,'id'=>$id,'status'=>'publish','url'=>get_permalink($id)));
}
/** Signed fallback for overdue GENZONE future posts only; never publish early. */
function gzbr_release_due_future(WP_REST_Request $request) {
    $ids=array();
    foreach(gzbr_today_scheduling_posts() as $post) {
        if($post->post_status!=='future'||get_post_meta($post->ID,'_gzbr_editorial_release',true)!=='approved-hmac')continue;
        if(strtotime($post->post_date_gmt.' GMT')>time()||!has_post_thumbnail($post->ID))continue;
        if(!gzbr_focus_prepare_future($post->ID))continue;
        check_and_publish_future_post($post->ID);
        if(get_post_status($post->ID)!=='publish')return new WP_Error('gzbr_due_failed','Pubblicazione programmata non confermata.',array('status'=>500));
        $ids[]=(int)$post->ID;
    }
    return rest_ensure_response(array('ok'=>true,'published_ids'=>$ids));
}
function gzbr_schedule_approved(WP_REST_Request $request) {
    return gzbr_publish_approved($request);
}
add_action('rest_api_init',static function(){
    register_rest_route('genzone-bridge/v1','/schedule-approved',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_schedule_approved'));
    register_rest_route('genzone-bridge/v1','/schedule-inventory',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_scheduling_inventory'));
    register_rest_route('genzone-bridge/v1','/recover-xfactor',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_recover_xfactor'));
    register_rest_route('genzone-bridge/v1','/release-due-future',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_release_due_future'));
});
