<?php get_header(); ?>
<div class="pz-container pz-archive-page"><header class="pz-archive-top"><span class="pz-eyebrow">ARCHIVIO Gen-Zone</span><h1><?php the_archive_title(); ?></h1><?php the_archive_description('<div class="pz-archive-description">','</div>'); ?></header>
<div class="pz-card-grid pz-archive-grid"><?php if(have_posts()):while(have_posts()):the_post();pz_post_card(get_the_ID());endwhile;else:echo '<p>Nessun articolo disponibile.</p>';endif; ?></div><div class="pz-pagination"><?php the_posts_pagination(); ?></div></div>
<?php get_footer(); ?>
