<?php
get_header();
/* GENZONE V11: solo articoli con vere copertine, demo esclusi */
$gz11_demo_ids = get_posts(array('post_type'=>'post','post_status'=>'publish',
    'posts_per_page'=>-1,'fields'=>'ids','suppress_filters'=>true));
$gz11_demo_ids = array_values(array_filter($gz11_demo_ids, static function($post_id){
    return strpos((string)get_post_field('post_name', $post_id), 'demo-popzine-') === 0;
}));
$gz11_has_photo = array(array('key'=>'_thumbnail_id', 'value'=>'0', 'compare'=>'>', 'type'=>'NUMERIC'));
$hero_query = new WP_Query(array('post_type'=>'post','post_status'=>'publish',
    'posts_per_page'=>4,'ignore_sticky_posts'=>true,'orderby'=>'date','order'=>'DESC',
    'post__not_in'=>$gz11_demo_ids,'meta_query'=>$gz11_has_photo));
$front_ids = array();
$hero_ids = array();
while ($hero_query->have_posts()) { $hero_query->the_post(); $hero_ids[] = get_the_ID(); $front_ids[] = get_the_ID(); }
wp_reset_postdata();
?>
<div class="pz-container pz-home">
  <div class="pz-breaking"><span class="pz-breaking-label">● HOT NOW</span><span>Musica, gossip, moda e trend: tutto quello che conta, in un unico posto.</span><span class="pz-breaking-star" aria-hidden="true">✦</span></div>
  <?php if ($hero_ids) : ?>
  <section class="pz-hero" aria-label="In copertina">
    <?php $main = get_post($hero_ids[0]); ?>
    <article class="pz-hero-main"><a class="pz-hero-link" href="<?php echo esc_url(get_permalink($main)); ?>">
      <?php pz_post_image($main->ID, 'pz-feature', 'pz-hero-img'); ?><span class="pz-hero-shade"></span>
      <div class="pz-hero-copy"><span class="pz-kicker">★ IN COPERTINA</span><h1><?php echo esc_html(get_the_title($main)); ?></h1><span class="pz-hero-cta">Leggi la storia <span aria-hidden="true">↗</span></span></div>
    </a></article>
    <div class="pz-hero-side">
      <?php foreach (array_slice($hero_ids, 1, 3) as $pos => $id) : $p=get_post($id); $cat=pz_first_category($id); ?>
      <article class="pz-mini-feature"><a href="<?php echo esc_url(get_permalink($p)); ?>"><?php pz_post_image($id); ?><span class="pz-hero-shade"></span><div><span class="pz-chip pz-chip-lime"><?php echo esc_html($cat ? $cat->name : 'Trend'); ?></span><h2><?php echo esc_html(get_the_title($p)); ?></h2></div></a></article>
      <?php endforeach; ?>
    </div>
  </section>
  <?php else : ?>
  <section class="pz-hero pz-hero-launch" aria-label="Benvenuti in GENZONE: rubriche e notizie in preparazione">
    <div class="pz-hero-main pz-hero-launch-main">
      <div class="pz-hero-launch-pattern" aria-hidden="true">✳</div>
      <div class="pz-hero-copy"><span class="pz-kicker">★ IL MAGAZINE POP</span>
        <h1>GENZONE: gossip, creator, musica e tutto il mondo POP.</h1>
        <p>La nuova redazione prende forma: intanto scopri rubriche, quiz e storie di cuore.</p>
        <a class="pz-hero-cta" href="<?php echo esc_url(pz_rubric_url('quiz-del-giorno','quiz-curiosita')); ?>">Scopri i quiz ↗</a>
      </div>
    </div>
    <div class="pz-hero-side">
      <article class="pz-mini-feature pz-hero-launch-tile pz-launch-love"><a href="<?php echo esc_url(pz_rubric_url('pop-love','amore-vita')); ?>"><div><span class="pz-chip pz-chip-lime">POP LOVE</span><h2>Amori, flirt e relazioni ♡</h2></div></a></article>
      <article class="pz-mini-feature pz-hero-launch-tile pz-launch-astro"><a href="<?php echo esc_url(pz_rubric_url('oroscopo','oroscopo')); ?>"><div><span class="pz-chip">OROSCOPO</span><h2>Le stelle incontrano il pop ✦</h2></div></a></article>
      <article class="pz-mini-feature pz-hero-launch-tile pz-launch-posters"><a href="<?php echo esc_url(pz_rubric_url('poster-wallpaper','poster-wallpaper')); ?>"><div><span class="pz-chip pz-chip-lime">POSTER</span><h2>Colora il tuo mondo ✳</h2></div></a></article>
    </div>
  </section>
  <?php endif; ?>
  <nav id="categorie" class="pz-topic-nav" aria-label="Esplora le aree">
    <?php $topics = array(array('Trend','trend-viral','♨'),array('People','people-gossip','☆'),array('Musica','musica','♫'),array('Cinema & TV','cinema-tv','▣'),array('Moda','moda','✦'),array('Beauty','beauty','✿'),array('Lifestyle','lifestyle','☕'),array('Amore & Vita','amore-vita','♡'),array('Game & Tech','game-tech','♧'),array('Manga & Libri','manga-libri','▤'),array('Quiz','quiz-curiosita','?'));
    foreach ($topics as $topic) : $term=get_category_by_slug($topic[1]); $href=$term ? get_category_link($term) : '#categorie'; ?>
      <a href="<?php echo esc_url($href); ?>"><span class="pz-topic-icon" aria-hidden="true"><?php echo esc_html($topic[2]); ?></span><span><?php echo esc_html($topic[0]); ?></span></a>
    <?php endforeach; ?>
  </nav>
  <section class="pz-section" aria-labelledby="pz-featured-heading">
    <div class="pz-section-head"><div><span class="pz-eyebrow">✦ SCELTI PER TE</span><h2 class="pz-brush-title" id="pz-featured-heading">IN EVIDENZA <span>↗</span></h2></div><p>Le storie che non puoi perderti.</p></div>
    <div class="pz-card-grid pz-featured-grid">
      <?php $q = new WP_Query(array('post_type'=>'post','post_status'=>'publish',
    'posts_per_page'=>5,'ignore_sticky_posts'=>true,'orderby'=>'date','order'=>'DESC',
    'post__not_in'=>array_merge($front_ids, $gz11_demo_ids),
    'meta_query'=>$gz11_has_photo)); while ($q->have_posts()) : $q->the_post(); $front_ids[]=get_the_ID(); pz_post_card(get_the_ID()); endwhile;
    if (!$q->post_count) : ?>
      <p class="pz-editorial-empty">La selezione in evidenza si aggiornerà con articoli e fotografie pertinenti, una volta verificati. Nessuna notizia inventata.</p>
    <?php endif; wp_reset_postdata(); ?>
    </div>
  </section>
  <?php pz_ad_area('pz-ads-feed'); ?>
  <section class="pz-playful-row" aria-label="Rubriche interattive">
    <a class="pz-rubric pz-rubric-quiz" href="<?php echo esc_url(pz_rubric_url('quiz-del-giorno','quiz-curiosita')); ?>"><span class="pz-rubric-doodle" aria-hidden="true">✦</span><span class="pz-rubric-tag">GIOCA!</span><strong>QUIZ <em>del giorno</em></strong><small>Quanto ne sai davvero?</small></a>
    <a class="pz-rubric pz-rubric-heart" href="<?php echo esc_url(pz_rubric_url('pop-love','amore-vita')); ?>"><span class="pz-rubric-doodle" aria-hidden="true">♡</span><span class="pz-rubric-tag">AMORI VIP</span><strong>POP <em>LOVE</em></strong><small>Coppie, flirt e relazioni</small></a>
    <a class="pz-rubric pz-rubric-astro" href="<?php echo esc_url(pz_rubric_url('oroscopo','oroscopo')); ?>"><span class="pz-rubric-doodle" aria-hidden="true">☾</span><span class="pz-rubric-tag">LE STELLE</span><strong>OROSCOPO</strong><small>Che giornata ti aspetta?</small></a>
    <a class="pz-rubric pz-rubric-poster" href="<?php echo esc_url(pz_rubric_url('poster-wallpaper','poster-wallpaper')); ?>"><span class="pz-rubric-doodle" aria-hidden="true">★</span><span class="pz-rubric-tag">COLLEZIONA</span><strong>POSTER <em>& wallpaper</em></strong><small>Un tocco pop per te</small></a>
  </section>
  <div class="pz-content-sidebar">
    <div>
      <section class="pz-section" aria-labelledby="pz-latest-heading">
        <div class="pz-section-head"><div><span class="pz-eyebrow">LIVE DAL MONDO POP</span><h2 id="pz-latest-heading">ULTIME NOTIZIE <span class="pz-pink-star">✳</span></h2></div><a class="pz-text-link" href="<?php echo esc_url(pz_rubric_url('ultime-notizie')); ?>">Vedi tutte ↗</a></div>
        <div class="pz-latest-grid">
         <?php $q=pz_posts(6,$front_ids); while ($q->have_posts()) : $q->the_post(); $front_ids[]=get_the_ID(); pz_post_card(get_the_ID(), 'pz-recent-card'); endwhile;
         if (!$q->post_count) : ?><p class="pz-editorial-empty">Le notizie compariranno qui in ordine di pubblicazione. Nel frattempo esplora quiz, oroscopo e sondaggi.</p><?php endif;
         wp_reset_postdata(); ?>
        </div>
      </section>
    </div>
    <aside class="pz-sidebar" aria-label="Extra e pubblicità"><div class="pz-sidebar-panel"><span class="pz-sidebar-tag">♥ EXTRA POP</span><h2>Che mood hai oggi?</h2><p>Tra test, curiosità e mini sfide, c'è sempre qualcosa di nuovo da scoprire.</p><span aria-hidden="true" class="pz-sidebar-spark">✳</span></div>
      <?php if (is_active_sidebar('gzav-magazine-widgets')) : dynamic_sidebar('gzav-magazine-widgets'); endif; ?>
      <?php pz_ad_area('pz-ads-sidebar'); ?></aside>
  </div>
  <?php $video_cat = get_category_by_slug('video-reel'); if ($video_cat): $videos=pz_posts(4,array(),array('cat'=>$video_cat->term_id)); if ($videos->have_posts()): ?>
    <section class="pz-video-section" aria-labelledby="pz-video-heading"><div class="pz-section-head"><div><span class="pz-eyebrow">▶ GUARDA E CONDIVIDI</span><h2 id="pz-video-heading">PLAY! VIDEO & REEL</h2></div></div><div class="pz-video-grid">
    <?php while ($videos->have_posts()):$videos->the_post(); ?><article class="pz-video-tile"><a href="<?php the_permalink(); ?>"><?php pz_post_image(get_the_ID()); ?><span class="pz-play-icon" aria-hidden="true">▶</span><h3><?php the_title(); ?></h3></a></article><?php endwhile; wp_reset_postdata(); ?></div></section>
  <?php endif; endif; ?>
  <section class="pz-fashion-section" aria-labelledby="pz-fashion-heading"><div class="pz-section-head"><div><span class="pz-eyebrow">✦ STYLE EDIT</span><h2 id="pz-fashion-heading">MODA: CREA IL TUO LOOK</h2></div></div>
  <div class="pz-fashion-grid"><div class="pz-fashion-copy"><span class="pz-fashion-eyebrow">STREETWEAR / TREND</span><h3>Lo stile è tuo.<br><em>La scelta anche.</em></h3><p>Scopri i look e gli accessori che fanno parlare tutti. I link ai prodotti saranno attivati solo quando configurati e consentiti.</p><?php $fashion=get_category_by_slug('moda'); if ($fashion) : ?><a class="pz-pill-button" href="<?php echo esc_url(get_category_link($fashion)); ?>">Esplora moda ↗</a><?php endif; ?></div><?php $look_content = shortcode_exists('popzine_look') ? do_shortcode('[popzine_look latest="1"]') : ''; ?>
  <?php if ($look_content): ?><div class="pz-fashion-live-look"><?php echo $look_content; // shortcode output is escaped by the plugin. ?></div>
  <?php else: ?><div class="pz-fashion-placeholder" aria-label="Area predisposta per moduli prodotti"><span aria-hidden="true">✦</span><strong>SHOP<br>THE<br>LOOK</strong><small>Attiva un look pubblicato nel plugin Gen-Zone Lookbook per mostrare i prodotti.</small></div><?php endif; ?></div></section>
  <?php // Last section of the homepage, after all news, video, fashion and advertising blocks. ?>
  <?php if (shortcode_exists('genzone_rubriche_home')) : ?>
    <?php echo do_shortcode('[genzone_rubriche_home]'); // Escaped by the plugin. ?>
  <?php endif; ?>
</div>
<?php get_footer(); ?>
