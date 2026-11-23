<?php
/**
 * Plugin Name: GENZONE - Rubriche interattive v13 (LocalWP)
 * Description: Quiz del giorno, oroscopo settimanale, posta anonima, poster originali e compleanni verificati.
 * Version: 13.0.0
 *
 * No duplicate taxonomy terms, no third-party content copied, no background
 * publication, no changes to existing articles or poll counts.
 */
if (!defined('ABSPATH')) { exit; }
if (wp_parse_url(home_url('/'), PHP_URL_HOST) !== 'genzone-test.local') { return; }

define('GZ13_ASSETS', plugin_dir_url(__FILE__) . 'genzone-v13-assets/');

function gz13_style_scripts() {
    if (is_admin()) { return; }
    wp_enqueue_style('genzone-rubriche-v13', GZ13_ASSETS . 'rubriche.css', array(), '13.0.0');
    wp_enqueue_script('genzone-rubriche-v13', GZ13_ASSETS . 'rubriche.js', array(), '13.0.0', true);
}
add_action('wp_enqueue_scripts', 'gz13_style_scripts', 60);

function gz13_route($name) {
    $map = array(
        'quiz' => array('quiz','quiz-curiosita'),
        'oroscopo' => array('oroscopo'),
        'posta' => array('posta-del-cuore','genzone-amore-vita-posta-del-cuore'),
        'poster' => array('poster-wallpaper'),
        'compleanni' => array('compleanni'),
    );
    if (!isset($map[$name])) { return ''; }
    foreach ($map[$name] as $slug) {
        $cat = get_category_by_slug($slug);
        if ($cat && !is_wp_error($cat)) { return get_category_link($cat); }
    }
    return '';
}

function gz13_navigation() {
    $labels = array('quiz'=>'Quiz del giorno','oroscopo'=>'Oroscopo',
                    'posta'=>'Posta del cuore','poster'=>'Poster & Wallpaper',
                    'compleanni'=>'Compleanni');
    $nav = '<nav class="gz13-link-nav" aria-label="Rubriche GENZONE">';
    foreach ($labels as $key=>$label) {
        $link = gz13_route($key);
        if ($link) {
            $nav .= '<a href="' . esc_url($link) . '">' . esc_html($label) . '</a>';
        }
    }
    return $nav . '</nav>';
}

function gz13_panel($kicker, $title, $body, $class='') {
    return '<div class="gz13-feature ' . esc_attr($class) . '">' .
           '<div class="gz13-feature-head"><span class="gz13-kicker">' .
           esc_html($kicker) . '</span><h2>' . esc_html($title) . '</h2></div>' .
           $body . gz13_navigation() . '</div>';
}

