<?php
/** Gen-Zone presentation layer. No tracking or ad-provider code is injected. */
if (!defined('ABSPATH')) { exit; }

function pz_setup() {
    add_theme_support('title-tag');
    add_theme_support('post-thumbnails');
    add_theme_support('automatic-feed-links');
    add_theme_support('responsive-embeds');
    add_theme_support('editor-styles');
    add_theme_support('custom-logo', array('height' => 100, 'width' => 420, 'flex-width' => true, 'flex-height' => true));
    add_theme_support('html5', array('search-form', 'comment-form', 'comment-list', 'gallery', 'caption', 'style', 'script'));
    add_theme_support('post-formats', array('video', 'gallery'));
    add_image_size('pz-feature', 980, 680, true);
    add_image_size('pz-card', 540, 400, true);
    register_nav_menus(array('primary' => __('Menu principale', 'popzine'), 'footer' => __('Menu footer', 'popzine')));
}
add_action('after_setup_theme', 'pz_setup');

function pz_assets() {
    $version = wp_get_theme()->get('Version');
    wp_enqueue_style('pz-site', get_template_directory_uri() . '/assets/css/site.css', array(), $version);
    wp_enqueue_style('pz-readability', get_template_directory_uri() . '/assets/css/readability.css', array('pz-site'), $version);
    wp_enqueue_style('pz-navigation', get_template_directory_uri() . '/assets/css/navigation.css', array('pz-readability'), $version);
    wp_enqueue_style('pz-brand-motion', get_template_directory_uri() . '/assets/css/brand-motion.css', array('pz-navigation'), $version);
    wp_enqueue_style('pz-header-v091', get_template_directory_uri() . '/assets/css/header-layout-v091.css', array('pz-brand-motion'), $version);
    wp_enqueue_style('pz-article-social', get_template_directory_uri() . '/assets/css/article-social.css', array('pz-header-v091'), $version);
    wp_enqueue_style('gz-media', get_template_directory_uri() . '/assets/css/media.css', array('pz-article-social'), $version);
    wp_enqueue_style('pz-altervista-magazine', get_template_directory_uri() . '/assets/css/altervista-magazine.css', array('gz-media'), $version);
    wp_enqueue_script('pz-site', get_template_directory_uri() . '/assets/js/site.js', array(), $version, true);
    wp_enqueue_script('gz-media', get_template_directory_uri() . '/assets/js/media.js', array(), $version, true);
    wp_enqueue_script('gz-freshness', get_template_directory_uri() . '/assets/js/freshness.js', array(), $version, true);
}
add_action('wp_enqueue_scripts', 'pz_assets');

function pz_widgets() {
    $areas = array(
        'pz-ads-top' => 'Area pubblicitaria superiore — solo pubblicità conforme alle policy e al consenso',
        'pz-ads-feed' => 'Area pubblicitaria feed — solo pubblicità conforme alle policy e al consenso',
        'pz-ads-sidebar' => 'Area pubblicitaria sidebar — solo pubblicità conforme alle policy e al consenso',
        'pz-ads-article' => 'Area pubblicitaria articolo — solo pubblicità conforme alle policy e al consenso',
    );
    foreach ($areas as $id => $name) {
        register_sidebar(array('name' => $name, 'id' => $id, 'description' => 'Attivare annunci solo dopo verifica delle policy AdSense e del consenso.', 'before_widget' => '<div class="pz-approved-widget">', 'after_widget' => '</div>', 'before_title' => '<h3 class="visually-hidden">', 'after_title' => '</h3>'));
    }
}
add_action('widgets_init', 'pz_widgets');

