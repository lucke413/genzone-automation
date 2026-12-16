<?php
/** Separate signed ingest for original, locally drawn editorial artwork. */
if (!defined('ABSPATH')) exit;
function gzbr_graphic_identity($p) {
    // Fix13: pertinent declared illustration covers only -- AI-generated
    // (declared) or original illustration; legacy editorial_graphic is
    // re-rendered subject-pertinent by the publisher, never anonymous.
    return is_array($p)&&in_array($p['media_kind']??'',array('editorial_graphic','ai_illustration','original_illustration'),true)
        &&is_string($p['slug']??null)&&strlen($p['slug'])<=145
        &&preg_match('/^[a-z0-9]+(?:-[a-z0-9]+)*$/D',$p['slug'])
        &&is_string($p['title']??null)&&strlen(trim($p['title']))>=15&&strlen($p['title'])<=200
        &&in_array($p['category_slug']??null,array('people-gossip','reality-talent','cinema-tv','musica','moda','beauty','trend-viral','game-tech','manga-libri','lifestyle','quiz-curiosita','amore-vita'),true)
        &&is_string($p['sha256']??null)&&preg_match('/^[0-9a-f]{64}$/D',$p['sha256']);
}
function gzbr_graphic_bytes($p) {
    if(!gzbr_graphic_identity($p)||!is_string($p['content_base64']??null)||strlen($p['content_base64'])>1250000)return false;
    $raw=base64_decode($p['content_base64'],true);
    if(!is_string($raw)||strlen($raw)<10000||strlen($raw)>900000||!hash_equals($p['sha256'],hash('sha256',$raw)))return false;
    $info=@getimagesizefromstring($raw);
    if(!is_array($info)||($info['mime']??'')!=='image/jpeg'||$info[0]!==1200||$info[1]!==675)return false;
    return $raw;
}
function gzbr_graphic_ready($cover,$doc) {
    if(!is_array($cover)||!is_array($doc)||!is_int($cover['media_id']??null)||$cover['media_id']<1)return false;
    $p=array_merge($doc,array('media_kind'=>$cover['media_kind']??null,'sha256'=>$cover['sha256']??null));
    if(!gzbr_graphic_identity($p))return false;
    $id=$cover['media_id'];$url=wp_get_attachment_url($id);
    return get_post_type($id)==='attachment'&&get_post_mime_type($id)==='image/jpeg'
        &&wp_attachment_is_image($id)&&is_string($url)&&wp_parse_url($url,PHP_URL_HOST)===GZBR_HOST
        &&get_post_meta($id,'_gzbr_graphic_slug',true)===$p['slug']
        &&get_post_meta($id,'_gzbr_graphic_title',true)===sanitize_text_field($p['title'])
        &&get_post_meta($id,'_gzbr_graphic_category',true)===$p['category_slug']
        &&get_post_meta($id,'_gzbr_graphic_sha256',true)===$p['sha256']
        &&get_post_meta($id,'_gzbr_media_verified',true)==='yes'
        &&get_post_meta($id,'_gzbr_commons_source',true)==='';
}
function gzbr_upload_graphic(WP_REST_Request $request) {
    if(!gzbr_allowed_site())return new WP_Error('gzbr_site','Sito non valido.',array('status'=>403));
    $p=$request->get_json_params();$raw=gzbr_graphic_bytes($p);
    if($raw===false)return new WP_Error('gzbr_graphic_invalid','Grafica originale non valida.',array('status'=>400));
    $existing=get_posts(array('post_type'=>'attachment','post_status'=>'inherit','posts_per_page'=>2,
        'meta_key'=>'_gzbr_graphic_slug','meta_value'=>$p['slug'],'fields'=>'ids','suppress_filters'=>true));
    if($existing){
        if(count($existing)!==1||!gzbr_graphic_ready(array('media_id'=>(int)$existing[0],'media_kind'=>$p['media_kind'],'sha256'=>$p['sha256']),$p))
            return new WP_Error('gzbr_graphic_conflict','Grafica precedente non identica; nessuna duplicazione.',array('status'=>409));
        return rest_ensure_response(array('media_id'=>(int)$existing[0],'status'=>'existing','sha256'=>$p['sha256']));
    }
    $filename='gz-cover-'.substr($p['slug'],0,110).'-'.substr($p['sha256'],0,12).'.jpg';
    $file=wp_upload_bits($filename,null,$raw);
    if(!is_array($file)||!empty($file['error'])||empty($file['file']))return new WP_Error('gzbr_graphic_upload','Salvataggio grafica fallito.',array('status'=>500));
    $is_ai=($p['media_kind']??'')==='ai_illustration';
    $credit=$is_ai?'Immagine generata con intelligenza artificiale (illustrazione, non fotografia dell’evento)':'Illustrazione editoriale originale GENZONE (non fotografia dell’evento)';
    $alt=$credit.' - '.sanitize_text_field($p['title']);
    $id=wp_insert_attachment(array('post_mime_type'=>'image/jpeg','post_title'=>sanitize_text_field($p['title']),
        'post_content'=>'','post_excerpt'=>$credit,'post_status'=>'inherit'),$file['file'],0,true);
    if(is_wp_error($id)||!is_int($id)||$id<1){@unlink($file['file']);return new WP_Error('gzbr_graphic_attachment','Allegato non creato.',array('status'=>500));}
    require_once ABSPATH.'wp-admin/includes/image.php';
    $meta=wp_generate_attachment_metadata($id,$file['file']);
    if(is_array($meta))wp_update_attachment_metadata($id,$meta);
    update_post_meta($id,'_gzbr_graphic_slug',$p['slug']);
    update_post_meta($id,'_gzbr_graphic_title',sanitize_text_field($p['title']));
    update_post_meta($id,'_gzbr_graphic_category',$p['category_slug']);
    update_post_meta($id,'_gzbr_graphic_sha256',$p['sha256']);
    update_post_meta($id,'_gzbr_media_verified','yes');
    update_post_meta($id,'_gzbr_cover_kind',$is_ai?'ai_illustration':'original_illustration');
    update_post_meta($id,'_wp_attachment_image_alt',$alt);
    if(!gzbr_graphic_ready(array('media_id'=>$id,'media_kind'=>$p['media_kind'],'sha256'=>$p['sha256']),$p))
        return new WP_Error('gzbr_graphic_unconfirmed','Metadati grafica non confermati; non pubblicare.',array('status'=>500));
    return new WP_REST_Response(array('media_id'=>$id,'status'=>'created','sha256'=>$p['sha256']),201);
}
add_action('rest_api_init',static function(){
    register_rest_route('genzone-bridge/v1','/upload-editorial-graphic',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_upload_graphic'));
});
