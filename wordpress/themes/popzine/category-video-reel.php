<?php
/** Dedicated editorial archive for the "video-reel" category, with no auto-loading external SDK. */
get_header();
$cat = get_queried_object();
?>
<div class="pz-container pz-video-archive">
  <?php pz_breadcrumbs(); ?>
  <header class="pz-video-header">
    <span class="pz-eyebrow">▶ GUARDA, SCOPRI, CONDIVIDI</span>
    <h1>Gen-Zone <em>PLAY</em></h1>
    <p>Musica, trend, curiosità e i video di cui si parla. Ogni contenuto ha una fonte e un contesto: niente clip rubate o ripubblicazioni non autorizzate.</p>
  </header>
  <div class="pz-video-tabs"><span>IL TUO FEED VIDEO</span><a href="<?php echo esc_url(home_url('/')); ?>">← Torna al magazine</a></div>
  <?php if (have_posts()): ?>
  <div class="pz-play-archive-grid">
    <?php while (have_posts()): the_post(); ?>
    <article class="pz-play-story"><a href="<?php the_permalink(); ?>" class="pz-play-thumb"><?php pz_post_image(get_the_ID(), 'pz-card'); ?><span aria-hidden="true" class="pz-play-button">▶</span></a><div class="pz-play-story-body"><span class="pz-eyebrow">VIDEO & REEL</span><h2><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h2><p><?php echo esc_html(wp_trim_words(get_the_excerpt(), 18)); ?></p><a href="<?php the_permalink(); ?>" class="pz-small-link">Scopri il video e la storia ↗</a></div></article>
    <?php endwhile; ?>
  </div>
  <div class="pz-pagination"><?php the_posts_pagination(array('mid_size'=>2, 'prev_text'=>'← Precedenti', 'next_text'=>'Successive →')); ?></div>
  <?php else: ?><div class="pz-empty"><h2>Il feed video è in preparazione</h2><p>Pubblica articoli nella categoria Video & Reel: compariranno qui automaticamente.</p></div><?php endif; ?>
  <?php pz_ad_area('pz-ads-feed'); ?>
  <div class="pz-video-rights"><strong>Video originali, fonti chiare.</strong><p>I player di terzi saranno gestiti tramite incorporamenti consentiti e controllo dei consensi, dopo la configurazione della privacy.</p></div>
</div>
<?php get_footer(); ?>
