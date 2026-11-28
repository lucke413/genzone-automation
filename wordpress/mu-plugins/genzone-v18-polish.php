<?php
/**
 * Plugin Name: GENZONE V18 — miglioramenti mirati
 * Description: Correzioni non distruttive per magazine, social, anteprime e navigazione.
 * Version: 18.10.11
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url('/'),PHP_URL_HOST),array('genzone.altervista.org','genzone-test.local'),true)) { return; }

/** Keep existing brand and WP content. Never rewrite a published article. */
function gz18_social_platforms() {
    return array(
        'facebook'=>array('label'=>'Facebook','option'=>'genzone_facebook_official_url','hosts'=>array('facebook.com','www.facebook.com','m.facebook.com')),
        'instagram'=>array('label'=>'Instagram','option'=>'genzone_instagram_official_url','hosts'=>array('instagram.com','www.instagram.com')),
        'tiktok'=>array('label'=>'TikTok','option'=>'genzone_tiktok_official_url','hosts'=>array('tiktok.com','www.tiktok.com')),
        'telegram'=>array('label'=>'Telegram','option'=>'genzone_telegram_official_url','hosts'=>array('t.me','telegram.me')),
        'whatsapp'=>array('label'=>'WhatsApp','option'=>'genzone_whatsapp_official_url','hosts'=>array('whatsapp.com','www.whatsapp.com'))
    );
}
function gz18_social_url($network) {
    $networks=gz18_social_platforms();
    if (!isset($networks[$network])) return '';
    return gz18_validate_social_url($network,get_option($networks[$network]['option'],''));
}
function gz18_validate_social_url($network,$raw) {
    $networks=gz18_social_platforms();
    if (!isset($networks[$network]) || !is_string($raw)) return '';
    $raw=trim($raw);
    if ($raw==='' || strlen($raw)>350) return '';
    $p=wp_parse_url($raw);
    if (!is_array($p) || ($p['scheme']??'')!=='https' ||
        !in_array(strtolower((string)($p['host']??'')),$networks[$network]['hosts'],true) ||
        empty($p['path']) || !empty($p['port']) || isset($p['user']) || isset($p['pass'])) return '';
    if ($network==='whatsapp' && !preg_match('~^/channel/[A-Za-z0-9]+/?$~D',(string)$p['path'])) return '';
    return esc_url_raw($raw,array('https'));
}
function gz18_social_icon($network) {
    $icons=array(
      'facebook'=>'<path d="M14 8h3V4h-3c-4 0-5 2-5 5v3H6v4h3v6h4v-6h3l1-4h-4V9c0-.6.2-1 1-1z" fill="currentColor"/>',
      'instagram'=>'<rect x="3" y="3" width="18" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17.7" cy="6.4" r="1.2" fill="currentColor"/>',
      'tiktok'=>'<path d="M14 3v11.5a4.5 4.5 0 1 1-4.5-4.5M14 3c.5 3.2 2.4 4.9 6 5" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/>',
      'telegram'=>'<path d="m2 11 20-8-4 18-6-6-4 3 1-6 9-6-12 7z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>',
      'whatsapp'=>'<path d="M20 11.7a8 8 0 0 1-11.7 7L3 20l1.4-5.1A8 8 0 1 1 20 11.7z" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M9 8.5c1 3 3.2 5 6.2 6.2l1.3-1.4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>'
    );
    return '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false" width="23" height="23">'.$icons[$network].'</svg>';
}
function gz18_social_links($compact=false) {
    $html='<div class="gz18-social-links'.($compact?' gz18-social-links-compact':'').'" aria-label="Profili ufficiali GENZONE">';
    foreach (gz18_social_platforms() as $network=>$meta) {
        $url=gz18_social_url($network);
        $inside=gz18_social_icon($network).'<span>'.esc_html($meta['label']).'</span>';
        $html.=$url
          ? '<a class="gz18-social-link gz18-'.$network.'" href="'.esc_url($url).'" rel="noopener noreferrer" target="_blank" aria-label="Segui GENZONE su '.esc_attr($meta['label']).'">'.$inside.'</a>'
          : '<span class="gz18-social-link gz18-social-pending gz18-'.$network.'" title="Profilo da collegare" aria-label="'.esc_attr($meta['label']).': profilo da collegare">'.$inside.'</span>';
    }
    return $html.'</div>';
}
function gz18_follow_bar() {
    if (is_admin() || is_feed()) return;
    echo '<div class="gz18-follow-bar" role="region" aria-label="Seguici"><span class="gz18-follow-label">SEGUICI</span>'.
         gz18_social_links(true).'</div>';
}
add_action('wp_body_open','gz18_follow_bar',16);

function gz18_social_widget() {
    return '<section class="gz18-follow-widget" aria-label="Seguici sui social"><span class="gz18-eyebrow">GENZONE / SOCIAL</span>'.
      '<h2>Entra nel mondo GenZone!</h2><p>Le notizie continuano sui nostri canali: seguici per non perderle.</p>'.
      gz18_social_links(false).'</section>';
}
add_shortcode('gz18_follow_widget','gz18_social_widget');
/** One central profile configuration, usable in any theme or widget area. */
function gz1811_social_compact_shortcode(){return gz18_social_links(true);}
add_shortcode('gz18_social_links','gz1811_social_compact_shortcode');
function gz1811_photo_social_template(){
    if(!is_singular('post') || is_admin() || is_feed())return;
    $id=get_queried_object_id();
    if(!$id)return;
    echo '<template id="gz1811-photo-social-template">'.gz18_share_html($id).'</template>';
}
add_action('wp_footer','gz1811_photo_social_template',81);
function gz1811_fashion_nav_template(){
    if(is_admin() || is_feed())return;
    $cat=get_category_by_slug('moda');
    if(!$cat)return;
    echo '<template id="gz1811-fashion-nav"><a href="'.esc_url(get_category_link($cat->term_id)).'">Moda</a></template>';
}
add_action('wp_footer','gz1811_fashion_nav_template',82);


function gz18_sidebar_social($index) {
    static $placed=false;
    if ($placed || !is_singular('post') || is_admin() ||
        preg_match('/footer|ad-|pubblicit|mobile/i',(string)$index)) return;
    // Only attach to an actual article sidebar; never move the theme layout.
    $placed=true;
    echo gz18_latest_html(4,get_queried_object_id(),false).gz18_social_widget();
}
add_action('dynamic_sidebar_after','gz18_sidebar_social',20,1);

/**
 * Popzine contains a real .pz-article-aside but does not invoke dynamic_sidebar
 * in single posts. Populate it non-destructively from vetted, server-rendered WP
 * widgets. No artificial advertising blocks or raw third-party scripts.
 */
function gz18_article_aside_html($post_id) {
    $out='<div class="gz18-article-aside-panel"><span class="gz18-eyebrow">NON PERDERTI IL MEGLIO</span>'.
      gz18_latest_html(4,(int)$post_id,false);
    $out.=gz18_social_widget();
    $out.=gz18_lookbook();
    if (shortcode_exists('genzone_poll')) {
        $out.='<section class="gz18-sidebar-poll" aria-label="Sondaggio POP"><h2>Sondaggio POP</h2>'.
          do_shortcode('[genzone_poll id="magazine"]').'</section>';
    }
    // Google AdSense Auto ads owns placement. No manual/legacy ad slot.
    $out.='<nav class="gz18-sidebar-explore" aria-label="Scopri le rubriche"><h2>Esplora GenZone</h2>'.
      '<a href="'.esc_url(home_url('/quiz-del-giorno/')).'">Quiz del giorno</a>'.
      '<a href="'.esc_url(home_url('/oroscopo/')).'">Oroscopo</a>'.
      '<a href="'.esc_url(home_url('/pop-love/')).'">POP LOVE</a></nav>';
    return $out.'</div>';
}
function gz18_article_aside_template() {
    if (is_admin() || !is_singular('post') || !get_queried_object_id()) return;
    echo '<template id="gz18-article-aside-template">'.
      gz18_article_aside_html(get_queried_object_id()).'</template>';
}
add_action('wp_footer','gz18_article_aside_template',72);


