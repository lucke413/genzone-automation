<?php get_header(); ?>
<div class="pz-container pz-archive-page">
 <div class="pz-archive-top"><span class="pz-eyebrow">IL MONDO POP, TUTTO QUI</span><h1><?php echo is_home() ? 'TUTTE LE NOTIZIE' : esc_html(wp_get_document_title()); ?></h1><p>Scopri tutte le ultime storie pubblicate su Gen-Zone</p></div>
 <div class="pz-card-grid pz-archive-grid">
 <?php if (have_posts()): while (have_posts()): the_post(); pz_post_card(get_the_ID()); endwhile; else: echo '<p>Non ci sono ancora notizie da mostrare.</p>'; endif; ?>
 </div>
 <div class="pz-pagination"><?php the_posts_pagination(array('mid_size'=>2,'prev_text'=>'← Precedenti','next_text'=>'Successive →')); ?></div>
</div>
<?php get_footer(); ?>
