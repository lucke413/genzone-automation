<?php
/**
 * Plugin Name: GENZONE Legal Finalize
 * GENZONE V18.8 — one-click, deliberately narrow repair and publication of
 * the existing two legal drafts. Never publishes automatically on plugin load.
 * The already published owner-edited Note legali is never touched.
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url('/'),PHP_URL_HOST),array('genzone.altervista.org','genzone-test.local'),true)) { return; }

function gz188_legal_identity($v) {
    if (!is_array($v) || !isset($v['owner'],$v['email']) ||
        !is_string($v['owner']) || !is_string($v['email']) ||
        trim($v['owner'])==='' || !is_email($v['email'])) return false;
    return true;
}

function gz188_legal_content($slug,$v) {
    if (!in_array($slug,array('privacy-policy','cookie-policy'),true) || !gz188_legal_identity($v)) return '';
    $owner=esc_html(trim($v['owner']));
    $email=sanitize_email($v['email']);
    $contact='<a href="mailto:'.esc_attr($email).'">'.antispambot(esc_html($email)).'</a>';
    $site=esc_url(home_url('/'));
    $privacy=esc_url(home_url('/privacy-policy/'));
    $cookie=esc_url(home_url('/cookie-policy/'));
    $today=esc_html(wp_date('d/m/Y'));
    if ($slug==='privacy-policy') {
        return <<<HTML
<h2>Informativa sul trattamento dei dati personali</h2>
<p><small>Ultimo aggiornamento: {$today}</small></p>
<p>La presente informativa riguarda <strong>GENZONE</strong> (<a href="{$site}">{$site}</a>), blog personale indipendente dedicato alla cultura pop e all'intrattenimento. GENZONE non è una testata giornalistica registrata.</p>
<h2>1. Titolare del trattamento</h2>
<p><strong>{$owner}</strong>, persona fisica che gestisce il blog a titolo personale. Email per richieste relative ai dati personali: {$contact}.</p>
<h2>2. Categorie di dati trattati</h2>
<p><strong>Dati di navigazione.</strong> L'infrastruttura WordPress/AlterVista può trattare indirizzi IP, informazioni tecniche sul browser e sul dispositivo, data e ora delle richieste e dati necessari alla sicurezza e al funzionamento.</p>
<p><strong>Dati forniti volontariamente.</strong> L'invio di email o l'utilizzo di eventuali moduli di contatto comporta il trattamento delle informazioni trasmesse per rispondere alle richieste.</p>
<p><strong>Funzionalità interattive.</strong> Quiz e sondaggi possono comportare il trattamento di dati tecnici per la gestione delle risposte e la prevenzione degli abusi, in base alla configurazione effettiva.</p>
<p><strong>Contenuti esterni e collegamenti commerciali.</strong> Gli articoli possono includere incorporamenti Instagram/TikTok e link affiliati Amazon. L'eventuale caricamento di contenuti esterni può trasmettere informazioni tecniche ai fornitori; l'apertura di un link Amazon conduce ai servizi Amazon.</p>
<h2>3. Finalità e basi giuridiche</h2>
<p><strong>Navigazione, manutenzione e sicurezza:</strong> funzionamento del sito, prevenzione degli abusi e tutela dei sistemi; legittimo interesse (art. 6, par. 1, lett. f, GDPR), nei limiti di necessità e proporzionalità.</p>
<p><strong>Comunicazioni:</strong> gestione di richieste, segnalazioni e rettifiche ricevute spontaneamente; legittimo interesse alla risposta, o misure precontrattuali se richieste dall'interessato (art. 6, par. 1, lett. f o b, GDPR secondo il caso).</p>
<p><strong>Interazioni e sondaggi:</strong> corretta gestione delle funzionalità; la base giuridica va verificata rispetto ai dati effettivamente raccolti.</p>
<p><strong>Cookie non necessari, eventuali analisi non esenti e pubblicità profilata:</strong> consenso preventivo, laddove richiesto (art. 6, par. 1, lett. a, GDPR e normativa cookie applicabile). L'inserimento di un messaggio di consenso non prova, da solo, l'effettivo blocco degli strumenti.</p>
<p><strong>Obblighi normativi:</strong> adempimenti previsti dalla legge (art. 6, par. 1, lett. c, GDPR).</p>
<h2>4. Hosting e fornitori esterni</h2>
<p><strong>AlterVista / WordPress:</strong> gestione tecnica e hosting. <a href="https://it.altervista.org/privacy.php">Informativa AlterVista</a>.</p>
<p><strong>Amazon:</strong> link commerciali del programma di affiliazione. I trattamenti effettuati dopo l'accesso al sito Amazon sono descritti nell'<a href="https://www.amazon.it/privacy">informativa Amazon</a>. La presenza di un link non equivale automaticamente all'installazione di cookie Amazon su GENZONE.</p>
<p><strong>Meta / Instagram:</strong> contenuti incorporati quando presenti negli articoli; <a href="https://privacycenter.instagram.com/policy/">informativa Meta</a>.</p>
<p><strong>TikTok:</strong> video incorporati quando presenti; <a href="https://www.tiktok.com/legal/page/eea/privacy-policy/it">informativa TikTok</a>.</p>
<p><strong>Google:</strong> Search Console per il monitoraggio della presenza del sito nella ricerca. Il messaggio GDPR di Google AdSense è stato configurato ma deve ancora essere pubblicato e verificato; il collegamento AdSense con AlterVista per l'erogazione degli annunci non risulta ancora abilitato. <a href="https://policies.google.com/privacy?hl=it">Informativa Google</a>.</p>
<h2>5. Destinatari e trasferimenti internazionali</h2>
<p>Alcuni servizi esterni possono effettuare trattamenti anche al di fuori dello Spazio Economico Europeo. Le destinazioni e le eventuali garanzie si verificano nelle informative e nei documenti dei singoli fornitori, nel rispetto degli artt. 44 e seguenti del GDPR. Non si presume che tutti i servizi siano sempre attivi.</p>
<h2>6. Conservazione</h2>
<p>I dati tecnici sono conservati secondo i criteri e le configurazioni effettivamente applicate dal fornitore di hosting. Per le comunicazioni, il criterio previsto dal gestore è la cancellazione entro 12 mesi dalla chiusura della richiesta, salvo obblighi legali o necessità documentate di tutela dei diritti. Tale criterio deve essere applicato operativamente. I periodi dei singoli cookie e quelli di terze parti devono essere verificati nelle relative informative e nell'<a href="{$cookie}">informativa cookie</a>.</p>
<h2>7. Diritti degli interessati</h2>
<p>Nei casi previsti dagli artt. 15–22 del GDPR è possibile esercitare i diritti di accesso, rettifica, cancellazione, limitazione, opposizione e portabilità. Quando un trattamento è basato sul consenso, questo può essere revocato senza pregiudicare la liceità del trattamento precedente. Per richieste scrivere a {$contact}. È possibile proporre reclamo al <a href="https://www.garanteprivacy.it/">Garante per la protezione dei dati personali</a>.</p>
<h2>8. Cookie, preferenze e aggiornamenti</h2>
<p>Tipologie di strumenti, terze parti e modalità di consenso sono illustrate nell'<a href="{$cookie}">informativa cookie</a>. L'informativa viene aggiornata in caso di variazioni dei servizi o delle modalità di trattamento.</p>
HTML;
    }
    return <<<HTML
<h2>Informativa cookie e strumenti di tracciamento</h2>
<p><small>Ultimo aggiornamento: {$today}</small></p>
<p>Questa informativa riguarda il sito <a href="{$site}">GENZONE</a>, blog personale indipendente. Titolare: <strong>{$owner}</strong>. Contatto: {$contact}.</p>
<h2>1. Che cosa sono i cookie</h2>
<p>I cookie sono informazioni che un sito o un servizio esterno può conservare nel browser. Tecnologie analoghe possono elaborare identificatori e informazioni di navigazione senza utilizzare un cookie tradizionale.</p>
<h2>2. Categorie e consenso</h2>
<p><strong>Cookie strettamente tecnici:</strong> necessari al funzionamento, alla sicurezza e all'autenticazione; quando ricorrono le condizioni di legge, non richiedono consenso preventivo.</p>
<p><strong>Cookie analitici:</strong> richiedono una valutazione delle caratteristiche e delle condizioni di esenzione eventualmente applicabili.</p>
<p><strong>Cookie di profilazione, pubblicitari e tracciamenti non necessari:</strong> richiedono il consenso preventivo quando previsto. Il consenso deve poter essere rifiutato e revocato con modalità adeguate.</p>
<h2>3. Servizi conosciuti e ambito dei possibili tracciamenti</h2>
<p><strong>WordPress e AlterVista:</strong> infrastruttura di hosting e gestione tecnica. Possono essere utilizzati cookie tecnici, inclusi quelli relativi all'accesso amministrativo e alla sicurezza. I nomi e i periodi di scadenza effettivi devono essere controllati nella configurazione del sito e del browser. <a href="https://it.altervista.org/privacy.php">Informativa AlterVista</a>.</p>
<p><strong>Amazon Affiliazione:</strong> il sito presenta collegamenti commerciali. Seguendo un collegamento, l'utente raggiunge Amazon, che può utilizzare proprie tecnologie secondo l'<a href="https://www.amazon.it/privacy">informativa Amazon</a>. Un semplice link affiliato non dimostra che su GENZONE siano installati cookie Amazon.</p>
<p><strong>Instagram (Meta) e TikTok:</strong> eventuali contenuti multimediali incorporati possono effettuare richieste verso le rispettive piattaforme e usare tecnologie di tracciamento. Il loro caricamento, e il blocco preventivo delle tecnologie non necessarie, richiedono verifica specifica. Informative: <a href="https://privacycenter.instagram.com/policy/">Meta</a> e <a href="https://www.tiktok.com/legal/page/eea/privacy-policy/it">TikTok</a>.</p>
<p><strong>Google:</strong> la piattaforma di messaggi GDPR è in fase di configurazione. AdSense non è ancora collegato ad AlterVista per l'erogazione degli annunci. Non si dichiara già operativo il relativo consenso pubblicitario. <a href="https://policies.google.com/privacy?hl=it">Informativa Google</a>.</p>
<h2>4. Inventario e durate dei cookie</h2>
<p><strong>Ricognizione tecnica ancora da completare:</strong> per i servizi sopra elencati devono essere confermati, attraverso una verifica del browser e delle risorse caricate sul sito, i nomi dei cookie, i relativi domini e fornitori, la categoria, la finalità e la scadenza. Le categorie indicate sopra descrivono servizi noti, non costituiscono un elenco certificato dei singoli cookie effettivamente presenti.</p>
<p>Le durate dipendono dal singolo identificatore e dalla configurazione del servizio. Non vengono attribuiti nomi o tempi di conservazione non verificati.</p>
<h2>5. Scelta, rifiuto e revoca del consenso</h2>
<p>GENZONE sta predisponendo la piattaforma di gestione del consenso Google attraverso AdSense — Privacy e messaggi. Il messaggio configurato prevede le scelte «Acconsenti», «Nega il consenso» e «Gestisci le opzioni», ma la sua effettiva pubblicazione e disponibilità su GENZONE devono ancora essere verificate.</p>
<p>Una volta operativo, il sistema dovrà consentire la modifica o revoca delle preferenze mediante un collegamento accessibile sul sito. Prima di tale verifica non si dichiara che questa funzione sia già disponibile ai visitatori.</p>
<p>Gli utenti possono inoltre gestire o cancellare i cookie dalle impostazioni del browser. La gestione del browser non sostituisce, quando obbligatorio, il meccanismo di consenso del sito.</p>
<h2>6. Contenuti incorporati e blocco preventivo</h2>
<p>Il sistema CMP di Google è orientato ai trattamenti e alle preferenze gestiti nell'ambito dei servizi Google. Non garantisce automaticamente il blocco dei tracciamenti di terze parti presenti negli incorporamenti social. I servizi non necessari devono essere gestiti in modo da rispettare l'eventuale obbligo di consenso preventivo.</p>
<h2>7. Diritti e ulteriori informazioni</h2>
<p>Per maggiori informazioni sui trattamenti e sui diritti degli utenti consulta la <a href="{$privacy}">Privacy Policy</a>. Per richieste specifiche contatta {$contact}.</p>
<p>Questa informativa sarà aggiornata dopo il completamento della ricognizione tecnica e in seguito alle variazioni dei servizi effettivamente utilizzati.</p>
HTML;
}

function gz188_legal_status($v) {
    if (!gz188_legal_identity($v)) return 'Mancano titolare identificabile o email di contatto valida nel modulo V18.7.';
    foreach (array('privacy-policy','cookie-policy') as $slug) {
        $p=get_page_by_path($slug,OBJECT,'page');
        if (!$p) return 'Manca la pagina esistente: '.$slug.'. Nessuna pagina sarà creata automaticamente.';
        if (!in_array($p->post_status,array('draft','publish'),true))
            return 'Stato inatteso per '.$slug.'; operazione interrotta.';
        if ($p->post_status==='draft' &&
            (get_post_meta($p->ID,'_gzav_managed_page',true)!=='yes' ||
             get_post_meta($p->ID,'_gz18_legal_generated',true)!=='yes'))
            return 'La pagina '.$slug.' è stata personalizzata o non è gestita dalla Suite: niente sovrascrittura.';
        if ($p->post_status==='publish' && get_post_meta($p->ID,'_gz188_legal_finalized',true)!=='yes')
            return 'La pagina '.$slug.' è già pubblicata e non è una versione V18.8: niente sovrascrittura.';
    }
    return '';
}

function gz188_legal_admin_page() {
    if (!current_user_can('manage_options')) wp_die('Non autorizzato.');
    $v=gz18_legal_data();
    $block=gz188_legal_status($v);
    echo '<div class="wrap"><h1>GENZONE V18.8 — Ripara e pubblica Privacy / Cookie</h1>';
    echo '<p>Questa funzione aggiorna soltanto le due pagine già esistenti, mantenendo URL e identità configurata nel modulo V18.7. Non modifica la pagina Note legali già pubblicata, gli articoli, il tema o AdSense.</p>';
    $notice=get_transient('gz188_legal_result_'.get_current_user_id());
    if ($notice) {echo '<div class="notice notice-info"><p>'.esc_html($notice).'</p></div>';delete_transient('gz188_legal_result_'.get_current_user_id());}
    foreach (array('privacy-policy','cookie-policy','note-legali') as $slug) {
        $p=get_page_by_path($slug,OBJECT,'page');
        echo '<p><strong>'.esc_html($slug).':</strong> '.esc_html($p ? $p->post_status : 'mancante').'</p>';
    }
    echo '<p><strong>Limite importante:</strong> l’inventario di cookie reali e il blocco preventivo dei tracker devono ancora essere verificati. La pagina Cookie riporta con trasparenza tale stato: pubblicarla non certifica la conformità GDPR né attiva automaticamente la CMP Google.</p>';
    if ($block!=='') echo '<div class="notice notice-warning"><p>'.esc_html($block).'</p></div>';
    if ($block==='') {
      echo '<form action="'.esc_url(admin_url('admin-post.php')).'" method="post"><input type="hidden" name="action" value="gz188_legal_publish">';
      wp_nonce_field('gz188_legal_publish','gz188_legal_nonce');
      echo '<p><label><input type="checkbox" name="gz188_legal_approval" value="1" required> Ho letto l’avviso: pubblico le informative con l’inventario cookie ancora in verifica e mi impegno a verificare il comportamento effettivo del sito e della CMP.</label></p>';
      submit_button('Applica testi corretti e pubblica Privacy e Cookie');
      echo '</form>';
    }
    echo '</div>';
}

function gz188_legal_publish() {
    if (!current_user_can('manage_options')) wp_die('Non autorizzato.');
    check_admin_referer('gz188_legal_publish','gz188_legal_nonce');
    if (empty($_POST['gz188_legal_approval'])) wp_die('Conferma obbligatoria.');
    $v=gz18_legal_data();
    $block=gz188_legal_status($v);
    if ($block!=='') wp_die(esc_html($block));
    $updated=array();$errors=array();
    foreach (array('privacy-policy','cookie-policy') as $slug) {
        $p=get_page_by_path($slug,OBJECT,'page');
        if ($p->post_status==='publish') { $updated[]=$slug.' (già pubblicata da V18.8)';continue; }
        $html=gz188_legal_content($slug,$v);
        if ($html==='' || strlen($html)<1500) { $errors[]=$slug.' (testo non valido)';continue; }
        $result=wp_update_post(array(
           'ID'=>(int)$p->ID,'post_content'=>$html,'post_status'=>'publish',
           'comment_status'=>'closed'
        ),true);
        if (is_wp_error($result)) {$errors[]=$slug.' (errore WordPress)';continue;}
        update_post_meta($p->ID,'_gz188_legal_finalized','yes');
        $updated[]=$slug.' (pubblicata)';
        if ($slug==='privacy-policy') update_option('wp_page_for_privacy_policy',(int)$p->ID);
    }
    // Always preserve owner-edited published Note legali; never call wp_update_post on that slug.
    $result='Aggiornamenti: '.implode('; ',$updated).'. '.($errors?'Errori: '.implode('; ',$errors):'');
    set_transient('gz188_legal_result_'.get_current_user_id(),$result,10*MINUTE_IN_SECONDS);
    wp_safe_redirect(admin_url('options-general.php?page=gz188-legal-finalize'));exit;
}
add_action('admin_post_gz188_legal_publish','gz188_legal_publish');
add_action('admin_menu',static function(){
    add_options_page('GENZONE — Pubblica Privacy/Cookie','GENZONE — Pubblica Privacy/Cookie','manage_options',
        'gz188-legal-finalize','gz188_legal_admin_page');
});
