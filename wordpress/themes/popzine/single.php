<?php
/** Article layout: advertising outside controls; optional, explicitly configured look blocks within body. */
get_header();
while (have_posts()): the_post();
  $cat = pz_first_category();
  $related_args = array('post_type'=>'post', 'post_status'=>'publish', 'posts_per_page'=>3, 'post__not_in'=>array(get_the_ID()), 'ignore_sticky_posts'=>true);
  if ($cat) $related_args['cat'] = (int) $cat->term_id;
  $related = new WP_Query($related_args);
?>
<article <?php post_class('pz-container pz-single pz-single-v3'); ?> id="post-<?php the_ID(); ?>">
  <?php pz_breadcrumbs(); ?>
  <header class="pz-article-header">
    <span class="pz-chip pz-chip-dark"><?php echo esc_html($cat ? $cat->name : 'Pop News'); ?></span>
    <h1><?php the_title(); ?></h1>
    <?php if (has_excerpt()): ?><p class="pz-article-excerpt"><?php echo esc_html(get_the_excerpt()); ?></p><?php endif; ?>
    <div class="pz-article-meta"><span>Di <?php the_author_posts_link(); ?></span><span aria-hidden="true">·</span><?php echo gz_published_time(get_the_ID()); ?><span aria-hidden="true">·</span><span><?php echo esc_html(pz_read_minutes(get_the_ID())); ?> min di lettura</span></div>
    <?php pz_article_share_links(get_the_ID()); ?>
  </header>
  <?php if (has_post_thumbnail()): ?><figure class="pz-article-cover"><?php the_post_thumbnail('large', array('loading'=>'eager','fetchpriority'=>'high')); $attachment = get_post(get_post_thumbnail_id()); if ($attachment && $attachment->post_excerpt): ?><figcaption><?php echo esc_html($attachment->post_excerpt); ?></figcaption><?php endif; ?></figure><?php endif; ?>
  <div class="pz-article-columns">
    <div class="pz-article-prose">
      <details class="pz-article-toc" id="pz-article-toc" hidden><summary>In questo articolo <span aria-hidden="true">⌄</span></summary><nav class="pz-toc-links" aria-label="Indice dell'articolo"></nav></details>
      <?php gz_media_post_feature(get_the_ID()); ?>
      <div class="pz-article-body" id="pz-article-body"><?php the_content(); wp_link_pages(); ?></div>
      <?php pz_ad_area('pz-ads-article'); ?>
      <?php if (has_tag()): ?><div class="pz-article-tags"><?php the_tags('', ' ', ''); ?></div><?php endif; ?>
      <div class="pz-article-footer"><h2>La storia continua!</h2><p>Il mondo pop non si ferma qui: scopri anche le altre notizie.</p><a href="<?php echo esc_url(home_url('/')); ?>">Vai alla homepage ↗</a></div>
    </div>
    <aside class="pz-article-aside" aria-label="Approfondimenti e pubblicità">
      <div class="pz-sidebar-panel"><span class="pz-sidebar-tag">POP FACT ✦</span><h2>Non perderti il meglio.</h2><p>Musica, look, creator, quiz e tutte le novità del momento.</p></div>
      <?php pz_ad_area('pz-ads-sidebar'); ?>
    </aside>
  </div>
  <?php if ($related->have_posts()): ?>
  <section class="pz-related-section" aria-labelledby="pz-related-title"><div class="pz-section-head"><div><span class="pz-eyebrow">ANCORA UN PO' DI POP</span><h2 id="pz-related-title">TI POTREBBE PIACERE</h2></div></div>
    <div class="pz-card-grid pz-related-grid"><?php while ($related->have_posts()): $related->the_post(); pz_post_card(get_the_ID()); endwhile; wp_reset_postdata(); ?></div>
  </section>
  <?php endif; ?>
</article>
<?php endwhile; get_footer(); ?>
