<?php
/**
 * Plugin Name: GENZONE POP experience (LocalWP)
 * Description: Editorial POP LOVE, POP BATTLE, Love Match and safe ad placements.
 * Version: 14.0.0
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url('/'), PHP_URL_HOST),
              array('genzone-test.local', 'genzone.altervista.org'), true)) { return; }

function gzpop_assets() {
    wp_enqueue_style('genzone-pop-experience', plugin_dir_url(__FILE__) . 'genzone-v13-assets/pop-experience.css', array(), '14.0.0');
}
add_action('wp_enqueue_scripts', 'gzpop_assets', 70);

function gzpop_love_shortcode() {
    // Only genuine already-published editorial posts; never fabricate news or dates.
    $category = get_category_by_slug('amore-vita');
    if (!$category || is_wp_error($category)) { $category = get_category_by_slug('people-gossip'); }
    $args = array('post_status'=>'publish','posts_per_page'=>6,'ignore_sticky_posts'=>true,
                  'no_found_rows'=>true, 'orderby'=>'date','order'=>'DESC');
    if ($category && !is_wp_error($category)) { $args['cat'] = (int) $category->term_id; }
    else { return '<section class="gzpop-panel"><h2>POP LOVE ♡</h2><p>Le storie verificate arriveranno qui.</p></section>'; }
    $posts = array_values(array_filter(get_posts($args), static function ($post) {
        $title = get_the_title($post);
        return (bool) preg_match('~(?:coppia|flirt|amore|innamorat|fidanzat|separat|lasciat|bacio|relazione|crush|matrimon|cuore|sentiment)~iu', $title);
    }));
    $html = '<section class="gzpop-panel gzpop-love" aria-label="POP LOVE"><p class="gzpop-eyebrow">AMORI · FLIRT · RELAZIONI VIP</p><h2>POP LOVE <span aria-hidden="true">♡</span></h2><p>Storie, coppie e curiosità dal mondo dello spettacolo.</p><div class="gzpop-cards">';
    foreach ($posts as $post) {
        $url = get_permalink($post);
        $title = get_the_title($post);
        $html .= '<article class="gzpop-story"><a href="' . esc_url($url) . '">';
        if (has_post_thumbnail($post)) {
            $html .= get_the_post_thumbnail($post, 'medium_large', array('loading'=>'lazy'));
        }
        $html .= '<span class="gzpop-story-title">' . esc_html($title) . '</span></a><time datetime="' .
                 esc_attr(get_the_date('c',$post)) . '">' .
                 esc_html(get_the_date('d/m/Y',$post)) . ' · ' .
                 esc_html(human_time_diff(get_post_time('U', true, $post), current_time('timestamp', true))) .
                 ' fa</time></article>';
    }
    if (!$posts) { $html .= '<p>Nessuna notizia pubblicata in questa categoria. Aggiungeremo solo contenuti verificati.</p>'; }
    $html .= '</div></section>';
    return $html;
}
add_shortcode('gz_pop_love','gzpop_love_shortcode');

function gzpop_battle_shortcode() {
    $date = new DateTimeImmutable('now', new DateTimeZone('Europe/Rome'));
    $ids = array('battle_music','battle_screen','battle_pop');
    $id = $ids[((int)$date->format('z')) % count($ids)];
    $content = function_exists('genzone_poll_shortcode') ? genzone_poll_shortcode(array('id'=>$id)) :
        '<p>Il sondaggio sarà disponibile quando il modulo di votazione è attivo.</p>';
    return '<section class="gzpop-panel gzpop-battle" aria-label="POP BATTLE"><p class="gzpop-eyebrow">LA SFIDA DEL ' .
        esc_html($date->format('d/m/Y')) . '</p><h2>POP BATTLE ⚡</h2>' . $content .
        '<p class="gzpop-note">Le sfide ruotano ogni giorno; i risultati raccolgono voti reali e possono includere voti dei precedenti turni della stessa sfida.</p></section>';
}
add_shortcode('gz_pop_battle','gzpop_battle_shortcode');

function gzpop_love_match_shortcode() {
    $signs = array('Ariete','Toro','Gemelli','Cancro','Leone','Vergine','Bilancia','Scorpione','Sagittario','Capricorno','Acquario','Pesci');
    $html = '<section class="gzpop-panel gzpop-match" aria-label="Love Match"><p class="gzpop-eyebrow">GIOCO ZODIACALE</p><h2>LOVE MATCH ✦</h2><p>Scegli due segni per una compatibilità tutta da giocare. Non è una previsione scientifica.</p><div class="gzpop-match-form">';
    foreach (array('a'=>'Primo segno','b'=>'Secondo segno') as $key=>$label) {
        $html .= '<label>' . esc_html($label) . '<select class="gzpop-sign-' . esc_attr($key) . '">';
        foreach ($signs as $sign) { $html .= '<option value="' . esc_attr($sign) . '">' . esc_html($sign) . '</option>'; }
        $html .= '</select></label>';
    }
    return $html . '</div><button type="button" class="gzpop-match-btn">Scopri la coppia ♡</button><p class="gzpop-match-result" role="status" aria-live="polite"></p></section>';
}
add_shortcode('gz_love_match','gzpop_love_match_shortcode');

/** Widget areas allow banner configuration from WordPress, without editing PHP. */
function gzpop_register_ad_areas() {
    $labels = array('top'=>'Testata','inline'=>'Dentro articolo',
                    'sidebar'=>'Colonna laterale','mobile'=>'Mobile');
    foreach ($labels as $key=>$label) {
        register_sidebar(array(
            'name'=>'GENZONE Pubblicità — ' . $label,
            'id'=>'gzpop-ad-' . $key,
            'description'=>'Lasciare vuoto finché non è configurato un circuito consentito.',
            'before_widget'=>'<div class="gzpop-ad-widget">',
            'after_widget'=>'</div>',
            'before_title'=>'<h3 class="gzpop-ad-title">',
            'after_title'=>'</h3>',
        ));
    }
}
add_action('widgets_init','gzpop_register_ad_areas');

