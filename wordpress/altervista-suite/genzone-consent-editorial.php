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
        return preg_replace('~<iframe\b~i','<iframe data-iub-purposes="3,5" data-suppressedsrc="'.esc_attr($url).'"',$tag,1);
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

function gz189_category_slugs($slug) {
    if (!is_string($slug)) return array();
    $out=array();
    if (preg_match('~(?:^|-)(?:grande-fratello|sanremo-giovani|x-factor|the-voice|ballando-con-le-stelle|isola-dei-famosi|temptation-island|uomini-e-donne|pechino-express|amici-(?:serale|finale|allievi|di-maria|20[0-9]{2}))(?=-|$)~i',$slug)
        || $slug==='elodie-amici-ricordo-social-due-album-2027-tappe-tour') $out[]='reality-talent';
    if (preg_match('~(?:^|-)(?:tiktok-live-fest|creator-competition)(?=-|$)~i',$slug)) $out[]='creator-social';
    return $out;
}
function gz189_assign_categories($id,$post) {
    if (!gz189_live() || !$post || $post->post_type!=='post' || $post->post_status!=='publish') return true;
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