/** Daily rotation: three original entertainment quizzes, 3 questions each. */
function gz13_quiz_bank() {
    return array(
        array(
            'title'=>'Quale vibe porti nel gruppo?',
            'caption'=>'Scopri il tuo lato pop con tre risposte: è solo un gioco!',
            'questions'=>array(
                array('Arrivi a una festa e…','Metto subito musica','Cerco qualcuno da ascoltare','Faccio foto e scopro ogni angolo'),
                array('Il sabato ideale?','Concerto sotto il palco','Film e chiacchiere','Un giro pieno di sorprese'),
                array('Quando arriva una novità…','La provo per primo','Ci penso e ne parlo','Cerco come personalizzarla'),
            ),
            'results'=>array(
                'Energia Live'=>'Porti movimento e iniziativa. La tua playlist potrebbe essere la colonna sonora del gruppo.',
                'Cuore Pop'=>'Sei quello che ascolta e tiene unito il gruppo. Le conversazioni contano più del rumore.',
                'Creatività Neon'=>'Ti piace sorprendere e cambiare prospettiva. Ogni dettaglio può diventare un’idea.',
            ),
        ),
        array(
            'title'=>'Che tipo di amico sei nelle chat?',
            'caption'=>'Tre situazioni leggere, nessuna etichetta psicologica.',
            'questions'=>array(
                array('Un amico propone un’uscita…','Preparo il gruppo','Chiedo come stanno tutti','Trovo un posto nuovo'),
                array('Un meme divertente…','Lo inoltro al volo','Lo mando alla persona giusta','Ne creo una versione mia'),
                array('La chat è silenziosa…','Lancio un’idea','Controllo se qualcuno ha bisogno','Arrivo con una novità'),
            ),
            'results'=>array(
                'Motore del gruppo'=>'Dai la spinta per organizzarsi: il bello è coinvolgere tutti.',
                'Amico presente'=>'Dai spazio alle persone e ricordi i piccoli dettagli.',
                'Inventore di momenti'=>'Trovi sempre un modo creativo per rendere speciale una giornata.',
            ),
        ),
        array(
            'title'=>'Quale weekend GENZONE fa per te?',
            'caption'=>'Scegli d’istinto e scopri il programma perfetto da immaginare.',
            'questions'=>array(
                array('Scegli un orario…','Tarda sera','Pomeriggio tranquillo','Mattina avventurosa'),
                array('Un posto da scoprire…','Un live pieno di energia','Un piccolo cinema','Un mercato creativo'),
                array('Un ricordo da conservare…','Il ritornello cantato insieme','Una conversazione infinita','Una foto originale'),
            ),
            'results'=>array(
                'Notte da palco'=>'Ti attirano concerti, amici e momenti da ricordare.',
                'Chill con stile'=>'Preferisci i posti dove puoi rilassarti e stare bene.',
                'Esplorazione pop'=>'Ti piace scoprire posti, colori e idee che ancora non conoscevi.',
            ),
        ),
    );
}

function gz13_quiz_shortcode() {
    $bank = gz13_quiz_bank();
    $date = new DateTimeImmutable('now', new DateTimeZone('Europe/Rome'));
    $index = ((int)$date->format('z')) % count($bank);
    $quiz = $bank[$index];
    $nonce = wp_unique_id('gz13-quiz-');
    $results = array_values($quiz['results']);
    $body = '<p class="gz13-feature-copy">' . esc_html($quiz['caption']) .
            '</p><form class="gz13-quiz-form" data-results="' .
            esc_attr(wp_json_encode($results)) . '">';
    foreach ($quiz['questions'] as $number=>$question) {
        $body .= '<fieldset class="gz13-question"><legend><span class="gz13-step">' .
                 ($number+1) . '/3</span> ' . esc_html($question[0]) . '</legend>';
        foreach (array_slice($question,1) as $i=>$answer) {
            $body .= '<label class="gz13-answer"><input type="radio" required name="' .
                     esc_attr($nonce . '-' . $number) . '" value="' . (int)$i .
                     '"><span>' . esc_html($answer) . '</span></label>';
        }
        $body .= '</fieldset>';
    }
    $body .= '<button type="submit" class="gz13-action">Scopri il risultato ✦</button>' .
             '<div class="gz13-result" role="status" aria-live="polite" hidden></div>' .
             '</form><p class="gz13-small">Quiz originale per intrattenimento; le risposte non vengono inviate al server.</p>';
    return gz13_panel('GIOCA / QUIZ DEL ' . $date->format('d.m.Y'),
                      $quiz['title'], $body, 'gz13-quiz');
}
add_shortcode('gz_quiz_del_giorno', 'gz13_quiz_shortcode');

