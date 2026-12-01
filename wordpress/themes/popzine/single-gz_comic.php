<?php
/** A single original comic episode. No ad inserted between individual panels. */
get_header();
while (have_posts()) : the_post(); ?>
<article class="pz-container pz-single pz-single-v3" id="post-<?php the_ID(); ?>">
  <div class="pz-breadcrumbs"><a href="<?php echo esc_url(home_url('/')); ?>">Home</a><span>›</span><a href="<?php echo esc_url(get_post_type_archive_link('gz_comic')); ?>">Gen-Zone Stories</a><span>›</span><span><?php the_title(); ?></span></div>
  <header class="pz-article-header"><span class="pz-chip pz-chip-dark">GEN-ZONE STORIES</span><h1><?php the_title(); ?></h1><?php if (has_excerpt()) : ?><p class="pz-article-excerpt"><?php echo esc_html(get_the_excerpt()); ?></p><?php endif; ?></header>
  <div class="gz-comic-article-body"><?php the_content(); ?></div>
  <p><a class="pz-pill-button" href="<?php echo esc_url(get_post_type_archive_link('gz_comic')); ?>">Tutti gli episodi ↗</a></p>
</article>
<?php endwhile;
get_footer();
