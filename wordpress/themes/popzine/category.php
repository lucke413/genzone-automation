<?php
/** Category / subcategory: consistent identity, navigable child terms, paginated editorial feed. */
get_header();
$term = get_queried_object();
$parent_id = $term->parent ? (int) $term->parent : (int) $term->term_id;
$accent = sanitize_hex_color(get_term_meta($parent_id, 'pz_color', true)) ?: '#7525ef';
$children = get_categories(array('parent' => $parent_id, 'hide_empty' => false));
$root = get_category($parent_id);
$is_sub = (bool) $term->parent;
?>
<div class="pz-container pz-archive-page pz-archive-v3">
  <?php pz_breadcrumbs(); ?>
  <header class="pz-archive-top pz-archive-category pz-archive-editorial" style="--pz-category-accent:<?php echo esc_attr($accent); ?>">
    <span class="pz-eyebrow"><?php echo $is_sub ? 'NEL MONDO DI ' . esc_html($root->name) : 'LA TUA DOSE DI POP'; ?></span>
    <h1><?php echo esc_html(single_cat_title('', false)); ?><span class="pz-pink-star" aria-hidden="true"> ✳</span></h1>
    <?php if (category_description()): ?><div class="pz-archive-description"><?php echo wp_kses_post(category_description()); ?></div>
    <?php else: ?><p><?php echo $is_sub ? 'Trend, storie e novità selezionate per te.' : 'Le storie più interessanti, tutte da scoprire.'; ?></p><?php endif; ?>
    <div class="pz-archive-stamp" aria-hidden="true">POP! ★</div>
  </header>
  <?php if ($children) : ?>
  <nav class="pz-category-filter pz-tabs" aria-label="Esplora le sottocategorie">
    <a href="<?php echo esc_url(get_category_link($root)); ?>" <?php if (!$is_sub) echo 'aria-current="page" class="active"'; ?>>Tutte</a>
    <?php foreach ($children as $child): ?><a href="<?php echo esc_url(get_category_link($child)); ?>" <?php if ((int)$child->term_id === (int)$term->term_id) echo 'aria-current="page" class="active"'; ?>><?php echo esc_html($child->name); ?></a><?php endforeach; ?>
  </nav>
  <?php endif; ?>
  <div class="pz-archive-body">
    <div class="pz-archive-main">
      <?php if (have_posts()): $i = 0; ?>
        <div class="pz-archive-lede"><span class="pz-eyebrow">LE STORIE DEL MOMENTO</span><h2><?php echo $is_sub ? 'Da non perdere' : 'Ultimi aggiornamenti'; ?></h2></div>
        <div class="pz-archive-story-grid">
          <?php while (have_posts()): the_post(); $i++; ?>
            <?php if ($i === 1 && !is_paged()): ?>
              <article class="pz-archive-lead">
                <a class="pz-archive-lead-image" href="<?php the_permalink(); ?>"><?php pz_post_image(get_the_ID(), 'pz-feature'); ?><span class="pz-chip pz-chip-lime"><?php echo esc_html($term->name); ?></span></a>
                <div class="pz-archive-lead-copy"><h3><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h3><p><?php echo esc_html(wp_trim_words(get_the_excerpt(), 25)); ?></p></div>
              </article>
            <?php else: ?><?php pz_post_card(get_the_ID()); ?><?php endif; ?>
            <?php if ($i === 6): ?></div><?php pz_ad_area('pz-ads-feed'); ?><div class="pz-archive-story-grid"><?php endif; ?>
          <?php endwhile; ?>
        </div>
        <div class="pz-pagination"><?php the_posts_pagination(array('mid_size' => 2, 'prev_text' => '← Precedenti', 'next_text' => 'Successive →')); ?></div>
      <?php else: ?>
        <div class="pz-empty"><h2>Qui sta per succedere qualcosa!</h2><p>Non ci sono ancora articoli pubblicati in questa sezione. Esplora le altre categorie.</p></div>
      <?php endif; ?>
    </div>
    <aside class="pz-archive-aside" aria-label="Scopri e pubblicità">
      <div class="pz-sidebar-panel"><span class="pz-sidebar-tag">✦ SCOPRI DI PIÙ</span><h2>Non fermarti qui.</h2><p>Tra musica, moda, viral e curiosità c'è sempre qualcosa che fa per te.</p><a class="pz-small-link" href="<?php echo esc_url(home_url('/')); ?>">Torna alla home ↗</a></div>
      <?php pz_ad_area('pz-ads-sidebar'); ?>
    </aside>
  </div>
</div>
<?php get_footer(); ?>
