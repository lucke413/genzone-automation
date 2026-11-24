<?php
/**
 * Plugin Name: GENZONE Local Social Players v10
 * Description: Reader-consent click-to-load players for exact official posts on LocalWP.
 * Version: 1.0.0
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url(), PHP_URL_HOST),
              array('genzone-test.local', 'genzone.altervista.org'), true)) { return; }

function genzone_v10_social_shortcode($atts) {
    $a = shortcode_atts(array('platform'=>'', 'id'=>'', 'type'=>'reel', 'title'=>'Post originale'), $atts, 'genzone_media_embed');
    $p = strtolower(sanitize_key($a['platform']));
    $id = (string)$a['id'];
    $kind = sanitize_key($a['type']);
    $src = '';
    $permalink = '';
    if ($p === 'instagram' && in_array($kind, array('p','reel','tv'), true) &&
        preg_match('/^[A-Za-z0-9_-]{4,80}$/D', $id)) {
        $src = 'https://www.instagram.com/' . $kind . '/' . rawurlencode($id) . '/embed/';
        $permalink = 'https://www.instagram.com/' . $kind . '/' . rawurlencode($id) . '/';
    } elseif ($p === 'tiktok' && preg_match('/^[0-9]{12,22}$/D', $id)) {
        $src = 'https://www.tiktok.com/embed/v2/' . rawurlencode($id);
        $permalink = 'https://www.tiktok.com/';
    } elseif ($p === 'youtube' && preg_match('/^[A-Za-z0-9_-]{11}$/D', $id)) {
        $src = 'https://www.youtube-nocookie.com/embed/' . rawurlencode($id);
        $permalink = 'https://www.youtube.com/watch?v=' . rawurlencode($id);
    } else {
        return '';
    }
    $title = sanitize_text_field((string)$a['title']);
    $portrait = ($p !== 'youtube');
    $shape = $portrait ? 'portrait' : 'landscape';
    return '<div class="genzone-v10-social-embed genzone-v10-social-' . esc_attr($shape) . '" ' .
           'data-player="' . esc_attr($src) . '" aria-label="' . esc_attr($title) . '">' .
           '<p class="gz10-consent-title">▶ ' . esc_html($title) . '</p>' .
           '<p class="gz10-consent-note">Video o post ufficiale di ' . esc_html(ucfirst($p)) .
           '. Il player si carica solo dopo il tuo clic.</p>' .
           '<button type="button" class="gz10-consent-play" aria-label="Carica player ufficiale di ' .
           esc_attr(ucfirst($p)) . '">Guarda il post</button>' .
           '<p><a href="' . esc_url($permalink) .
           '" target="_blank" rel="noopener noreferrer">Apri la piattaforma ufficiale</a></p></div>';
}
add_shortcode('genzone_media_embed','genzone_v10_social_shortcode');

function genzone_v10_social_styles() {
    wp_register_style('genzone-v10-social', false, array(), '1.0.0');
    wp_enqueue_style('genzone-v10-social');
    wp_add_inline_style('genzone-v10-social', '
      .genzone-v10-social-embed{max-width:680px;width:100%;box-sizing:border-box;
        border-radius:20px;padding:20px 22px;margin:20px 0;
        background:linear-gradient(150deg,#1b0c31,#4b1676);
        border:1px solid #bb50dd;color:#fff;text-align:center}
      .genzone-v10-social-portrait{max-width:350px}
      .gz10-consent-title{color:#fff!important;font-size:1.15rem;font-weight:800;margin:0 0 12px}
      .gz10-consent-note{color:#f1e7fc!important;font-size:.9rem}
      .gz10-consent-play{border:0;background:#d6fb5b;color:#241137;border-radius:40px;
        padding:12px 20px;font-weight:850;cursor:pointer}
      .genzone-v10-social-embed a{color:#eea6ff!important}
      .genzone-v10-social-embed iframe{display:block;width:100%;border:0;border-radius:13px;
        aspect-ratio:9/16;background:#1d1031}
      .genzone-v10-social-landscape iframe{aspect-ratio:16/9}
    ');
}
add_action('wp_enqueue_scripts', 'genzone_v10_social_styles', 35);

function genzone_v10_social_js() {
    ?>
    <script>
    (function() {
      document.addEventListener('click', function(event) {
        const btn = event.target.closest('.gz10-consent-play');
        if (!btn) return;
        const wrapper = btn.closest('.genzone-v10-social-embed');
        if (!wrapper || wrapper.dataset.loaded) return;
        const url = wrapper.dataset.player;
        let parsed;
        try { parsed = new URL(url); } catch (e) { return; }
        if (parsed.protocol !== 'https:' ||
            !['www.instagram.com','www.tiktok.com','www.youtube-nocookie.com'].includes(parsed.hostname))
            return;
        const iframe = document.createElement('iframe');
        iframe.src = url;
        iframe.title = wrapper.getAttribute('aria-label') || 'Post ufficiale';
        iframe.loading = 'lazy';
        iframe.referrerPolicy = 'strict-origin-when-cross-origin';
        iframe.allow = 'fullscreen; encrypted-media; picture-in-picture';
        iframe.setAttribute('allowfullscreen','');
        const info = wrapper.querySelector('.gz10-consent-note');
        if (info) info.textContent = 'Contenuto esterno caricato da ' + parsed.hostname + '.';
        btn.replaceWith(iframe);
        wrapper.dataset.loaded = '1';
      });
    })();
    </script>
    <?php
}
add_action('wp_footer', 'genzone_v10_social_js', 95);
