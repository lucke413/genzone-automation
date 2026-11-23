<?php
/**
 * Plugin Name: GENZONE - Rubriche interattive v13 (LocalWP)
 * Description: Quiz del giorno, oroscopo settimanale, poster originali e compleanni verificati.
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
        'love' => array('amore-vita'),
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
                    'love'=>'POP LOVE','poster'=>'Poster & Wallpaper',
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
                      $quiz['title'], $body, 'gz13-quiz') . (shortcode_exists('gz_pop_battle') ? do_shortcode('[gz_pop_battle]') : '');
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
                      'La tua settimana, il tuo segno', $body, 'gz13-oroscopo') . (shortcode_exists('gz_love_match') ? do_shortcode('[gz_love_match]') : '');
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
    // Actual artists; images edited and distributed only with documented CC permission.
    $items = array(
        array('billie-eilish', 'Billie Eilish', 'the CwE', 'CC BY 3.0',
              'https://creativecommons.org/licenses/by/3.0/',
              'https://commons.wikimedia.org/wiki/File:Billie_Eilish_during_a_show_in_Inglewood_(Dec_2024;_3).png'),
        array('olivia-rodrigo', 'Olivia Rodrigo', 'Csab6482', 'CC0 1.0',
              'https://creativecommons.org/publicdomain/zero/1.0/',
              'https://commons.wikimedia.org/wiki/File:OlivaRO230724_ATL_Ballad_of_a_Homeschooled_Girl.jpg'),
        array('taylor-swift', 'Taylor Swift', 'Emazasm', 'CC BY 4.0',
              'https://creativecommons.org/licenses/by/4.0/',
              'https://commons.wikimedia.org/wiki/File:Taylor_swift.jpg'),
        array('sabrina-carpenter', 'Sabrina Carpenter', 'Vedi fonte Commons', 'CC BY 3.0',
              'https://creativecommons.org/licenses/by/3.0/',
              'https://commons.wikimedia.org/wiki/File:Sabrina_Carpenter_en_Coachella_01.jpg'),
        array('dua-lipa', 'Dua Lipa', 'Vedi fonte Commons', 'CC BY 3.0',
              'https://creativecommons.org/licenses/by/3.0/',
              'https://commons.wikimedia.org/wiki/File:Dua_Lipa_at_Future_Nostalgia_Tour_2.jpg'),
        array('ariana-grande', 'Ariana Grande', 'Vedi fonte Commons', 'CC BY 4.0',
              'https://creativecommons.org/licenses/by/4.0/',
              'https://commons.wikimedia.org/wiki/File:Ariana_Grande_Eternal_Sunshine_Tour_on_Stage.jpg'),
    );
    // Each ISO week features a different set of three artists.
    // Past posters remain accessible in a separate archive, never discarded.
    $now = new DateTimeImmutable('now',new DateTimeZone('Europe/Rome'));
    $week = (int)$now->format('W');
    $first = (($week - 1) % 2) * 3;
    $featured = array_slice($items, $first, 3);
    $archive = array_slice($items, 0, $first);
    $archive = array_merge($archive, array_slice($items, $first + 3));
    $items = array_merge($featured, $archive);
    $body = '<p class="gz13-feature-copy">La nuova collezione GENZONE è dedicata a veri protagonisti della musica.' .
        ' Fotografie con licenze controllate e design originale: scarica il poster ad alta definizione.' .
        ' Ogni settimana cambia il trio in evidenza; le uscite precedenti restano scaricabili in archivio.' .
        ' Le fotografie sono immagini d’archivio, non scatti del giorno.</p>' .
        '<div class="gz13-wall-grid gz15-fan-grid">';
    foreach ($items as $index=>$item) {
        $filename = 'gz15-' . $item[0] . '.png';
        $url = GZ13_ASSETS . $filename;
        $body .= '<article class="gz13-wall-card gz15-fan-card">' .
            '<div class="gz15-fan-photo"><img loading="lazy" alt="' .
            esc_attr('Poster fotografico di ' . $item[1]) . '" src="' . esc_url($url) .
            '"></div><div class="gz13-wall-info"><strong>' .
            ($index < 3 ? '<span class="gz13-daily-pick">Selezione della settimana</span> ' : '<span class="gz15-archive-badge">Archivio</span> ') .
            esc_html($item[1]) . '</strong>' .
            '<span>Fan poster HD · 1080×1920</span>' .
            '<a class="gz13-action" href="' . esc_url($url) .
            '" download="' . esc_attr($filename) . '">Scarica poster PNG ↓</a>' .
            '<small class="gz15-credit">Fotografia: ' . esc_html($item[2]) .
            ' · <a href="' . esc_url($item[4]) .
            '" rel="noopener noreferrer" target="_blank">' . esc_html($item[3]) . '</a>' .
            ' · <a href="' . esc_url($item[5]) .
            '" rel="noopener noreferrer" target="_blank">Fonte originale</a>. ' .
            'Elaborazione grafica GENZONE.</small></div></article>';
    }
    $body .= '</div><p class="gz13-small">I download sono disponibili per i soli file verificati durante la build.' .
             ' Rispettare la licenza indicata anche in caso di ulteriore condivisione.</p>';
    return gz13_panel('GENZONE / FAN COLLECTION',
                      'Poster dei tuoi artisti', $body, 'gz13-wallpaper');
}
add_shortcode('gz_poster_wallpaper', 'gz13_wallpaper_shortcode');

/** Posta del cuore was retired. Previously stored letters are left untouched in the database. */

/** Add feature INSIDE already-existing category archives. No new categories/pages. */
function gz13_archive_feature($description) {
    if (!is_category() || is_admin() || is_feed() || is_paged()) { return $description; }
    $current = get_queried_object();
    if ($current && isset($current->slug) && $current->slug === 'amore-vita' && shortcode_exists('gz_pop_love')) {
        return $description . do_shortcode('[gz_pop_love]');
    }
    $term = get_queried_object();
    if (!$term || empty($term->slug)) { return $description; }
    $route = array(
       'quiz-curiosita'=>'quiz', 'quiz'=>'quiz',
       'oroscopo'=>'oroscopo',
       'poster-wallpaper'=>'poster','compleanni'=>'compleanni',
    );
    $key = $route[$term->slug] ?? null;
    if (!$key) { return $description; }
    $function = array('quiz'=>'gz13_quiz_shortcode','oroscopo'=>'gz13_astro_shortcode',
        'poster'=>'gz13_wallpaper_shortcode',
        'compleanni'=>'gz13_birthdays_shortcode')[$key];
    return $description . '<div class="gz13-archive-module">' . call_user_func($function) . '</div>';
}
add_filter('get_the_archive_description','gz13_archive_feature', 35);

/** Replace only these EXISTING category archive templates so empty categories
 *  still show their interactive content. Never create duplicate categories. */
function gz13_rubric_category_template($template) {
    if (!is_category() || is_admin() || is_feed()) { return $template; }
    $term = get_queried_object();
    $names = array('quiz-curiosita','quiz','oroscopo',
                   'poster-wallpaper','compleanni');
    if (!$term || !in_array($term->slug ?? '', $names, true)) { return $template; }
    $filename = plugin_dir_path(__FILE__) . 'genzone-v13-assets/category-rubric.php';
    return is_readable($filename) ? $filename : $template;
}
add_filter('template_include','gz13_rubric_category_template', 99);

/** Shortcode also works in the existing posts and pages when placed manually. */