function gzpop_ad_shortcode($atts) {
    $atts = shortcode_atts(array('position'=>'inline'),$atts,'gz_ad_slot');
    $position = sanitize_key($atts['position']);
    if (!in_array($position,array('top','inline','sidebar','mobile'),true)) { return ''; }
    // Empty by default: never render artificial advertising placeholders.
    $area = 'gzpop-ad-' . $position;
    $code = '';
    if (is_active_sidebar($area)) {
        ob_start();
        dynamic_sidebar($area);
        $code = ob_get_clean();
    }
    if ($code === '') { $code = apply_filters('gzpop_ad_markup', '', $position); }
    if (!is_string($code) || trim($code) === '') {
        // Editorial preview, visible to authorized admins only.
        if (!is_user_logged_in() || !current_user_can('manage_options')) { return ''; }
        $labels = array('top'=>'Leaderboard / testata','inline'=>'Dentro articolo',
            'sidebar'=>'Sidebar','mobile'=>'Mobile');
        return '<aside class="gzpop-ad gzpop-ad-' . esc_attr($position) .
            ' gzpop-ad-preview" aria-label="Anteprima posizione pubblicitaria"><span class="gzpop-ad-label">' .
            'PUBBLICITÀ — ANTEPRIMA REDAZIONE</span><strong>Spazio ' .
            esc_html($labels[$position]) .
            '</strong><span>Configura un widget pubblicitario; non è un annuncio attivo.</span></aside>';
    }
    return '<aside class="gzpop-ad gzpop-ad-' . esc_attr($position) . '" aria-label="Pubblicità"><span class="gzpop-ad-label">Pubblicità</span>' .
        wp_kses_post($code) . '</aside>';
}
add_shortcode('gz_ad_slot','gzpop_ad_shortcode');

/**
 * Optional homepage showcase. Insert only for the main WordPress loop,
 * never alter the theme files, page content, existing IDs or archive terms.
 */
