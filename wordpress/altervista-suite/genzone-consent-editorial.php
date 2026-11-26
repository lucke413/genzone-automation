<?php
/** GENZONE 18.9: native Iubenda integration, conservative editorial repair. */
if (!defined('ABSPATH')) { exit; }

function gz189_live() {
    return wp_parse_url(home_url('/'), PHP_URL_HOST)==='genzone.altervista.org';
}

/** The existing Iubenda instance releases these scripts, never a second CMP.
 * Experience and marketing are requested conservatively for third-party media.
 * No Iubenda activation means no execution, including when CMP fails to load.
 */
function gz189_gate_inline($attributes) {
    if (!gz189_live() || ($attributes['id']??'')!=='gzbr-social-script-js-after') return $attributes;
    $attributes['type']='text/plain';
    $attributes['class']=trim(($attributes['class']??'').' _iub_cs_activate');
    $attributes['data-iub-purposes']='3,5';
    return $attributes;
}
add_filter('wp_inline_script_attributes','gz189_gate_inline',100);

function gz189_gate_media_tag($tag,$handle,$src) {
    if (!gz189_live() || $handle!=='gzmedia-script' || !is_string($tag)) return $tag;
    // WordPress 6.0+ compatible: remove active src from this one known script tag.
    $tag=preg_replace('~\s(?:type|src|class|data-iub-purposes)\s*=\s*(["\']).*?\1~is','',$tag);
    return preg_replace('~<script\b~i','<script type="text/plain" class="_iub_cs_activate" data-iub-purposes="3,5" data-suppressedsrc="'.esc_attr($src).'"',$tag,1);
}
add_filter('script_loader_tag','gz189_gate_media_tag',100,3);

/** Protect existing provider iframes, including earlier optional video modules. */
function gz189_gate_iframes($content) {
    if (!gz189_live() || !is_string($content) || !is_singular('post')) return $content;
    return preg_replace_callback('~<iframe\b[^>]*>~i',static function($match) {
        $tag=$match[0];
        if (!preg_match('~\ssrc\s*=\s*(["\'])(.*?)\1~is',$tag,$m)) return $tag;
        $url=html_entity_decode($m[2],ENT_QUOTES,'UTF-8');
        $host=strtolower((string)wp_parse_url($url,PHP_URL_HOST));
        if (!in_array($host,array('instagram.com','www.instagram.com','tiktok.com','www.tiktok.com','youtube.com','www.youtube.com','www.youtube-nocookie.com','player.vimeo.com'),true)) return $tag;
        // Fail closed on malformed markup; preserve all unrelated attributes.
        $tag=preg_replace('~\ssrc\s*=\s*(["\']).*?\1~is','',$tag,1);
        $tag=preg_replace('~\sdata-iub-purposes\s*=\s*(["\']).*?\1~is','',$tag);
        if (preg_match('~\sclass\s*=\s*(["\'])(.*?)\1~is',$tag,$c)) {
            $tag=str_replace($c[0],' class="'.esc_attr(html_entity_decode($c[2],ENT_QUOTES,'UTF-8').' _iub_cs_activate').'"',$tag);
        } else {
            $tag=preg_replace('~<iframe\b~i','<iframe class="_iub_cs_activate"',$tag,1);
        }
        return preg_replace('~<iframe\b~i','<iframe src="about:blank" data-iub-purposes="3,5" data-suppressedsrc="'.esc_attr($url).'"',$tag,1);
    },$content);
}
add_filter('the_content','gz189_gate_iframes',999);

/** LocalWP legacy click handler would bypass Iubenda; disable it on live host.
 * Existing canonical Bridge and approved media metadata are the supported paths.
 */
function gz189_disable_legacy_player() {
    if (gz189_live()) remove_action('wp_footer','genzone_v10_social_js',95);
}
add_action('wp_loaded','gz189_disable_legacy_player',50);

