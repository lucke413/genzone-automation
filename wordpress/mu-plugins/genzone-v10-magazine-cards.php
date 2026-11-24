<?php
/**
 * Plugin Name: GENZONE LocalWP Recent Cards v10
 * Description: Theme-safe recent-articles thumbnail cards. LocalWP only.
 * Version: 1.0.0
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url(), PHP_URL_HOST),
              array('genzone-test.local', 'genzone.altervista.org'), true)) { return; }

/** A real featured photo when it exists; otherwise a clearly graphic tile. */
function gz10_recent_cards_html($atts = array()) {
    $atts = shortcode_atts(array('count' => 8), $atts, 'genzone_recent_cards');
    $n = min(12, max(1, (int) $atts['count']));
    $query = new WP_Query(array(
        'post_type' => 'post',
        'post_status' => 'publish',
        'posts_per_page' => $n,
        'ignore_sticky_posts' => true,
        'no_found_rows' => true,
        'orderby' => 'date',
        'order' => 'DESC',
    ));
    if (!$query->have_posts()) {
        wp_reset_postdata();
        return '<p>Nessun articolo pubblicato.</p>';
    }
    $icons = array(
        'People & Gossip' => '★',
        'Musica' => '♫',
        'Cinema & TV' => '▣',
        'Trend & Viral' => '✦',
        'Beauty' => '✿',
        'Game & Tech' => '◈',
        'Amore & Vita' => '♡',
        'Lifestyle' => '✳',
    );
    $markup = '<section class="gz10-recent" aria-label="Articoli recenti GENZONE">'
            . '<div class="gz10-recent-top"><h2>ARTICOLI RECENTI</h2>'
            . '<span>Novità, guide e storie da scoprire</span></div>'
            . '<div class="gz10-recent-grid">';
    while ($query->have_posts()) {
        $query->the_post();
        $id = get_the_ID();
        $cats = get_the_category($id);
        $cat = '';
        foreach ($cats as $term) {
            if ((int)$term->parent === 0 && $term->name !== 'Senza categoria') {
                $cat = $term->name;
                break;
            }
        }
        if (!$cat && $cats) { $cat = $cats[0]->name; }
        $thumb = get_the_post_thumbnail_url($id, 'medium_large');
        $title = get_the_title();
        $permalink = get_permalink($id);
        $icon = $icons[$cat] ?? '✦';
        $markup .= '<article class="gz10-recent-card">'
                 . '<a class="gz10-recent-link" href="' . esc_url($permalink) . '">'
                 . '<div class="gz10-recent-media">';
        if ($thumb) {
            $markup .= '<img src="' . esc_url($thumb) . '" alt="' .
                       esc_attr($title) . '" loading="lazy" decoding="async">';
        } else {
            // An illustration, NOT a fabricated photograph.
            $markup .= '<div class="gz10-art-tile" aria-label="Grafica editoriale">'
                     . '<span aria-hidden="true">' . esc_html($icon) . '</span>'
                     . '<small>GENZONE / ' . esc_html($cat ?: 'MAGAZINE') . '</small>'
                     . '</div>';
        }
        $markup .= '</div><div class="gz10-recent-copy">'
                 . '<span class="gz10-tag">' . esc_html($cat ?: 'GENZONE') . '</span>'
                 . '<h3>' . esc_html($title) . '</h3>'
                 . '<div class="gz10-date"><time datetime="' .
                   esc_attr(get_the_date('c')) . '">' .
                   esc_html(get_the_date('j F Y')) . '</time></div>'
                 . '</div></a></article>';
    }
    wp_reset_postdata();
    return $markup . '</div></section>';
}
add_shortcode('genzone_recent_cards', 'gz10_recent_cards_html');

