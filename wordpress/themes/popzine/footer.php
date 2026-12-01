<?php if (!defined('ABSPATH')) { exit; } ?>
</main>
<footer class="pz-site-footer">
  <div class="pz-container pz-footer-grid">
    <div class="pz-footer-brand"><a class="pz-brand" href="<?php echo esc_url(home_url('/')); ?>"><span>GEN<i>-</i><b>ZONE</b></span></a><p>Il tuo spazio pop tra news, stile e cultura.</p>
       <div class="pz-social-links">
       <?php foreach (array('pz_instagram_url' => 'Instagram', 'pz_tiktok_url' => 'TikTok', 'pz_whatsapp_url' => 'WhatsApp') as $id => $label) : $url = get_theme_mod($id, ''); if ($url) : ?><a href="<?php echo esc_url($url); ?>" rel="noopener noreferrer" target="_blank"><?php echo esc_html($label); ?></a><?php endif; endforeach; ?>
       </div>
    </div>
    <div><h2>Il magazine</h2><ul>
       <?php foreach (array('chi-siamo' => 'Chi siamo', 'la-redazione' => 'La redazione', 'contatti' => 'Contatti', 'politica-editoriale' => 'Politica editoriale', 'utilizzo-ai' => 'Utilizzo dell’AI', 'rettifiche' => 'Rettifiche') as $slug => $label) : $url = pz_footer_page_url($slug); if ($url) : ?><li><a href="<?php echo esc_url($url); ?>"><?php echo esc_html($label); ?></a></li><?php endif; endforeach; ?>
    </ul></div>
    <div><h2>Esplora</h2><ul><?php wp_nav_menu(array('theme_location' => 'footer','container' => false,'items_wrap' => '%3$s','fallback_cb' => false, 'depth' => 1)); ?></ul></div>
    <div><h2>Informazioni</h2><ul>
      <?php foreach (array('privacy-policy' => 'Privacy Policy', 'cookie-policy' => 'Cookie Policy', 'termini-di-utilizzo' => 'Termini di utilizzo', 'affiliazioni' => 'Affiliazioni', 'copyright' => 'Copyright e segnalazioni', 'tutela-dei-minori' => 'Tutela dei minori', 'community-policy' => 'Regole della community', 'accessibilita' => 'Accessibilità', 'preferenze-privacy' => 'Preferenze privacy') as $slug => $label) : $url = pz_footer_page_url($slug); if ($url) : ?><li><a href="<?php echo esc_url($url); ?>"><?php echo esc_html($label); ?></a></li><?php endif; endforeach; ?>
    </ul><?php
        $pz_c = function_exists('pzc_cfg') ? pzc_cfg() : array();
        if (!empty($pz_c['cmp_preferences_url'])) : ?>
        <a class="pz-footer-prefs" href="<?php echo esc_url($pz_c['cmp_preferences_url']); ?>">Gestisci preferenze cookie ↗</a>
        <?php endif; ?>
      </div>
  </div>
  <div class="pz-container pz-footer-bottom"><span>© <?php echo esc_html(wp_date('Y')); ?> <?php echo esc_html(get_bloginfo('name')); ?> · Tutti i diritti riservati.</span><span>Design Gen-Zone · Tema WordPress indipendente dall'hosting</span></div>
</footer>
<?php wp_footer(); ?>
</body>
</html>