function gz189_preferences_footer() {
    if (!gz189_live()) return;
    echo '<div class="gz189-privacy-footer" style="text-align:center;padding:.7rem;font-size:.85rem"><a href="#" class="iubenda-cs-preferences-link">Preferenze privacy</a></div>';
}
add_action('wp_footer','gz189_preferences_footer',80);

function gz189_social_placeholder_css() {
    if (!gz189_live() || !is_singular('post') || !wp_style_is('gzbr-social-style','enqueued')) return;
    wp_add_inline_style('gzbr-social-style','.gzbr-social-stage:empty::before{content:"Contenuto esterno disponibile dopo il consenso nelle Preferenze privacy.";display:block;padding:1rem;text-align:center;color:#fff;font-size:.9rem}');
}
add_action('wp_enqueue_scripts','gz189_social_placeholder_css',110);

/** Update only obsolete exact sentences on our own finalized legal pages. */
function gz189_refresh_legal_copy() {
    if (!gz189_live() || !current_user_can('manage_options') || get_option('gz189_legal_copy_done')==='yes') return;
    $replacements=array(
       "Il messaggio GDPR di Google AdSense è stato configurato ma deve ancora essere pubblicato e verificato; il collegamento AdSense con AlterVista per l'erogazione degli annunci non risulta ancora abilitato."=>"La gestione delle preferenze avviene tramite il banner Iubenda integrato da AlterVista; il collegamento AdSense con AlterVista per l'erogazione degli annunci non risulta ancora abilitato.",
       "la piattaforma di messaggi GDPR è in fase di configurazione. AdSense non è ancora collegato"=>"il banner Iubenda di AlterVista è visibile. AdSense non è ancora collegato",
       "GENZONE sta predisponendo la piattaforma di gestione del consenso Google attraverso AdSense — Privacy e messaggi. Il messaggio configurato prevede le scelte «Acconsenti», «Nega il consenso» e «Gestisci le opzioni», ma la sua effettiva pubblicazione e disponibilità su GENZONE devono ancora essere verificate."=>"GENZONE utilizza il banner Iubenda integrato da AlterVista. Il visitatore può accettare, continuare senza accettare o personalizzare le preferenze. L’effettiva trasmissione del consenso pubblicitario e il blocco delle risorse di terza parte devono ancora essere verificati.",
       "Una volta operativo, il sistema dovrà consentire la modifica o revoca delle preferenze mediante un collegamento accessibile sul sito. Prima di tale verifica non si dichiara che questa funzione sia già disponibile ai visitatori."=>"Il collegamento «Preferenze privacy» nel sito consente di richiamare il pannello Iubenda quando la CMP è disponibile. Il funzionamento della revoca deve essere verificato nel browser.",
       "Il sistema CMP di Google è orientato ai trattamenti e alle preferenze gestiti nell'ambito dei servizi Google. Non garantisce automaticamente il blocco dei tracciamenti di terze parti presenti negli incorporamenti social."=>"Il sistema Iubenda non garantisce, da solo, il blocco dei tracciamenti di terze parti presenti negli incorporamenti social."
    );
    $ok=true;
    foreach (array('privacy-policy','cookie-policy') as $slug) {
        $post=get_page_by_path($slug,OBJECT,'page');
        if (!$post || $post->post_status!=='publish' || get_post_meta($post->ID,'_gz188_legal_finalized',true)!=='yes') continue;
        $old=$post->post_content;
        $new=strtr($old,$replacements);
        if ($old===$new) continue;
        $result=wp_update_post(array('ID'=>$post->ID,'post_content'=>wp_slash($new)),true);
        if (is_wp_error($result) || !$result) $ok=false;
    }
    if ($ok) update_option('gz189_legal_copy_done','yes',false);
}
add_action('admin_init','gz189_refresh_legal_copy',71);