function pz_is_institutional_page() {
    return is_page(array(
       'chi-siamo','la-redazione','contatti','privacy-policy','cookie-policy',
       'preferenze-privacy','termini-di-utilizzo','affiliazioni',
       'pubblicita-collaborazioni','copyright','politica-editoriale','utilizzo-ai',
       'rettifiche','community-policy','tutela-dei-minori','accessibilita'
    ));
}
function pz_ad_area($id) {
    // Deliberately keep all institutional, legal and contact pages ad-free.
    if (pz_is_institutional_page()) return;
    if (is_active_sidebar($id)) {
        echo '<aside class="pz-ad-container" aria-label="Pubblicità">';
        dynamic_sidebar($id);
        echo '</aside>';
    }
}

function pz_posts($count = 6, $exclude = array(), $more = array()) {
    return new WP_Query(array_merge(array('post_type' => 'post', 'post_status' => 'publish', 'posts_per_page' => absint($count), 'post__not_in' => array_map('absint', $exclude), 'ignore_sticky_posts' => true), $more));
}
function pz_first_category($id = 0) {
    $cats = get_the_category($id ?: get_the_ID());
    return !empty($cats) ? $cats[0] : null;
}
function pz_post_image($id = 0, $size = 'pz-card', $class = '') {
    $id = $id ?: get_the_ID();
    if (has_post_thumbnail($id)) {
        echo get_the_post_thumbnail($id, $size, array('class' => 'pz-post-image ' . sanitize_html_class($class), 'loading' => 'lazy', 'decoding' => 'async'));
    } else {
        echo '<span class="pz-photo-placeholder" aria-hidden="true"><span>GEN<span>-ZONE</span></span></span>';
    }
}
/** Category glyphs are decorative; the category name remains text for accessibility. */
function pz_category_symbol($cat) {
    $symbols = array(
        'trend-viral'=>'✦', 'people-gossip'=>'★', 'musica'=>'♫', 'cinema-tv'=>'▣',
        'moda'=>'✧', 'beauty'=>'✿', 'lifestyle'=>'☼', 'amore-vita'=>'♡',
        'game-tech'=>'♟', 'manga-libri'=>'▤', 'quiz-curiosita'=>'?',
        'video-reel'=>'▶', 'cyberbullismo-sicurezza-online'=>'♡',
    );
    if (!$cat) { return '✦'; }
    $slug = $cat->slug;
    for ($depth = 0; $depth < 4; $depth++) {
        if (isset($symbols[$slug])) { return $symbols[$slug]; }
        if (empty($cat->parent)) { break; }
        $parent = get_term($cat->parent, 'category');
        if (!$parent || is_wp_error($parent)) { break; }
        $cat = $parent;
        $slug = $cat->slug;
    }
    return '✦';
}


/** Date of first publication: never treat homepage rotation or article edits as new publication. */
function gz_published_label($post = null) {
    $post = get_post($post);
    if (!$post) { return ''; }
    $published = (int) get_post_time('U', true, $post);
    if (!$published) { return get_the_date('j F Y', $post); }
    $age = max(0, time() - $published);
    if ($age < 60) { return 'Appena pubblicato'; }
    if ($age < 3600) {
        $minutes = max(1, (int) floor($age / 60));
        return sprintf(_n('%d minuto fa', '%d minuti fa', $minutes, 'popzine'), $minutes);
    }
    if ($age < 86400) {
        $hours = max(1, (int) floor($age / 3600));
        return sprintf(_n('%d ora fa', '%d ore fa', $hours, 'popzine'), $hours);
    }
    if ($age < 172800) { return 'Ieri'; }
    return get_the_date('j F Y', $post);
}
/** Semantic <time> with progressively enhanced live age on already rendered cards. */
function gz_published_time($post = null) {
    $post = get_post($post);
    if (!$post) { return ''; }
    $datetime = get_the_date('c', $post);
    $utc = (int) get_post_time('U', true, $post);
    $absolute = get_the_date('j F Y, H:i', $post);
    return '<time class="gz-published-time" datetime="' . esc_attr($datetime) . '" data-gz-timestamp="' . esc_attr((string) $utc) . '" data-gz-date="' . esc_attr(get_the_date('j F Y', $post)) . '" title="Pubblicato il ' . esc_attr($absolute) . '">' . esc_html(gz_published_label($post)) . '</time>';
}

