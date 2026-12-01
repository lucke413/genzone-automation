<?php
/**
 * Plugin Name: GENZONE Suite Altervista
 * Plugin URI: https://genzone.altervista.org/
 * Description: GENZONE magazine, rubriche, widget, media e allestimento iniziale.
 * Version: 18.10.16
 * Requires at least: 6.0
 * Requires PHP: 8.0
 * Text Domain: genzone-altervista-suite
 */
if (!defined('ABSPATH')) { exit; }

function gzav_host_allowed() {
    $host = wp_parse_url(home_url('/'), PHP_URL_HOST);
    return in_array($host, array('genzone-test.local','genzone.altervista.org'), true);
}

function gzav_admin_warning($message) {
    add_action('admin_notices', static function () use ($message) {
        if (!current_user_can('manage_options')) { return; }
        echo '<div class="notice notice-warning"><p><strong>GENZONE:</strong> '.
             esc_html($message).'</p></div>';
    });
}

function gzav_boot_modules() {
    if (!gzav_host_allowed()) {
        gzav_admin_warning('Suite non attivata: dominio non autorizzato. Controllare l’indirizzo WordPress.');
        return;
    }
    // A LocalWP full-site migration may also carry MU-plugins. Load only the
    // missing modules; do not redeclare a function and crash WordPress.
    $dir = plugin_dir_path(__FILE__).'modules/';
    $modules = array(
        'genzone-local-interactions.php' => 'genzone_poll_shortcode',
        'genzone-rubriche-v13.php' => 'gz13_style_scripts',
        'genzone-pop-experience-v14.php' => 'gzpop_assets',
        'genzone-media-editor-v15.php' => 'gzmedia_add_editor_box',
        'genzone-v16-amazon.php' => 'gz16_amazon_pick',
        'genzone-v17-magazine-style.php' => 'gz17_magazine_css',
        'genzone-v18-polish.php' => 'gz18_assets',
        'genzone-v18-legal-setup.php' => 'gz18_legal_page',
        'genzone-v18-8-legal-finalize.php' => 'gz188_legal_admin_page',
        'genzone-v18-3-amazon-engine.php' => 'gz183_affiliate_url',
    );
    foreach ($modules as $module => $fingerprint) {
        if (function_exists($fingerprint)) { continue; }
        $path = $dir.$module;
        if (!is_file($path)) {
            gzav_admin_warning('Pacchetto incompleto: manca '.$module);
            continue;
        }
        require_once $path;
    }
}
add_action('plugins_loaded','gzav_boot_modules',0);

// Verification only: no advertising requests, CMP scripts or ads.txt changes.
// Altervista must enable the AdSense association before ad serving is integrated.
function gzav_adsense_verification_meta() {
    if (wp_parse_url(home_url('/'), PHP_URL_HOST) !== 'genzone.altervista.org') {
        return;
    }
    echo '<meta name="google-adsense-account" content="ca-pub-7248850124367665">' . "\n";
}
add_action('wp_head','gzav_adsense_verification_meta',1);

require_once plugin_dir_path(__FILE__).'genzone-site-setup.php';
require_once plugin_dir_path(__FILE__).'genzone-consent-editorial.php';
require_once plugin_dir_path(__FILE__).'genzone-article-readings.php';
// Always load the compatibility fix, even when an older MU module supplies gz18_assets.
require_once plugin_dir_path(__FILE__).'genzone-retired-community.php';