function gz13_zodiac_signs() {
    return array('Ariete'=>'Inizia con entusiasmo, ma lascia spazio a chi ti sta vicino.',
       'Toro'=>'Scegli ciò che ti fa stare bene, senza avere fretta di decidere.',
       'Gemelli'=>'Una conversazione curiosa può aprire possibilità inaspettate.',
       'Cancro'=>'La sensibilità è una forza quando la accompagni alla chiarezza.',
       'Leone'=>'Condividi la scena: le idee migliori crescono insieme.',
       'Vergine'=>'Il tuo senso pratico è utile, ma non devi controllare ogni dettaglio.',
       'Bilancia'=>'Cerca un accordo sincero senza dimenticare ciò che desideri.',
       'Scorpione'=>'Una domanda aperta può valere più di una conclusione affrettata.',
       'Sagittario'=>'La curiosità ti spinge avanti: ascolta chi fa un percorso diverso.',
       'Capricorno'=>'Organizzare aiuta, ma ogni tanto concediti un imprevisto felice.',
       'Acquario'=>'Le idee originali funzionano meglio quando tutti possono partecipare.',
       'Pesci'=>'Segui l’immaginazione e trasformala in un gesto concreto.');
}
function gz13_astro_shortcode() {
    $date = new DateTimeImmutable('now', new DateTimeZone('Europe/Rome'));
    $monday = $date->modify('monday this week');
    $sunday = $monday->modify('+6 days');
    $signs = gz13_zodiac_signs();
    $focus = array(
        'Amore'=>'Parla con sincerità: nessun segno può sapere cosa prova davvero una persona.',
        'Amicizia'=>'Fai spazio a un’amicizia, rispettando tempi e confini di entrambi.',
        'Scuola'=>'Un piccolo piano di studio può aiutarti più di una previsione.',
        'Lavoro'=>'Le idee di squadra migliorano quando i ruoli sono chiari.',
    );
    $body = '<p class="gz13-feature-copy">Scegli un segno e un tema: amore, amicizia, scuola o lavoro.' .
            ' Questa è una rubrica creativa di intrattenimento, non una previsione scientifica.</p>' .
            '<div class="gz13-astro-form" data-signs="' .
            esc_attr(wp_json_encode($signs)) . '" data-focus="' .
            esc_attr(wp_json_encode($focus)) . '">' .
            '<label>Il tuo segno<select name="sign" aria-label="Il tuo segno">';
    foreach ($signs as $sign=>$value) { $body .= '<option>' . esc_html($sign) . '</option>'; }
    $body .= '</select></label><label>Parliamo di<select name="focus">';
    foreach ($focus as $name=>$value) { $body .= '<option>' . esc_html($name) . '</option>'; }
    $body .= '</select></label><button type="button" class="gz13-action gz13-astro-go">Scopri la tua settimana ✧</button>' .
             '<div class="gz13-result" aria-live="polite" role="status" hidden></div></div>' .
             '<p class="gz13-small">Compatibilità: un gioco sulle differenze, non un giudizio sulle relazioni.</p>';
    return gz13_panel('OROSCOPO / ' . $monday->format('d.m') . ' – ' .
                      $sunday->format('d.m.Y'),
                      'La tua settimana, il tuo segno', $body, 'gz13-oroscopo');
}
add_shortcode('gz_oroscopo', 'gz13_astro_shortcode');