function gz189_category_slugs($slug) {
    if (!is_string($slug)) return array();
    $out=array();
    if (preg_match('~^(?:moda-|cozy-chic-|streetwear-|fashion-)~i',$slug)) $out[]='moda';
    if (preg_match('~(?:^|-)(?:grande-fratello|sanremo-giovani|x-factor|the-voice|ballando-con-le-stelle|isola-dei-famosi|temptation-island|uomini-e-donne|pechino-express|amici-(?:serale|finale|allievi|di-maria|20[0-9]{2}))(?=-|$)~i',$slug)
        || $slug==='elodie-amici-ricordo-social-due-album-2027-tappe-tour') $out[]='reality-talent';
    if (preg_match('~(?:^|-)(?:tiktok-live-fest|creator-competition)(?=-|$)~i',$slug)) $out[]='creator-social';
    return $out;
}
function gz189_assign_categories($id,$post) {
    if (!gz189_live() || !$post || $post->post_type!=='post' || !in_array($post->post_status,array('publish','future'),true)) return true;
    foreach (gz189_category_slugs($post->post_name) as $slug) {
        $term=get_category_by_slug($slug);
        if (!$term) return false;
        if (has_category((int)$term->term_id,$id)) continue;
        $result=wp_set_post_categories($id,array((int)$term->term_id),true);
        if (is_wp_error($result) || !is_array($result)) return false;
    }
    return true;
}
add_action('wp_after_insert_post','gz189_assign_categories',30,2);

/** Restore the one already reviewed original social dossier from the repo.
 * Only an exact signed, published article; never replace owner metadata.
 */
function gz189_repair_reviewed_social($post) {
    if (!$post || $post->post_type!=='post' || $post->post_status!=='publish' ||
        $post->post_name!=='cesare-cremonini-amatour-palco-centrale-ancona-video-24-novembre-2026') return true;
    if (get_post_meta($post->ID,'_gzbr_editorial_release',true)!=='approved-hmac' || !function_exists('gzbr_social_approved')) return false;
    $old=get_post_meta($post->ID,'_gzbr_social_canonical',true);
    if (is_string($old) && $old!=='' && $old!=='[]') return true;
    $items=gzbr_social_approved(array(array(
        'provider'=>'instagram','url'=>'https://www.instagram.com/reel/DgFD-Lto8_z/',
        'title'=>'Il video originale del palco centrale di AMATOUR 2026 condiviso da Cesare Cremonini',
        'official_account_verified'=>true,'story_match_verified'=>true,'public_post_verified'=>true,
        'evidence_url'=>'https://www.rds.it/scopri/magazine/musica/cantanti/cesare-cremonini-amatour-2026-palco-video-date-tour',
        'account'=>'@cesarecremonini'
    )));
    if (!is_array($items) || count($items)!==1) return false;
    return update_post_meta($post->ID,'_gzbr_social_canonical',wp_json_encode($items))!==false;
}

/** Add missing categories without removing existing ones or rewriting URLs.
 * No posts, dates, images or titles are created or changed by this repair.
 */
function gz189_backfill() {
    if (!gz189_live() || !current_user_can('manage_options') || get_option('gz189_backfill_done')==='yes') return;
    $slugs=array(
       'grande-fratello-vip-2026-valeria-marini-eliminata-televoto',
       'sanremo-giovani-2026-sei-finalisti-sara-sanremo-11-dicembre',
       'elodie-amici-ricordo-social-due-album-2027-tappe-tour',
       'tiktok-live-fest-2026-creator-competition-finale-tokyo-2027',
       'cesare-cremonini-amatour-palco-centrale-ancona-video-24-novembre-2026'
    );
    $ok=true;
    foreach ($slugs as $slug) {
        $post=get_page_by_path($slug,OBJECT,'post');
        if (!$post || $post->post_status!=='publish') continue;
        if (!gz189_assign_categories($post->ID,$post) || !gz189_repair_reviewed_social($post)) $ok=false;
    }
    if ($ok) update_option('gz189_backfill_done','yes',false);
}
add_action('admin_init','gz189_backfill',70);

