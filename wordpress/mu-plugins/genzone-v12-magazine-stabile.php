<?php
/**
 * Plugin Name: GENZONE V12 - Magazine stabile (solo LocalWP)
 * Description: Social cards in every single article; optional verified Amazon disclosure; safe recent thumbnails.
 * Version: 12.0.0
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url(), PHP_URL_HOST),
              array('genzone-test.local', 'genzone.altervista.org'), true)) { return; }

function gz12_safe_social_url($url, $platform) {
    if (!is_string($url) || !$url || strlen($url) > 500) { return ''; }
    $parsed = wp_parse_url($url);
    if (!is_array($parsed) || ($parsed['scheme'] ?? '') !== 'https' ||
        isset($parsed['user']) || isset($parsed['pass']) ||
        !empty($parsed['fragment']) || !empty($parsed['port'])) { return ''; }
    $host = strtolower((string)($parsed['host'] ?? ''));
    $allowed = $platform === 'instagram'
        ? array('instagram.com', 'www.instagram.com')
        : array('tiktok.com', 'www.tiktok.com');
    if (!in_array($host, $allowed, true)) { return ''; }
    return esc_url_raw($url, array('https'));
}

/** Only explicit, previously connected account links may be clickable. */
function gz12_social_follow() {
    $ig = gz12_safe_social_url(get_option('genzone_instagram_official_url', ''), 'instagram');
    $tt = gz12_safe_social_url(get_option('genzone_tiktok_official_url', ''), 'tiktok');
    $item = function($name, $glyph, $link) {
        $base = '<span class="gz12-social-glyph" aria-hidden="true">' .
                esc_html($glyph) . '</span><span class="gz12-social-name">' .
                esc_html($name) . '</span>';
        return '<div class="gz12-social-item">' .
               ($link ? '<a href="' . esc_url($link) .
                 '" target="_blank" rel="noopener noreferrer" class="gz12-social-link">' .
                 $base . '<small>Profilo ufficiale</small></a>'
                : '<div class="gz12-social-link gz12-social-wait">' . $base .
                  '<small>Account da collegare</small></div>') .
               '</div>';
    };
    return '<section class="gz12-social-widget" aria-label="GENZONE su Instagram e TikTok">' .
           '<p class="gz12-kicker">GENZONE / SOCIAL</p><h2>Continuiamo la storia</h2>' .
           '<p>Foto, backstage e video brevi: seguici quando attiveremo i profili ufficiali.</p>' .
           '<div class="gz12-social-items">' .
           $item('Instagram', '◎', $ig) .
           $item('TikTok', '♪', $tt) .
           '</div></section>';
}
add_shortcode('genzone_v12_social', 'gz12_social_follow');

/**
 * Add social section even to articles that were written before v12.
 * The old importers did not actually insert the social widgets in all posts.
 * Do not rewrite post_content in the database or disrupt working surveys.
 */
function gz12_append_social_to_single($content) {
    if (!is_singular('post') || !in_the_loop() || !is_main_query() ||
        is_feed() || is_admin()) { return $content; }
    if (strpos($content, 'gz12-social-widget') !== false ||
        strpos($content, '[genzone_v12_social]') !== false) { return $content; }

    // The November gossip post has been reported as displaying a mismatched
    // Instagram preview. We cannot independently inspect Instagram's content.
    // Remove only that unverified preview in the locally rendered page, keep
    // other content and link to the factual source that was actually checked.
    if (get_post_field('post_name', get_the_ID()) === 'samurai-jay-isobel-amici-coppia-maria-2026') {
        $content = preg_replace(
            '~<aside class="genzone-media genzone-official-link"[^>]*>.*?'
            . 'https://www\.instagram\.com/p/Df2VpF-CraN/.*?</aside>~is',
            '<aside class="gz12-unverified-social"><strong>Contenuto Instagram in verifica</strong>'
            . '<p>Non mostriamo un post se la fotografia non può essere confermata.'
            . ' <a href="https://www.105.net/isobel-kinnear-e-samurai-jay-e-ufficiale-la-prima-foto-insieme/"'
            . ' rel="noopener noreferrer" target="_blank">Apri la fonte della notizia su Radio 105</a>.</p></aside>',
            $content, 1
        );
    }
    return $content . gz12_social_follow();
}
add_filter('the_content', 'gz12_append_social_to_single', 90);

/**
 * Optional Amazon affiliate card. Disabled by default, NO fabricated product,
 * price, review, discount, ASIN or tracking ID. Enable only after an admin
 * has confirmed that this site's affiliate links are valid IconA links.
 *
 * E.g. [genzone_amazon title="Supporto cuffie" url="https://www.amazon.it/..."]
 * This shortcode is NOT the IconA integration itself; use Altervista's native
 * IconA service when deploying to Altervista.
 */
