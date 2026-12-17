<?php
/**
 * Plugin Name: GENZONE Secure Bridge
 * Description: Collegamento firmato GitHub, fotografie con licenza e post/Reel Instagram o TikTok integrati nel magazine.
 * Version: 1.5.12
 * Requires PHP: 8.0
 * Text Domain: genzone-secure-bridge
 */
if (!defined('ABSPATH')) { exit; }
define('GZBR_HOST', 'genzone.altervista.org');
define('GZBR_OPT', 'genzone_secure_bridge_key');

function gzbr_allowed_site() {
    return wp_parse_url(home_url('/'), PHP_URL_HOST) === GZBR_HOST && is_ssl();
}

function gzbr_validate_signature(WP_REST_Request $request) {
    if (!gzbr_allowed_site()) {
        return new WP_Error('gzbr_site', 'Dominio o HTTPS non valido.', array('status'=>403));
    }
    $key = get_option(GZBR_OPT, '');
    if (!is_string($key) || !preg_match('/^[a-f0-9]{64}$/D', $key)) {
        return new WP_Error('gzbr_not_configured', 'Chiave GENZONE Bridge non configurata.', array('status'=>503));
    }
    $body = $request->get_body();
    $max = in_array($request->get_route(),array('/genzone-bridge/v1/upload-commons-photo','/genzone-bridge/v1/upload-editorial-graphic'),true) ? 5000000 : 150000;
    if (strlen($body) > $max) {
        return new WP_Error('gzbr_too_large', 'Richiesta troppo grande.', array('status'=>413));
    }
    $stamp = $request->get_header('x-gz-timestamp');
    $nonce = $request->get_header('x-gz-nonce');
    $signature = $request->get_header('x-gz-signature');
    if (!is_string($stamp) || !preg_match('/^[0-9]{10,12}$/D', $stamp) ||
        abs(time() - (int)$stamp) > 300 ||
        !is_string($nonce) || !preg_match('/^[A-Za-z0-9_-]{20,80}$/D', $nonce) ||
        !is_string($signature) || !preg_match('/^sha256=[a-f0-9]{64}$/D', $signature)) {
        return new WP_Error('gzbr_bad_signature', 'Firma non valida o richiesta scaduta.', array('status'=>401));
    }
    $expected = 'sha256=' . hash_hmac('sha256', $stamp . "\n" . $nonce . "\n" . $body, $key);
    if (!hash_equals($expected, $signature)) {
        return new WP_Error('gzbr_bad_signature', 'Firma non valida.', array('status'=>401));
    }
    $seen = 'gzbr_nonce_' . hash('sha256', $nonce);
    if (get_transient($seen) !== false) {
        return new WP_Error('gzbr_replay', 'Richiesta già utilizzata.', array('status'=>409));
    }
    set_transient($seen, 'used', 10 * MINUTE_IN_SECONDS);
    return true;
}

function gzbr_image($info) {
    if (!is_array($info) || !isset($info['media_id']) || !is_int($info['media_id']) ||
        $info['media_id'] <= 0 || ($info['rights_verified'] ?? null) !== true ||
        ($info['exact_subject_verified'] ?? null) !== true) {
        return false;
    }
    foreach (array('credit','license','alt','source_page') as $required) {
        if (!isset($info[$required]) || !is_string($info[$required]) || trim($info[$required]) === '') return false;
    }
    $src = wp_parse_url($info['source_page']);
    if (!is_array($src) || ($src['scheme'] ?? '') !== 'https' || empty($src['host']) ||
        !empty($src['user']) || !empty($src['pass'])) return false;
    $id = $info['media_id'];
    $mime = get_post_mime_type($id);
    if (get_post_type($id) !== 'attachment' || !is_string($mime) || strpos($mime, 'image/') !== 0) return false;
    $url = wp_get_attachment_url($id);
    if (!$url || wp_parse_url($url, PHP_URL_HOST) !== GZBR_HOST) return false;
    return $url;
}

function gzbr_ping(WP_REST_Request $request) {
    return rest_ensure_response(array('ok'=>true,'mode'=>'signed-read-only','site'=>home_url('/'),'native_scheduling'=>true,'schedule_revision'=>2,'rome_slots'=>function_exists('gzbr_rome_slots')?gzbr_rome_slots():array(),'video_revision'=>1,'breaking_revision'=>1,'poll_revision'=>2,'seo_revision'=>1,'seo_provider'=>gzbr_focus_provider()['name']??null,'graphic_revision'=>1,'real_cover_revision'=>1,'rejected_cover_revision'=>1,'inside_photos_revision'=>1,'product_revision'=>1,'backfill_revision'=>1,'inside_illustrations_revision'=>1,'cover_illustration_revision'=>1,'graphic_cover_inside_photos_revision'=>1,'dedupe_revision'=>1));
}