/** Owner-requested withdrawal of exactly one signed draft, reversible trash only. */
function gz1811_withdraw_xfactor() {
    if (!gz189_live() || !current_user_can('manage_options')) return;
    $slug='x-factor-2026-semifinale-26-novembre-sayf-quattro-finalisti';
    $posts=get_posts(array('name'=>$slug,'post_type'=>'post','post_status'=>'draft','posts_per_page'=>2,'suppress_filters'=>true));
    if(count($posts)!==1)return;
    $post=$posts[0];
    if($post->post_name!==$slug || $post->post_status!=='draft' ||
       get_post_meta($post->ID,'_gzbr_signed_dossier',true)!=='1')return;
    wp_trash_post($post->ID);
}
add_action('admin_init','gz1811_withdraw_xfactor',72);

/** Reuse the exact Moda taxonomy; append its link only to the primary editorial menu. */
function gz1811_sync_fashion(){
    if(!gz189_live() || !current_user_can('manage_options') || get_option('gz1811_fashion_done')==='yes')return;
    $cat=get_category_by_slug('moda');
    if(!$cat){
        $new=wp_insert_term('Moda','category',array('slug'=>'moda'));
        if(is_wp_error($new))return;
        $cat=get_category_by_slug('moda');
        if(!$cat)return;
    }
    $ok=true;
    foreach(array('cozy-chic-inverno-2026-outfit-capi-gia-nell-armadio','moda-inverno-2026-abiti-maglia-cappotti-look','moda-leggere-etichette-lavaggio-capi-preferiti') as $slug){
        $post=get_page_by_path($slug,OBJECT,'post');
        if($post && in_array($post->post_status,array('publish','future'),true) && !gz189_assign_categories($post->ID,$post))$ok=false;
    }
    $locations=get_theme_mod('nav_menu_locations',array());
    $menu_id=0;
    foreach(array('primary','menu-1','main','header','main-menu') as $key){
        if(!empty($locations[$key])){$menu_id=(int)$locations[$key];break;}
    }
    if(!$menu_id){$menu=wp_get_nav_menu_object('GENZONE — Navigazione');if($menu)$menu_id=(int)$menu->term_id;}
    if($menu_id){
        $exists=false;
        $url=get_category_link($cat->term_id);
        foreach((array)wp_get_nav_menu_items($menu_id) as $item){
            if(($item->object==='category' && (int)$item->object_id===(int)$cat->term_id) ||
               untrailingslashit((string)$item->url)===untrailingslashit($url)){$exists=true;break;}
        }
        if(!$exists){
            $res=wp_update_nav_menu_item($menu_id,0,array('menu-item-object-id'=>(int)$cat->term_id,
                'menu-item-object'=>'category','menu-item-type'=>'taxonomy','menu-item-title'=>'Moda','menu-item-status'=>'publish'));
            if(is_wp_error($res)||!$res)$ok=false;
        }
    }
    if($ok)update_option('gz1811_fashion_done','yes',false);
}
add_action('admin_init','gz1811_sync_fashion',73);

/** Explicit owner-reported mismatch. Correct presentation only for exact article ID.
 * Do not delete shared attachments, change post dates or imply a photo of the event.
 */
