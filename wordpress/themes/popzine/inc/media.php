<?php
/** Gen-Zone official interview, podcast and video embeds. No third-party load before click. */
if (!defined('ABSPATH')) { exit; }

/** Parse only explicitly supported HTTPS providers. Never use arbitrary embed HTML from post meta. */
function gz_media_provider($input_url) {
    $url = esc_url_raw(trim((string) $input_url), array('https'));
    if (!$url) { return null; }
    $p = wp_parse_url($url);
    if (!is_array($p) || !isset($p['scheme'], $p['host']) || strtolower($p['scheme']) !== 'https' || isset($p['user']) || isset($p['pass'])) { return null; }
    $host = strtolower($p['host']);
    $path = isset($p['path']) ? $p['path'] : '';
    $query = array();
    if (isset($p['query'])) { wp_parse_str($p['query'], $query); }
    if (in_array($host, array('youtu.be', 'www.youtube.com', 'youtube.com', 'm.youtube.com'), true)) {
        $id = '';
        if ($host === 'youtu.be') { $id = trim($path, '/'); }
        elseif (preg_match('~^/(?:shorts|embed|live)/([a-zA-Z0-9_-]{11})/?$~', $path, $m)) { $id = $m[1]; }
        elseif ($path === '/watch' && isset($query['v']) && is_string($query['v'])) { $id = $query['v']; }
        if (!preg_match('~^[a-zA-Z0-9_-]{11}$~', $id)) { return null; }
        return array('name'=>'YouTube', 'type'=>'video', 'embed'=>'https://www.youtube-nocookie.com/embed/' . $id . '?rel=0', 'url'=>$url);
    }
    if ($host === 'open.spotify.com') {
        if (preg_match('~^/(?:intl-[a-z]{2}/)?(episode|show)/([a-zA-Z0-9]{12,30})/?$~', $path, $m)) {
            return array('name'=>'Spotify', 'type'=>'audio', 'embed'=>'https://open.spotify.com/embed/' . $m[1] . '/' . $m[2], 'url'=>$url);
        }
        return null; // No music albums/tracks: interview/podcast only.
    }
    if (in_array($host, array('soundcloud.com', 'www.soundcloud.com'), true)) {
        if (!preg_match('~^/[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+(?:/)?$~', $path)) { return null; }
        $clean = 'https://soundcloud.com' . rtrim($path, '/');
        return array('name'=>'SoundCloud', 'type'=>'audio', 'embed'=>'https://w.soundcloud.com/player/?url=' . rawurlencode($clean) . '&auto_play=false&hide_related=true&show_comments=false', 'url'=>$clean);
    }
    if (in_array($host, array('tiktok.com','www.tiktok.com','m.tiktok.com'), true)) {
        if (preg_match('~/video/([0-9]{12,24})(?:/)?$~', $path, $m)) {
            return array('name'=>'TikTok', 'type'=>'video', 'embed'=>'https://www.tiktok.com/player/v1/' . $m[1] . '?autoplay=0', 'url'=>$url);
        }
        return null;
    }
    if (in_array($host, array('instagram.com','www.instagram.com'), true)) {
        if (preg_match('~^/(?:p|reel|tv)/[a-zA-Z0-9_-]+/?$~', $path)) {
            return array('name'=>'Instagram', 'type'=>'external', 'embed'=>'', 'url'=>'https://www.instagram.com' . $path);
        }
    }
    return null;
}

/** Accessible, responsive consent gate. The external iframe is constructed only on click. */
function gz_media_render($url, $title = '', $label = 'intervista', $source = '') {
    $provider = gz_media_provider($url);
    if (!$provider) { return ''; }
    $title = trim(wp_strip_all_tags($title));
    $title = $title !== '' ? $title : 'Contenuto di ' . $provider['name'];
    $label = in_array($label, array('intervista','podcast','video','reel','audio','approfondimento'), true) ? $label : 'intervista';
    $source = trim(wp_strip_all_tags($source));
    $out = '<section class="gz-media-unit" aria-label="Contenuto multimediale: ' . esc_attr($title) . '">';
    $out .= '<span class="gz-media-kicker">✦ GEN-ZONE PLAY · ' . esc_html(strtoupper($label)) . '</span>';
    $out .= '<h3 class="gz-media-title">' . esc_html($title) . '</h3>';
    if ($source) { $out .= '<p class="gz-media-credit">Fonte: ' . esc_html($source) . '</p>'; }
    if ($provider['type'] === 'external') {
        $out .= '<p class="gz-media-desc">Questo contenuto si apre su Instagram: non viene caricato alcun tracker sul nostro sito.</p>';
    } else {
        $out .= '<p class="gz-media-desc">Il player esterno di ' . esc_html($provider['name']) . ' viene caricato soltanto se scegli di aprirlo. Il servizio potrebbe trattare dati e utilizzare cookie secondo la propria informativa privacy.</p>';
        $out .= '<button class="gz-media-load" type="button" data-gz-embed="' . esc_attr($provider['embed']) . '" data-gz-type="' . esc_attr($provider['type']) . '" data-gz-name="' . esc_attr($provider['name']) . '" aria-label="Carica ' . esc_attr($label) . ' da ' . esc_attr($provider['name']) . '">▶ Carica e ' . ($provider['type'] === 'audio' ? 'ascolta' : 'guarda') . '</button>';
        $out .= '<div class="gz-media-player" aria-live="polite"></div>';
    }
    $out .= '<a class="gz-media-original" href="' . esc_url($provider['url']) . '" target="_blank" rel="noopener noreferrer nofollow">Apri su ' . esc_html($provider['name']) . ' ↗</a>';
    $out .= '</section>';
    return $out;
}