function gzbr_create_draft(WP_REST_Request $request) {
    $doc = $request->get_json_params();
    if (!is_array($doc) || ($doc['site'] ?? '') !== 'https://genzone.altervista.org' ||
        !isset($doc['slug']) || !is_string($doc['slug']) ||
        !preg_match('/^[a-z0-9]+(?:-[a-z0-9]+)*$/D', $doc['slug']) ||
        strlen($doc['slug']) > 145) {
        return new WP_Error('gzbr_bad_doc', 'Dossier non valido.', array('status'=>400));
    }
    $title = $doc['title'] ?? '';
    $excerpt = $doc['excerpt'] ?? '';
    if (!is_string($title) || strlen(trim($title)) < 20 || strlen($title) > 145 ||
        !is_string($excerpt) || strlen(trim($excerpt)) < 40) {
        return new WP_Error('gzbr_text', 'Titolo o sommario non valido.', array('status'=>400));
    }
    $review = $doc['review'] ?? null;
    $flags = array('facts_checked','primary_sources_verified','original_text_approved',
                   'media_rights_approved','title_checked','editor_approved');
    if (!is_array($review)) {
        return new WP_Error('gzbr_review','Approvazioni mancanti.',array('status'=>400));
    }
    foreach ($flags as $flag) {
        if (($review[$flag] ?? false) !== true) {
            return new WP_Error('gzbr_review','Approvazione mancante.',array('status'=>400));
        }
    }
    $sources = $doc['sources'] ?? null;
    if (!is_array($sources) || !$sources) {
        return new WP_Error('gzbr_sources','Fonti mancanti.',array('status'=>400));
    }
    foreach ($sources as $source) {
        if (!is_array($source) || !is_string($source['url'] ?? null) ||
            wp_parse_url($source['url'],PHP_URL_SCHEME) !== 'https' ||
            !wp_http_validate_url($source['url']) || !is_string($source['name'] ?? null) ||
            trim($source['name']) === '') {
            return new WP_Error('gzbr_sources','Fonti non valide.',array('status'=>400));
        }
    }
    $sections = $doc['sections'] ?? null;
    if (!is_array($sections) || count($sections) < 3 || count($sections) > 60) {
        return new WP_Error('gzbr_sections','Sezioni insufficienti o eccessive.',array('status'=>400));
    }
    $words = 0;
    $html = '';
    $paragraphs = 0;
    foreach ($sections as $section) {
        if (!is_array($section) || !in_array($section['type'] ?? '', array('paragraph','h2','h3'), true) ||
            !is_string($section['text'] ?? null) || trim($section['text']) === '') {
            return new WP_Error('gzbr_sections','Blocco non valido.',array('status'=>400));
        }
        $words += preg_match_all("/[\\p{L}\\p{N}]+(?:['\u{2019}-][\\p{L}\\p{N}]+)*/u", $section['text']);
        $tag = $section['type'] === 'paragraph' ? 'p' : $section['type'];
        $html .= '<'.$tag.'>'.(function_exists('gzbr_inline_emphasis') ? gzbr_inline_emphasis($section['text']) : esc_html($section['text'])).'</'.$tag.'>';
        if ($tag === 'p') $paragraphs++;
    }
    if ($words < 180 || $paragraphs < 2) {
        return new WP_Error('gzbr_length','Articolo troppo breve.',array('status'=>400,'words'=>$words,'paragraphs'=>$paragraphs,'expected_words'=>180,'expected_paragraphs'=>2));
    }
    $cover = $doc['cover'] ?? null;
    $inline = $doc['inside_photo'] ?? null;
    // Fix10: up to 3 inside photos (cover excluded), each licensed/pertinent.
    $inside_list = $doc['inside_photos'] ?? ($inline!==null ? array($inline) : array());
    // Luca 17/12: 2-3 distinct contextual inside images; licensed photos
    // first, declared pertinent illustrations as fallback. Never anonymous.
    $inside_ill = $doc['inside_illustrations'] ?? array();
    if (!is_array($inside_list) || !is_array($inside_ill) ||
        count($inside_list)+count($inside_ill)>3)
        return new WP_Error('gzbr_media','Foto interne non valide.',array('status'=>400));
    $graphic = ($doc['media_mode']??'')==='editorial_graphic';
    if ($graphic) {
        if (!gzbr_graphic_ready($cover,$doc))return new WP_Error('gzbr_graphic','Copertina originale non verificata.',array('status'=>400));
        $cover_url=wp_get_attachment_url($cover['media_id']);
    } else {
    $single=($doc['media_mode']??'')==='commons_cover';
    $cover_url = gzbr_image($cover);
    if (!$cover_url || (!$single && !$inside_list)) {
        return new WP_Error('gzbr_media','Sono obbligatorie foto autorizzate già nella Libreria Media.',array('status'=>400));
    }
    }
    // Insert inside figures spread through the article (after p2, p4, p6),
    // each with caption: alt text + credit/license attribution.
    $positions=array(2,4,6);
    foreach (array_values($inside_list) as $i=>$photo) {
        $url=gzbr_image($photo);
        if (!$url || !is_array($photo) || empty($photo['alt']))
            return new WP_Error('gzbr_media','Foto interna non verificata.',array('status'=>400));
        $caption=esc_html($photo['alt']);
        if (function_exists('gzbr_attribution') && gzbr_attribution($photo))
            $caption.=' <span class="gzbr-inside-credit">'.gzbr_attribution($photo).'</span>';
        $figure='<figure class="wp-block-image genzone-licensed-photo gzbr-inside-photo" data-gz-caption="keep">'.
            '<img src="'.esc_url($url).'" alt="'.esc_attr($photo['alt']).'" loading="lazy">'.
            '<figcaption>'.$caption.'</figcaption></figure>';
        $needle='</p>';$pos=false;$offset=0;$count=0;
        while ($count<$positions[$i] && ($found=strpos($html,$needle,$offset))!==false) {
            $pos=$found;$offset=$found+strlen($needle);$count++;
        }
        if ($pos!==false) $html=substr_replace($html,$figure,$pos+strlen($needle),0);
        else $html.=$figure;
    }
    $ill_positions=array(3,5,7);$ill_ids=array();
    foreach (array_values($inside_ill) as $i=>$ill) {
        if (!is_array($ill) || !is_int($ill['media_id']??null) ||
            isset($ill_ids[$ill['media_id']]) ||
            !is_string($ill['slug']??null) ||
            !preg_match('/^[a-z0-9]+(?:-[a-z0-9]+)*-inside-[1-3]$/D',$ill['slug']) ||
            empty($ill['alt']) || empty($ill['caption']) || empty($ill['credit']) ||
            strlen($ill['alt'])>400 || strlen($ill['caption'])>400 ||
            get_post_meta($ill['media_id'],'_gzbr_graphic_slug',true)!==$ill['slug'] ||
            get_post_meta($ill['media_id'],'_gzbr_graphic_title',true)!==sanitize_text_field($doc['title']??'') ||
            get_post_meta($ill['media_id'],'_gzbr_graphic_sha256',true)!==($ill['sha256']??'') ||
            get_post_meta($ill['media_id'],'_gzbr_media_verified',true)!=='yes' ||
            get_post_meta($ill['media_id'],'_gzbr_commons_source',true)!=='')
            return new WP_Error('gzbr_media','Illustrazione interna non verificata.',array('status'=>400));
        $ill_ids[$ill['media_id']]=true;
        $url=wp_get_attachment_url($ill['media_id']);
        if (!$url || wp_parse_url($url,PHP_URL_HOST)!==GZBR_HOST)
            return new WP_Error('gzbr_media','Illustrazione interna non disponibile.',array('status'=>400));
        $figure='<figure class="wp-block-image gzbr-inside-photo gzbr-inside-illustration" data-gz-caption="keep">'.
            '<img src="'.esc_url($url).'" alt="'.esc_attr($ill['alt']).'" loading="lazy">'.
            '<figcaption>'.esc_html($ill['caption']).' <span class="gzbr-inside-credit">'.
            esc_html($ill['credit']).'</span></figcaption></figure>';
        $needle='</p>';$pos=false;$offset=0;$count=0;
        while ($count<$ill_positions[$i] && ($found=strpos($html,$needle,$offset))!==false) {
            $pos=$found;$offset=$found+strlen($needle);$count++;
        }
        if ($pos!==false) $html=substr_replace($html,$figure,$pos+strlen($needle),0);
        else $html.=$figure;
    }
    $provider=gzbr_focus_provider();
    $body=implode(' ',array_column($sections,'text'));
    $keyword=$doc['focus_keyword']??gzbr_focus_derive($title,$body);
    if(!$provider||!gzbr_focus_valid($keyword,$title,$body))return new WP_Error('gzbr_seo_keyword','Parola chiave SEO non verificata nel titolo e nel testo, o plugin SEO non supportato.',array('status'=>400));
    $keyword=trim($keyword);
    $slug = $doc['slug'];
    // Check ALL statuses, including trash, to fail closed against duplicates.
    $existing = get_posts(array('name'=>$slug,'post_type'=>'post','post_status'=>'any',
       'posts_per_page'=>1,'fields'=>'ids','suppress_filters'=>true));
    $trashed = get_posts(array('name'=>$slug,'post_type'=>'post','post_status'=>'trash',
       'posts_per_page'=>1,'fields'=>'ids','suppress_filters'=>true));
    if ($existing || $trashed) {
        return new WP_Error('gzbr_duplicate','Slug già presente, nessuna modifica.',array('status'=>409));
    }
    // Dedupe definitivo: titolo normalizzato/tema/slug-base contro
    // pubblicati+programmati oggi e ultimi 7 giorni, prima di creare.
    if (function_exists('gzbr_dedupe_guard')) {
        $dedupe = gzbr_dedupe_guard($doc);
        if (is_wp_error($dedupe)) return $dedupe;
    }
    $author = (int) get_option('gzbr_author_id', 0);
    if (!$author || !user_can($author, 'edit_posts')) {
        return new WP_Error('gzbr_author','Autore amministratore non configurato.',array('status'=>503));
    }
    $post_id = wp_insert_post(array(
        'post_type'=>'post','post_status'=>'draft','post_author'=>$author,
        'post_name'=>$slug,'post_title'=>sanitize_text_field($title),
        'post_excerpt'=>sanitize_textarea_field($excerpt),
        'post_content'=>wp_slash(wp_kses_post($html)),'comment_status'=>'closed',
    ), true);
    if (is_wp_error($post_id)) {
        return new WP_Error('gzbr_insert','WordPress non ha creato la bozza.',array('status'=>500));
    }
    if(!gzbr_focus_store_missing($post_id,$keyword,$provider)||!gzbr_focus_post_ready($post_id))return new WP_Error('gzbr_seo_save','Keyword SEO non salvata: bozza conservata, nessuna pubblicazione.',array('status'=>500,'post_id'=>$post_id));
    update_post_meta($post_id,'_gzbr_focus_gate','1');
    set_post_thumbnail($post_id, (int)$cover['media_id']);
    update_post_meta($post_id,'_gzbr_signed_dossier', '1');
    // Store editorial references separately from mandatory photo attribution.
    gzbr_store_editorial_sources($post_id,$sources);
    if ($graphic) {
        $kind=in_array($doc['cover_kind']??'',array('ai_illustration','original_illustration'),true)?$doc['cover_kind']:'original_illustration';
        update_post_meta($post_id,'_gzbr_media_mode','editorial_graphic');
        update_post_meta($post_id,'_gzbr_cover_kind',$kind);
        update_post_meta($post_id,'_gzbr_photo_credit',$kind==='ai_illustration'?'Immagine generata con intelligenza artificiale (illustrazione, non fotografia dell’evento)':'Illustrazione editoriale originale GENZONE (non fotografia dell’evento)');
        update_post_meta($post_id,'_gzbr_photo_license',$kind);
    } else {
        update_post_meta($post_id,'_gzbr_media_mode','commons_cover');
        update_post_meta($post_id,'_gzbr_photo_credit', sanitize_text_field($cover['credit']));
        update_post_meta($post_id,'_gzbr_photo_license', sanitize_text_field($cover['license']));
    }
    if (get_post_status($post_id) !== 'draft' || !has_post_thumbnail($post_id)) {
        wp_delete_post($post_id, true);
        return new WP_Error('gzbr_incomplete','Bozza incompleta annullata.',array('status'=>500));
    }
    return new WP_REST_Response(array('id'=>$post_id,'status'=>'draft','slug'=>get_post_field('post_name',$post_id)), 201);
}