function gzpop_home_showcase() {
    return '<div class="gzpop-home-showcase" aria-label="GENZONE rubriche">' .
        do_shortcode('[gz_ad_slot position="top"]') .
        do_shortcode('[gz_pop_love]') .
        do_shortcode('[gz_ad_slot position="mobile"]') .
        do_shortcode('[gz_pop_battle]') .
        '<nav class="gzpop-home-links" aria-label="Esplora GENZONE">' .
        '<a href="' . esc_url(gzpop_existing_category_url('oroscopo')) . '">Oroscopo e Love Match</a>' .
        '<a href="' . esc_url(gzpop_existing_category_url('poster-wallpaper')) . '">Poster & Wallpaper</a>' .
        '<a href="' . esc_url(gzpop_existing_category_url('compleanni')) . '">Compleanni</a>' .
        '</nav></div>';
}
function gzpop_existing_category_url($slug) {
    $category = get_category_by_slug($slug);
    return $category && !is_wp_error($category) ? get_category_link($category) : home_url('/');
}
add_shortcode('gz_pop_home','gzpop_home_showcase');

/** Prepend showcase to the first main homepage loop only; prevent duplicates. */
function gzpop_home_loop_start($query) {
    static $rendered = false;
    if ($rendered || is_admin() || is_feed() || !is_front_page() ||
        !method_exists($query, 'is_main_query') || !$query->is_main_query()) { return; }
    // The Altervista magazine page explicitly renders its own showcase.
    // Do not prepend the legacy showcase a second time.
    if (is_page()) {
        $page=get_queried_object();
        if ($page instanceof WP_Post && has_shortcode($page->post_content, 'gzav_home')) { return; }
    }
    $rendered = true;
    echo gzpop_home_showcase();
}
add_action('loop_start','gzpop_home_loop_start', 8);

/** Retire only the old letter destination from classic navigation. */
function gzpop_remove_retired_letter_menu($items) {
    return array_values(array_filter($items, static function ($item) {
        $url = isset($item->url) ? (string)$item->url : '';
        $parsed = wp_parse_url($url);
        $path = is_array($parsed) ? ($parsed['path'] ?? '') : '';
        return !preg_match('~/(?:posta-del-cuore|genzone-amore-vita-posta-del-cuore)(?:/|$)~i', $path);
    }));
}
add_filter('wp_nav_menu_objects','gzpop_remove_retired_letter_menu', 20);

/** Insert non-disruptive ad positions into articles only when approved markup exists. */
function gzpop_post_ad_positions($content) {
    if (is_admin() || is_feed() || !is_singular('post') ||
        !in_the_loop() || !is_main_query()) { return $content; }
    $ad = do_shortcode('[gz_ad_slot position="inline"]');
    if (!$ad) { return $content; }
    $parts = preg_split('~(</p>)~i', $content, -1, PREG_SPLIT_DELIM_CAPTURE);
    if (!is_array($parts)) { return $content; }
    $paragraphs = 0;
    $result = '';
    $inserted = false;
    foreach ($parts as $part) {
        $result .= $part;
        if (strtolower($part) === '</p>') {
            $paragraphs++;
            if ($paragraphs === 3) { $result .= $ad; $inserted = true; }
        }
    }
    return $inserted ? $result : $content;
}
add_filter('the_content','gzpop_post_ad_positions', 95);

/**
 * Only show videos explicitly linked to a specific post and trusted
 * provider. Never auto-attach a random clip from search results.
 */