function gz1812_amici_target($id){
    if(!gz189_live() || (int)$id!==260)return false;
    $post=get_post(260);
    return $post && $post->post_name==='amici-26-senza-cri-incontro-allievi-25-novembre' && $post->post_type==='post';
}
function gz1812_amici_cover($html,$post_id,$thumbnail_id,$size,$attr){
    if(!gz1812_amici_target($post_id))return $html;
    $source=rawurldecode((string)get_post_meta($thumbnail_id,'_gzbr_commons_source',true));
    $source=str_replace('_',' ',$source);
    if(stripos($source,'Dornbirn-ORF Vorarlberg-Television studio-recording studio-microphone-13ASD.jpg')===false)return $html;
    return '<div class="gz1812-editorial-cover" role="img" aria-label="Copertina editoriale testuale, non una foto della puntata"><small>GENZONE / REALITY &amp; TALENT</small><strong>Amici 26: incontro con Senza Cri</strong><small>25 NOVEMBRE · CLIP UFFICIALE</small></div>';
}
// V18.10.3: replace the actual WordPress featured attachment, not the HTML element.
function gz1813_amici_real_cover(){
    if(!current_user_can('manage_options') || !gz1812_amici_target(260))return;
    $id=260;
    if(get_post_meta($id,'_gzbr_editorial_release',true)!=='approved-hmac')return;
    $old=(int)get_post_thumbnail_id($id);
    $source=str_replace('_',' ',rawurldecode((string)get_post_meta($old,'_gzbr_commons_source',true)));
    if($old && stripos($source,'Dornbirn-ORF Vorarlberg-Television studio-recording studio-microphone-13ASD.jpg')===false)return;
    $file=__DIR__.'/assets/genzone-amici-senza-cri-cover.jpg';
    if(!is_readable($file))return;
    $image=getimagesize($file);
    if(!$image || $image[0]!==1200 || $image[1]!==675 || $image['mime']!=='image/jpeg')return;
    $existing=get_posts(array('post_type'=>'attachment','post_status'=>'inherit','posts_per_page'=>2,
        'meta_key'=>'_gz1813_original_cover_for','meta_value'=>'260','fields'=>'ids'));
    if(count($existing)>1)return;
    if(count($existing)===1){
        $media=(int)$existing[0];
        if(!wp_attachment_is_image($media))return;
    }else{
        require_once ABSPATH.'wp-admin/includes/file.php';
        require_once ABSPATH.'wp-admin/includes/media.php';
        require_once ABSPATH.'wp-admin/includes/image.php';
        $tmp=wp_tempnam('genzone-amici-senza-cri-cover.jpg');
        if(!$tmp || !copy($file,$tmp))return;
        $media=media_handle_sideload(array('name'=>'genzone-amici-senza-cri-cover.jpg','tmp_name'=>$tmp),$id,'Illustrazione editoriale originale GENZONE: Amici, incontro con Senza Cri');
        if(is_wp_error($media)){@unlink($tmp);return;}
        update_post_meta($media,'_gz1813_original_cover_for','260');
        update_post_meta($media,'_wp_attachment_image_alt','Grafica editoriale GENZONE dedicata all’incontro di Amici con Senza Cri, non fotografia della puntata');
    }
    if(set_post_thumbnail($id,$media) && (int)get_post_thumbnail_id($id)===(int)$media){
        update_post_meta($id,'_gz1813_cover_previous_id',$old);
    }
}
add_action('admin_init','gz1813_amici_real_cover',74);
// While a new attachment is pending, keep the original image element structure
// but use the original editorial asset instead of the incorrect studio photo.
function gz1813_amici_cover_fallback($html,$post_id,$thumbnail_id,$size,$attr){
    if(!gz1812_amici_target($post_id))return $html;
    $source=str_replace('_',' ',rawurldecode((string)get_post_meta($thumbnail_id,'_gzbr_commons_source',true)));
    if(stripos($source,'Dornbirn-ORF Vorarlberg-Television studio-recording studio-microphone-13ASD.jpg')===false)return $html;
    if(!is_readable(__DIR__.'/assets/genzone-amici-senza-cri-cover.jpg'))return $html;
    return '<img class="wp-post-image gz1813-original-editorial" width="1200" height="675" src="'.esc_url(plugins_url('assets/genzone-amici-senza-cri-cover.jpg',__FILE__)).'" alt="Grafica editoriale GENZONE: incontro con Senza Cri, non foto della puntata">';
}
add_filter('post_thumbnail_html','gz1813_amici_cover_fallback',99,5);

