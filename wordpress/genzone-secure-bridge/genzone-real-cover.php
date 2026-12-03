<?php
/** Restricted replacement of signed original graphics by verified Commons photographs.
 * Never creates/reposts/deletes articles, never accepts arbitrary post content.
 */
if(!defined('ABSPATH'))exit;
function gzbr_real_cover_target($post) {
    if(!$post || $post->post_type!=='post'||!in_array($post->post_status,array('publish','future'),true)
        || get_post_meta($post->ID,'_gzbr_editorial_release',true)!=='approved-hmac')return false;
    $old=(int)get_post_thumbnail_id($post->ID);
    if(!$old||get_post_meta($old,'_gzbr_graphic_slug',true)!==$post->post_name
        ||get_post_meta($post->ID,'_gzbr_media_mode',true)!=='editorial_graphic'
        ||get_post_meta($old,'_gzbr_media_verified',true)!=='yes')return false;
    return $old;
}
function gzbr_real_cover_inventory(WP_REST_Request $request) {
    $rows=array();
    // Bounded newest signed original graphics, including already published posts.
    $posts=get_posts(array('post_type'=>'post','post_status'=>array('publish','future'),'posts_per_page'=>100,
        'meta_key'=>'_gzbr_media_mode','meta_value'=>'editorial_graphic','orderby'=>'date','order'=>'DESC','suppress_filters'=>true));
    foreach($posts as $post) {
        $old=gzbr_real_cover_target($post);
        if($old)$rows[]=array('post_id'=>(int)$post->ID,'slug'=>$post->post_name,'status'=>$post->post_status,
            'title'=>$post->post_title,'old_media_id'=>$old,'date_gmt'=>$post->post_date_gmt);
    }
    return rest_ensure_response(array('ok'=>true,'rows'=>$rows,'capped'=>count($posts)>=100));
}
function gzbr_replace_original_cover(WP_REST_Request $request) {
    $p=$request->get_json_params();
    if(!is_array($p)||!is_int($p['post_id']??null)||!is_int($p['old_media_id']??null)||
        !is_string($p['slug']??null)||!preg_match('/^[a-z0-9]+(?:-[a-z0-9]+)*$/D',$p['slug']))return new WP_Error('gzbr_cover_input','Dossier non valido.',array('status'=>400));
    $post=get_post($p['post_id']);
    if(!$post||$post->post_name!==$p['slug']||gzbr_real_cover_target($post)!==$p['old_media_id'])
        return new WP_Error('gzbr_cover_changed','Copertina originale non corrispondente; nessuna modifica.',array('status'=>409));
    $id=(int)$post->ID;
    $old=$p['old_media_id'];
    $pattern='~<span class="gzbr-original-cover-credit">[^<]+</span>~u';
    if(preg_match_all($pattern,$post->post_content)!==1)
        return new WP_Error('gzbr_cover_credit','Attribuzione originale non univoca.',array('status'=>409));
    if(($p['mode']??'')==='check')return rest_ensure_response(array('ok'=>true,'post_id'=>$id,'old_media_id'=>$old));
    if(($p['mode']??'')!=='apply')return new WP_Error('gzbr_cover_mode','Modalità non valida.',array('status'=>400));
    $photo=$p['photo']??array();
    $url=gzbr_image($photo);$media=$photo['media_id']??0;
    $credit=is_array($photo)?gzbr_attribution($photo):'';
    if(!$url||!$credit||$media===$old||
        get_post_meta($media,'_gzbr_commons_source',true)!==$photo['source_page']||
        get_post_meta($media,'_gzbr_commons_license',true)!==$photo['license']||
        get_post_meta($media,'_gzbr_commons_credit',true)!==sanitize_text_field($photo['credit'])||
        get_post_meta($media,'_gzbr_media_verified',true)!=='yes'||
        get_post_mime_type($media)!=='image/jpeg')
        return new WP_Error('gzbr_cover_photo','Foto non verificata.',array('status'=>400));
    // Reject use in any other published or future post; do not rely solely on client inventory.
    $other=get_posts(array('post_type'=>'post','post_status'=>array('publish','future'),'posts_per_page'=>2,
        'meta_key'=>'_thumbnail_id','meta_value'=>$media,'post__not_in'=>array($id),'fields'=>'ids','suppress_filters'=>true));
    if($other||gzbr_pending_photo_conflict($photo,null))return new WP_Error('gzbr_cover_duplicate','Foto già usata o riservata.',array('status'=>409));
    $updated=preg_replace_callback($pattern,static function()use($credit,$photo){
        return $credit.' · '.esc_html($photo['alt']).' (foto di repertorio; ridimensionata)';
    },$post->post_content,1);
    if(!is_string($updated))return new WP_Error('gzbr_cover_credit','Attribuzione non aggiornata.',array('status'=>500));
    $backup=array('thumbnail'=>$old,'content'=>$post->post_content,'status'=>$post->post_status,'date'=>$post->post_date,'date_gmt'=>$post->post_date_gmt);
    if(!add_post_meta($id,'_gzbr_original_cover_backup',$backup,true))
        return new WP_Error('gzbr_cover_backup','Correzione precedente presente; verificare prima di ripetere.',array('status'=>409));
    // WordPress may transition an overdue future post during update. Preserve
    // dates explicitly, and never retry a write with an uncertain result.
    set_post_thumbnail($id,$media);
    if((int)get_post_thumbnail_id($id)!==$media){
        delete_post_meta($id,'_gzbr_original_cover_backup');return new WP_Error('gzbr_cover_thumbnail','Copertina non salvata.',array('status'=>500));
    }
    $saved=wp_update_post(array('ID'=>$id,'post_content'=>wp_slash($updated),'post_date'=>$post->post_date,
        'post_date_gmt'=>$post->post_date_gmt,'edit_date'=>true),true);
    if(is_wp_error($saved)){
        set_post_thumbnail($id,$old);
        delete_post_meta($id,'_gzbr_original_cover_backup');
        return $saved;
    }
    update_post_meta($id,'_gzbr_media_mode','commons_cover');
    update_post_meta($id,'_gzbr_photo_credit',sanitize_text_field($photo['credit']));
    update_post_meta($id,'_gzbr_photo_license',sanitize_text_field($photo['license']));
    clean_post_cache($id);
    $after=get_post($id);
    if(!$after||(int)get_post_thumbnail_id($id)!==$media||$after->post_name!==$p['slug']||
        $after->post_date_gmt!==$backup['date_gmt']||strpos($after->post_content,'gzbr-original-cover-credit')!==false||
        !in_array($after->post_status,array('publish','future'),true))
        return new WP_Error('gzbr_cover_unconfirmed','Verifica finale fallita; nessuna ripetizione automatica.',array('status'=>500));
    return rest_ensure_response(array('ok'=>true,'post_id'=>$id,'media_id'=>$media,'status'=>$after->post_status,'new_url'=>$url));
}
add_action('rest_api_init',static function(){
    register_rest_route('genzone-bridge/v1','/real-cover-inventory',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_real_cover_inventory'));
    register_rest_route('genzone-bridge/v1','/replace-original-cover',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_replace_original_cover'));
});