function gzpop_verified_video_url($url) {
    if (!is_string($url) || strlen($url) > 500) { return ''; }
    $parts = wp_parse_url(trim($url));
    if (!is_array($parts) || ($parts['scheme'] ?? '') !== 'https' ||
        isset($parts['user']) || isset($parts['pass']) ||
        isset($parts['port']) || isset($parts['fragment'])) { return ''; }
    $host = strtolower((string)($parts['host'] ?? ''));
    if (!in_array($host, array('www.youtube.com','youtube.com','youtu.be',
        'www.vimeo.com','vimeo.com'), true)) { return ''; }
    return esc_url_raw($url, array('https'));
}
function gzpop_optional_video($content) {
    if (is_admin() || is_feed() || !is_singular('post') ||
        !in_the_loop() || !is_main_query()) { return $content; }
    $id = get_the_ID();
    $url = gzpop_verified_video_url(get_post_meta($id, '_genzone_verified_video_url', true));
    if (!$url) { return $content; }
    $embed = wp_oembed_get($url, array('width'=>900));
    if (!$embed) { return $content; }
    $source = get_post_meta($id, '_genzone_verified_video_source', true);
    if (!is_string($source) || trim($source) === '') { return $content; }
    return $content . '<section class="gzpop-video" aria-label="Video verificato">' .
        '<h2>Guarda il video</h2><div class="gzpop-video-frame">' .
        wp_kses($embed, array('iframe'=>array('src'=>true,'width'=>true,
          'height'=>true,'allow'=>true,'allowfullscreen'=>true,'frameborder'=>true,
          'title'=>true,'loading'=>true))) . '</div><p>Fonte: ' .
        esc_html($source) . '</p></section>';
}
add_filter('the_content','gzpop_optional_video', 96);

function gzpop_footer_js() { ?>
<script>
(function () {
  document.querySelectorAll('.gzpop-match').forEach(function (panel) {
    const button = panel.querySelector('.gzpop-match-btn');
    if (!button) return;
    button.addEventListener('click', function () {
      const a = panel.querySelector('.gzpop-sign-a').selectedIndex;
      const b = panel.querySelector('.gzpop-sign-b').selectedIndex;
      const words = ['energia e spontaneità','intesa e dialogo','fantasia e sorprese','equilibrio e ascolto','curiosità e creatività'];
      const idx = (a * 7 + b * 11 + Math.min(a,b)) % words.length;
      panel.querySelector('.gzpop-match-result').textContent = 'La vostra vibe: ' + words[idx] + '! Un gioco pop, non un giudizio sulle persone.';
    });
  });
})();
</script>
<?php }
add_action('wp_footer','gzpop_footer_js',89);
/** Fix legacy Popzine homepage tile and child menu links without editing an unavailable theme. */
function gzpop_retired_posta_ui() {
    if (is_admin()) { return; }
    $url = gzpop_existing_category_url('amore-vita');
    ?>
<script>
(function () {
  'use strict';
  const loveUrl = <?php echo wp_json_encode($url); ?>;
  const retiredPath = /\/(?:posta-del-cuore|genzone-amore-vita-posta-del-cuore)(?:\/|$)/i;
  const retiredLabel = /posta\s+del\s+cuore/i;
  function fix() {
    document.querySelectorAll('a[href]').forEach(function (a) {
      let oldUrl = false;
      try { const u = new URL(a.href, location.href);
        oldUrl = u.origin === location.origin && retiredPath.test(u.pathname);
      } catch (_) {}
      const oldText = retiredLabel.test(a.textContent || '');
      if (!oldUrl && !oldText) return;
      const withinNav = !!a.closest('nav,header,.menu,.wp-block-navigation');
      const card = a.closest('.pz-rubric-card,.pz-rubric-tile,.pz-feature-card,.pz-home-rubric,.pz-card,article,section');
      if (!withinNav && card) {
        a.href = loveUrl;
        const iter = document.createTreeWalker(a, NodeFilter.SHOW_TEXT);
        let node;
        while ((node = iter.nextNode())) {
          node.textContent = node.textContent.replace(/posta\s+del\s+cuore/gi,'POP LOVE')
            .replace(/raccontaci/gi,'Amori & flirt')
            .replace(/le storie dei lettori/gi,'Gossip, coppie e relazioni VIP');
        }
        a.setAttribute('aria-label','POP LOVE – coppie e relazioni VIP');
        return;
      }
      // Remove obsolete menu parent WITH any nested submenu in one step.
      const menuItem = a.closest('li,.wp-block-navigation-item,.menu-item');
      if (menuItem) menuItem.remove();
      else a.remove();
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',fix,{once:true});
  else fix();
})();
</script>
<?php
}
add_action('wp_footer','gzpop_retired_posta_ui',98);