function gz1812_amici_content($content){
    if(!is_singular('post') || !in_the_loop() || !is_main_query() || !gz1812_amici_target(get_the_ID()))return $content;
    $clip='<aside class="gz1812-official-clip"><strong>Il video originale di Amici</strong><p>Incontro con Senza Cri del 25 novembre, circa 12 minuti. Guarda la registrazione integrale sul sito ufficiale.</p><a href="https://www.wittytv.it/amici/gli-allievi-di-amici-incontrano-senza-cri-25-novembre/" target="_blank" rel="noopener noreferrer">Guarda la clip su Witty TV</a></aside>';
    if(strpos($content,'gz1812-official-clip')!==false)return $content;
    $count=0;
    $out=preg_replace_callback('~<figure\\b[^>]*class="[^"]*genzone-licensed-photo[^"]*"[^>]*>.*?</figure>~si',static function($m)use($clip,&$count){
        if(stripos($m[0],'amici-26-senza-cri-incontro-allievi-25-novembre-2')===false && stripos($m[0],'Hyperthreat')===false)return $m[0];
        $count++;
        return $clip;
    },$content);
    return $count===1?$out:($count===0?$clip.$content:$content);
}
add_filter('the_content','gz1812_amici_content',33);

/** Repair old JSON escapes only when the approved original matches the damaged
 * value exactly. Never overwrite editor changes or reorder vote options. */
function gz1813_restore_poll_text(){
    if(!gz189_live() || !current_user_can('manage_options') || get_option('gz1813_poll_migration_done')==='yes')return;
    $file=__DIR__.'/assets/approved-polls.json';
    if(!is_readable($file)||!function_exists('gzbr_poll_validate'))return;
    $polls=json_decode(file_get_contents($file),true);
    if(!is_array($polls))return;
    $ok=true;
    foreach($polls as $slug=>$expected){
        $post=get_page_by_path($slug,OBJECT,'post');
        if(!$post || !in_array($post->post_status,array('publish','future'),true) ||
           get_post_meta($post->ID,'_gzbr_editorial_release',true)!=='approved-hmac')continue;
        $valid=gzbr_poll_validate($expected);
        $raw=get_post_meta($post->ID,'_gzbr_poll',true);
        if(!$valid || !is_string($raw) || $raw==='')continue;
        $current=json_decode($raw,true);
        if($current===$valid)continue;
        // Compare exactly with the one known historic WordPress unslashing failure.
        $broken=json_decode(stripslashes(wp_json_encode($valid)),true);
        if(!is_array($current) || $broken!==$current)continue;
        $backup='_gz1813_poll_before_repair';
        if(get_post_meta($post->ID,$backup,true)==='')add_post_meta($post->ID,$backup,wp_slash($raw),true);
        update_post_meta($post->ID,'_gzbr_poll',wp_slash(wp_json_encode($valid,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES)));
        if(json_decode(get_post_meta($post->ID,'_gzbr_poll',true),true)!==$valid)$ok=false;
    }
    if($ok)update_option('gz1813_poll_migration_done','yes',false);
}
add_action('admin_init','gz1813_restore_poll_text',75);

/** A cropped WordPress derivative cannot be uncropped by CSS. Use the original
 * featured attachment on the public magazine, leaving editor previews untouched. */
function gz1813_full_featured_size($size,$post_id){
    if(!gz189_live() || is_admin() || is_feed())return $size;
    return get_post_type($post_id)==='post' && !in_array($size,array('thumbnail','medium','medium_large'),true)?'full':$size;
}
add_filter('post_thumbnail_size','gz1813_full_featured_size',90,2);

/** Also cover themes that request the featured image URL directly. */
function gz1813_full_featured_url($url,$post,$size){
    if(!gz189_live() || is_admin() || is_feed() || !$post || $post->post_type!=='post' || in_array($size,array('thumbnail','medium','medium_large'),true))return $url;
    $full=wp_get_attachment_image_url(get_post_thumbnail_id($post),'full');
    return $full?:$url;
}
add_filter('post_thumbnail_url','gz1813_full_featured_url',90,3);