function gz18_latest_html($count=4,$exclude=0,$related=false) {
    $count=max(1,min(4,(int)$count));
    $args=array('post_type'=>'post','post_status'=>'publish','posts_per_page'=>$count,
      'post__not_in'=>$exclude?array((int)$exclude):array(),
      'ignore_sticky_posts'=>true,'orderby'=>'date','order'=>'DESC',
      'no_found_rows'=>true);
    if ($related && $exclude) {
        $categories=wp_get_post_categories($exclude);
        if ($categories) $args['category__in']=$categories;
    }
    $q=new WP_Query($args);$posts=$q->posts;
    if ($related && count($posts)<$count) {
        unset($args['category__in']);
        $args['posts_per_page']=$count-count($posts);
        $args['post__not_in']=array_merge($args['post__not_in'],wp_list_pluck($posts,'ID'));
        $extra=new WP_Query($args);
        $posts=array_merge($posts,$extra->posts);
    }
    if (!$posts) return '';
    $title=$related?'Potrebbe interessarti anche':'Ultime notizie';
    $out='<section class="gz18-newsbox'.($related?' gz18-related':' gz18-side-news').'" aria-label="'.esc_attr($title).'">'.
      '<h2>'.esc_html($title).'</h2><div class="gz18-news-grid">';
    foreach ($posts as $p) {
        $age=human_time_diff(get_post_time('U',true,$p),current_time('timestamp',true));
        $out.='<a class="gz18-news-item" href="'.esc_url(get_permalink($p)).'">';
        if (has_post_thumbnail($p)) $out.='<span class="gz18-news-thumb">'.wp_get_attachment_image(get_post_thumbnail_id($p),'medium',false,array('class'=>'gz1814-news-image','loading'=>'eager','decoding'=>'async','sizes'=>'(max-width: 820px) 76px, 64px')).'</span>';
        $out.='<span class="gz18-news-copy"><strong>'.esc_html(get_the_title($p)).'</strong>'.
          '<small>'.esc_html($age).' fa</small></span></a>';
    }
    return $out.'</div></section>';
}
function gz18_latest_shortcode() { return gz18_latest_html(4,0,false); }
function gz18_related_shortcode() { return gz18_latest_html(4,get_queried_object_id(),true); }
add_shortcode('gz18_latest','gz18_latest_shortcode');
add_shortcode('gz18_related','gz18_related_shortcode');

function gz18_share_html($id) {
    $url=get_permalink($id);
    if (!$url) return '';
    $enc=rawurlencode($url);
    $title=rawurlencode(get_the_title($id));
    return '<nav class="gz18-share" aria-label="Condividi articolo"><strong>Condividi questa notizia</strong>'.
      '<a href="https://www.facebook.com/sharer/sharer.php?u='.$enc.'" target="_blank" rel="noopener noreferrer">Facebook</a>'.
      '<a href="https://t.me/share/url?url='.$enc.'&amp;text='.$title.'" target="_blank" rel="noopener noreferrer">Telegram</a>'.
      '<a href="https://api.whatsapp.com/send?text='.$title.'%20'.$enc.'" target="_blank" rel="noopener noreferrer">WhatsApp</a>'.
      '<a class="gz1815-share-platform gz1815-share-instagram" href="https://www.instagram.com/" target="_blank" rel="noopener noreferrer" data-url="'.esc_attr($url).'" data-platform="Instagram" title="Copia il link e apri Instagram">Instagram</a>'.
      '<a class="gz1815-share-platform gz1815-share-tiktok" href="https://www.tiktok.com/" target="_blank" rel="noopener noreferrer" data-url="'.esc_attr($url).'" data-platform="TikTok" title="Copia il link e apri TikTok">TikTok</a>'.
      '<small class="gz1815-share-hint">Instagram e TikTok: copia il link e apri il social per condividerlo manualmente.</small>'.
      '<span class="gz18-copy-status" aria-live="polite"></span></nav>';
}
function gz18_post_extras($content) {
    if (is_admin() || is_feed() || !is_singular('post') || !in_the_loop() ||
        !is_main_query() || !get_the_ID()) return $content;
    if (strpos($content,'gz18-post-extras')!==false) return $content;
    $id=get_the_ID();
    $out='<div class="gz18-post-extras">'.gz18_share_html($id);
    $out.=gz18_latest_html(4,$id,true);
    // The article right column owns the follow widget. Keep one below content
    // only for themes without an aside (removed by the JS if the aside exists).
    $out.=gz18_social_widget();
    $out.='</div>';
    return $content.$out;
}
add_filter('the_content','gz18_post_extras',120);

function gz18_special_extras($content) {
    if (is_admin() || is_feed() || !is_page() || !in_the_loop() || !is_main_query()) return $content;
    $page=get_post_field('post_name',get_the_ID());
    if (!in_array($page,array('oroscopo','sondaggi-pop','quiz-del-giorno','pop-love','cuori-consigli','community-genzone',
       'gossip-vip','reality-talent','creator-social','musica-pop','tv-serie','trend-virali',
       'moda-beauty','gaming-tech'),true)) return $content;
    if (strpos($content,'gz18-special-latest')!==false) return $content;
    // Do not duplicate automatic Google AdSense placements.
    return $content.'<div class="gz18-special-latest">'.gz18_latest_html(4,0,true).'</div>';
}
add_filter('the_content','gz18_special_extras',121);

/** Existing approved Amazon products only; no made-up catalog, prices or tags. */
/**
 * The homepage sidebar owns a SINGLE fashion unit. V18.6 removes the old
 * category tiles and inspiration grid; the existing Amazon SHOP THE LOOK
 * module supplies the only visible "Crea la tua Moda" panel.
 */
function gz18_lookbook() {
    $shopping=apply_filters('gz18_lookbook_extra','');
    if (!is_string($shopping) || trim($shopping)==='') {
        // Fail closed if the configured affiliate ID is missing or incorrect.
        // Never link a visitor to someone else's Amazon Associates account.
        $shopping='<section class="gz183-lookbook-shopping" aria-label="Crea la tua Moda">'.
          '<h2>Crea la tua Moda <span>✦</span></h2>'.
          '<p>I suggerimenti Amazon non sono disponibili al momento.</p></section>';
    }
    return '<section class="gz18-lookbook gz18-lookbook-single" aria-label="Crea la tua Moda">'.
        $shopping.'</section>';
}
add_shortcode('gz18_lookbook','gz18_lookbook');
function gz18_front_lookbook_template() {
    if (!is_front_page()) return;
    echo '<template id="gz18-lookbook-template">'.gz18_lookbook().'</template>';
}
add_action('wp_footer','gz18_front_lookbook_template',70);

/** Only in the templates and pages expressly retired by the owner. */
function gz18_remove_page_links($items) {
    return array_values(array_filter($items,static function($item) {
        if (($item->object??'')!=='page') return true;
        $slug=get_post_field('post_name',(int)($item->object_id??0));
        return !in_array($slug,array('compleanni-vip','poster-wallpaper'),true);
    }));
}
add_filter('wp_nav_menu_objects','gz18_remove_page_links',25);
function gz18_retire_managed_pages() {
    if (!current_user_can('manage_options') || get_option('gz18_retired_pages_v1')==='yes') return;
    foreach (array('compleanni-vip','poster-wallpaper') as $slug) {
        $p=get_page_by_path($slug,OBJECT,'page');
        if ($p && $p->post_status!=='trash' &&
            get_post_meta($p->ID,'_gzav_managed_page',true)==='yes') {
            wp_trash_post($p->ID);
        }
    }
    update_option('gz18_retired_pages_v1','yes',false);
}
add_action('admin_init','gz18_retire_managed_pages',50);
function gz18_social_hub_shortcode() {
    $q=new WP_Query(array('post_type'=>'post','post_status'=>'publish','posts_per_page'=>15,'no_found_rows'=>true,'ignore_sticky_posts'=>true));
    if (!$q->have_posts()) return '<p>Le notizie social arriveranno presto.</p>';
    $out='<div class="gz18-social-hub"><h2>Le notizie che hai visto sui nostri social</h2><div class="gz18-hub-grid">';
    while ($q->have_posts()) { $q->the_post();
        $out.='<a href="'.esc_url(get_permalink()).'">'.(has_post_thumbnail()?get_the_post_thumbnail(get_the_ID(),'medium',array('loading'=>'lazy')):'').
          '<strong>'.esc_html(get_the_title()).'</strong></a>';
    }
    wp_reset_postdata();
    return $out.'</div></div>';
}
add_shortcode('gz18_social_hub','gz18_social_hub_shortcode');
function gz18_add_social_hub_page() {
    if (!current_user_can('manage_options') || get_option('gz18_social_page_ready')==='yes') return;
    if (!get_page_by_path('social',OBJECT,'page')) {
        $id=wp_insert_post(array('post_type'=>'page','post_name'=>'social','post_title'=>'Da Instagram e TikTok',
          'post_status'=>'publish','post_content'=>'[gz18_social_hub]',
          'comment_status'=>'closed','ping_status'=>'closed'),true);
        if (is_wp_error($id)) return;
        update_post_meta($id,'_gzav_managed_page','yes');
    }
    update_option('gz18_social_page_ready','yes',false);
}
add_action('admin_init','gz18_add_social_hub_page',51);