function gz12_amazon_shortcode($atts) {
    $atts = shortcode_atts(array('title'=>'', 'url'=>'', 'note'=>''), $atts, 'genzone_amazon');
    if (get_option('genzone_amazon_affiliation_approved', 'no') !== 'yes') {
        return ''; // Off until valid affiliate setup and permission.
    }
    $title = trim(sanitize_text_field($atts['title']));
    $url = trim((string)$atts['url']);
    $parsed = wp_parse_url($url);
    if (!$title || !is_array($parsed) ||
        ($parsed['scheme'] ?? '') !== 'https' ||
        !in_array(strtolower((string)($parsed['host'] ?? '')), array('amazon.it','www.amazon.it'), true) ||
        !empty($parsed['user']) || !empty($parsed['pass']) ||
        !empty($parsed['port']) || !empty($parsed['fragment']) ||
        !isset($parsed['query']) || !preg_match('/(?:^|&)tag=[A-Za-z0-9_-]{4,40}(?:&|$)/', $parsed['query'])) {
        return '';
    }
    $note = trim(sanitize_text_field($atts['note']));
    return '<aside class="gz12-amazon" aria-label="Collegamento pubblicitario Amazon">' .
      '<span class="gz12-kicker">LINK AFFILIATO / PRODOTTO CORRELATO</span>' .
      '<h3>' . esc_html($title) . '</h3>' .
      ($note ? '<p>' . esc_html($note) . '</p>' : '') .
      '<p class="gz12-disclosure">In qualità di Affiliato Amazon io ricevo un guadagno dagli acquisti idonei.</p>' .
      '<a href="' . esc_url($url) . '" target="_blank" rel="sponsored nofollow noopener noreferrer" ' .
      'class="gz12-amazon-button">Compralo su Amazon</a></aside>';
}
add_shortcode('genzone_amazon', 'gz12_amazon_shortcode');

/** For v12 and no v11 recent-posts plugin, make WordPress's Recent posts show thumbnails. */
function gz12_recent_fallback($output, $block) {
    if (function_exists('gz11_replace_latest_posts') || is_admin() ||
        ($block['blockName'] ?? '') !== 'core/latest-posts') { return $output; }
    $attrs = isset($block['attrs']) && is_array($block['attrs']) ? $block['attrs'] : array();
    $limit = max(1, min(8, (int)($attrs['postsToShow'] ?? 5)));
    $q = new WP_Query(array('post_type'=>'post','post_status'=>'publish',
         'posts_per_page'=>$limit, 'ignore_sticky_posts'=>true,
         'orderby'=>'date','order'=>'DESC'));
    if (!$q->have_posts()) { return $output; }
    $html = '<div class="gz12-recent">';
    while ($q->have_posts()) {
        $q->the_post(); $id = get_the_ID();
        if (strpos((string)get_post_field('post_name',$id),'demo-popzine-') === 0) { continue; }
        $html .= '<a href="' . esc_url(get_permalink($id)) . '" class="gz12-recent-link">';
        $html .= '<div class="gz12-recent-thumb">';
        if (has_post_thumbnail($id)) {
            $html .= get_the_post_thumbnail($id, 'medium', array('loading'=>'lazy'));
        } else {
            $html .= '<span class="gz12-recent-art">GENZONE</span>';
        }
        $html .= '</div><strong>' . esc_html(get_the_title($id)) .
                 '</strong></a>';
    }
    wp_reset_postdata();
    return $html . '</div>';
}
add_filter('render_block', 'gz12_recent_fallback', 22, 2);

function gz12_css() {
    wp_register_style('genzone-v12-stable', false, array(), '12.0.0');
    wp_enqueue_style('genzone-v12-stable');
    wp_add_inline_style('genzone-v12-stable', '
      .gz12-social-widget{clear:both;margin:32px 0;padding:25px 24px;
       background:linear-gradient(135deg,#210b39 0%,#641681 100%);
       border:1px solid #cb51ec;border-radius:23px;color:#fff;
       box-shadow:0 14px 35px #28103d22}
      .gz12-social-widget h2{font:900 clamp(1.25rem,2.4vw,1.7rem)/1.2 system-ui!important;
       margin:5px 0 10px!important;color:white!important}
      .gz12-social-widget p{color:#e7d7f3!important;font-size:.94rem;margin:0 0 13px}
      .gz12-kicker{color:#ddfc62!important;font-weight:900;font-size:.72rem!important;letter-spacing:.12em}
      .gz12-social-items{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:13px}
      .gz12-social-link{display:flex;align-items:center;gap:10px;flex-wrap:wrap;
       border:1px solid #ffffff70;background:#ffffff16;padding:13px;border-radius:15px;
       text-decoration:none!important;color:#fff!important}
      .gz12-social-link small{width:100%;color:#f0dff8;font-size:.73rem}
      .gz12-social-glyph{font-size:1.7rem;color:#dffc62}
      .gz12-social-name{font-weight:850;font-size:1.07rem;color:#fff}
      .gz12-unverified-social{border-left:4px solid #e754bb;
       background:#f7edf9;padding:12px 16px;margin:18px 0;border-radius:10px}
      .gz12-unverified-social p{margin:8px 0 0}
      .gz12-amazon{margin:22px 0;padding:21px;border:1px solid #b7a6ce;
       border-radius:17px;background:#fbf8fd;color:#25102e}
      .gz12-amazon h3{margin:5px 0 10px;color:#25102e;font-size:1.2rem}
      .gz12-disclosure{font-size:.76rem;color:#594965}
      .gz12-amazon-button{display:inline-flex;background:#d9fb5e;color:#28113b!important;
       border-radius:50px;padding:12px 20px;font-weight:900;text-decoration:none!important}
      .gz12-recent{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}
      .gz12-recent-link{display:block;border:1px solid #e2d6e8;border-radius:14px;
       overflow:hidden;text-decoration:none!important;background:white;color:#21112e!important}
      .gz12-recent-thumb{aspect-ratio:16/10;background:#250e41}
      .gz12-recent-thumb img{height:100%;width:100%;object-fit:cover}
      .gz12-recent-link strong{display:block;font-size:.89rem;line-height:1.35;padding:10px}
      .gz12-recent-art{height:100%;display:grid;place-items:center;color:#d9fb5e;font-weight:900}
      @media(max-width:460px){.gz12-recent{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}}
    ');
}
add_action('wp_enqueue_scripts', 'gz12_css', 45);
