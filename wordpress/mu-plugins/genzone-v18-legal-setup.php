<?php
/**
 * Plugin Name: GENZONE Legal Setup
 * GENZONE — Guided editorial/legal-page completion.
 * Must not automatically publish policies without verified owner/provider data.
 * The site owner explicitly completes/reviews the data in WordPress.
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url('/'),PHP_URL_HOST),array('genzone.altervista.org','genzone-test.local'),true)) { return; }

function gz18_legal_fields() {
    return array(
      'owner' => array('Titolare del sito e del trattamento','text'),
      'address' => array('Recapito postale o professionale (facoltativo per il blog personale; NON inserire il domicilio se non necessario)','text'),
      'email' => array('Email di contatto per privacy e rettifiche','email'),
      'legal_bases' => array('Finalità e basi giuridiche effettive (navigazione, contatti, analytics, advertising ecc.)','textarea'),
      'retention' => array('Tempi di conservazione o criteri di cancellazione (log, modulo contatti ecc.)','textarea'),
      'providers' => array('Fornitori, destinatari e trasferimenti di dati verificati','textarea'),
      'cookie_inventory' => array('Inventario reale dei cookie e tracker (nome, provider, finalità, durata, categoria)','textarea'),
      'cookie_consent' => array('Sistema consenso attivo e istruzioni per rifiutare/revocare/modificare','textarea')
    );
}
function gz18_legal_data() {
    $v=get_option('gz18_legal_config',array());
    return is_array($v) ? $v : array();
}
function gz18_legal_complete($v) {
    foreach (array_keys(gz18_legal_fields()) as $key) {
        // Art. 13 GDPR: identita e contatti effettivi, non obbligo generalizzato
        // di diffondere il domicilio privato. Un recapito postale e facoltativo.
        if ($key==='address') continue;
        if (!isset($v[$key]) || !is_string($v[$key]) || trim($v[$key])==='') return false;
    }
    return (bool)is_email($v['email']);
}
function gz18_legal_markup($slug,$v) {
    $owner=esc_html($v['owner']);
    $address=isset($v['address']) && is_string($v['address']) ? esc_html(trim($v['address'])) : '';
    $address_suffix=$address!=='' ? ', '.$address : '';
    $email=antispambot(esc_html($v['email']));
    $contact='<a href="mailto:'.esc_attr($v['email']).'">'.$email.'</a>';
    $providers=nl2br(esc_html($v['providers']));
    $basis=nl2br(esc_html($v['legal_bases']));
    $retention=nl2br(esc_html($v['retention']));
    $inventory=nl2br(esc_html($v['cookie_inventory']));
    $consent=nl2br(esc_html($v['cookie_consent']));
    $privacy=esc_url(home_url('/privacy-policy/'));
    $cookie=esc_url(home_url('/cookie-policy/'));
    if ($slug==='privacy-policy') {
        return '<h2>Informativa sul trattamento dei dati personali</h2>'.
          '<p>Questa informativa riguarda il sito <strong>GenZone</strong> ('.esc_html(home_url('/')).') e i trattamenti effettivamente svolti durante la navigazione e l’utilizzo dei servizi.</p>'.
          '<h2>Titolare del trattamento</h2><p><strong>'.$owner.'</strong>'.$address_suffix.'. Contatto privacy: '.$contact.'.</p>'.
          '<h2>Tipologie di dati e finalità</h2><p>Durante la navigazione possono essere trattati dati tecnici necessari al funzionamento del sito, fra cui richieste al server, indirizzo IP e informazioni sul dispositivo. Qualora siano abilitati moduli di contatto, i dati inseriti volontariamente (come nome, indirizzo email e contenuto del messaggio) possono essere utilizzati per rispondere alla richiesta. Eventuali misurazioni, inserzioni e contenuti incorporati da piattaforme esterne sono descritti nelle sezioni pertinenti e nell’<a href="'.$cookie.'">informativa cookie</a>.</p>'.
          '<h2>Finalità e basi giuridiche verificate</h2><p>'.$basis.'</p>'.
          '<h2>Fornitori, destinatari e trasferimenti</h2><p>'.$providers.'</p>'.
          '<h2>Conservazione</h2><p>'.$retention.'</p>'.
          '<h2>Diritti degli interessati</h2><p>Nei casi previsti dal Regolamento (UE) 2016/679 si possono esercitare i diritti di accesso, rettifica, cancellazione, limitazione, opposizione e portabilità; ove il trattamento si basi sul consenso, lo si può revocare senza pregiudicare la liceità del trattamento precedente. Per richieste scrivere a '.$contact.'. Resta possibile proporre reclamo al Garante per la protezione dei dati personali.</p>'.
          '<h2>Cookie e preferenze</h2><p>Tipologie, fornitori e gestione delle preferenze: <a href="'.$cookie.'">Cookie Policy</a>.</p>'.
          '<p><small>Ultimo aggiornamento: '.esc_html(wp_date('d/m/Y')).'.</small></p>';
    }
    if ($slug==='cookie-policy') {
        return '<h2>Informativa cookie e strumenti di tracciamento</h2>'.
          '<p>Questo sito utilizza le funzionalità effettivamente configurate su WordPress/AlterVista e può incorporare contenuti di servizi esterni. Non tutte le categorie di cookie sono necessariamente presenti: fa fede l’inventario verificato qui sotto.</p>'.
          '<h2>Titolare e contatti</h2><p>'.$owner.$address_suffix.'. Email: '.$contact.'.</p>'.
          '<h2>Inventario verificato di cookie e tracker</h2><p>'.$inventory.'</p>'.
          '<h2>Consenso e modifica delle preferenze</h2><p>'.$consent.'</p>'.
          '<h2>Cookie tecnici, misurazione e profilazione</h2><p>I cookie strettamente necessari al funzionamento sono distinti da quelli non essenziali. Dove richiesto dalla legge, le tecnologie non essenziali devono essere bloccate fino alla scelta dell’utente. La presenza di un banner non basta, da sola, a dimostrare il corretto blocco preventivo; le impostazioni di consenso devono essere verificate nel browser.</p>'.
          '<h2>Servizi di terze parti</h2><p>'.$providers.'</p>'.
          '<h2>Informazioni e diritti</h2><p>Per dettagli sui trattamenti e i diritti degli interessati consulta la <a href="'.$privacy.'">Privacy Policy</a> oppure scrivi a '.$contact.'.</p>'.
          '<p><small>Ultimo aggiornamento: '.esc_html(wp_date('d/m/Y')).'.</small></p>';
    }
    if ($slug==='note-legali') {
        return '<h2>Note legali e informazioni editoriali</h2>'.
          '<p>Il blog personale indipendente <strong>GenZone</strong> è disponibile all’indirizzo '.esc_html(home_url('/')).'. Il sito non è una testata giornalistica registrata.</p>'.
          '<h2>Gestore del sito</h2><p>'.$owner.'. '.($address!=='' ? 'Recapito postale: '.$address.'. ' : '').'Email: '.$contact.'.</p>'.
          '<h2>Contenuti editoriali</h2><p>GenZone pubblica testi e materiali editoriali originali, basati su fonti identificabili e su verifiche redazionali. Titoli, fotografie, video e materiali di terze parti restano soggetti ai relativi diritti e alle condizioni delle rispettive licenze. Non è consentito presumere che l’incorporamento di un post social autorizzi a scaricarlo o ripubblicarlo altrove.</p>'.
          '<h2>Segnalazioni, rettifiche e diritti</h2><p>Per segnalare un errore, chiedere una rettifica o comunicare una contestazione sui diritti dei contenuti scrivere a '.$contact.'. La segnalazione dovrà identificare il contenuto e il motivo della richiesta.</p>'.
          '<h2>Pubblicità e contenuti sponsorizzati</h2><p>Qualora vengano attivati spazi pubblicitari o link di affiliazione, i relativi contenuti saranno riconoscibili e gestiti secondo le condizioni dei rispettivi circuiti.</p>'.
          '<p>Per il trattamento dei dati consulta la <a href="'.$privacy.'">Privacy Policy</a> e la <a href="'.$cookie.'">Cookie Policy</a>.</p>'.
          '<p><small>Ultimo aggiornamento: '.esc_html(wp_date('d/m/Y')).'.</small></p>';
    }
    return '';
}
function gz18_legal_page() {
    if (!current_user_can('manage_options')) wp_die('Non autorizzato.');
    $stored=gz18_legal_data();
    echo '<div class="wrap"><h1>GENZONE — Completa le tre pagine legali</h1>'.
      '<p>GenZone è un blog personale indipendente, non una testata giornalistica registrata. Inserisci identità e contatti reali senza pubblicare inutilmente il domicilio privato. Prima di pubblicare, verifica l’inventario dei tracker e il sistema di consenso effettivamente attivo.</p>';
    $notice=get_transient('gz18_legal_result_'.get_current_user_id());
    if ($notice) {echo '<div class="notice notice-info"><p>'.esc_html($notice).'</p></div>';delete_transient('gz18_legal_result_'.get_current_user_id());}
    echo '<form method="post" action="'.esc_url(admin_url('admin-post.php')).'"><input type="hidden" name="action" value="gz18_legal_save">';
    wp_nonce_field('gz18_legal_save','gz18_legal_nonce');
    echo '<table class="form-table" role="presentation">';
    foreach (gz18_legal_fields() as $key=>$spec) {
        $val=isset($stored[$key]) && is_string($stored[$key]) ? $stored[$key] : '';
        echo '<tr><th><label for="gz18-legal-'.esc_attr($key).'">'.esc_html($spec[0]).'</label></th><td>';
        if ($spec[1]==='textarea') {
            echo '<textarea id="gz18-legal-'.esc_attr($key).'" name="gz18_legal['.esc_attr($key).']" rows="4" class="large-text" required>'.esc_textarea($val).'</textarea>';
        } else {
            echo '<input id="gz18-legal-'.esc_attr($key).'" type="'.esc_attr($spec[1]).'" name="gz18_legal['.esc_attr($key).']" value="'.esc_attr($val).'" class="regular-text"'.($key==='address'?'':' required').'>';
        }
        echo '</td></tr>';
    }
    echo '</table><p><label><input type="checkbox" name="gz18_publish_legal" value="1"> <strong>Pubblica le tre pagine</strong> (se non selezionato, salva soltanto le bozze)</label></p>';
    echo '<p><label><input type="checkbox" name="gz18_confirm_legal" value="1"> Ho verificato i dati, le basi giuridiche, l’inventario cookie, il consenso e l’assenza di campi provvisori e autorizzo la pubblicazione.</label></p>';
    submit_button('Salva e aggiorna le pagine');echo '</form>';
    echo '<p><strong>Nota:</strong> il sistema non attiva né certifica il CMP o gli annunci. Per la conformità, valutare una revisione professionale e testare il blocco dei cookie non essenziali.</p>';
    foreach (array('privacy-policy','cookie-policy','note-legali') as $slug) {
        $p=get_page_by_path($slug,OBJECT,'page');
        echo '<p>'.esc_html($slug).': <strong>'.esc_html($p ? $p->post_status : 'mancante').'</strong>';
        if ($p)echo ' · <a href="'.esc_url(get_edit_post_link($p->ID)).'">Modifica pagina</a>';
        echo '</p>';
    }
    echo '<p><a href="'.esc_url(admin_url('options-general.php?page=gz188-legal-finalize')).'">GENZONE V18.8 — Ripara e pubblica le due informative esistenti</a></p>';
    echo '</div>';
}
function gz18_legal_save() {
    if (!current_user_can('manage_options')) wp_die('Non autorizzato.');
    check_admin_referer('gz18_legal_save','gz18_legal_nonce');
    $input=isset($_POST['gz18_legal']) && is_array($_POST['gz18_legal']) ? wp_unslash($_POST['gz18_legal']) : array();
    $data=array();
    foreach (gz18_legal_fields() as $key=>$spec) {
        $raw=isset($input[$key]) && is_string($input[$key]) ? $input[$key] : '';
        $data[$key]=($spec[1]==='email') ? sanitize_email($raw) :
          (($spec[1]==='textarea') ? sanitize_textarea_field($raw) : sanitize_text_field($raw));
    }
    update_option('gz18_legal_config',$data,false);
    $publish= !empty($_POST['gz18_publish_legal']) && !empty($_POST['gz18_confirm_legal']) && gz18_legal_complete($data);
    $updated=0;$skipped=array();
    foreach (array('privacy-policy','cookie-policy','note-legali') as $slug) {
        $page=get_page_by_path($slug,OBJECT,'page');
        if (!$page) {
            $id=wp_insert_post(array('post_type'=>'page','post_title'=>ucwords(str_replace('-',' ',$slug)),
              'post_name'=>$slug,'post_status'=>'draft','post_content'=>'', 'comment_status'=>'closed'),true);
            if (is_wp_error($id)) {$skipped[]=$slug;continue;}
            update_post_meta($id,'_gzav_managed_page','yes');
            $page=get_post($id);
        }
        // Never overwrite an owner-reviewed published page from the legacy wizard.
        // V18.8 provides a separate, explicitly authorized draft-publication action.
        if ($page->post_status==='publish') {
            $skipped[]=$slug.' (già pubblicata; non sovrascritta)';
            continue;
        }
        $managed=(get_post_meta($page->ID,'_gzav_managed_page',true)==='yes');
        $old=$page->post_content;
        $placeholder=(strpos($old,'DA COMPLETARE')!==false ||
          strpos($old,'DA PERSONALIZZARE')!==false ||
          strpos($old,'DA COMPILARE')!==false ||
          get_post_meta($page->ID,'_gz18_legal_generated',true)==='yes' ||
          trim(wp_strip_all_tags($old))==='');
        if (!$managed || !$placeholder || $page->post_status==='publish' && get_post_meta($page->ID,'_gz18_legal_generated',true)!=='yes') {
            $skipped[]=$slug.' (pagina personalizzata; non sovrascritta)';
            continue;
        }
        if (!gz18_legal_complete($data)) {
            $skipped[]=$slug.' (dati mancanti; bozza conservata)';
            continue;
        }
        $result=wp_update_post(array('ID'=>$page->ID,
          'post_content'=>gz18_legal_markup($slug,$data),
          'post_status'=>$publish?'publish':'draft'),true);
        if (is_wp_error($result)) {$skipped[]=$slug.' (errore salvataggio)';continue;}
        update_post_meta($page->ID,'_gz18_legal_generated','yes');
        $updated++;
        if ($slug==='privacy-policy' && $publish) {
            update_option('wp_page_for_privacy_policy',(int)$page->ID);
        }
    }
    $message='Pagine aggiornate: '.$updated.'; stato: '.($publish?'pubblicate su autorizzazione':'bozza').'.';
    if (!gz18_legal_complete($data)) $message.=' Prima di pubblicare, compilare i campi obbligatori e inserire una email valida. Il recapito postale è facoltativo.';
    if ($skipped) $message.=' Verifiche: '.implode('; ',$skipped);
    set_transient('gz18_legal_result_'.get_current_user_id(),$message,5*MINUTE_IN_SECONDS);
    wp_safe_redirect(admin_url('options-general.php?page=gz18-legal'));exit;
}
add_action('admin_post_gz18_legal_save','gz18_legal_save');
add_action('admin_menu',static function(){
    add_options_page('GENZONE — Pagine legali','GENZONE — Pagine legali','manage_options',
      'gz18-legal','gz18_legal_page');
});