/** Insert multiple media boxes at the exact point needed in a WordPress article. */
add_shortcode('gz_media', function($atts) {
    $a = shortcode_atts(array('url'=>'', 'title'=>'', 'kind'=>'intervista', 'source'=>''), $atts, 'gz_media');
    return gz_media_render($a['url'], $a['title'], $a['kind'], $a['source']);
});

/** Optional featured media at the top of the article, edited from the post screen. */
function gz_media_post_feature($post_id) {
    $url = get_post_meta($post_id, '_gz_media_url', true);
    if (!$url) { return; }
    if (get_post_meta($post_id, '_gz_media_reviewed', true) !== '1') { return; }
    echo gz_media_render($url,
        get_post_meta($post_id, '_gz_media_title', true),
        get_post_meta($post_id, '_gz_media_kind', true),
        get_post_meta($post_id, '_gz_media_source', true)
    );
}

add_action('add_meta_boxes_post', function() {
    add_meta_box('gz-article-media', 'Gen-Zone Play · Audio e video', 'gz_media_metabox', 'post', 'normal', 'default');
});
function gz_media_metabox($post) {
    wp_nonce_field('gz_media_save', 'gz_media_nonce');
    $url = get_post_meta($post->ID, '_gz_media_url', true);
    $title = get_post_meta($post->ID, '_gz_media_title', true);
    $source = get_post_meta($post->ID, '_gz_media_source', true);
    $kind = get_post_meta($post->ID, '_gz_media_kind', true);
    $reviewed = get_post_meta($post->ID, '_gz_media_reviewed', true) === '1';
    echo '<p>Intervista audio, podcast, video o Reel ufficiale. Il lettore compare dopo l’introduzione. Per altri riquadri usa lo shortcode indicato sotto.</p>';
    echo '<p><label for="gz-media-url"><strong>Link ufficiale HTTPS</strong></label><br><input style="width:100%" type="url" id="gz-media-url" name="gz_media_url" value="' . esc_attr($url) . '" placeholder="https://open.spotify.com/episode/..." /></p>';
    echo '<p><label for="gz-media-title"><strong>Titolo del contenuto</strong></label><br><input style="width:100%" type="text" id="gz-media-title" name="gz_media_title" value="' . esc_attr($title) . '" maxlength="180" /></p>';
    echo '<p><label for="gz-media-source"><strong>Fonte / intervistatore</strong></label><br><input style="width:100%" type="text" id="gz-media-source" name="gz_media_source" value="' . esc_attr($source) . '" maxlength="180" /></p>';
    echo '<p><label for="gz-media-kind"><strong>Tipo</strong></label> <select id="gz-media-kind" name="gz_media_kind">';
    foreach (array('intervista'=>'Intervista','podcast'=>'Podcast','video'=>'Video','reel'=>'Reel','audio'=>'Audio','approfondimento'=>'Approfondimento') as $value=>$name) {
        echo '<option value="' . esc_attr($value) . '" ' . selected($kind, $value, false) . '>' . esc_html($name) . '</option>';
    }
    echo '</select></p>';
    echo '<p><label><input type="checkbox" name="gz_media_reviewed" value="1" ' . checked($reviewed, true, false) . '> Ho verificato che il link è ufficiale o incorporabile e il contenuto è adatto a questo articolo.</label></p>';
    echo '<p><small>Supportati: Spotify episodi/podcast, SoundCloud, YouTube/Shorts, TikTok; Instagram come collegamento esterno. Nessun audio o video viene copiato sul server.</small></p>';
    echo '<p><small>Per inserire un contenuto nel punto esatto del testo usa <code>[gz_media url="https://..." title="Intervista a..." kind="intervista" source="Fonte ufficiale"]</code>. Anche questi contenuti richiedono verifica editoriale.</small></p>';
}
add_action('save_post_post', function($post_id) {
    if (!isset($_POST['gz_media_nonce']) || !wp_verify_nonce(sanitize_text_field(wp_unslash($_POST['gz_media_nonce'])), 'gz_media_save')) { return; }
    if (!current_user_can('edit_post', $post_id) || (defined('DOING_AUTOSAVE') && DOING_AUTOSAVE) || wp_is_post_revision($post_id)) { return; }
    $fields = array('gz_media_url'=>'_gz_media_url','gz_media_title'=>'_gz_media_title','gz_media_source'=>'_gz_media_source','gz_media_kind'=>'_gz_media_kind');
    foreach ($fields as $field=>$meta) {
        $value = isset($_POST[$field]) && is_string($_POST[$field]) ? wp_unslash($_POST[$field]) : '';
        if ($field === 'gz_media_url') { $value = gz_media_provider($value) ? esc_url_raw($value, array('https')) : ''; }
        elseif ($field === 'gz_media_kind') { $value = in_array($value, array('intervista','podcast','video','reel','audio','approfondimento'), true) ? $value : 'intervista'; }
        else { $value = sanitize_text_field($value); }
        update_post_meta($post_id, $meta, $value);
    }
    update_post_meta($post_id, '_gz_media_reviewed', (!empty($_POST['gz_media_reviewed']) && get_post_meta($post_id, '_gz_media_url', true)) ? '1' : '0');
});