function gz10_enqueue_styles() {
    wp_register_style('genzone-v10-cards', false, array(), '1.0.0');
    wp_enqueue_style('genzone-v10-cards');
    wp_add_inline_style('genzone-v10-cards', '
      .gz10-recent{margin:24px auto 36px;max-width:1400px;padding:5px 0;font-family:inherit;color:#1c0d2c}
      .gz10-recent-top{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:18px;flex-wrap:wrap}
      .gz10-recent-top h2{margin:0!important;font-size:clamp(1.3rem,2.6vw,1.8rem)!important;line-height:1.3!important;font-weight:900!important;letter-spacing:-.025em;color:#200f30!important}
      .gz10-recent-top span{font-weight:600;color:#645374;font-size:.88rem}
      .gz10-recent-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(235px,1fr));gap:19px}
      .gz10-recent-card{background:#fff;border:1px solid #eee3f5;border-radius:18px;box-shadow:0 7px 24px #28123312;overflow:hidden;transition:transform .2s,box-shadow .2s}
      .gz10-recent-card:hover{transform:translateY(-3px);box-shadow:0 12px 27px #27113928}
      .gz10-recent-link,.gz10-recent-link:hover{display:block;text-decoration:none!important;color:inherit!important}
      .gz10-recent-media{height:auto;aspect-ratio:16/10;background:#220c35;overflow:hidden}
      .gz10-recent-media img{display:block;width:100%;height:100%;object-fit:cover;transition:transform .25s}
      .gz10-recent-card:hover img{transform:scale(1.035)}
      .gz10-art-tile{display:flex;flex-direction:column;align-items:center;justify-content:center;height:100%;background:radial-gradient(circle at 73% 25%,#bb39bb78,transparent 47%),linear-gradient(145deg,#240b38,#701b9c);position:relative}
      .gz10-art-tile>span{font-size:4.2rem;line-height:1;color:#dafc5f;text-shadow:0 5px 18px #0402047a}
      .gz10-art-tile small{color:#fff;font-size:.65rem;font-weight:900;letter-spacing:.17em;margin-top:14px;text-transform:uppercase}
      .gz10-recent-copy{padding:15px 16px 18px}
      .gz10-tag{display:inline-block;border-radius:6px;background:#d8fc63;color:#170d21!important;font-size:.7rem;line-height:1.4;font-weight:900;text-transform:uppercase;padding:3px 8px;letter-spacing:.02em}
      .gz10-recent-copy h3{font-size:1.06rem!important;line-height:1.38!important;letter-spacing:-.015em!important;margin:10px 0 13px!important;font-weight:850!important;color:#1e0d30!important}
      .gz10-date{color:#725c79;font-size:.77rem;font-weight:600}
      .gz10-front-injected{max-width:1400px;margin:14px auto 28px}
      @media(max-width:650px){.gz10-recent-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.gz10-recent-copy{padding:10px}.gz10-recent-copy h3{font-size:.9rem!important}.gz10-recent-media{aspect-ratio:1.25}.gz10-recent-top span{font-size:.8rem}}
    ');
}
add_action('wp_enqueue_scripts', 'gz10_enqueue_styles', 30);

/**
 * Replace ONLY the prior listing adjacent to the "Articoli recenti" heading.
 * If the theme markup cannot be identified confidently, preserve it untouched
 * and display the new grid immediately after the heading as a safe preview.
 */
function gz10_frontpage_recent_upgrade() {
    if (!is_front_page() || is_admin()) { return; }
    $new_html = gz10_recent_cards_html(array('count' => 8));
    echo '<template id="gz10-recent-template">' . $new_html . '</template>';
    echo '<script>(function(){
      function ready(){
        if(document.querySelector(".gz10-front-injected"))return;
        const heads=[...document.querySelectorAll("h1,h2,h3,h4")];
        const heading=heads.find(el=>/^(articoli recenti|ultimi articoli)$/i.test((el.textContent||"").trim()));
        if(!heading)return;
        const tpl=document.getElementById("gz10-recent-template");
        if(!tpl)return;
        const wrapper=document.createElement("div");
        wrapper.className="gz10-front-injected";
        wrapper.appendChild(tpl.content.cloneNode(true));
        const section=heading.closest("section");
        // Only hide existing cards when the section is clearly a recent-post
        // listing; avoid touching other sections of the homepage.
        if(section){
          const nodes=[...section.querySelectorAll("article")];
          const text=(section.textContent||"").slice(0,150).toLowerCase();
          if(nodes.length>=2&&nodes.length<=15&&text.includes("articoli recenti")){
            section.insertAdjacentElement("afterend",wrapper);
            section.style.display="none";
            return;
          }
        }
        heading.insertAdjacentElement("afterend",wrapper);
      }
      if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",ready);
      else ready();
    })();</script>';
}
add_action('wp_footer', 'gz10_frontpage_recent_upgrade', 100);
