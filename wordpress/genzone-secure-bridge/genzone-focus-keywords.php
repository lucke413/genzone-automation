<?php
/** Focus keyword gate and bounded, signed archive repair. Never changes editorial copy or URLs. */
if (!defined('ABSPATH')) exit;
function gzbr_focus_provider() {
    $p=array();
    if(defined('WPSEO_VERSION'))$p[] = array('name'=>'yoast','meta'=>'_yoast_wpseo_focuskw');
    if(defined('RANK_MATH_VERSION'))$p[] = array('name'=>'rank_math','meta'=>'rank_math_focus_keyword');
    return count($p)===1?$p[0]:null;
}
function gzbr_focus_stop($word) {
    static $stop=null;
    if($stop===null)$stop=array_fill_keys(explode(' ','a ad al alla alle allo agli ai an anche ancora altro altra altri altre che chi ci cio come con cosa da dal dalla dalle dei del della delle degli di d dopo dove e ed ecco gli i il in io l la le lo loro ma mi ne nel nella nelle non o od per perche piu quale quali quanto qui se si sia sono su sul sulla sulle tra un una uno vi voi oggi ieri domani nuovo nuova nuovi nuove tutto tutti tutte notizia notizie scopri guida news cambia cambiato sapere vediamo'),true);
    return isset($stop[$word]);
}
function gzbr_focus_words($text) {
    $text=html_entity_decode(preg_replace('~<[^>]*>~u',' ',(string)$text),ENT_QUOTES|ENT_HTML5,'UTF-8');
    preg_match_all('/[\p{L}\p{N}]+/u',$text,$m);
    return $m[0]??array();
}
function gzbr_focus_norm($words) {
    return array_map(static function($w){return strtolower(remove_accents($w));},$words);
}
function gzbr_focus_occurrences($tokens,$phrase) {
    $n=count($phrase);$count=0;
    for($i=0;$i<=count($tokens)-$n;$i++)if(array_slice($tokens,$i,$n)===$phrase)$count++;
    return $count;
}
function gzbr_focus_valid_parts($parts) {
    $p=gzbr_focus_norm($parts);$n=count($p);
    if($n<2||$n>5||strlen(implode(' ',$parts))<5||strlen(implode(' ',$parts))>100)return false;
    if(gzbr_focus_stop($p[0])||gzbr_focus_stop($p[$n-1]))return false;
    $meaningful=count(array_filter($p,static function($w){return !gzbr_focus_stop($w);}));
    return $meaningful>=2&&preg_match('/\p{L}/u',implode(' ',$p));
}
function gzbr_focus_valid($keyword,$title,$body) {
    if(!is_string($keyword)||trim($keyword)===''||strlen($keyword)>100||preg_match('/[<>,\r\n]/u',$keyword))return false;
    $parts=gzbr_focus_words($keyword);
    if(!gzbr_focus_valid_parts($parts))return false;
    $p=gzbr_focus_norm($parts);
    return gzbr_focus_occurrences(gzbr_focus_norm(gzbr_focus_words($title)),$p)>0&&gzbr_focus_occurrences(gzbr_focus_norm(gzbr_focus_words($body)),$p)>0;
}
function gzbr_focus_derive($title,$body) {
    $t=gzbr_focus_words($title);$b=gzbr_focus_norm(gzbr_focus_words($body));$best=null;$score=null;
    for($i=0;$i<count($t);$i++)for($n=2;$n<=5;$n++) {
        $parts=array_slice($t,$i,$n);
        if(count($parts)!==$n||!gzbr_focus_valid_parts($parts))continue;
        $p=gzbr_focus_norm($parts);$occ=gzbr_focus_occurrences($b,$p);if(!$occ)continue;
        $meaningful=count(array_filter($p,static function($w){return !gzbr_focus_stop($w);}));
        $rank=10*min($meaningful,3)+3*min($occ,4)-2*abs($n-3)-2*$i;
        if($score===null||$rank>$score){$score=$rank;$best=implode(' ',$parts);}
    }
    return $best;
}
function gzbr_focus_body($post) {
    $html=preg_replace('~<(figure|aside|details|script|style|nav)\b[^>]*>.*?</\1\s*>~isu',' ',$post->post_content);
    return strip_shortcodes((string)$html);
}
function gzbr_focus_existing($id,$provider) {
    $values=get_post_meta($id,$provider['meta'],false);
    foreach($values as $v)if(is_string($v)&&trim($v)!=='')return trim($v);
    return null;
}
function gzbr_focus_store_missing($id,$keyword,$provider) {
    // Preserve all manually entered keywords, including a different existing value.
    if(gzbr_focus_existing($id,$provider)!==null)return false;
    $values=get_post_meta($id,$provider['meta'],false);
    if(count($values)>1||($values&&!is_string($values[0])))return false;
    if($values)update_post_meta($id,$provider['meta'],wp_slash($keyword),$values[0]);
    else add_post_meta($id,$provider['meta'],wp_slash($keyword),true);
    return gzbr_focus_existing($id,$provider)===$keyword;
}
function gzbr_focus_post_ready($id) {
    $provider=gzbr_focus_provider();$post=get_post($id);
    if(!$provider||!$post||$post->post_type!=='post')return false;
    $keyword=gzbr_focus_existing($id,$provider);
    return $keyword!==null&&gzbr_focus_valid($keyword,$post->post_title,gzbr_focus_body($post));
}
function gzbr_focus_prepare_future($id) {
    if(get_post_meta($id,'_gzbr_focus_gate',true)!=='1')return true;
    if(gzbr_focus_post_ready($id))return true;
    $provider=gzbr_focus_provider();$post=get_post($id);
    if($provider&&$post&&gzbr_focus_existing($id,$provider)===null) {
        $candidate=gzbr_focus_derive($post->post_title,gzbr_focus_body($post));
        if($candidate&&gzbr_focus_store_missing($id,$candidate,$provider)&&gzbr_focus_post_ready($id))return true;
    }
    return false;
}
function gzbr_focus_future_guard($id) {
    $post=get_post($id);
    if(!$post||$post->post_type!=='post'||$post->post_status!=='future'||get_post_meta($id,'_gzbr_focus_gate',true)!=='1')return;
    if(!gzbr_focus_prepare_future($id)) {
        // Stop this one native Cron transition; retain the article as a draft for review.
        wp_update_post(array('ID'=>$id,'post_status'=>'draft'),true);
    }
}
add_action('publish_future_post','gzbr_focus_future_guard',1);
function gzbr_focus_archive(WP_REST_Request $request) {
    $p=$request->get_json_params();$provider=gzbr_focus_provider();
    if(!$provider)return new WP_Error('gzbr_seo_provider','Un solo plugin SEO supportato deve essere attivo.',array('status'=>409));
    $mode=$p['mode']??'audit';$page=$p['page']??1;$daily=($p['daily']??false)===true;
    if(!in_array($mode,array('audit','repair'),true)||!is_int($page)||$page<1||$page>100)
        return new WP_Error('gzbr_seo_scope','Richiesta SEO non valida.',array('status'=>400));
    $day=(new DateTimeImmutable('now',new DateTimeZone('Europe/Rome')))->format('Y-m-d');
    if($mode==='repair'&&$daily&&$page===1&&get_option('gzbr_focus_archive_audit_day','')===$day)
        return rest_ensure_response(array('ok'=>true,'provider'=>$provider['name'],'skipped_daily'=>true,'rows'=>array(),'next_page'=>null));
    $posts=get_posts(array('post_type'=>'post','post_status'=>array('publish','future'),'posts_per_page'=>40,
        'paged'=>$page,'orderby'=>'ID','order'=>'ASC','suppress_filters'=>true,'no_found_rows'=>true));
    $rows=array();
    foreach($posts as $post) {
        $id=(int)$post->ID;$existing=gzbr_focus_existing($id,$provider);$candidate=null;$state='present';
        if($existing===null) {
            $candidate=gzbr_focus_derive($post->post_title,gzbr_focus_body($post));
            $state=$candidate?'missing':'manual_review';
            if($mode==='repair'&&$candidate) {
                if(gzbr_focus_store_missing($id,$candidate,$provider)&&gzbr_focus_existing($id,$provider)===$candidate)$state='repaired';
                else $state='manual_review';
            }
        }
        $rows[]=array('id'=>$id,'slug'=>$post->post_name,'status'=>$post->post_status,'keyword_state'=>$state,
                      'focus_keyword'=>$existing??$candidate);
    }
    $next=count($posts)===40?$page+1:null;
    if($next===null&&$mode==='repair'&&$daily)update_option('gzbr_focus_archive_audit_day',$day,false);
    return rest_ensure_response(array('ok'=>true,'provider'=>$provider['name'],'rows'=>$rows,'next_page'=>$next));
}
add_action('rest_api_init',static function(){
    register_rest_route('genzone-bridge/v1','/seo-keyword-inventory',array('methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_focus_archive'));
});