/** Only verified names and dates with explicit source links are displayed. */
function gz13_birthdays_data() {
    return array(
      array('name'=>'Hailey Bieber','date'=>'11-22','year'=>1996,'what'=>'Modella e imprenditrice',
            'url'=>'https://www.imdb.com/name/nm2440257/bio/'),
      array('name'=>'Miley Cyrus','date'=>'11-23','year'=>1992,'what'=>'Cantante e attrice',
            'url'=>'https://www.biography.com/musicians/miley-cyrus'),
      array('name'=>'Avani Gregg','date'=>'11-23','year'=>2002,'what'=>'Creator e make-up artist',
            'url'=>'https://www.imdb.com/name/nm11200688/bio/'),
      array('name'=>'Christina Applegate','date'=>'11-25','year'=>1971,'what'=>'Attrice',
            'url'=>'https://www.biography.com/actors/christina-applegate'),
      array('name'=>'Rita Ora','date'=>'11-26','year'=>1990,'what'=>'Cantante e attrice',
            'url'=>'https://www.allmusic.com/artist/rita-ora-mn0002118074/biography'),
      array('name'=>'Jimi Hendrix','date'=>'11-27','year'=>1942,'what'=>'Musicista (1942–1970)',
            'url'=>'https://www.jimihendrix.com/jimi/'),
      array('name'=>'Chadwick Boseman','date'=>'11-29','year'=>1976,'what'=>'Attore (1976–2020)',
            'url'=>'https://naacp.org/resources/honoring-life-and-legacy-chadwick-boseman'),
      array('name'=>'Kaley Cuoco','date'=>'11-30','year'=>1985,'what'=>'Attrice',
            'url'=>'https://www.biography.com/actors/kaley-cuoco'),
    );
}
function gz13_birthdays_shortcode() {
    $today = new DateTimeImmutable('now', new DateTimeZone('Europe/Rome'));
    $body = '<p class="gz13-feature-copy">Scopri alcune date di nascita verificate di creator, artisti e protagonisti dello spettacolo.' .
            ' Nessuna fotografia casuale e nessun compleanno inventato.</p><div class="gz13-birthday-search">' .
            '<label>Cerca un personaggio<input type="search" placeholder="Es. Miley Cyrus" name="search"></label>' .
            '<label>Oppure scegli un giorno<input type="date" name="day" value="' .
             esc_attr($today->format('Y-m-d')) . '"></label></div>' .
            '<div class="gz13-birthday-grid" data-birthdays="1">';
    foreach (gz13_birthdays_data() as $person) {
        $body .= '<article class="gz13-birthday" data-date="' . esc_attr($person['date']) .
                 '" data-name="' . esc_attr(function_exists('mb_strtolower') ? mb_strtolower($person['name']) : strtolower($person['name'])) . '">' .
                 '<div class="gz13-birth-glyph" aria-hidden="true">✦</div>' .
                 '<span class="gz13-birth-date">' . esc_html(substr($person['date'],3,2) . '/' . substr($person['date'],0,2)) .
                 '</span><h3>' . esc_html($person['name']) . '</h3><p>' .
                 esc_html($person['what']) . '</p><small>Anno di nascita: ' .
                 (int)$person['year'] . '</small><a href="' . esc_url($person['url']) .
                 '" target="_blank" rel="noopener noreferrer">Verifica la data</a></article>';
    }
    $body .= '</div><p class="gz13-birthday-empty" hidden>Per questa ricerca non abbiamo ancora compleanni verificati.' .
             ' Il calendario è in aggiornamento: non riempiamo i giorni con nomi inventati.</p>' .
             '<p class="gz13-small">Le schede indicano anche persone scomparse, senza presentarle come compleanni festeggiati in vita.</p>';
    return gz13_panel('CALENDARIO POP / QUANDO È NATO',
                      'Chi compie gli anni?', $body, 'gz13-compleanni');
}
add_shortcode('gz_compleanni', 'gz13_birthdays_shortcode');

function gz13_wallpaper_shortcode() {
    $items = array(
      array('neon-phone','Neon Pulse','Wallpaper smartphone','1080×1920'),
      array('cosmic-phone','Cosmic Vibes','Wallpaper smartphone','1080×1920'),
      array('lime-phone','Lime Energy','Wallpaper smartphone','1080×1920'),
      array('neon-desktop','Dream in Color','Wallpaper desktop','1920×1080'),
      array('poster-a4','Stay Pop!','Poster A4','2480×3508'),
    );
    $body = '<p class="gz13-feature-copy">Cinque grafiche originali GENZONE da usare come sfondo o stampare.' .
            ' Nessuna foto di celebrità senza autorizzazione.</p><div class="gz13-wall-grid">';
    foreach ($items as $item) {
        $filename = 'gz13-' . $item[0] . '.png';
        $url = GZ13_ASSETS . $filename;
        $body .= '<article class="gz13-wall-card"><img loading="lazy" alt="' .
                 esc_attr('Grafica originale GENZONE: ' . $item[1]) . '" src="' .
                 esc_url($url) . '"><div class="gz13-wall-info"><strong>' .
                 esc_html($item[1]) . '</strong><span>' . esc_html($item[2] . ' · ' . $item[3]) .
                 '</span><a href="' . esc_url($url) . '" download="' . esc_attr($filename) .
                 '" class="gz13-action">Scarica PNG ↓</a></div></article>';
    }
    $body .= '</div><p class="gz13-small">File PNG originali scaricabili, per uso personale.' .
             ' Il poster A4 è predisposto alla stampa a 300 DPI.</p>';
    return gz13_panel('GENZONE / COLLEZIONA',
                      'Poster & Wallpaper', $body, 'gz13-wallpaper');
}
add_shortcode('gz_poster_wallpaper', 'gz13_wallpaper_shortcode');

