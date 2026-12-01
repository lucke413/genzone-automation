<?php get_header(); while(have_posts()):the_post(); ?>
<article <?php post_class('pz-container pz-static-page'); ?>><div class="pz-breadcrumbs"><a href="<?php echo esc_url(home_url('/')); ?>">Home</a><span>›</span><?php the_title(); ?></div><header class="pz-article-header"><span class="pz-eyebrow">Gen-Zone · INFORMAZIONI</span><h1><?php the_title(); ?></h1></header><div class="pz-page-content"><?php the_content(); ?></div></article>
<?php endwhile; get_footer(); ?>
