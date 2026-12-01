<?php if (!defined('ABSPATH')) { exit; } ?>
<!doctype html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo('charset'); ?>">
<meta name="viewport" content="width=device-width,initial-scale=1">
<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>
<a class="pz-skip" href="#contenuto">Vai al contenuto</a>
<header class="pz-site-header">
  <div class="pz-container pz-header-inner">
    <?php if (has_custom_logo()) : ?>
      <div class="pz-user-custom-brand"><?php echo get_custom_logo(); ?></div>
    <?php else : ?>
      <a class="pz-brand pz-brand-v09" href="<?php echo esc_url(home_url('/')); ?>" aria-label="Gen-Zone — torna alla homepage">
        <img class="pz-brand-mark" src="<?php echo esc_url(get_template_directory_uri() . '/assets/brand/gz-mark.png'); ?>" alt="" width="380" height="375" decoding="async" fetchpriority="high">
        <span class="pz-brand-lockup">
          <img class="pz-brand-wordmark" src="<?php echo esc_url(get_template_directory_uri() . '/assets/brand/gen-zone-wordmark.png'); ?>" alt="" width="1170" height="247" decoding="async" fetchpriority="high">
          <span class="pz-brand-tagline">Il tuo spazio pop tra news, stile e cultura.</span>
        </span>
      </a>
    <?php endif; ?>
    <nav class="pz-primary-nav" aria-label="Navigazione principale" id="pz-primary-nav">
      <?php wp_nav_menu(array('theme_location' => 'primary', 'container' => false, 'menu_class' => 'pz-nav-list', 'fallback_cb' => 'pz_primary_fallback', 'depth' => 2)); ?>
    </nav>
    <div class="pz-header-tools">
      <button type="button" class="pz-icon-button pz-search-toggle" aria-label="Apri la ricerca" aria-expanded="false" aria-controls="pz-search-panel"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 5 5"/></svg></button>
      <button type="button" class="pz-icon-button pz-nav-toggle" aria-label="Apri menu" aria-expanded="false" aria-controls="pz-primary-nav"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg></button>
    </div>
  </div>
  <div class="pz-search-panel" id="pz-search-panel" hidden><div class="pz-container"><?php get_search_form(); ?></div></div>
</header>
<div class="pz-social-rail" aria-label="Canali social Gen-Zone">
  <div class="pz-container pz-social-rail-inner">
    <div class="pz-social-rail-intro"><span class="pz-social-rail-spark" aria-hidden="true">✦</span><strong>SEGUICI!</strong><span class="pz-social-rail-copy">Foto, Reel e notizie pop: anche fuori dal magazine.</span></div>
    <div class="pz-social-rail-items">
      <?php
      $pz_social_profiles = array(
          array('pz_instagram_url', 'Instagram', 'instagram', '◎'),
          array('pz_tiktok_url', 'TikTok', 'tiktok', '♪'),
          array('pz_whatsapp_url', 'WhatsApp', 'whatsapp', '◉'),
      );
      foreach ($pz_social_profiles as $pz_social) :
          $pz_social_url = trim((string) get_theme_mod($pz_social[0], ''));
          $pz_social_live = !empty($pz_social_url);
      ?>
      <?php if ($pz_social_live) : ?>
        <a class="pz-social-rail-chip pz-social-rail-<?php echo esc_attr($pz_social[2]); ?>" href="<?php echo esc_url($pz_social_url); ?>" target="_blank" rel="noopener noreferrer" aria-label="Visita Gen-Zone su <?php echo esc_attr($pz_social[1]); ?> (si apre in una nuova scheda)"><span class="pz-social-rail-icon" aria-hidden="true"><?php echo esc_html($pz_social[3]); ?></span><?php echo esc_html($pz_social[1]); ?></a>
      <?php else : ?>
        <span class="pz-social-rail-chip pz-social-rail-<?php echo esc_attr($pz_social[2]); ?> is-pending" title="Canale in preparazione: nessun link attivo"><span class="pz-social-rail-icon" aria-hidden="true"><?php echo esc_html($pz_social[3]); ?></span><?php echo esc_html($pz_social[1]); ?><span class="pz-social-pending-tag">presto</span></span>
      <?php endif; ?>
      <?php endforeach; ?>
    </div>
  </div>
</div>
<?php pz_ad_area('pz-ads-top'); ?>
<main id="contenuto" tabindex="-1">