function gzav_admin_page() {
    if (!current_user_can('manage_options')) { wp_die('Non autorizzato.'); }
    $host = wp_parse_url(home_url('/'),PHP_URL_HOST);
    $theme = wp_get_theme();
    $upload = wp_upload_dir();
    $checks = array(
        'Indirizzo corretto GENZONE' => gzav_host_allowed(),
        'HTTPS attivo' => is_ssl(),
        'Tema Popzine attivo' => ($theme->get_stylesheet()==='popzine' || $theme->get_template()==='popzine'),
        'Cartella immagini scrivibile' => (empty($upload['error']) && is_dir($upload['basedir']) && is_writable($upload['basedir'])),
        'Rubriche GENZONE caricate' => function_exists('gz13_style_scripts'),
        'POP LOVE caricato' => function_exists('gzpop_love_shortcode'),
        'Modulo foto e social caricato' => function_exists('gzmedia_add_editor_box'),
        'Stile magazine caricato' => function_exists('gz17_magazine_css'),
        'Permalink leggibili attivi' => (get_option('permalink_structure')!==''),
    );
    echo '<div class="wrap"><h1>GENZONE — Verifica migrazione Altervista</h1>';
    echo '<p>Questo controllo non scrive articoli, non copia immagini e non modifica il database.</p>';
    echo '<p><strong>Sito:</strong> '.esc_html(home_url('/')).' · <strong>Tema:</strong> '.esc_html($theme->get('Name')).'</p>';
    echo '<table class="widefat striped" style="max-width:900px"><thead><tr><th>Verifica</th><th>Esito</th></tr></thead><tbody>';
    foreach ($checks as $label=>$ok) {
        echo '<tr><td>'.esc_html($label).'</td><td><strong>'.($ok?'OK':'DA CONTROLLARE').'</strong></td></tr>';
    }
    echo '</tbody></table>';
    echo '<p><a class="button button-primary" href="'.esc_url(admin_url('tools.php?page=genzone-site-setup')).'">Configura tutte le pagine, i menu e i widget</a></p>';
    echo '<h2>Plugin integrativi: verifica e configurazione</h2>';
    echo '<p>I moduli GENZONE (quiz, sondaggi, rubriche, social, Amazon, layout) sono già inclusi. I servizi esterni richiedono invece configurazioni e verifiche specifiche.</p>';
    $active=(array)get_option('active_plugins',array());
    $recommended=array(
        'SEO — attivare solo uno' => array('plugins'=>array('wordpress-seo/wp-seo.php','seo-by-rank-math/rank-math.php'),'search'=>'Yoast SEO'),
        'Backup programmati' => array('plugins'=>array('updraftplus/updraftplus.php','wpvivid-backuprestore/wpvivid-backuprestore.php'),'search'=>'UpdraftPlus'),
        'Consenso cookie e privacy' => array('plugins'=>array('complianz-gdpr/complianz-gpdr.php','cookie-notice/cookie-notice.php'),'search'=>'Complianz'),
        'Sicurezza accessi' => array('plugins'=>array('wordfence/wordfence.php','two-factor/two-factor.php'),'search'=>'Two-Factor'),
        'SMTP/email (se contatti attivi)' => array('plugins'=>array('wp-mail-smtp/wp_mail_smtp.php'),'search'=>'WP Mail SMTP')
    );
    echo '<table class="widefat striped" style="max-width:900px"><thead><tr><th>Funzione</th><th>Stato</th><th>Gestione</th></tr></thead><tbody>';
    foreach ($recommended as $label=>$rec) {
        $found=(bool)array_intersect($active,$rec['plugins']);
        $link=admin_url('plugin-install.php?tab=search&s='.rawurlencode($rec['search']));
        echo '<tr><td>'.esc_html($label).'</td><td>'.
            ($found ? 'Plugin attivo; configurazione da verificare' : 'Non ancora attivato').
            '</td><td><a href="'.esc_url($link).'">Cerca nel catalogo WordPress</a></td></tr>';
    }
    echo '</tbody></table>';
    echo '<p>Non installare due plugin SEO o più plugin di caching contemporaneamente. Verificare compatibilità e risorse del piano Altervista prima di installare strumenti esterni.</p>';
    $published=(int)get_option('page_for_privacy_policy');
    echo '<p><strong>Pagina privacy configurata:</strong> '.($published>0 && get_post_status($published)==='publish'?'Sì':'No, completare prima di attivare i contatti').'</p>';
    global $wpdb;
    $legacy_like='%genzone-test.local%';
    $oldlinks=(int)$wpdb->get_var($wpdb->prepare(
        "SELECT COUNT(ID) FROM {$wpdb->posts} WHERE post_content LIKE %s", $legacy_like));
    echo '<p><strong>Contenuti con URL di LocalWP:</strong> '.(int)$oldlinks.
      ' — se maggiore di zero, serve una migrazione URL compatibile con i dati serializzati.</p>';
    echo '<p>Per recuperare layout, menu, opzioni, immagini e voti dal vecchio sito serve una migrazione dei contenuti: questa Suite contiene soltanto il codice dei moduli.</p>';
    echo '<p><strong>Importante:</strong> il controllo non certifica licenze fotografiche, il funzionamento degli iframe social né la pubblicazione automatica.</p></div>';
}
function gzav_admin_menu() {
    if (gzav_host_allowed()) {
        add_management_page('GENZONE — Migrazione','GENZONE — Migrazione',
            'manage_options','genzone-altervista-check','gzav_admin_page');
    }
}
add_action('admin_menu','gzav_admin_menu');


/* Social preview fallback. Existing SEO providers retain ownership. */
function gzav_social_preview_fallback() {
    if (!gzav_host_allowed() || !is_singular('post') || is_preview()) { return; }
    if (defined('WPSEO_VERSION') || defined('RANK_MATH_VERSION') ||
        defined('AIOSEO_VERSION') || defined('SEOPRESS_VERSION') ||
        defined('JETPACK__VERSION')) { return; }
    $id = get_queried_object_id();
    if (!$id || get_post_status($id) !== 'publish' || post_password_required($id)) { return; }
    $image = wp_get_attachment_image_src(get_post_thumbnail_id($id), 'full');
    if (!$image || wp_parse_url($image[0], PHP_URL_SCHEME) !== 'https') { return; }
    $description = wp_trim_words(wp_strip_all_tags(get_the_excerpt($id)), 28, '…');
    $tags = array(
        'og:type' => 'article',
        'og:title' => get_the_title($id),
        'og:description' => $description,
        'og:url' => get_permalink($id),
        'og:image' => $image[0],
        'og:image:width' => (string) $image[1],
        'og:image:height' => (string) $image[2],
    );
    foreach ($tags as $property => $value) {
        echo '<meta property="'.esc_attr($property).'" content="'.esc_attr($value).'">'."\n";
    }
}
// Opt-in only after live HTML audit confirms no other Open Graph provider.
if (defined('GENZONE_SOCIAL_PREVIEW_FALLBACK') && GENZONE_SOCIAL_PREVIEW_FALLBACK) {
    add_action('wp_head', 'gzav_social_preview_fallback', 5);
}