/** Anonymous, editor-only letter submissions. No email, account, IP or publishing. */
function gz13_register_letter_posttype() {
    register_post_type('gz13_letter', array(
        'label'=>'Posta del cuore / lettere',
        'public'=>false, 'publicly_queryable'=>false, 'exclude_from_search'=>true,
        'show_ui'=>true, 'show_in_menu'=>true, 'show_in_rest'=>false,
        'supports'=>array('title','editor'),
        'capability_type'=>'post', 'map_meta_cap'=>true,
    ));
}
add_action('init', 'gz13_register_letter_posttype');

/** Back-office: clearly locate and triage anonymous submissions, never publish them. */
function gz13_letter_admin_columns($columns) {
    return array('cb'=>'<input type="checkbox" />', 'title'=>'Lettera anonima',
                 'gz13_topic'=>'Rubrica', 'date'=>'Ricevuta il');
}
add_filter('manage_gz13_letter_posts_columns', 'gz13_letter_admin_columns');
function gz13_letter_admin_column($column, $post_id) {
    if ($column !== 'gz13_topic') { return; }
    $title = get_the_title($post_id);
    $parts = explode(' · ', $title);
    echo esc_html(isset($parts[1]) ? ucfirst($parts[1]) : 'Da classificare');
}
add_action('manage_gz13_letter_posts_custom_column', 'gz13_letter_admin_column', 10, 2);


function gz13_letter_shortcode() {
    $status = isset($_GET['gz_posta']) ? sanitize_key(wp_unslash($_GET['gz_posta'])) : '';
    $msg = $status === 'inviata' ?
        '<p class="gz13-success" role="status">Messaggio ricevuto. Se supera i controlli rigorosi può comparire in rubrica; altrimenti resta riservato alla redazione.</p>' :
        ($status === 'errore' ?
        '<p class="gz13-error" role="alert">Controlla il testo: non includere dati personali, link, numeri o indirizzi email.</p>' : '');
    $body = $msg . '<p class="gz13-feature-copy">Hai una domanda su amicizia, crush o relazioni?' .
            ' Scrivi senza nomi, account social, numeri o altre informazioni che identifichino persone.' .
            ' Solo messaggi idonei possono essere mostrati pubblicamente dopo il filtro automatico.</p>' .
            '<form class="gz13-letter-form" method="post" action="' .
            esc_url(admin_url('admin-post.php')) . '">' .
            '<input type="hidden" name="action" value="gz13_send_letter">' .
            wp_nonce_field('gz13_send_letter','gz13_nonce',true,false) .
            '<label>Argomento<select name="topic" required>' .
            '<option value="amicizia">Amicizie e litigi</option><option value="crush">Crush e primi amori</option>' .
            '<option value="relazioni">Problemi di coppia</option><option value="gelosia">Gelosia e fiducia</option>' .
            '<option value="rotture">Rotture ed ex</option><option value="flirt">Flirt e appuntamenti</option>' .
            '<option value="famiglia">Famiglia e persone care</option><option value="autostima">Autostima e insicurezze</option>' .
            '<option value="scuola">Scuola e vita quotidiana</option>' .
            '</select></label><label>Nickname (facoltativo, non usare nomi reali)<input name="nickname" type="text" maxlength="24" autocomplete="off" placeholder="Es. CuoreNeon"></label><label>La tua storia<textarea name="story" rows="6" minlength="60" maxlength="1600" required ' .
            'placeholder="Racconta il problema in modo anonimo, senza dati personali..."></textarea></label>' .
            '<label class="gz13-consent"><input type="checkbox" name="consent" value="1" required> ' .
            '<span>Non inserisco dati identificativi e acconsento alla possibile pubblicazione anonima dopo controlli automatici; i contenuti non idonei restano riservati.</span></label>' .
            '<input type="text" name="nickname_confirm" value="" tabindex="-1" autocomplete="off" ' .
            'class="gz13-honeypot" aria-hidden="true">' .
            '<button type="submit" class="gz13-action">Invia alla Posta del cuore ♡</button></form>' .
            '<p class="gz13-small">Versione di prova SOLO LocalWP. Non è un servizio di emergenza,' .
            ' terapia o consulenza professionale. Il filtro non garantisce di intercettare ogni rischio: segnalaci eventuali contenuti problematici.</p>' .
            gz13_public_letters_html();
    return gz13_panel('LE STORIE / POSTA DEL CUORE',
                      'Hai qualcosa da raccontare?', $body, 'gz13-posta');
}
add_shortcode('gz_posta_del_cuore', 'gz13_letter_shortcode');