function pz_post_card($id, $variant = '') {
    $p = get_post($id);
    if (!$p) { return; }
    $cat = pz_first_category($p->ID);
    $cat_label = $cat ? $cat->name : 'News';
    ?>
    <article class="pz-card <?php echo esc_attr($variant); ?>">
      <a class="pz-card-media" href="<?php echo esc_url(get_permalink($p)); ?>" aria-label="<?php echo esc_attr(get_the_title($p)); ?>">
        <?php pz_post_image($p->ID); ?>
        <span class="pz-chip"><?php echo esc_html($cat_label); ?></span>
      </a>
      <div class="pz-card-content">
        <?php if (strpos($variant, 'pz-recent-card') !== false) : ?>
          <span class="pz-recent-cat"><span class="pz-recent-icon" aria-hidden="true"><?php echo esc_html(pz_category_symbol($cat)); ?></span><?php echo esc_html($cat_label); ?></span>
        <?php endif; ?>
        <h3><a href="<?php echo esc_url(get_permalink($p)); ?>"><?php echo esc_html(get_the_title($p)); ?></a></h3>
        <div class="pz-meta"><?php echo gz_published_time($p); ?><span>·</span><span><?php echo esc_html(pz_read_minutes($p->ID)); ?> min di lettura</span></div>
      </div>
    </article>
    <?php
}
function pz_read_minutes($id) {
    $post = get_post($id);
    return max(1, (int)ceil(str_word_count(wp_strip_all_tags($post ? $post->post_content : '')) / 200));
}
function pz_primary_fallback() {
    // Keep all 11 main categories visible even before a WordPress menu is assigned.
    // Populate dropdowns dynamically from real WordPress category children.
    $roots = array(
        'Trend & Viral' => 'trend-viral',
        'People & Gossip' => 'people-gossip',
        'Musica' => 'musica',
        'Cinema & TV' => 'cinema-tv',
        'Moda' => 'moda',
        'Beauty' => 'beauty',
        'Lifestyle' => 'lifestyle',
        'Amore & Vita' => 'amore-vita',
        'Game & Tech' => 'game-tech',
        'Manga & Libri' => 'manga-libri',
        'Quiz & Curiosità' => 'quiz-curiosita',
    );
    echo '<ul class="pz-nav-list">';
    foreach ($roots as $label => $slug) {
        $term = get_category_by_slug($slug);
        $href = $term ? get_category_link($term->term_id) : home_url('/#categorie');
        $children = $term ? get_categories(array(
            'parent' => (int) $term->term_id,
            'hide_empty' => false,
            'orderby' => 'name',
            'order' => 'ASC',
        )) : array();
        $has_children = !empty($children) && !is_wp_error($children);
        echo '<li class="menu-item' . ($has_children ? ' menu-item-has-children' : '') . '">';
        echo '<a href="' . esc_url($href) . '">' . esc_html($label) . '</a>';
        if ($has_children) {
            echo '<ul class="sub-menu">';
            foreach ($children as $child) {
                echo '<li><a href="' . esc_url(get_category_link($child->term_id)) . '">' . esc_html($child->name) . '</a></li>';
            }
            echo '</ul>';
        }
        echo '</li>';
    }
    echo '</ul>';
}
function pz_theme_customize($wp_customize) {
    $wp_customize->add_section('pz_magazine', array('title' => 'Gen-Zone · Impostazioni', 'priority' => 32));
    $fields = array(
        'pz_instagram_url' => array('Instagram (link profilo)', 'url'),
        'pz_tiktok_url' => array('TikTok (link profilo)', 'url'),
        'pz_whatsapp_url' => array('Canale WhatsApp (link)', 'url'),
        'pz_youtube_url' => array('Canale YouTube (link)', 'url'),
        'pz_google_profile_url' => array('Profilo Google (link, facoltativo)', 'url'),
        'pz_contact_email' => array('Email pubblica redazione', 'email'),
    );
    foreach ($fields as $id => $cfg) {
        $wp_customize->add_setting($id, array('default' => '', 'sanitize_callback' => $cfg[1] === 'email' ? 'sanitize_email' : 'esc_url_raw', 'transport' => 'refresh'));
        $wp_customize->add_control($id, array('section' => 'pz_magazine', 'label' => $cfg[0], 'type' => $cfg[1]));
    }
    $wp_customize->add_setting('pz_accent', array('default' => '#dfff35', 'sanitize_callback' => 'sanitize_hex_color'));
    $wp_customize->add_control(new WP_Customize_Color_Control($wp_customize, 'pz_accent', array('label' => 'Colore lime', 'section' => 'pz_magazine')));
}
add_action('customize_register', 'pz_theme_customize');

