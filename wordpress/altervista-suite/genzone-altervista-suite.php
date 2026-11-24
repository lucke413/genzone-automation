<?php
/**
 * Plugin Name: GENZONE — Suite magazine per Altervista
 * Description: Moduli editoriale POP, quiz, sondaggi, audio/video, media audit e stile GENZONE; controlli di migrazione.
 * Version: 17.1.0
 * Requires PHP: 8.0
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
    // MU-plugins are loaded before regular plugins. Never redeclare their functions.
    if (function_exists('gz13_style_scripts') || function_exists('gzpop_assets') ||
        function_exists('gzmedia_add_editor_box') || function_exists('gz17_magazine_css')) {
        gzav_admin_warning('Trovati moduli GENZONE installati come MU-plugin: evitare di installare anche la Suite. Disattivare questo plugin oppure rimuovere prima i doppioni.');
        return;
    }
    $dir = plugin_dir_path(__FILE__).'modules/';
    $modules = array(
        'genzone-local-interactions.php',
        'genzone-rubriche-v13.php',
        'genzone-pop-experience-v14.php',
        'genzone-media-editor-v15.php',
        'genzone-v16-amazon.php',
        'genzone-v17-magazine-style.php',
    );
    foreach ($modules as $module) {
        $path = $dir.$module;
        if (!is_file($path)) {
            gzav_admin_warning('Pacchetto incompleto: manca '.$module);
            return;
        }
    }
    foreach ($modules as $module) {
        require_once $dir.$module;
    }
}
add_action('plugins_loaded','gzav_boot_modules',0);
require_once plugin_dir_path(__FILE__).'genzone-site-setup.php';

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