/** Conservative fail-closed screening. This is NOT semantic or legal certification.
 * Only low-risk topics with simple punctuation are eligible; borderline content
 * remains private. For a public deployment an abuse-reporting workflow is mandatory.
 */
function gz13_moderation_status($topic, $nickname, $story) {
    if (!in_array($topic, array('amicizia','crush','flirt'), true)) { return 'hold'; }
    $value = $nickname . ' ' . $story;
    if (preg_match('~(?:https?://|www\\.|@|[0-9]{3,}|[<>\\[\\]{}\\\\]|\\b(?:instagram|tiktok|whatsapp|telegram|snapchat|discord|via|indirizzo|telefono|cellulare|email|cognome|scuola|classe|professore|professoressa|citta|paese|suicid|autolesion|tagli|violenz|abus|stupro|ricatt|minacc|bullism|drog|alcool|alcol|sesso|nudo|nuda|foto privat|password|odio|uccid|morit|muoio|depress|ansia|terapia|medic|diagnos|incinta|gravidanz)\\w*)~iu', $value)) {
        return 'hold';
    }
    // Limit low-confidence screening to uncomplicated short Italian text.
    $word_count = count(preg_split('/\\s+/u', trim($story), -1, PREG_SPLIT_NO_EMPTY));
    if ($word_count > 75 || preg_match('/[\\p{L}]{22,}/u', $story)) { return 'hold'; }
    // Simple automated filters cannot reliably recognize names and identifying clues.
    // Therefore leave all real submissions private until an expert classifier and
    // abuse-response mechanisms have been properly integrated and tested.
    return 'hold';
}

function gz13_public_letters_html() {
    $posts = get_posts(array('post_type'=>'gz13_letter','post_status'=>'publish',
        'posts_per_page'=>15,'orderby'=>'date','order'=>'DESC','no_found_rows'=>true));
    $html = '<section class="gz13-public-letters" aria-label="Lettere dei lettori"><h3>Le vostre storie</h3>';
    if (!$posts) { return $html . '<p>La rubrica raccoglie le prime storie. Nessun messaggio viene mostrato senza controllo.</p></section>'; }
    foreach ($posts as $letter) {
        $nickname = get_post_meta($letter->ID, '_gz13_nickname', true);
        $topic = get_post_meta($letter->ID, '_gz13_topic', true);
        $date = get_the_date('d/m/Y', $letter->ID);
        $html .= '<article class="gz13-reader-letter"><p><strong>' . esc_html($nickname ?: 'Anonimo') .
            '</strong> · ' . esc_html(ucfirst($topic)) . ' · <time>' .
            esc_html($date) . '</time></p><p>' . nl2br(esc_html($letter->post_content)) . '</p></article>';
    }
    return $html . '</section>';
}