add_action('rest_api_init', static function () {
    register_rest_route('genzone-bridge/v1','/ping',array(
        'methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_ping'
    ));
    register_rest_route('genzone-bridge/v1','/create-draft',array(
        'methods'=>'POST','permission_callback'=>'gzbr_validate_signature','callback'=>'gzbr_create_draft'
    ));
});

function gzbr_admin_action() {
    if (!current_user_can('manage_options')) wp_die('Non autorizzato.');
    check_admin_referer('gzbr_rotate','gzbr_nonce');
    if (!gzbr_allowed_site()) wp_die('Il dominio o HTTPS non è corretto.');
    $secret = bin2hex(random_bytes(32));
    update_option(GZBR_OPT, $secret, false);
    update_option('gzbr_author_id', get_current_user_id(), false);
    set_transient('gzbr_new_key_'.get_current_user_id(), $secret, 5 * MINUTE_IN_SECONDS);
    wp_safe_redirect(admin_url('tools.php?page=genzone-secure-bridge')); exit;
}
add_action('admin_post_gzbr_rotate','gzbr_admin_action');

function gzbr_admin_page() {
    if (!current_user_can('manage_options')) wp_die('Non autorizzato.');
    echo '<div class="wrap"><h1>GENZONE — Collegamento GitHub</h1>';
    echo '<p>Il server accetta soltanto richieste HTTPS firmate con chiave privata. La firma scade dopo 5 minuti e non può essere riutilizzata.</p>';
    if (!gzbr_allowed_site()) echo '<div class="notice notice-error"><p>HTTPS o dominio GENZONE non valido.</p></div>';
    $secret = get_transient('gzbr_new_key_'.get_current_user_id());
    if ($secret) {
        echo '<div class="notice notice-warning"><p><strong>Copia questa chiave adesso: comparirà una sola volta.</strong> Non inviarla in chat né archiviarla nel repository.</p>';
        echo '<p><input class="regular-text" type="text" readonly value="'.esc_attr($secret).'" style="width:580px;max-width:100%"></p>';
        echo '<p>In GitHub Settings → Secrets and variables → Actions salva con nome <code>GENZONE_BRIDGE_SECRET</code>.</p></div>';
        delete_transient('gzbr_new_key_'.get_current_user_id());
    }
    echo '<p><strong>Stato chiave:</strong> '.(get_option(GZBR_OPT)?'Attiva':'Non configurata').'</p>';
    echo '<form method="post" action="'.esc_url(admin_url('admin-post.php')).'">';
    echo '<input type="hidden" name="action" value="gzbr_rotate">';
    wp_nonce_field('gzbr_rotate','gzbr_nonce');
    submit_button(get_option(GZBR_OPT)?'Rigenera e revoca la chiave precedente':'Genera chiave per GitHub');
    echo '</form><p>Questa connessione accetta dossier approvati, pubblicazione immediata e programmazione nativa WordPress con due immagini autorizzate. La chiave già configurata rimane valida.</p>';
    echo '<p>Per prima cosa eseguire il workflow «GENZONE — test bridge firmato» che verifica la firma senza creare bozze.</p></div>';
}
add_action('admin_menu',static function(){
    if (gzbr_allowed_site()) add_management_page('GENZONE — Collegamento GitHub','GENZONE — Collegamento GitHub',
      'manage_options','genzone-secure-bridge','gzbr_admin_page');
});

require_once plugin_dir_path(__FILE__) . 'genzone-editorial-sources.php';
require_once plugin_dir_path(__FILE__) . 'genzone-focus-keywords.php';
require_once plugin_dir_path(__FILE__) . 'genzone-feed-indexing.php';
require_once plugin_dir_path(__FILE__) . 'genzone-original-graphic.php';
require_once plugin_dir_path(__FILE__) . 'genzone-publication.php';
require_once plugin_dir_path(__FILE__) . 'genzone-polls.php';
require_once plugin_dir_path(__FILE__) . 'genzone-social-embeds.php';

require_once plugin_dir_path(__FILE__) . 'genzone-photo-repair.php';

require_once plugin_dir_path(__FILE__) . 'genzone-scheduling.php';
require_once plugin_dir_path(__FILE__) . 'genzone-dedupe.php';

require_once plugin_dir_path(__FILE__) . 'genzone-archive-repairs.php';

require_once plugin_dir_path(__FILE__) . 'genzone-real-cover.php';
