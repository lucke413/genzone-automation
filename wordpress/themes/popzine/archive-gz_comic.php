<?php
/** Original Gen-Zone Stories comic archive. */
get_header();
?>
<div class="gz-comic-archive">
  <span class="pz-eyebrow">★ MANGA &amp; LIBRI · SERIE ORIGINALE</span>
  <h1>GEN-ZONE STORIES</h1>
  <p>Mini-fumetti su amicizie, scuola, gaming e trend. Nuovi episodi quando saranno pronti e approvati dalla redazione.</p>
  <div class="gz-comic-archive-grid">
  <?php if (have_posts()) : while (have_posts()) : the_post(); ?>
    <a class="gz-comic-archive-card" href="<?php the_permalink(); ?>">
      <?php if (function_exists('gz_rubriche_panels')) : ?>
        <img src="<?php echo esc_url(plugins_url('genzone-rubriche/assets/img/' . (get_post_meta(get_the_ID(), 'gz_visual_set', true) === 'ep01-color' ? 'ep01-color/scene-01.webp' : (get_post_meta(get_the_ID(), 'gz_visual_set', true) === 'ep01-manga' ? 'ep01-manga/scene-01.webp' : 'mia.webp')))); ?>" alt="Gen-Zone Stories, personaggi e vignette pop" width="450" height="450" loading="lazy">
      <?php endif; ?>
      <strong><?php the_title(); ?></strong>
      <span><?php echo gz_published_time(get_the_ID()); ?> · Leggi l'episodio ↗</span>
    </a>
  <?php endwhile; else : ?><p>Nessun episodio pubblicato per ora.</p><?php endif; ?>
  </div>
  <?php the_posts_pagination(); ?>
</div>
<?php get_footer(); ?>
