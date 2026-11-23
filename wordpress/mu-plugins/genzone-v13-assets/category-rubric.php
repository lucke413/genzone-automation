<?php
/**
 * GENZONE: category archive for existing interactive rubrics only.
 * Reuses popzine header/footer, existing category URL, WP loop and theme cards.
 * A self-contained fallback even for empty categories (no articles yet).
 */
if (!defined('ABSPATH')) { exit; }
get_header();
$term = get_queried_object();
$slug = isset($term->slug) ? $term->slug : '';
$type = array(
  'quiz-curiosita'=>'quiz', 'quiz'=>'quiz', 'oroscopo'=>'oroscopo',
  'posta-del-cuore'=>'posta','genzone-amore-vita-posta-del-cuore'=>'posta',
  'poster-wallpaper'=>'poster','compleanni'=>'compleanni',
)[$slug] ?? '';
$shortcodes = array(
  'quiz'=>'[gz_quiz_del_giorno]', 'oroscopo'=>'[gz_oroscopo]',
  'posta'=>'[gz_posta_del_cuore]', 'poster'=>'[gz_poster_wallpaper]',
  'compleanni'=>'[gz_compleanni]',
);
?>
<div class="pz-container pz-archive-page gz13-custom-archive" style="max-width:1200px;margin:0 auto;padding:25px 16px 42px">
  <header class="pz-archive-top">
    <span class="pz-eyebrow">✦ GENZONE / RUBRICHE POP</span>
    <h1><?php single_cat_title(); ?></h1>
    <?php if ($term && !empty($term->description)) : ?>
      <div class="pz-archive-description"><?php echo wp_kses_post(wpautop($term->description)); ?></div>
    <?php endif; ?>
  </header>
  <?php if (isset($shortcodes[$type])) : ?>
    <?php echo do_shortcode($shortcodes[$type]); ?>
  <?php endif; ?>
  <?php if (have_posts()) : ?>
    <section aria-label="Articoli e approfondimenti della rubrica" class="gz13-archive-stories">
      <div class="pz-section-head">
        <div><span class="pz-eyebrow">LEGGI ANCHE SU GENZONE</span>
          <h2>Altre storie da scoprire</h2></div>
      </div>
      <div class="pz-card-grid pz-archive-grid">
        <?php while (have_posts()) : the_post(); ?>
          <?php if (function_exists('pz_post_card')) : ?>
            <?php pz_post_card(get_the_ID()); ?>
          <?php else : ?>
            <article class="gz13-archive-fallback">
              <a href="<?php the_permalink(); ?>">
                <?php if (has_post_thumbnail()) { the_post_thumbnail('medium'); } ?>
                <h3><?php the_title(); ?></h3>
              </a>
            </article>
          <?php endif; ?>
        <?php endwhile; ?>
      </div>
      <div class="pz-pagination"><?php the_posts_pagination(); ?></div>
    </section>
  <?php else : ?>
    <p class="gz13-small" style="text-align:center;color:#4b2d62;margin-top:22px">
      I prossimi approfondimenti di questa rubrica arriveranno qui. Il contenuto interattivo qui sopra è già utilizzabile.
    </p>
  <?php endif; ?>
</div>
<?php get_footer(); ?>
