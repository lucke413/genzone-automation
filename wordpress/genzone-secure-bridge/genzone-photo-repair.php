<?php
/** Restricted, one-purpose repair of the six known duplicate photographs. */
if (!defined('ABSPATH')) { exit; }
function gzbr_duplicate_photo_repair(WP_REST_Request $request) {
    $p=$request->get_json_params();
    $allowed=array(
        'grande-fratello-vip-2026-valeria-marini-eliminata-televoto:cover' => 'valeria-marini-festival-venezia-2026.jpg',
        'grande-fratello-vip-2026-valeria-marini-eliminata-televoto:inside' => 'valeria-marini-festival-venezia-2026-02.jpg',
        'elodie-show-2027-date-tour-come-prepararsi:inside' => 'elodie-foto-reale-2022.jpg',
        'ghosting-crush-non-risponde-messaggi-cosa-fare-consigli:inside' => 'cyberbullismo-chat-smartphone-mano.jpg',
        'tiktok-ai-2026-riconoscere-video-generati-intelligenza-artificiale:inside' => 'cyberbullismo-chat-schermo-smartphone.jpg',
        'youtube-guarda-piu-tardi-organizzare-video-salvati:inside' => 'cyberbullismo-chat-schermo-smartphone.jpg',
    );
    $slug=$p['slug']??''; $role=$p['role']??''; $old=$p['old_file']??'';
    if (!is_string($slug)||!is_string($role)||!isset($allowed[$slug.':'.$role])||$allowed[$slug.':'.$role]!==$old)
        return new WP_Error('gzbr_repair_scope','Correzione fuori perimetro.',array('status'=>400));
    $post=get_post((int)($p['post_id']??0));
    if (!$post || $post->post_name!==$slug || $post->post_type!=='post' || $post->post_status!=='publish' ||
        get_post_meta($post->ID,'_gzbr_editorial_release',true)!=='approved-hmac')
        return new WP_Error('gzbr_repair_target','Articolo pubblicato non corrispondente.',array('status'=>409));
    $id=(int)$post->ID; $content=$post->post_content;
    $oldsource=$p['old_source']??'';
    if (!gzbr_commons_source($oldsource))
        return new WP_Error('gzbr_repair_source','Fonte precedente non valida.',array('status'=>400));
    $oldurl='https://genzone.altervista.org/wp-content/uploads/2026/11/'.$old;
    if ($role==='cover') {
        if (wp_get_attachment_url(get_post_thumbnail_id($id))!==$oldurl)
            return new WP_Error('gzbr_repair_changed','Copertina cambiata.',array('status'=>409));
    } else {
        if (substr_count($content,$oldurl)!==1)
            return new WP_Error('gzbr_repair_changed','Foto interna non univoca.',array('status'=>409));
    }
    // Only the existing credits disclosure may be changed; require exact old source once.
    if (!preg_match('~<details\\b[^>]*class="gzbr-photo-credits"[^>]*>.*?</details>~s',$content,$m))
        return new WP_Error('gzbr_repair_credits','Crediti originali non trovati.',array('status'=>409));
    $credits=$m[0];
    $pattern='~<a\\b[^>]*href="'.preg_quote(esc_url($oldsource),'~').'"[^>]*>[^<]*</a>\\s*·\\s*<a\\b[^>]*>[^<]*</a>~u';
    if (preg_match_all($pattern,$credits)!==1)
        return new WP_Error('gzbr_repair_credits','Attribuzione originale non univoca.',array('status'=>409));
    if (($p['mode']??'')==='check')
        return rest_ensure_response(array('ok'=>true,'post_id'=>$id,'role'=>$role,'mode'=>'check'));
    if (($p['mode']??'')!=='apply')
        return new WP_Error('gzbr_repair_mode','Modalità non ammessa.',array('status'=>400));
    $photo=$p['photo']??array();
    $url=gzbr_image($photo);$media=$photo['media_id']??0;
    if (!$url || !gzbr_attribution($photo) || $url===$oldurl ||
        get_post_meta($media,'_gzbr_commons_source',true)!==$photo['source_page'] ||
        get_post_meta($media,'_gzbr_commons_license',true)!==$photo['license'] ||
        get_post_meta($media,'_gzbr_media_verified',true)!=='yes')
        return new WP_Error('gzbr_repair_media','Nuovo allegato non verificato.',array('status'=>400));
    $updatedcredits=preg_replace_callback($pattern,static function()use($photo){return gzbr_attribution($photo);},$credits,1);
    $updated=str_replace($credits,$updatedcredits,$content);
    if ($role==='inside') {
        $count=0;
        $updated=preg_replace_callback('~<figure\\b[^>]*class="[^"]*genzone-licensed-photo[^"]*"[^>]*>.*?</figure>~s',static function($match)use($oldurl,$url,$photo,&$count){
            if (strpos($match[0],$oldurl)===false)return $match[0];
            $count++;
            $new=str_replace($oldurl,esc_url($url),$match[0]);
            return preg_replace_callback('~\\balt="[^"]*"~',static function()use($photo){return 'alt="'.esc_attr($photo['alt']).'"';},$new,1);
        },$updated);
        if ($count!==1)return new WP_Error('gzbr_repair_figure','Figura originale non univoca.',array('status'=>409));
    }
    // Keep original content and thumbnail for rollback, once per role.
    add_post_meta($id,'_gzbr_duplicate_repair_backup_'.$role,array('content'=>$content,'thumbnail'=>get_post_thumbnail_id($id)),true);
    $saved=wp_update_post(array('ID'=>$id,'post_content'=>wp_slash($updated)),true);
    if (is_wp_error($saved))return $saved;
    if ($role==='cover') {
        set_post_thumbnail($id,$media);
        if ((int)get_post_thumbnail_id($id)!==$media) {
            wp_update_post(array('ID'=>$id,'post_content'=>wp_slash($content)));
            return new WP_Error('gzbr_repair_thumbnail','Copertina non aggiornata.',array('status'=>500));
        }
        update_post_meta($id,'_gzbr_photo_credit',$photo['credit']);
        update_post_meta($id,'_gzbr_photo_license',$photo['license']);
    }
    clean_post_cache($id);
    return rest_ensure_response(array('ok'=>true,'post_id'=>$id,'role'=>$role,'new_url'=>$url));
}
add_action('rest_api_init',static function(){
    register_rest_route('genzone-bridge/v1','/repair-duplicate-photo',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_duplicate_photo_repair'));
});