function gz13_send_letter() {
    if (!isset($_POST['gz13_nonce']) ||
        !wp_verify_nonce(sanitize_text_field(wp_unslash($_POST['gz13_nonce'])), 'gz13_send_letter')) {
        wp_die('Invio non autorizzato.', 'Richiesta non valida', array('response'=>403));
    }
    $ref = gz13_route('posta');
    if (!$ref) { $ref = home_url('/'); }
    $bad = add_query_arg('gz_posta', 'errore', $ref);
    if (!empty($_POST['nickname_confirm']) ||
        empty($_POST['consent']) || $_POST['consent'] !== '1') {
        wp_safe_redirect($bad); exit;
    }
    $topics = array('amicizia','crush','relazioni','gelosia','rotture','flirt','famiglia','autostima','scuola');
    $topic = isset($_POST['topic']) ? sanitize_key(wp_unslash($_POST['topic'])) : '';
    $story = isset($_POST['story']) ? sanitize_textarea_field(wp_unslash($_POST['story'])) : '';
    $nickname = isset($_POST['nickname']) ? sanitize_text_field(wp_unslash($_POST['nickname'])) : '';
    $nickname = trim($nickname);
    $nickname_len = function_exists('mb_strlen') ? mb_strlen($nickname) : strlen($nickname);
    $len = function_exists('mb_strlen') ? mb_strlen($story) : strlen($story);
    if (!in_array($topic, $topics, true) || $len<60 || $len>1600 || $nickname_len>24 ||
        ($nickname !== '' && !preg_match('/^[\\p{L}\\p{N}_ -]+$/u', $nickname)) ||
        preg_match('~(?:https?://|www\.|@|[0-9]{7,})~i', $story)) {
        wp_safe_redirect($bad); exit;
    }
    $moderation = gz13_moderation_status($topic, $nickname, $story);
    $post = wp_insert_post(array(
        'post_type'=>'gz13_letter',
        'post_status'=>$moderation === 'approved' ? 'publish' : 'private',
        'post_title'=>'Lettera anonima · ' . ucfirst($topic) . ' · ' . wp_date('d/m/Y H:i'),
        'post_content'=>$story, 'post_author'=>0,
    ), true);
    if (is_wp_error($post) || !$post) {
        wp_safe_redirect($bad); exit;
    }
    update_post_meta($post, '_gz13_nickname', $nickname === '' ? 'Anonimo' : $nickname);
    update_post_meta($post, '_gz13_topic', $topic);
    update_post_meta($post, '_gz13_moderation', $moderation);
    wp_safe_redirect(add_query_arg('gz_posta','inviata',$ref)); exit;
}
add_action('admin_post_gz13_send_letter','gz13_send_letter');
add_action('admin_post_nopriv_gz13_send_letter','gz13_send_letter');

/** Add feature INSIDE already-existing category archives. No new categories/pages. */
function gz13_archive_feature($description) {
    if (!is_category() || is_admin() || is_feed() || is_paged()) { return $description; }
    $term = get_queried_object();
    if (!$term || empty($term->slug)) { return $description; }
    $route = array(
       'quiz-curiosita'=>'quiz', 'quiz'=>'quiz',
       'oroscopo'=>'oroscopo',
       'posta-del-cuore'=>'posta','genzone-amore-vita-posta-del-cuore'=>'posta',
       'poster-wallpaper'=>'poster','compleanni'=>'compleanni',
    );
    $key = $route[$term->slug] ?? null;
    if (!$key) { return $description; }
    $function = array('quiz'=>'gz13_quiz_shortcode','oroscopo'=>'gz13_astro_shortcode',
        'posta'=>'gz13_letter_shortcode','poster'=>'gz13_wallpaper_shortcode',
        'compleanni'=>'gz13_birthdays_shortcode')[$key];
    return $description . '<div class="gz13-archive-module">' . call_user_func($function) . '</div>';
}
add_filter('get_the_archive_description','gz13_archive_feature', 35);

/** Replace only these EXISTING category archive templates so empty categories
 *  still show their interactive content. Never create duplicate categories. */
function gz13_rubric_category_template($template) {
    if (!is_category() || is_admin() || is_feed()) { return $template; }
    $term = get_queried_object();
    $names = array('quiz-curiosita','quiz','oroscopo','posta-del-cuore',
                   'genzone-amore-vita-posta-del-cuore','poster-wallpaper','compleanni');
    if (!$term || !in_array($term->slug ?? '', $names, true)) { return $template; }
    $filename = plugin_dir_path(__FILE__) . 'genzone-v13-assets/category-rubric.php';
    return is_readable($filename) ? $filename : $template;
}
add_filter('template_include','gz13_rubric_category_template', 99);

/** Shortcode also works in the existing posts and pages when placed manually. */