/** SEO fallback: never duplicate Yoast/Rank Math/other dedicated SEO output. */
function gz18_seo_fallback() {
    if (!is_singular('post') || defined('WPSEO_VERSION') ||
        defined('RANK_MATH_VERSION') || class_exists('AIOSEO\Plugin\Common\Main')) return;
    $id=get_queried_object_id();$post=get_post($id);
    if (!$post || $post->post_status!=='publish') return;
    $description=wp_strip_all_tags(get_the_excerpt($post));
    if (!$description) $description=wp_trim_words(wp_strip_all_tags($post->post_content),28,'…');
    $description=function_exists('mb_substr') ? mb_substr($description,0,160) : substr($description,0,160);
    $image=get_the_post_thumbnail_url($id,'full');
    echo "\n<meta name=\"description\" content=\"".esc_attr($description)."\">\n";
    echo '<meta property="og:type" content="article">'."\n";
    echo '<meta property="og:title" content="'.esc_attr(get_the_title($id)).'">'."\n";
    echo '<meta property="og:description" content="'.esc_attr($description).'">'."\n";
    echo '<meta property="og:url" content="'.esc_url(get_permalink($id)).'">'."\n";
    if ($image) echo '<meta property="og:image" content="'.esc_url($image).'">'."\n";
    $json=array('@context'=>'https://schema.org','@type'=>'NewsArticle','headline'=>get_the_title($id),
       'description'=>$description,'datePublished'=>get_the_date('c',$id),
       'dateModified'=>get_the_modified_date('c',$id),
       'mainEntityOfPage'=>get_permalink($id),'url'=>get_permalink($id));
    if ($image) $json['image']=array($image);
    echo '<script type="application/ld+json">'.wp_json_encode($json,JSON_HEX_TAG|JSON_HEX_AMP|JSON_HEX_QUOT|JSON_HEX_APOS).'</script>'."\n";
}
add_action('wp_head','gz18_seo_fallback',30);

/** Preserve homepage layout; expand only latest-post counts below nine. */
function gz18_home_query($query) {
    if (is_admin() || !($query->is_home() || $query->is_front_page() || is_front_page())) return;
    $n=(int)$query->get('posts_per_page');
    // On Popzine the 6-card latest list is a secondary WP_Query, not the main archive.
    // Keep the featured-story query (which uses a different count) untouched.
    if (!$query->is_main_query() && $n===6 &&
        in_array($query->get('post_type'),array('',null,'post'),true)) {
        $query->set('posts_per_page',9);
    } elseif ($query->is_main_query() && $n>0 && $n<9) {
        $query->set('posts_per_page',9);
    }
}
add_action('pre_get_posts','gz18_home_query',20);
function gz18_home_latest_block($block) {
    if (!is_admin() && is_front_page() && ($block['blockName']??'')==='core/latest-posts') {
        if ((int)($block['attrs']['postsToShow']??5)<9) $block['attrs']['postsToShow']=9;
    }
    return $block;
}
add_filter('render_block_data','gz18_home_latest_block',30);

/** Public pages only. Hidden until the visitor scrolls away from navigation. */
function gz1816_back_to_categories() {
    if(is_admin() || is_feed())return;
    echo '<button type="button" id="gz1816-back-top" class="gz1816-back-top" aria-label="Torna su alle categorie" hidden><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5m-6 6 6-6 6 6"/></svg><span>Torna su</span></button>';
}
add_action('wp_footer','gz1816_back_to_categories',90);