function pz_custom_css() {
    $color = sanitize_hex_color(get_theme_mod('pz_accent', '#dfff35')) ?: '#dfff35';
    wp_add_inline_style('pz-site', ':root{--lime:' . $color . ';}');
}
add_action('wp_enqueue_scripts', 'pz_custom_css', 20);

function pz_theme_document_title($title) { return $title; }

function pz_breadcrumbs() {
    echo '<nav class="pz-breadcrumbs" aria-label="Percorso"><a href="' . esc_url(home_url('/')) . '">Home</a>';
    if (is_category()) {
        $term = get_queried_object();
        if (!empty($term->parent)) {
            $parent = get_category($term->parent);
            if ($parent) { echo '<span>›</span><a href="' . esc_url(get_category_link($parent)) . '">' . esc_html($parent->name) . '</a>'; }
        }
        echo '<span>›</span><span>' . esc_html(single_cat_title('', false)) . '</span>';
    } elseif (is_single()) {
        $cat = pz_first_category();
        if ($cat) { echo '<span>›</span><a href="' . esc_url(get_category_link($cat)) . '">' . esc_html($cat->name) . '</a>'; }
        echo '<span>›</span><span>' . esc_html(get_the_title()) . '</span>';
    }
    echo '</nav>';
}

/** Links to the newly provisioned GENZONE editorial pages; category fallback for legacy sites. */
function pz_rubric_url($page_slug, $category_slug = '') {
    $page = get_page_by_path($page_slug, OBJECT, 'page');
    if ($page && $page->post_status === 'publish') {
        return get_permalink($page);
    }
    if ($category_slug !== '') {
        $category = get_category_by_slug($category_slug);
        if ($category && !is_wp_error($category)) return get_category_link($category);
    }
    return home_url('/#categorie');
}

function pz_footer_page_url($slug) {
    $p = get_page_by_path($slug);
    return ($p && $p->post_status === 'publish') ? get_permalink($p) : '';
}

/** Click-to-share links. These are plain anchor tags; no social trackers run on load. */
function pz_article_share_links($post_id) {
    $url = get_permalink($post_id);
    $title = get_the_title($post_id);
    if (!$url) { return; }
    $encoded = rawurlencode($title . ' ' . $url);
    $wa = 'https://api.whatsapp.com/send?text=' . $encoded;
    $tg = 'https://t.me/share/url?url=' . rawurlencode($url) . '&text=' . rawurlencode($title);
    echo '<nav class="pz-article-share" aria-label="Condividi questo articolo"><span>Condividi la storia</span><a href="' . esc_url($wa) . '" target="_blank" rel="noopener noreferrer">WhatsApp</a><a href="' . esc_url($tg) . '" target="_blank" rel="noopener noreferrer">Telegram</a></nav>';
}

// Interview/audio/video player with click-to-load and post editor fields.
require_once get_template_directory() . '/inc/media.php';
