<?php get_header(); ?>
<div class="pz-container pz-archive-page"><header class="pz-archive-top"><span class="pz-eyebrow">RICERCA</span><h1>RISULTATI PER: <?php echo esc_html(get_search_query()); ?></h1></header>
<div class="pz-card-grid pz-archive-grid"><?php if(have_posts()):while(have_posts()):the_post();pz_post_card(get_the_ID());endwhile;else:echo '<p>Nessun risultato. Prova con altre parole chiave.</p>';endif; ?></div><div class="pz-pagination"><?php the_posts_pagination(); ?></div></div>
<?php get_footer(); ?>