function gz18_assets() {
    if (is_admin()) return;
    wp_register_style('gz18-polish',false,array(),'18.10.11');wp_enqueue_style('gz18-polish');
    $css=<<<'CSS'
/* V18.10.11: brand wordmark only; restore all editorial headline typography. */
.gz1819-brand-wordmark{
  font-family:"Arial Black",Arial,system-ui,sans-serif!important;
  font-weight:900!important;font-style:italic!important;letter-spacing:-.055em!important;
  color:#fff!important;-webkit-text-stroke:1px #211029;
  paint-order:stroke fill;text-shadow:1px 2px 0 #211029,2px 3px 0 #f500a8,-1px -1px 0 #f500a8;
}
.gz1819-brand-wordmark .gz1819-brand-zone{color:#dfff00!important;-webkit-text-stroke:1px #211029}
.gz1819-image-credits{font-size:.75rem!important;margin:.35rem 0 1rem!important;opacity:1!important;max-width:100%;overflow-wrap:anywhere}
.gz1819-image-credits summary{cursor:pointer;color:inherit;font-weight:600;list-style:none;width:max-content;min-width:24px;min-height:24px;padding:3px 6px;font-size:1rem}
.gz1819-image-credits summary::-webkit-details-marker{display:none}
.gz1819-image-credits summary:focus-visible{outline:2px solid currentColor;outline-offset:3px}
.gz1819-image-credits:not([open])>p{display:none!important}
.gzbr-poll-disclaimer{display:none!important}
/* Keep the original card dimensions: display the FULL original image without distortion. */
.gzav-story-photo,.gz10-recent-media,.gzpop-story a:has(img){background:#251238}
.gzav-story-photo img,.gz10-recent-media img,.gzpop-story img,
.gz12-recent-thumb img,.gz18-news-thumb img,.gz18-social-hub img,
.home .post-thumbnail img,.archive .post-thumbnail img,
.home .featured-image img,.archive .featured-image img{
  display:block;max-width:100%;width:100%;height:100%;object-fit:contain!important;object-position:center;transform:none!important}
.single-post .gz1814-hero-image{display:block;max-width:100%;width:100%;height:auto!important;max-height:none!important;aspect-ratio:auto!important;object-fit:contain!important;object-position:center!important;transform:none!important}
.single-post .gz1813-main-cover{height:auto!important;max-height:none!important;aspect-ratio:auto!important}
.home img.wp-post-image,.archive img.wp-post-image,.search img.wp-post-image{object-fit:contain!important;object-position:center!important;transform:none!important;clip-path:none!important}
.gz1813-cover-frame{display:block!important;box-sizing:border-box;overflow:hidden;background:#21122c}
.gz1813-cover-frame>img,.gz1813-cover-frame>a>img,.gz1813-cover-frame>picture>img,.gz1813-cover-frame>a>picture>img{display:block!important;width:100%!important;height:100%!important;max-height:none!important;max-width:100%!important;object-fit:contain!important;object-position:center!important;transform:none!important;clip-path:none!important}
.single-post .gz1813-main-cover{display:block!important;height:auto!important;max-height:none!important;aspect-ratio:auto!important}
.single-post .gz1813-main-cover .gz1814-hero-image{position:static!important;inset:auto!important;width:100%!important;height:auto!important;max-height:none!important;aspect-ratio:auto!important;object-fit:contain!important;transform:none!important;clip-path:none!important}
.gz-box.gz-poll h3,.gzbr-poll h2,.gz-poll .gz-poll-question,.gzbr-poll-option span,.gz-choice span{white-space:normal!important;overflow-wrap:anywhere;word-break:normal!important;line-height:1.4!important;max-width:100%;height:auto!important;text-overflow:clip!important;display:block;opacity:1!important;color:#fff!important}
.gzav-story-photo,.gz10-recent-media,.gz12-recent-thumb{background:#21122c}
/* Fix question text contrast while leaving options, vote controls and theme intact. */
.gz-box.gz-poll h3,.gzpop-battle .gz-box h3,.gzbr-poll h2,
.gzbr-poll .gzbr-poll-question,.gz-poll .gz-poll-question{color:#fff!important;opacity:1!important}
.gz18-follow-bar,.gz18-follow-widget,.gz18-newsbox,.gz18-lookbook{box-sizing:border-box}
.gz18-follow-bar{background:#1e0c2e;color:#fff;display:flex;justify-content:center;align-items:center;gap:20px;min-height:48px;padding:8px 14px;border-bottom:1px solid #853cc0}
.gz18-follow-label,.gz18-eyebrow{font-weight:900;letter-spacing:.09em;font-size:.71rem;color:#d9ff67!important}
.gz18-social-links{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:8px}
.gz18-native-social .gz18-social-links{margin-left:auto;max-width:100%;flex-wrap:wrap}
.gz18-social-link{display:inline-flex;align-items:center;gap:7px;text-decoration:none!important;padding:9px 12px;border:1px solid #ffffff66;border-radius:12px;color:#fff!important;background:#ffffff14;font-weight:800;font-size:.82rem;min-height:44px}
.gz18-social-link:hover,.gz18-social-link:focus-visible{background:#8f2dd4;color:#fff!important;outline:2px solid #d9ff67;outline-offset:1px}
.gz18-social-pending{opacity:.65;cursor:default;border-style:dashed}
.gz18-social-links-compact .gz18-social-link{padding:7px 9px;min-height:36px;border-radius:9px}
.gz18-social-links-compact .gz18-social-link span{font-size:.73rem}
/* Stable responsive navigation: wrap, never use a horizontally moving rail. */
.gz1810-category-row{
 display:flex!important;flex-flow:row wrap!important;align-items:center!important;
 gap:4px clamp(4px,.55vw,10px)!important;justify-content:center!important;
 max-width:100%!important;min-width:0!important;width:100%!important;
 overflow:visible!important;scrollbar-width:none;scroll-behavior:auto!important;animation:none!important;transform:none!important;
}
.gz1810-category-row > :is(li,a,div){flex:0 0 auto!important;width:auto!important;min-width:0!important;white-space:nowrap!important;margin:0!important}
.gz1810-category-row > a,.gz1810-category-row > li > a,.gz1810-category-row > div > a{
 display:flex!important;align-items:center;justify-content:center;min-height:44px;
 padding:9px clamp(5px,.65vw,12px)!important;font-size:clamp(.72rem,.82vw,.9rem)!important;
 line-height:1.2!important;white-space:nowrap!important;max-width:none!important;text-align:center
}
.gz1810-category-row:focus-visible,.gz1810-category-row a:focus-visible{outline:2px solid #d9ff67;outline-offset:-3px}
@media(min-width:1500px){.gz1810-category-row{justify-content:center!important}}
/* Replace the entire obsolete native social group, keeping the theme's intro. */
.pz-social-rail.gz18-native-social{display:block!important}
.gz1810-social-row{
 display:flex;align-items:center;justify-content:space-between;gap:12px 20px;
 width:min(100%,1480px);max-width:100%;margin-inline:auto;padding:8px 16px;box-sizing:border-box
}
.gz1810-social-row>.pz-social-rail-intro{flex:1 1 auto;min-width:0}
.gz1810-social-row>.gz18-social-links,.gz18-follow-bar>.gz18-social-links{
 display:flex;flex-flow:row nowrap;justify-content:flex-end;gap:8px;flex:0 0 auto;margin:0;max-width:100%
}
.gz1810-social-row .gz18-social-link,.gz18-follow-bar .gz18-social-link{
 --gz-social-accent:#892cbd;
 display:inline-flex;align-items:center;justify-content:center;gap:7px;
 min-height:44px;padding:8px 11px;border-radius:999px;
 border:1px solid #decce9;background:#fff;color:#24142c!important;
 font-size:.8rem;line-height:1;white-space:nowrap;font-weight:800;
 box-shadow:0 2px 7px #3b145313;
 transition:transform .2s ease,box-shadow .2s ease,background .2s ease,border-color .2s ease,color .2s ease
}
.gz1810-social-row .gz18-social-link svg,.gz18-follow-bar .gz18-social-link svg{
 flex:none;width:21px;height:21px;color:var(--gz-social-accent);transition:transform .2s ease,color .2s ease
}
.gz1810-social-row .gz18-facebook,.gz18-follow-bar .gz18-facebook{--gz-social-accent:#1877f2}
.gz1810-social-row .gz18-instagram,.gz18-follow-bar .gz18-instagram{--gz-social-accent:#d42676}
.gz1810-social-row .gz18-tiktok,.gz18-follow-bar .gz18-tiktok{--gz-social-accent:#171322}
.gz1810-social-row .gz18-telegram,.gz18-follow-bar .gz18-telegram{--gz-social-accent:#087fae}
.gz1810-social-row .gz18-whatsapp,.gz18-follow-bar .gz18-whatsapp{--gz-social-accent:#087d45}
.gz1810-social-row a.gz18-social-link:hover,.gz18-follow-bar a.gz18-social-link:hover,
.gz1810-social-row a.gz18-social-link:focus-visible,.gz18-follow-bar a.gz18-social-link:focus-visible{
 transform:translateY(-3px);background:#21102f;color:#fff!important;border-color:#f82f9d;
 box-shadow:0 5px 16px #db2f9940;outline:2px solid #f82f9d;outline-offset:2px
}
.gz1810-social-row a.gz18-social-link:hover svg,.gz18-follow-bar a.gz18-social-link:hover svg,
.gz1810-social-row a.gz18-social-link:focus-visible svg,.gz18-follow-bar a.gz18-social-link:focus-visible svg{
 color:#e5ff73;transform:scale(1.12)
}
.gz1810-social-row .gz18-social-pending,.gz18-follow-bar .gz18-social-pending{
 opacity:1;background:#f8f4fa;color:#594b63!important;border:1px dashed #bea8c9;cursor:default;box-shadow:none
}
@media(max-width:1050px){
 .gz1810-social-row{gap:8px 12px}
 .gz1810-social-row .gz18-social-link,.gz18-follow-bar .gz18-social-link{width:44px;height:44px;padding:0}
 .gz1810-social-row .gz18-social-link span,.gz18-follow-bar .gz18-social-link span{display:none}
}
@media(max-width:620px){
 .gz1810-social-row{flex-direction:column;align-items:center;text-align:center;padding:8px 10px}
 .gz1810-social-row>.gz18-social-links,.gz18-follow-bar>.gz18-social-links{justify-content:center;gap:7px}
}
@media(prefers-reduced-motion:reduce){
 .gz1810-social-row .gz18-social-link,.gz1810-social-row .gz18-social-link svg,
 .gz18-follow-bar .gz18-social-link,.gz18-follow-bar .gz18-social-link svg{transition:none!important;transform:none!important}
}
.gz18-follow-widget,.gz18-newsbox,.gz18-lookbook{margin:20px 0;padding:18px;border:1px solid #ab60d5;border-radius:18px;background:linear-gradient(135deg,#241037,#42145f);color:#fff}
/* V18.6: keep one sidebar panel, with no double border around SHOP THE LOOK. */
.gz18-lookbook-single{padding:0;border:0;background:transparent;margin:20px 0}
.gz18-lookbook-single>.gz183-lookbook-shopping{margin:0}
.gz18-follow-widget h2,.gz18-newsbox h2,.gz18-lookbook h2{font-size:1.28rem!important;line-height:1.25!important;color:#fff!important;margin:8px 0 12px!important}
.gz18-follow-widget p,.gz18-lookbook p{color:#ebddf3!important;font-size:.9rem}
.gz18-news-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.gz18-side-news .gz18-news-grid{grid-template-columns:1fr}
.gz18-news-item{display:flex;gap:10px;padding:9px;border:1px solid #ffffff38;border-radius:11px;color:#fff!important;text-decoration:none!important;align-items:center}
.gz18-news-thumb{flex:0 0 76px;width:76px;height:68px;background:#1b0c2b;border-radius:7px;overflow:hidden}
.gz18-news-copy{display:block;min-width:0}.gz18-news-copy strong{display:block;line-height:1.28;font-size:.84rem;color:#fff}
.gz18-news-copy small{display:block;color:#dcff6d;margin-top:5px;font-size:.72rem}
.gz18-side-news{position:sticky;top:90px}
.gz18-post-extras{clear:both;margin:34px 0}
.gz18-share{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:14px 0;border-block:1px solid #dbc2e8}
.gz18-share strong{flex-basis:100%}
.gz18-share a,.gz18-share button{display:inline-flex;padding:8px 12px;border:1px solid #a055d0;border-radius:99px;background:#271039;color:#fff!important;font-size:.79rem;font-weight:750;text-decoration:none!important;cursor:pointer}
.gz18-copy-status{font-size:.75rem}
.gz1812-official-clip{padding:18px;border-radius:14px;background:#281339;color:#fff!important;margin:22px 0;border:1px solid #9958c0}
.gz1812-official-clip p,.gz1812-official-clip strong{color:#fff!important}
.gz1812-official-clip a{display:inline-block;background:#d9ff6c;color:#241034!important;padding:10px 14px;border-radius:9px;font-weight:800;text-decoration:none!important}
.gz1812-editorial-cover{display:flex;min-height:150px;aspect-ratio:16/9;flex-direction:column;justify-content:center;align-items:center;text-align:center;background:linear-gradient(135deg,#21102e,#5c227c);color:#fff!important;padding:12px;box-sizing:border-box;border-radius:12px}
.gz1812-editorial-cover strong{color:#fff!important;font-size:clamp(1rem,3vw,2rem)}
.gz1812-editorial-cover small{color:#d9ff6c!important;font-weight:700}
.gz1811-photo-social{justify-content:center;max-width:100%;border:0;margin:12px auto 18px;padding:8px 12px;box-sizing:border-box}
.gz1811-photo-social strong{flex-basis:auto;color:#241039;font-size:.85rem}
.gz1811-photo-social a,.gz1811-photo-social button{min-height:42px;align-items:center;font-size:.85rem}
@media(max-width:620px){.gz1811-photo-social strong{flex-basis:100%;text-align:center}}
.gz18-look-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}
.gz18-look-link{display:flex;flex-direction:column;justify-content:center;padding:15px 11px;min-height:95px;background:#ffffff12;border:1px solid #d8ff6770;border-radius:13px;color:#fff!important;text-decoration:none!important}
.gz18-look-link strong{color:#d9ff67;font-size:1.07rem}.gz18-look-link small{color:#eee4fa;font-size:.73rem;margin-top:5px}
.gz18-look-note{display:block;margin-top:12px;color:#f0dff8}
.gz18-inspo-title{font-size:1rem!important;color:#fff!important;margin:17px 0 10px!important}
.gz18-inspo-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}
.gz18-inspo-card{display:block;overflow:hidden;border:1px solid #ffffff40;border-radius:11px;color:#fff!important;text-decoration:none!important;background:#190d2a}
.gz18-inspo-card img{display:block;width:100%;aspect-ratio:16/10;object-fit:contain;background:#140b23}
.gz18-inspo-card span{display:block;padding:9px;font-size:.77rem;font-weight:750;line-height:1.35}
.gz18-mobile-lookbook{margin:20px auto 32px;width:min(100%,1050px)}
/* Retire precisely the theme-controlled poster card; keep the other three. */
body.home .pz-rubric-poster{display:none!important}
body.home .pz-playful-row{grid-template-columns:repeat(3,minmax(0,1fr))!important}
/* The Popzine article has a pre-existing right-hand column. */
body.single-post .pz-article-columns{grid-template-columns:minmax(0,1fr) minmax(0,320px);gap:28px}
body.single-post .pz-article-prose{min-width:0}
body.single-post .pz-article-aside.gz18-article-aside-ready{
   display:block!important;align-self:start;min-width:0;position:static;top:auto
}
.gz18-article-aside-panel{display:grid;gap:15px}
.gz18-article-aside-panel .gz18-newsbox,.gz18-article-aside-panel .gz18-follow-widget{
   margin:0;padding:15px;border-radius:16px
}
.gz18-article-aside-panel .gz18-side-news{position:static!important}
.gz18-article-aside-panel .gz18-news-item{padding:7px}
.gz18-article-aside-panel .gz18-news-thumb{flex-basis:64px;width:64px;height:64px}
.gz18-article-aside-panel .gz18-news-copy strong{font-size:.78rem}
.gz18-sidebar-poll,.gz18-sidebar-explore{background:linear-gradient(135deg,#26103e,#41145a);color:#fff;border:1px solid #aa58ce;border-radius:17px;padding:15px}
.gz18-sidebar-poll h2,.gz18-sidebar-explore h2{font-size:1.16rem!important;color:#fff!important;margin:0 0 10px!important}
.gz18-sidebar-poll .gz-box{margin:0!important;padding:9px!important;border:0!important;box-shadow:none!important}
.gz18-sidebar-explore a{display:block;color:#d9ff67!important;font-weight:800;padding:7px 0;text-decoration:none!important}
.gz18-post-extras .gz18-related{display:block!important;visibility:visible}
/* Allow standard 300px ads in a separate desktop column, without scaling the creative. */
@media (min-width:821px) and (max-width:1099px){
 body.single-post .pz-article-columns{grid-template-columns:minmax(0,1fr)!important}
 body.single-post .pz-article-aside.gz18-article-aside-ready{width:100%;margin:20px 0}
}
body.home :is(.pz-sidebar-panel,.pz-sidebar,.pz-main),body.single-post :is(.pz-article-prose,.pz-article-aside){min-width:0;box-sizing:border-box}
@media(max-width:820px){
 body.home .pz-playful-row{grid-template-columns:repeat(2,minmax(0,1fr))!important}
 body.single-post .pz-article-columns{grid-template-columns:minmax(0,1fr)!important}
 body.single-post .pz-article-aside.gz18-article-aside-ready{
   display:block!important;position:static!important;top:auto!important;width:100%;margin:20px 0
 }
}
@media(max-width:520px){
 body.home .pz-playful-row{grid-template-columns:1fr!important}
}

.gz18-hub-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:15px}
.gz18-hub-grid a{display:block;border:1px solid #e6d1f0;border-radius:14px;overflow:hidden;text-decoration:none;color:inherit}
.gz18-hub-grid img{aspect-ratio:16/10;background:#271039}
.gz18-hub-grid strong{display:block;padding:10px}
@media(max-width:700px){
 .gz18-follow-bar{flex-wrap:wrap;gap:6px}
 .gz18-social-links-compact .gz18-social-link span{display:none}
 .gz18-news-grid{grid-template-columns:1fr}
 .gz18-side-news{position:static}
}
@media(prefers-reduced-motion:reduce){.gz18-social-link{transition:none}}
.gz1815-share-hint{flex-basis:100%;font-size:.72rem;color:#594763;line-height:1.4}
.gz18-article-aside-panel>.gz18-lookbook{margin:0;min-width:0;width:100%;box-sizing:border-box}
.gz18-article-aside-panel>.gz18-lookbook .gz183-lookbook-shopping{max-width:100%;box-sizing:border-box}
 /* V18.10.11: compact image frames and muted plum, scoped to article modules. */
body.single-post .gz18-newsbox,body.single-post .gz18-follow-widget,body.single-post .gz18-sidebar-poll,body.single-post .gz18-sidebar-explore{background:linear-gradient(135deg,#50385f,#644b75)!important;border-color:#9e87ad!important;color:#fff}
body.single-post .gz18-sidebar-poll .gz-box{background:transparent!important}
body.single-post .gz18-eyebrow{color:#644b75!important}
body.single-post .gz18-newsbox h2{border-color:#d891cb!important}
body.single-post .gz18-news-item{height:auto!important;min-height:0!important;max-height:none!important;align-items:center!important;background:#ffffff09;border:1px solid #ffffff26;overflow:hidden}
body.single-post .gz18-news-thumb{display:block!important;position:relative!important;flex:0 0 76px!important;width:76px!important;height:68px!important;min-height:0!important;max-height:68px!important;aspect-ratio:auto!important;overflow:hidden!important;background:#42334d;border-radius:8px}
body.single-post .gz18-article-aside-panel .gz18-news-thumb{flex-basis:64px!important;width:64px!important;height:64px!important;max-height:64px!important}
body.single-post .gz18-news-thumb img,body.single-post .gz18-news-thumb picture img{display:block!important;position:absolute!important;inset:0!important;width:100%!important;height:100%!important;min-height:0!important;max-height:100%!important;max-width:100%!important;aspect-ratio:auto!important;object-fit:contain!important;object-position:center!important;transform:none!important;clip-path:none!important;margin:0!important}
body.single-post .gz18-news-copy{flex:1 1 auto;min-width:0;overflow-wrap:anywhere}
body.single-post .gz18-news-copy strong{text-decoration:none!important;border:0!important;box-shadow:none!important}
body.single-post .gz18-news-copy small{color:#e6ff9a!important}
body.single-post img.wp-post-image:not(.gz1814-hero-image):not(.gz1814-news-image){display:block!important;position:static!important;width:100%!important;height:auto!important;min-height:0!important;max-height:220px!important;object-fit:contain!important;object-position:center!important;transform:none!important}
body.single-post :is(.pz-card-media,.pz-card-image,.pz-story-media,.gz1814-continuation .post-thumbnail,.gz1814-continuation .featured-image){display:block!important;height:auto!important;min-height:0!important;max-height:220px!important;aspect-ratio:16/10!important;overflow:hidden!important;background:#eee7f2!important;border-color:transparent!important}
body.single-post :is(.pz-card-media,.pz-card-image,.pz-story-media,.gz1814-continuation .post-thumbnail,.gz1814-continuation .featured-image) img{display:block!important;position:static!important;width:100%!important;height:100%!important;min-height:0!important;max-height:220px!important;object-fit:contain!important;object-position:center!important;margin:0!important;transform:none!important}
body.single-post .gz1814-continuation img:not(.gz1814-hero-image){max-height:220px!important;min-height:0!important;object-fit:contain!important;background:#eee7f2}
body.single-post .gz1814-continuation :is(article,.pz-card,.pz-story-card){min-height:0!important;height:auto!important;align-self:start!important;border-color:#e1d7e9!important}
body.single-post .gz1814-continuation :is(article,.pz-card,.pz-story-card) a{box-shadow:none!important}

/* Floating return to editorial navigation, independent of the magazine layout. */
.gz1816-back-top[hidden]{display:none!important}
.gz1816-back-top{position:fixed;right:max(16px,env(safe-area-inset-right));bottom:calc(22px + env(safe-area-inset-bottom,0px));z-index:900;display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:48px;padding:10px 16px;border:1px solid #b49dc4;border-radius:999px;background:#644b75;color:#fff!important;font:inherit;font-size:.82rem;font-weight:800;line-height:1;box-shadow:0 4px 16px #28133930;cursor:pointer;transition:background .18s ease,transform .18s ease}
.gz1816-back-top svg{flex:none;color:#d9ff67}
.gz1816-back-top:hover{background:#50385f;transform:translateY(-2px)}
.gz1816-back-top:focus-visible{outline:3px solid #d9ff67;outline-offset:3px}
@media(max-width:600px){.gz1816-back-top{right:max(12px,env(safe-area-inset-right));bottom:calc(16px + env(safe-area-inset-bottom,0px));min-height:44px;padding:9px 12px;font-size:.76rem}}
@media(prefers-reduced-motion:reduce){.gz1816-back-top{transition:none!important;transform:none!important}}
CSS;
    wp_add_inline_style('gz18-polish',$css);
    wp_register_script('gz18-ui',false,array(),'18.10.11',true);wp_enqueue_script('gz18-ui');
    $js=<<<'JS'
(function(){
"use strict";
function normalized(value){return (value||'').toLowerCase().replace(/[’']/g,'').replace(/\s+/g,' ').trim();}
function moduleBox(el) {
  if(!el)return null;
  return el.closest('.widget,.pz-widget,.sidebar-widget,.sidebar-box,.pz-sidebar-panel,.card') || null;
}
// The native Popzine community banner is separate from the configured social
// rail and the sidebar follow widget. Match its own heading and copy, not a generic section.
// Guard editorial DOM substitutions. A provider may initialize its existing
// slot asynchronously, so empty ad containers are not safe to delete either.
function hasAdvertisingInfrastructure(node){
 if(!node || !node.querySelectorAll)return false;
 const candidates=[node,...node.querySelectorAll('[id],[class],[data-ad-client],[data-ad-slot],iframe,ins,script,object,embed')];
 return candidates.some(el=>{
   if(el.matches('iframe,ins,script,object,embed,[data-ad-client],[data-ad-slot]'))return true;
   const tokens=((el.id||'')+' '+(el.getAttribute('class')||'')).toLowerCase();
   return /(?:^|[\s_-])(?:ad|ads|adv|advert|advertisement|advertising|banner|pubblicita|pubblicità)(?:$|[\s_-])|adsbygoogle|av_adv|altervista.*(?:ad|banner)|(?:ad|ads|adv)[_-]?(?:slot|container|unit|wrapper|widget)|google_ads_iframe/.test(tokens);
 });
}
function removeArticleCommunityBanners(){
  document.querySelectorAll('h2,h3,h4').forEach(function(h){
    if(normalized(h.textContent)!=='entra nella gen-zone!')return;
    if(h.closest('#wpadminbar,footer,.pz-article-aside,.gz18-article-aside-panel,.gz18-follow-widget,.pz-social-rail,.gz18-follow-bar,.gz18-share'))return;
    var box=h.parentElement, candidate=null;
    for(var depth=0;box&&depth<5;depth++,box=box.parentElement){
      if(box.matches('body,main,article,footer,header,.pz-article-columns,.entry-content,.pz-article-content'))break;
      var copy=normalized(box.textContent);
      if(!copy.includes('la community gen-zone')||!copy.includes('news, quiz, video e nuove storie'))continue;
      if(box.querySelectorAll('h1,h2,h3,h4').length!==1)break;
      if(hasAdvertisingInfrastructure(box)||box.querySelector('.gzbr-poll,.gz183-auto-affiliate,.gz18-share,.gz18-follow-widget,.gz18-newsbox,.gz18-lookbook,.pz-article-aside,article,iframe'))break;
      // Prefer the dedicated outer banner over its inner text column.
      // Bound the match to the short banner, never a general article wrapper.
      if(copy.length>800||box.querySelector('img,video,figure,form'))break;
      if(box.matches('section,aside,div')){
        candidate=box;
        if(box.matches('section,aside')||/community|(?:^|[-_])cta(?:[-_]|$)/i.test(String(box.className)))break;
      }
    }
    if(candidate){var box=candidate;box.remove();}
  });
}
function styleSiteWordmark(){
  // Only an exact text wordmark in the header, never article titles, tagline or nav.
  var candidates=document.querySelectorAll('header a,header .site-title,header .pz-brand,header .pz-logo,#masthead .site-title,#masthead a,.pz-header a');
  Array.from(candidates).forEach(function(el){
    if(el.closest('#wpadminbar,nav,footer,.gz18-social-links')||el.children.length||el.classList.contains('gz1819-brand-wordmark'))return;
    if(!/^gen[\s-]?zone$/i.test(el.textContent.trim()))return;
    var words=el.textContent.trim().match(/^(gen[\s-]?)(zone)$/i);
    if(!words)return;
    el.classList.add('gz1819-brand-wordmark');
    var zone=document.createElement('span');zone.className='gz1819-brand-zone';zone.textContent=words[2];
    el.replaceChildren(document.createTextNode(words[1]),zone);
  });
}
function movePhotoCredits(){
  // Retain every existing photographer and license link; change presentation only.
  var excluded='#wpadminbar,.gz18-newsbox,.pz-article-aside,.gz18-post-extras,.gz18-social-hub,.pz-card,.pz-story-card,footer';
  var hero=Array.from(document.querySelectorAll('.pz-article-hero,.gz1813-main-cover,.post-thumbnail,.featured-image')).find(function(el){
    return el.querySelector('img')&&!el.closest(excluded);
  });
  var inside=Array.from(document.querySelectorAll('figure.genzone-licensed-photo')).find(function(el){return !el.closest(excluded);});
  var target=hero||inside;
  if(!target){
    var image=Array.from(document.querySelectorAll('main article img.wp-post-image,main article figure img,.entry-content figure img,.pz-article-content figure img')).find(function(el){return !el.closest(excluded);});
    if(image)target=image.closest('figure')||image.closest('picture')||image;
    // Do not insert disclosures inside an image link.
    if(target&&target.closest('a'))target=target.closest('a');
  }
  document.querySelectorAll('details.gzbr-photo-credits,section.gzbr-photo-credits').forEach(function(block){
    if(block.closest('.pz-article-aside,footer,.gz18-newsbox'))return;
    var details=block;
    if(block.tagName==='SECTION'){
      // Legacy sections: preserve all nodes except the redundant heading.
      if(!block.querySelector('a[href*="creativecommons.org/licenses"],a[href*="commons.wikimedia.org"]'))return;
      details=document.createElement('details');
      details.className='gzbr-photo-credits';
      var heading=block.querySelector('h2,h3,h4');
      if(heading&&/^(crediti fotografici|crediti immagini|fonti foto|attribuzioni immagini)$/i.test(heading.textContent.trim()))heading.remove();
      while(block.firstChild)details.appendChild(block.firstChild);
      block.replaceWith(details);
    }
    var summary=details.querySelector('summary');
    if(!summary){summary=document.createElement('summary');details.prepend(summary);}
    summary.textContent='ⓘ';
    summary.setAttribute('aria-label','Autori, fonti e licenze delle fotografie');
    summary.setAttribute('title','Informazioni sulle immagini');
    summary.removeAttribute('style');
    details.classList.add('gz1819-image-credits');
    details.removeAttribute('style');
    details.removeAttribute('open');
    // Keep an accessible icon even if a legacy layout has no identifiable photo.
    if(target&&!details.contains(target)&&!target.contains(details))target.after(details);
  });
}
function init(){
 styleSiteWordmark();
 // Cover sizing is scoped to real hero or dedicated media wrappers.
 // Do not set a thumbnail/card's parent to height:100% or expand a link containing text.
 var single=document.body.classList.contains('single-post');
 if(single){
   removeArticleCommunityBanners();
   movePhotoCredits();
   var primary=document.querySelector('.pz-article-hero img.wp-post-image,.pz-article-hero img,.post-thumbnail img.wp-post-image,.featured-image img.wp-post-image');
   if(!primary)primary=Array.from(document.querySelectorAll('img.wp-post-image')).find(function(img){
      return !img.closest('.gz18-newsbox,.pz-article-aside,.gz18-post-extras,.gz18-social-hub,.pz-card,.pz-story-card,footer');
   });
   if(primary){
     primary.classList.add('gz1814-hero-image');
     var heroFrame=primary.closest('.pz-article-hero,.post-thumbnail,.featured-image');
     if(heroFrame)heroFrame.classList.add('gz1813-main-cover');
   }
   // Native story continuation cards, separate from the four GENZONE related links.
   var continuation=Array.from(document.querySelectorAll('h2,h3')).find(function(h){
      return normalized(h.textContent)==='la storia continua!';
   });
   if(continuation){
     var section=continuation.closest('section');
     if(section && section.querySelectorAll('img').length>=2)section.classList.add('gz1814-continuation');
   }
 }else{
   document.querySelectorAll('.pz-story-media,.pz-card-media,.pz-card-image,.post-thumbnail,.featured-image,.gzav-story-photo').forEach(function(frame){
     if(frame.querySelector('img')&&!frame.closest('#wpadminbar,.gz18-lookbook,.gz18-newsbox'))frame.classList.add('gz1813-cover-frame');
   });
 }
 // Replace the theme's incomplete share strip near the article hero, not the photo.
 if(document.body.classList.contains('single-post')){
   var template=document.getElementById('gz1811-photo-social-template');
   var hero=document.querySelector('.pz-article-hero,.single-post .post-thumbnail,.single-post .featured-image');
   var nativeShare=Array.from(document.querySelectorAll('nav,div')).find(function(el){
     if(el.closest('#wpadminbar,footer,.gz18-post-extras,.pz-article-aside') || el.children.length>8)return false;
     return Array.from(el.children).some(function(c){return normalized(c.textContent)==='condividi la storia';}) &&
       !!el.querySelector('a[href*="whatsapp"],a[href*="t.me/share"]');
   });
   if(template && !document.querySelector('.gz1811-photo-social')){
     var nav=template.content.firstElementChild.cloneNode(true);
     nav.classList.add('gz1811-photo-social');
     if(nativeShare&&!hasAdvertisingInfrastructure(nativeShare))nativeShare.replaceWith(nav);
     else if(hero)hero.before(nav);
   }
 }
 document.querySelectorAll('.gz18-copy-link,.gz1815-share-platform').forEach(function(button){
   button.addEventListener('click',async function(){
     var msg=button.parentElement.querySelector('.gz18-copy-status');
     try {await navigator.clipboard.writeText(button.dataset.url);if(msg)msg.textContent=button.dataset.platform?'Link copiato. Incollalo su '+button.dataset.platform+'.':'Link copiato.';}
     catch(e){if(msg)msg.textContent='Copia l’indirizzo dalla barra del browser.';}
   });
 });
 // Replace the native social group, including non-link placeholder pills.
 // Move the original intro and the single server-rendered group, preserving
 // the theme rail itself. Never touch sidebar widgets, share links or footer.
 var freshBar=document.querySelector('.gz18-follow-bar');
 var oldRailIntro=document.querySelector('.pz-social-rail-intro');
 if(freshBar && oldRailIntro){
   var rail=oldRailIntro.closest('.pz-social-rail');
   var copy=freshBar.querySelector('.gz18-social-links');
   if(rail && copy){
     var row=document.createElement('div');
     row.className='gz1810-social-row';
     row.appendChild(oldRailIntro);
     row.appendChild(copy);
     if(!hasAdvertisingInfrastructure(rail))rail.replaceChildren(row);
     rail.classList.add('gz18-native-social');
     freshBar.remove();
   }
 }
 // Locate only the category navigation using the actual editorial page URLs.
 // Do not alter arbitrary menus, the WP admin bar or article sharing controls.
 var editorialSlugs=new Set(['ultime-notizie','gossip-vip','reality-talent','creator-social','musica-pop','tv-serie','trend-virali','pop-love','cuori-consigli','quiz-del-giorno','oroscopo','sondaggi-pop','moda-beauty','gaming-tech','oroscopo-love-match']);
 var groups=new Map();
 document.querySelectorAll('header a[href], nav a[href], .pz-nav a[href], .pz-navigation a[href], .pz-main-nav a[href]').forEach(function(a){
   if(a.closest('#wpadminbar,footer,.gz18-share,.gz18-sidebar-explore,.pz-social-rail'))return;
   var u;try{u=new URL(a.href,location.href);}catch(e){return;}
   if(u.origin!==location.origin)return;
   var slug=u.pathname.split('/').filter(Boolean).pop();
   if(!editorialSlugs.has(slug))return;
   var item=a.closest('li')||a;
   var parent=item.parentElement;
   if(!parent)return;
   if(!groups.has(parent))groups.set(parent,new Set());
   groups.get(parent).add(slug);
 });
 groups.forEach(function(slugs,parent){
   if(slugs.size<6)return;
   // Some themes render a static category rail rather than wp_nav_menu.
   var fashion=document.getElementById('gz1811-fashion-nav');
   if(fashion && fashion.content.firstElementChild){
     var fashionLink=fashion.content.firstElementChild;
     var already=Array.from(parent.querySelectorAll('a[href]')).some(function(a){
       return normalized(a.textContent)==='moda'||a.href.replace(/[/]$/,'')===fashionLink.href.replace(/[/]$/,'');
     });
     if(!already){
       var a=fashionLink.cloneNode(true);
       var first=parent.firstElementChild;
       var entry=a;
       if(first && (first.tagName==='LI'||first.tagName==='DIV')){
         entry=document.createElement(first.tagName.toLowerCase());entry.className=first.className;entry.appendChild(a);
       }
       parent.appendChild(entry);
     }
   }
   // Reorder only the direct Moda item; retain every other editorial item.
   var directItem=function(a){var node=a;while(node.parentElement&&node.parentElement!==parent)node=node.parentElement;return node.parentElement===parent?node:null;};
   var links=Array.from(parent.querySelectorAll('a[href]'));
   var trend=links.find(function(a){var slug=new URL(a.href,location.href).pathname.split('/').filter(Boolean).pop();return ['trend-virali','trend-viral','trend-e-viral','trend-viralita'].includes(slug)||/^trend\s*(?:&|e)\s*viral(?:i)?$/.test(normalized(a.textContent));});
   var moda=links.find(function(a){return normalized(a.textContent)==='moda'||new URL(a.href,location.href).pathname.replace(/[/]$/,'').endsWith('/category/moda');});
   var trendItem=trend&&directItem(trend),modaItem=moda&&directItem(moda);
   if(trendItem&&modaItem&&trendItem!==modaItem&&trendItem.nextElementSibling!==modaItem)trendItem.after(modaItem);
   parent.classList.add('gz1810-category-row');
   if(!parent.hasAttribute('tabindex'))parent.setAttribute('tabindex','0');
 });
 // Return to the visible category rail; on mobile use the header/menu control
 // when the theme collapses its desktop navigation. No automatic menu opening.
 var back=document.getElementById('gz1816-back-top');
 if(back){
   var visible=function(el){return el&&el.getClientRects().length&&getComputedStyle(el).visibility!=='hidden'&&el.getBoundingClientRect().height>0;};
   var destination=function(){
     return Array.from(document.querySelectorAll('.gz1810-category-row')).find(visible)||
       Array.from(document.querySelectorAll('header, .pz-header, #masthead')).find(visible);
   };
   var updateBack=function(){
     var target=destination();
     back.hidden=window.scrollY<Math.max(320,window.innerHeight*.65)||!!(target&&target.getBoundingClientRect().bottom>0);
   };
   // When a theme uses a sticky header, the header stays visible even on deep
   // scroll. Only hide near the top; do not suppress the control indefinitely.
   updateBack=function(){back.hidden=window.scrollY<Math.max(320,window.innerHeight*.65);};
   window.addEventListener('scroll',updateBack,{passive:true});
   window.addEventListener('resize',updateBack,{passive:true});
   updateBack();
   back.addEventListener('click',function(){
     var target=destination(),bar=document.getElementById('wpadminbar');
     var offset=(bar&&visible(bar)?bar.getBoundingClientRect().height:0)+16;
     var y=target?target.getBoundingClientRect().top+window.scrollY-offset:0;
     if(target&&getComputedStyle(target).position==='fixed')y=0;
     if(target&&target.getBoundingClientRect().top>=0&&target.getBoundingClientRect().top<window.innerHeight&&window.scrollY>320)y=0;
     if(target){
       if(!target.hasAttribute('tabindex'))target.setAttribute('tabindex','-1');
       target.focus({preventScroll:true});
     }
     window.scrollTo({top:Math.max(0,y),behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
   });
 }
 // The fourth playful card is hardcoded by Popzine (not a managed WP page).
 // Remove exactly that card, never the whole section.
 var oldPoster=document.querySelector('body.home .pz-playful-row > a.pz-rubric-poster');
 if(oldPoster&&!hasAdvertisingInfrastructure(oldPoster))oldPoster.remove();
 // Popzine's native article aside is intentionally present but contains a
 // static placeholder. Fill it with real, non-duplicated article widgets.
 if(document.body.classList.contains('single-post')){
   var aside=document.querySelector('.pz-article-columns > .pz-article-aside');
   var cols=document.querySelector('.pz-article-columns');
   if(!aside && cols){
     aside=document.createElement('aside');
     aside.className='pz-article-aside';
     aside.setAttribute('aria-label','Ultime notizie e rubriche');
     cols.appendChild(aside);
   }
   var source=document.querySelector('#gz18-article-aside-template');
   if(aside && source){
     // Preserve all native children, including an unfilled Altervista slot.
     // Only the GENZONE panel is appended, once; no provider node is moved.
     if(!aside.querySelector('.gz18-article-aside-panel')){
       aside.appendChild(source.content.cloneNode(true));
     }
     aside.classList.add('gz18-article-aside-ready');
     document.querySelectorAll('.gz18-post-extras > .gz18-follow-widget').forEach(function(w){w.remove();});
   }
 }

 document.querySelectorAll('h2,h3,h4').forEach(function(h){
   if(normalized(h.textContent)==='ancora un po di pop')h.remove();
 });
 // Keep a single follow widget: prefer the actual sidebar over the fallback after content.
 if(document.querySelector('.gz18-follow-widget:not(.gz18-post-extras .gz18-follow-widget)')) {
   document.querySelectorAll('.gz18-post-extras .gz18-follow-widget').forEach(function(w){w.remove();});
 }
 // Only our own empty, explicitly marked editorial preview may be removed.
 // Never remove a provider widget just because it has no creative yet.
 document.querySelectorAll('.gzpop-ad-preview[aria-label="Anteprima posizione pubblicitaria"]').forEach(function(w){
   if(w.querySelector('iframe,ins,script,object,embed,[data-ad-client],[data-ad-slot],.gzpop-ad-widget'))return;
   if(normalized(w.textContent).includes('non e un annuncio attivo'))w.remove();
 });
 if(document.body.classList.contains('home')||document.body.classList.contains('page-template')){
   var headings=[].slice.call(document.querySelectorAll('h2,h3,h4'));
   var extra=headings.find(function(h){return normalized(h.textContent)==='extra pop';});
   var moda=headings.find(function(h){var t=normalized(h.textContent);return t==='crea la tua moda'||t==='moda: crea il tuo look';});
   var sidePanels=[].slice.call(document.querySelectorAll('.pz-sidebar-panel'));
   var target=moduleBox(extra)||sidePanels.find(function(el){return normalized(el.textContent).includes('extra pop');});
   var old=moduleBox(moda);
   if(!old && moda){
     var sec=moda.closest('section');
     if(sec && !sec.contains(target) && sec.querySelectorAll('h2,h3').length<=3)old=sec;
   }
   var template=document.getElementById('gz18-lookbook-template');
   if(target && template && !hasAdvertisingInfrastructure(target)){
     if(old && old!==target && !old.contains(target) && !hasAdvertisingInfrastructure(old))old.remove();
     target.replaceWith(template.content.cloneNode(true));
   }
   // The theme hides its magazine sidebar on mobile. Move this one component
   // below the homepage story grid when the original position is hidden.
   if(window.matchMedia('(max-width:700px)').matches){
     var main=document.querySelector('main')||document.querySelector('#content');
     var existing=document.querySelector('.gz18-lookbook');
     if(main && existing && existing.getBoundingClientRect().width===0 && !hasAdvertisingInfrastructure(existing)){
       main.appendChild(existing);
       existing.classList.add('gz18-mobile-lookbook');
     }else if(main && !existing && template){
       var clone=template.content.cloneNode(true);
       var el=clone.querySelector('.gz18-lookbook');
       if(el)el.classList.add('gz18-mobile-lookbook');
       main.appendChild(clone);
     }
   }
 }
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
JS;
    wp_add_inline_script('gz18-ui',$js);
}
add_action('wp_enqueue_scripts','gz18_assets',95);

/** Admin configuration of real profiles; don't make up URLs or counts. */
function gz18_social_admin() {
    if (!current_user_can('manage_options')) return;
    echo '<div class="wrap"><h1>GENZONE — Profili social</h1><p>Inserisci qui una sola volta i cinque link ufficiali: verranno usati nella fascia Seguici e in tutti i widget GENZONE. Per sostituire un widget social del tema o di AlterVista usa il blocco Shortcode [gz18_social_links] oppure [gz18_follow_widget]. Le icone senza URL restano visibili come anteprime non cliccabili. Non serve modificare il tema.</p>';
    echo '<form method="post" action="options.php">';settings_fields('gz18_social');
    foreach (gz18_social_platforms() as $slug=>$meta) {
        $value=get_option($meta['option'],'');
        echo '<p><label for="gz18-'.esc_attr($slug).'"><strong>'.esc_html($meta['label']).'</strong></label><br><input class="regular-text" type="url" id="gz18-'.esc_attr($slug).'" name="'.esc_attr($meta['option']).'" value="'.esc_attr($value).'" placeholder="https://"></p>';
    }
    submit_button('Salva profili ufficiali');echo '</form>';
    echo '<p>Privacy, cookie, consenso AlterVista e affiliazioni devono essere configurati e verificati separatamente. Il plugin non attiva pubblicità senza autorizzazioni.</p></div>';
}
function gz18_social_admin_settings() {
    foreach (gz18_social_platforms() as $slug=>$meta) {
        register_setting('gz18_social',$meta['option'],array('type'=>'string','default'=>'',
          'sanitize_callback'=>static function($value) use ($slug,$meta) {
            if (is_string($value) && trim($value)==='') return '';
            $valid=gz18_validate_social_url($slug,$value);
            if ($valid!=='') return $valid;
            add_settings_error('gz18_social','gz18_invalid_'.$slug,
                'Link '.$meta['label'].' non valido: inserisci un URL HTTPS ufficiale del profilo o del canale.','error');
            return get_option($meta['option'],'');
          }));
    }
}
add_action('admin_init','gz18_social_admin_settings');
add_action('admin_menu',static function(){
  add_options_page('GENZONE — Social','GENZONE — Social','manage_options','gz18-social','gz18_social_admin');
});
