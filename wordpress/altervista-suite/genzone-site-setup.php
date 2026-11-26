<?php
/**
 * GENZONE — One-click, idempotent initial site layout.
 * Loaded by the normal WordPress plugin. Never overwrites authored material.
 */
if (!defined('ABSPATH')) { exit; }

function gzav_site_categories() {
    return array(
      'people-gossip' => 'People & Gossip',
      'reality-talent' => 'Reality & Talent',
      'creator-social' => 'Creator & Social',
      'cinema-tv' => 'Cinema & TV',
      'trend-viral' => 'Trend & Viral',
      'musica' => 'Musica',
      'amore-vita' => 'Amore & Vita',
      'moda' => 'Moda', 'beauty' => 'Beauty',
      'lifestyle' => 'Lifestyle',
      'game-tech' => 'Game & Tech',
      'manga-libri' => 'Manga & Libri',
      'quiz-curiosita' => 'Quiz & Curiosità',
      'oroscopo' => 'Oroscopo',
      'quiz' => 'Quiz',
      'compleanni' => 'Compleanni',
      'poster-wallpaper' => 'Poster & Wallpaper'
    );
}

function gzav_site_pages() {
    $intro = '<p>Notizie, personaggi, talent, creator e storie che fanno parlare: la nostra redazione pop racconta i fatti verificati con un linguaggio diretto. Le novità vengono pubblicate solo dopo i controlli editoriali.</p>';
    return array(
      'genzone-home' => array('GENZONE — Magazine', '[gzav_home]', 'publish'),
      'ultime-notizie' => array('Ultime notizie', '<p>Le ultime storie verificate, dalla più recente.</p>[gzav_latest]', 'publish'),
      'gossip-vip' => array('Gossip e VIP', '<p>Coppie, dichiarazioni, retroscena confermati e grandi personaggi: scopri le ultime notizie di GENZONE.</p>[gzav_topic category="people-gossip"]', 'publish'),
      'reality-talent' => array('Reality e talent', '<p>Amici, reality, talent e i momenti televisivi di cui tutti parlano: notizie verificate e aggiornamenti sui protagonisti.</p>[gzav_topic category="reality-talent"]', 'publish'),
      'creator-social' => array('Creator e social', '<p>La scena dei creator, video ufficiali, community e fenomeni social raccontati senza trasformare ogni rumor in una notizia.</p>[gzav_topic category="creator-social"]', 'publish'),
      'musica-pop' => array('Musica pop', '<p>Nuove canzoni, artisti, esibizioni, interviste e momenti live.</p>[gzav_topic category="musica"]', 'publish'),
      'tv-serie' => array('TV e serie', '<p>Programmi TV, talent, fiction, film e serie da scoprire con notizie verificate, senza spoiler inventati.</p>[gzav_topic category="cinema-tv"]', 'publish'),
      'trend-virali' => array('Trend e viral', '<p>Le conversazioni, i fenomeni social e gli argomenti che stanno attirando l’attenzione: fonti e contesto prima della viralità.</p>[gzav_topic category="trend-viral"]', 'publish'),
      'moda-beauty' => array('Moda e beauty', '<p>Look, makeup, haircare e tendenze nel mondo della cultura pop: senza recensioni sponsorizzate camuffate da notizie.</p>[gzav_topic category="moda,beauty"]', 'publish'),
      'gaming-tech' => array('Gaming e tech', '<p>Videogiochi, nuove console, gaming e innovazione per chi ama la cultura digitale.</p>[gzav_topic category="game-tech"]', 'publish'),
      'cuori-consigli' => array('Cuori e consigli', '<h2>Amore, amicizie e relazioni: parliamone senza drammi inventati</h2><p><strong>Non tutti i silenzi significano disinteresse.</strong> Quando un messaggio rimane senza risposta, proviamo a non trasformare ogni minuto in una prova. Una conversazione calma spesso chiarisce più di cento supposizioni.</p><h2>Come riconoscere i tuoi confini</h2><p>Puoi voler bene a qualcuno e continuare ad avere bisogno dei tuoi spazi. <strong>Dire di no non è mancare di rispetto:</strong> è esprimere con chiarezza ciò che ti fa stare bene, senza imporre agli altri di provare le stesse cose.</p><h2>Il famoso ghosting</h2><p>Quando una persona interrompe i contatti senza spiegazioni può essere spiacevole. Evita di inseguire risposte a ogni costo: un messaggio rispettoso e chiaro può bastare. Se una relazione ti mette spesso a disagio, parlarne con qualcuno di fiducia può aiutarti a vedere la situazione con più lucidità.</p><h2>Tre green flag da ricordare</h2><p><strong>Ascolto, coerenza e rispetto.</strong> Una relazione sana lascia spazio alle opinioni diverse, alle amicizie e ai progetti personali. Non servono gesti grandiosi ogni giorno: il comportamento quotidiano conta molto di più.</p><h2>Love Match</h2><p>E per giocare con i segni zodiacali, ecco la nostra compatibilità pop: è intrattenimento, non un test scientifico.</p>[gz_love_match]', 'publish'),
      'community-genzone' => array('Community GENZONE', '<h2>La tua voce conta</h2><p>Partecipa ai sondaggi su musica, reality, creator e nuove rubriche. I voti mostrati sono soltanto quelli realmente espressi: non inventiamo follower, commenti o risultati.</p>[genzone_poll id="magazine"]<h2>I nostri social</h2>[genzone_social]', 'publish'),
      'pop-love' => array('POP LOVE', '<p>Amori VIP, coppie e relazioni: distinguendo sempre le conferme dalle indiscrezioni.</p>[gz_pop_love][gz_love_match]', 'publish'),
      'quiz-del-giorno' => array('Quiz del giorno', '<p>Ogni giorno un nuovo modo di giocare con la tua vibe e i tuoi gusti pop. I risultati sono un gioco, non valutazioni psicologiche.</p>[gz_quiz_del_giorno]', 'publish'),
      'oroscopo' => array('Oroscopo e Love Match', '<p>Segni zodiacali, affinità e giochi romantici: contenuti di intrattenimento, non previsioni scientifiche.</p>[gz_oroscopo][gz_love_match]', 'publish'),
      'sondaggi-pop' => array('Sondaggi POP', '<p>Esprimi la tua preferenza e guarda i risultati reali del sondaggio.</p>[gz_pop_battle][genzone_poll id="magazine"]', 'publish'),
      'chi-siamo' => array('Chi siamo', '<h2>GENZONE: il magazine della cultura pop</h2>'.$intro.'<p>Parliamo di gossip, televisione, creator, musica, relazioni, quiz e curiosità. I titoli possono essere vivaci, ma non attribuiamo dichiarazioni inesistenti e separiamo le notizie dalle opinioni.</p><h2>Le nostre fonti</h2><p>Privilegiamo le comunicazioni originali dei protagonisti, gli account ufficiali, le emittenti e altre fonti identificabili. Segnaliamo quando una notizia è ancora un’indiscrezione e accreditiamo i materiali fotografici quando richiesto.</p><h2>Fotografie e video</h2><p>Le fotografie sono utilizzate nel rispetto dei diritti disponibili; i post social e i video possono essere incorporati dai loro fornitori ufficiali, quando consentito. Le piattaforme esterne possono applicare proprie condizioni.</p>', 'publish'),
      'contatti' => array('Contatti', '<p>Per segnalazioni editoriali, comunicazioni, rettifiche o collaborazioni puoi utilizzare il modulo di contatto qui sotto, una volta completate le informazioni sulla privacy.</p>[gzav_contact]', 'publish'),
      'privacy-policy' => array('Informativa sulla privacy', '<h2>Informativa sulla privacy — DA PERSONALIZZARE PRIMA DELLA PUBBLICAZIONE</h2><p><strong>Titolare del trattamento:</strong> [NOME/RAGIONE SOCIALE, INDIRIZZO E RECAPITI DEL TITOLARE].</p><p><strong>Dati raccolti:</strong> verificare i dati effettivamente trattati da WordPress, hosting, plugin, form, commenti, analytics, newsletter e servizi esterni.</p><p><strong>Finalità e basi giuridiche:</strong> [DA VERIFICARE SUI TRATTAMENTI EFFETTIVI].</p><p><strong>Conservazione, fornitori, trasferimenti, diritti e contatti:</strong> [DA COMPILARE].</p><p>La presente pagina è una bozza tecnica e non un testo legale definitivo.</p>', 'draft'),
      'cookie-policy' => array('Informativa cookie', '<h2>Cookie e contenuti incorporati — DA COMPLETARE</h2><p>WordPress e l’hosting possono utilizzare cookie tecnici. Video, Reel, social network, analytics e pubblicità possono comportare ulteriori cookie o chiamate esterne: verificarli prima di abilitare servizi non essenziali.</p><p><strong>Elenco cookie, durata, fornitori, finalità, consenso e revoca:</strong> [COMPILARE DOPO AUDIT DEI SERVIZI ATTIVATI].</p><p>Questa è una bozza tecnica, non una cookie policy pubblicabile senza revisione.</p>', 'draft'),
      'note-legali' => array('Note legali e rettifiche', '<h2>Note legali — DA COMPLETARE</h2><p><strong>Gestore del sito e recapiti:</strong> [DA COMPILARE].</p><p>Testi, marchio e grafiche originali GENZONE sono soggetti ai rispettivi diritti. Eventuali immagini, video e contenuti di terzi restano attribuiti ai rispettivi titolari.</p><p>Per richiedere una rettifica o segnalare un problema editoriale, utilizzare i contatti ufficiali una volta attivati.</p><p>Completare e verificare le informazioni prima della pubblicazione.</p>', 'draft')
    );
}

function gzav_get_page($slug) {
    return get_page_by_path($slug, OBJECT, 'page');
}

function gzav_cards_html($posts, $empty='Nessuna notizia verificata è stata ancora pubblicata in questa sezione.') {
    if (!$posts) {
        return '<p class="gzav-empty">'.esc_html($empty).'</p>';
    }
    $out='<div class="gzav-grid">';
    foreach ($posts as $post) {
        $url=get_permalink($post);
        $img=has_post_thumbnail($post) ? get_the_post_thumbnail($post,'medium_large',
             array('loading'=>'lazy','decoding'=>'async')) : '';
        $age=human_time_diff(get_post_time('U',true,$post),current_time('timestamp',true));
        $out.='<article class="gzav-story"><a href="'.esc_url($url).'">'.
           ($img ? '<div class="gzav-story-photo">'.$img.'</div>' : '').
           '<h3>'.esc_html(get_the_title($post)).'</h3></a>'.
           '<p class="gzav-story-time"><time datetime="'.esc_attr(get_the_date('c',$post)).'">'.
           esc_html($age).' fa</time></p></article>';
    }
    return $out.'</div>';
}
function gzav_latest_shortcode($atts=array()) {
    $atts=shortcode_atts(array('count'=>12),$atts,'gzav_latest');
    $count=max(1,min(18,(int)$atts['count']));
    $posts=get_posts(array('post_type'=>'post','post_status'=>'publish',
        'posts_per_page'=>$count,'ignore_sticky_posts'=>true,'no_found_rows'=>true));
    return gzav_cards_html($posts);
}
add_shortcode('gzav_latest','gzav_latest_shortcode');

/**
 * Reality & Talent includes editorially recognizable coverage already filed
 * under Gossip/Musica, without editing post categories or inventing content.
 * Match exact show names in the post slug, NOT generic terms ("amici" alone).
 */
function gzav_is_reality_talent_story($post) {
    if (!is_object($post) || !isset($post->post_name,$post->post_status) ||
        $post->post_status!=='publish') return false;
    $slug=(string)$post->post_name;
    return (bool)preg_match(
        '~(?:^|-)(?:grande-fratello|sanremo-giovani|x-factor|the-voice|ballando-con-le-stelle|'.
        'isola-dei-famosi|temptation-island|uomini-e-donne|pechino-express|'.
        'amici-(?:ricordo|serale|finale|allievi|di-maria|20[0-9]{2}))(?=-|$)~i',
        $slug
    );
}
function gzav_topic_shortcode($atts) {
    $atts=shortcode_atts(array('category'=>'people-gossip','count'=>12),$atts,'gzav_topic');
    $slugs=array_map('sanitize_title',explode(',',(string)$atts['category']));
    $limit=max(1,min(18,(int)$atts['count']));
    $ids=array();
    foreach ($slugs as $slug) {
        $cat=get_category_by_slug($slug);
        if ($cat) $ids[]=(int)$cat->term_id;
    }
    $posts=$ids ? get_posts(array('post_type'=>'post','post_status'=>'publish','category__in'=>$ids,
         'posts_per_page'=>$limit,'ignore_sticky_posts'=>true,'no_found_rows'=>true)) : array();

    // The live category initially had zero articles even though three relevant
    // posts were published under people-gossip/musica. Include them in the
    // listing only, without writing to WordPress or creating duplicate posts.
    if (in_array('reality-talent',$slugs,true)) {
        $candidates=get_posts(array('post_type'=>'post','post_status'=>'publish',
            'posts_per_page'=>150,'orderby'=>'date','order'=>'DESC',
            'ignore_sticky_posts'=>true,'no_found_rows'=>true));
        $seen=array();
        foreach ($posts as $post) $seen[(int)$post->ID]=true;
        foreach ($candidates as $post) {
            if (!gzav_is_reality_talent_story($post) || isset($seen[(int)$post->ID])) continue;
            $posts[]=$post;
            $seen[(int)$post->ID]=true;
        }
        usort($posts,static function($a,$b) {
            return strcmp((string)$b->post_date_gmt,(string)$a->post_date_gmt);
        });
        $posts=array_slice($posts,0,$limit);
    }
    if (!$ids && !$posts) {
        return '<p class="gzav-empty">Questa rubrica è pronta; arriveranno soltanto notizie verificate.</p>';
    }
    return gzav_cards_html($posts);
}
add_shortcode('gzav_topic','gzav_topic_shortcode');

function gzav_page_link($slug,$label) {
    $page=gzav_get_page($slug);
    if (!$page || $page->post_status!=='publish') { return ''; }
    return '<a href="'.esc_url(get_permalink($page)).'">'.esc_html($label).'</a>';
}
function gzav_home_shortcode() {
    $news=get_posts(array('post_type'=>'post','post_status'=>'publish',
        'posts_per_page'=>3,'ignore_sticky_posts'=>false,'no_found_rows'=>true));
    $out='<main class="gzav-home" aria-label="GENZONE Magazine">';
    $out.='<div class="gzav-kicker">GENZONE · IL MAGAZINE POP</div><h1 class="gzav-main-title">Le storie che fanno parlare.</h1>';
    $out.='<p class="gzav-deck">Gossip, creator, realtà TV, musica, quiz e relazioni: ogni articolo nasce da una notizia controllata, non da un rumor inventato.</p>';
    $out.='<section class="gzav-section"><h2>In evidenza</h2>'.gzav_cards_html($news).'</section>';
    $out.='<section class="gzav-section"><h2>Ultime notizie</h2>'.gzav_latest_shortcode(array('count'=>9)).
        '<p>'.gzav_page_link('ultime-notizie','Vai a tutte le notizie').'</p></section>';
    $out.='<section class="gzav-section"><h2>Gossip e POP LOVE</h2>';
    if (shortcode_exists('gz_pop_love')) { $out.=do_shortcode('[gz_pop_love]'); }
    $out.='</section><section class="gzav-section"><h2>Quiz, sondaggi e oroscopo</h2>';
    $out.='<div class="gzav-hub-links">'.gzav_page_link('quiz-del-giorno','Quiz del giorno').
      gzav_page_link('oroscopo','Oroscopo').gzav_page_link('sondaggi-pop','Sondaggi').
      '' .'</div>';
    if (shortcode_exists('gz_pop_battle')) { $out.=do_shortcode('[gz_pop_battle]'); }
    $out.='</section><section class="gzav-section"><h2>Le rubriche GENZONE</h2><div class="gzav-hub-links">'.
         gzav_page_link('gossip-vip','Gossip e VIP').
         gzav_page_link('reality-talent','Reality e talent').
         gzav_page_link('creator-social','Creator e social').
         gzav_page_link('musica-pop','Musica pop').
         gzav_page_link('tv-serie','TV e serie').
         gzav_page_link('trend-virali','Trend & Viral').
         gzav_page_link('cuori-consigli','Cuori e consigli').
         gzav_page_link('community-genzone','Community').'</div></section>';
    $out.='<section class="gzav-section"><h2>Da non perdere</h2>[gzav_widget_area]</section></main>';
    return do_shortcode($out);
}
add_shortcode('gzav_home','gzav_home_shortcode');

function gzav_contact_shortcode() {
    $privacy=get_privacy_policy_url();
    if (!$privacy || !get_option('gzav_contact_enabled')) {
        return '<p class="gzav-empty">Il modulo di contatto sarà attivato dopo la verifica delle informazioni sulla privacy e del recapito email. Nessun messaggio viene raccolto nel frattempo.</p>';
    }
    $status=isset($_GET['gzav_contact_status']) ? sanitize_key(wp_unslash($_GET['gzav_contact_status'])) : '';
    $form='<form class="gzav-contact" action="'.esc_url(admin_url('admin-post.php')).'" method="post">'.
       '<input type="hidden" name="action" value="gzav_contact_submit">'.
       wp_nonce_field('gzav_contact_submit','gzav_nonce',true,false).
       '<p><label>Nome (facoltativo)<input type="text" name="gzav_name" maxlength="80" autocomplete="name"></label></p>'.
       '<p><label>Email per ricevere risposta (obbligatoria)<input type="email" name="gzav_email" maxlength="140" required autocomplete="email"></label></p>'.
       '<p class="gzav-honeypot" aria-hidden="true"><label>Lascia vuoto questo campo<input type="text" name="gzav_website" tabindex="-1" autocomplete="off"></label></p>'.
       '<p><label>Il tuo messaggio<textarea name="gzav_message" maxlength="3500" rows="6" required></textarea></label></p>'.
       '<p><label><input type="checkbox" name="gzav_consent" value="1" required> Ho letto l’<a href="'.esc_url($privacy).'">informativa privacy</a> e autorizzo il trattamento dei dati inseriti per ricevere risposta.</label></p>'.
       '<p>Non inviare informazioni sensibili o dati personali di terzi e minori.</p>'.
       '<button type="submit">Invia il messaggio</button></form>';
    if ($status==='sent') $form='<p role="status">Messaggio inviato. Grazie!</p>'.$form;
    if ($status==='error') $form='<p role="alert">Invio non riuscito. Riprovare più tardi.</p>'.$form;
    return $form;
}
add_shortcode('gzav_contact','gzav_contact_shortcode');

function gzav_contact_submit() {
    $back=home_url('/contatti/');
    if (!gzav_host_allowed() || !isset($_POST['gzav_nonce']) ||
        !wp_verify_nonce(sanitize_text_field(wp_unslash($_POST['gzav_nonce'])),'gzav_contact_submit') ||
        !get_option('gzav_contact_enabled') || !get_privacy_policy_url()) {
        wp_safe_redirect(add_query_arg('gzav_contact_status','error',$back));exit;
    }
    if (!empty($_POST['gzav_website'])) { wp_safe_redirect($back);exit; }
    $raw_email=isset($_POST['gzav_email']) && is_string($_POST['gzav_email']) ? wp_unslash($_POST['gzav_email']) : '';
    $raw_name=isset($_POST['gzav_name']) && is_string($_POST['gzav_name']) ? wp_unslash($_POST['gzav_name']) : '';
    $raw_message=isset($_POST['gzav_message']) && is_string($_POST['gzav_message']) ? wp_unslash($_POST['gzav_message']) : '';
    $email=sanitize_email($raw_email);
    $name=sanitize_text_field($raw_name);
    $message=sanitize_textarea_field($raw_message);
    if (!is_email($email) || strlen($message)<12 || strlen($message)>3500 ||
        empty($_POST['gzav_consent'])) {
        wp_safe_redirect(add_query_arg('gzav_contact_status','error',$back));exit;
    }
    $key='gzav_contact_'.hash_hmac('sha256', (string)($_SERVER['REMOTE_ADDR']??'none'),wp_salt('auth'));
    if (get_transient($key)) { wp_safe_redirect(add_query_arg('gzav_contact_status','error',$back));exit; }
    set_transient($key,1,MINUTE_IN_SECONDS*2);
    $recipient=get_option('admin_email');
    $sent=wp_mail($recipient,'[GENZONE] Nuovo messaggio di contatto',
        "Nome: {$name}\nEmail: {$email}\n\n{$message}",
        array('Reply-To: '.$email));
    wp_safe_redirect(add_query_arg('gzav_contact_status',$sent?'sent':'error',$back));exit;
}
add_action('admin_post_gzav_contact_submit','gzav_contact_submit');
add_action('admin_post_nopriv_gzav_contact_submit','gzav_contact_submit');

class GZAV_Magazine_Widget extends WP_Widget {
    public function __construct() {
        parent::__construct('gzav_magazine_widget','GENZONE — Rubrica magazine',
           array('description'=>'Ultime notizie, sondaggio o link alle rubriche GENZONE'));
    }
    public function widget($args,$instance) {
        $kind=$instance['kind']??'latest';
        echo $args['before_widget'];
        if ($kind==='poll') {
            echo '<h3>Sondaggio POP</h3>'.do_shortcode('[genzone_poll id="battle_pop"]');
        } elseif ($kind==='social' && function_exists('gz18_social_widget')) {
            echo gz18_social_widget();
        } elseif ($kind==='links') {
            echo '<h3>Esplora GENZONE</h3><nav class="gzav-hub-links">'.
                gzav_page_link('quiz-del-giorno','Quiz').gzav_page_link('oroscopo','Oroscopo').
                ''.'</nav>';
        } else {
            echo '<h3>Ultime notizie</h3>'.gzav_latest_shortcode(array('count'=>3));
        }
        echo $args['after_widget'];
    }
    public function form($instance) {
        $kind=$instance['kind']??'latest';
        echo '<p><label>Contenuto: <select class="widefat" name="'.esc_attr($this->get_field_name('kind')).'">';
        foreach (array('latest'=>'Ultime notizie','poll'=>'Sondaggio','links'=>'Rubriche','social'=>'Social (configurazione unica)') as $key=>$label) {
            echo '<option value="'.esc_attr($key).'" '.selected($kind,$key,false).'>'.esc_html($label).'</option>';
        }
        echo '</select></label></p>';
    }
    public function update($new,$old) {
        $kind=sanitize_key($new['kind']??'latest');
        return array('kind'=>in_array($kind,array('latest','poll','links','social'),true)?$kind:'latest');
    }
}
function gzav_register_widgets() {
    register_widget('GZAV_Magazine_Widget');
    register_sidebar(array(
        'name'=>'GENZONE — Widget magazine',
        'id'=>'gzav-magazine-widgets',
        'description'=>'Widget preconfigurati, inseriti anche tramite [gzav_widget_area].',
        'before_widget'=>'<section class="gzav-widget %2$s" id="%1$s">',
        'after_widget'=>'</section>',
        'before_title'=>'<h3>',
        'after_title'=>'</h3>'
    ));
}
add_action('widgets_init','gzav_register_widgets');
function gzav_widget_area_shortcode() {
    if (!is_active_sidebar('gzav-magazine-widgets')) return '';
    ob_start();dynamic_sidebar('gzav-magazine-widgets');return ob_get_clean();
}
add_shortcode('gzav_widget_area','gzav_widget_area_shortcode');

function gzav_setup_widgets() {
    $areas=wp_get_sidebars_widgets();
    if (!empty($areas['gzav-magazine-widgets'])) return;
    $options=get_option('widget_gzav_magazine_widget',array());
    if (!is_array($options)) $options=array();
    $next=2;
    foreach (array_keys($options) as $key) {
        if (is_numeric($key)) $next=max($next,(int)$key+1);
    }
    $new=array();
    foreach (array('latest','poll','links') as $kind) {
        $options[$next]=array('kind'=>$kind);
        $new[]='gzav_magazine_widget-'.$next;
        $next++;
    }
    $options['_multiwidget']=1;
    update_option('widget_gzav_magazine_widget',$options);
    $areas['gzav-magazine-widgets']=$new;
    wp_set_sidebars_widgets($areas);
}

function gzav_setup_categories() {
    $result=array('created'=>0,'existing'=>0,'errors'=>array());
    foreach (gzav_site_categories() as $slug=>$name) {
        if (get_category_by_slug($slug)) {$result['existing']++;continue;}
        $new=wp_insert_term($name,'category',array('slug'=>$slug));
        if (is_wp_error($new)) $result['errors'][]=$slug.': '.$new->get_error_message();
        else $result['created']++;
    }
    return $result;
}
function gzav_setup_pages() {
    $result=array('created'=>0,'existing'=>0,'errors'=>array());
    foreach (gzav_site_pages() as $slug=>$data) {
        $existing=gzav_get_page($slug);
        if ($existing) {
            // Never overwrite content or status supplied by the site owner.
            $result['existing']++;
            continue;
        }
        $id=wp_insert_post(array(
            'post_type'=>'page','post_name'=>$slug,'post_title'=>$data[0],
            'post_status'=>$data[2],'post_content'=>$data[1],
            'comment_status'=>'closed','ping_status'=>'closed'
        ),true);
        if (is_wp_error($id)) {$result['errors'][]=$slug.': '.$id->get_error_message();continue;}
        update_post_meta($id,'_gzav_managed_page','yes');
        $result['created']++;
    }
    return $result;
}
function gzav_setup_navigation($menu_name,$slugs,$location_priority=array()) {
    $menu=wp_get_nav_menu_object($menu_name);
    if (!$menu) {
        $id=wp_create_nav_menu($menu_name);
        if (is_wp_error($id)) return false;
    } else $id=$menu->term_id;
    $items=wp_get_nav_menu_items($id);
    if (!is_array($items)) $items=array();
    $linked=array_map(static function($item){return (int)$item->object_id;},$items);
    foreach ($slugs as $slug) {
        $page=gzav_get_page($slug);
        if (!$page || $page->post_status!=='publish' || in_array((int)$page->ID,$linked,true)) continue;
        wp_update_nav_menu_item($id,0,array('menu-item-object-id'=>$page->ID,
          'menu-item-object'=>'page','menu-item-type'=>'post_type',
          'menu-item-title'=>$page->post_title,'menu-item-status'=>'publish'));
        $linked[]=(int)$page->ID;
    }
    $locations=get_theme_mod('nav_menu_locations',array());
    $registered=get_registered_nav_menus();
    foreach ($location_priority as $location) {
        if (isset($registered[$location]) && empty($locations[$location])) {
            $locations[$location]=(int)$id;
            set_theme_mod('nav_menu_locations',$locations);
            break;
        }
    }
    return (int)$id;
}
function gzav_run_setup($make_home=false) {
    $cat=gzav_setup_categories();
    $pages=gzav_setup_pages();
    gzav_setup_widgets();
    gzav_setup_navigation('GENZONE — Navigazione',array(
       'ultime-notizie','gossip-vip','reality-talent','creator-social',
       'musica-pop','tv-serie','trend-virali','moda-beauty','gaming-tech','pop-love','cuori-consigli','quiz-del-giorno','oroscopo',
       'sondaggi-pop'),
       array('primary','menu-1','main','header','main-menu'));
    gzav_setup_navigation('GENZONE — Footer',array('chi-siamo','contatti','community-genzone'),
       array('footer','footer-menu','secondary'));
    if ($make_home && (int)get_option('page_on_front')===0 && get_option('show_on_front')==='posts') {
        $home=gzav_get_page('genzone-home');
        if ($home && $home->post_status==='publish') {
            update_option('page_on_front',(int)$home->ID);
            update_option('show_on_front','page');
        }
    }
    update_option('gzav_site_setup_version','17.2');
    return array('categories'=>$cat,'pages'=>$pages);
}
function gzav_handle_setup() {
    if (!current_user_can('manage_options') || !gzav_host_allowed()) wp_die('Non autorizzato');
    check_admin_referer('gzav_site_setup','gzav_nonce');
    $make_home=!empty($_POST['gzav_set_home']);
    $result=gzav_run_setup($make_home);
    set_transient('gzav_setup_result_'.get_current_user_id(),$result,MINUTE_IN_SECONDS*5);
    wp_safe_redirect(admin_url('tools.php?page=genzone-site-setup&gzav_setup=done'));exit;
}
add_action('admin_post_gzav_site_setup','gzav_handle_setup');

function gzav_site_setup_admin() {
    if (!current_user_can('manage_options')) wp_die('Non autorizzato');
    echo '<div class="wrap"><h1>GENZONE — Allestimento completo</h1>';
    echo '<p>Prepara senza duplicati tutte le rubriche, i menu, i widget e le pagine mancanti. Le pagine esistenti non sono sovrascritte. Nessun articolo viene inventato o pubblicato.</p>';
    $result=get_transient('gzav_setup_result_'.get_current_user_id());
    if ($result) {
        echo '<div class="notice notice-success"><p>Operazione eseguita: '.(int)$result['categories']['created'].
          ' categorie e '.(int)$result['pages']['created'].' pagine create. Pagine già esistenti: '.
          (int)$result['pages']['existing'].'.</p></div>';
        $errors=array_merge($result['categories']['errors'],$result['pages']['errors']);
        if ($errors) echo '<div class="notice notice-warning"><p>'.esc_html(implode('; ',$errors)).'</p></div>';
        delete_transient('gzav_setup_result_'.get_current_user_id());
    }
    echo '<form action="'.esc_url(admin_url('admin-post.php')).'" method="post">';
    echo '<input type="hidden" name="action" value="gzav_site_setup">';
    wp_nonce_field('gzav_site_setup','gzav_nonce');
    echo '<p><label><input type="checkbox" name="gzav_set_home" value="1"> Imposta la homepage GENZONE come pagina iniziale SOLO se non hai ancora configurato una homepage statica.</label></p>';
    submit_button('PREPARA PAGINE, MENU, CATEGORIE E WIDGET');
    echo '</form><h2>Pagine pubbliche</h2><ul>';
    foreach (gzav_site_pages() as $slug=>$data) {
        $page=gzav_get_page($slug);
        echo '<li>'.esc_html($data[0]).' — '.($page ? esc_html($page->post_status) : 'da creare').'</li>';
    }
    echo '</ul><h2>Da completare prima del lancio</h2>';
    echo '<p>Le pagine Privacy, Cookie e Note legali nascono come <strong>bozze</strong>: completare titolare, recapiti, trattamenti e provider, poi pubblicarle. Configurare in Impostazioni → Privacy la pagina pubblicata.</p>';
    echo '<p>Il modulo Contatti resta disabilitato finché non esiste una privacy policy configurata e finché l’amministratore non abilita l’invio dopo una prova email.</p>';
    $contact_state=(bool)get_option('gzav_contact_enabled');
    $contact_ready=(bool)get_privacy_policy_url() && is_email(get_option('admin_email'));
    echo '<form action="'.esc_url(admin_url('admin-post.php')).'" method="post">';
    echo '<input type="hidden" name="action" value="gzav_contact_control">';
    wp_nonce_field('gzav_contact_control','gzav_nonce');
    echo '<p><label><input type="checkbox" name="gzav_contact_enable" value="1" '.
         checked($contact_state,true,false).($contact_ready?'':' disabled').
         '> Abilita il modulo dopo aver pubblicato la privacy, verificato l’email amministratore e testato la consegna.</label></p>';
    submit_button('Salva attivazione contatti','secondary');
    echo '</form>';
    echo '<p>Google Login, newsletter, analytics, pubblicità, consenso cookie e pubblicazione automatica NON vengono attivati senza i relativi account, credenziali e verifiche.</p></div>';
}
function gzav_toggle_contact() {
    if (!current_user_can('manage_options') || !gzav_host_allowed()) wp_die('Non autorizzato');
    check_admin_referer('gzav_contact_control','gzav_nonce');
    $enable=!empty($_POST['gzav_contact_enable']);
    if ($enable && (!get_privacy_policy_url() || !is_email(get_option('admin_email')))) {
        wp_safe_redirect(admin_url('tools.php?page=genzone-site-setup&gzav_contact=blocked')); exit;
    }
    update_option('gzav_contact_enabled',$enable ? 1 : 0);
    wp_safe_redirect(admin_url('tools.php?page=genzone-site-setup&gzav_contact=updated')); exit;
}
add_action('admin_post_gzav_contact_control','gzav_toggle_contact');

function gzav_site_setup_menu() {
    if (gzav_host_allowed()) add_management_page('GENZONE — Allestimento',
       'GENZONE — Allestimento','manage_options','genzone-site-setup','gzav_site_setup_admin');
}
add_action('admin_menu','gzav_site_setup_menu');

function gzav_article_freshness($content) {
    if (is_admin() || is_feed() || !is_singular('post') ||
        !in_the_loop() || !is_main_query()) return $content;
    $post=get_post();
    if (!$post || $post->post_status!=='publish') return $content;
    $age=human_time_diff(get_post_time('U',true,$post),current_time('timestamp',true));
    return '<p class="gzav-article-age"><time datetime="'.esc_attr(get_the_date('c',$post)).
       '">Pubblicato '.esc_html($age).' fa</time></p>'.$content;
}
add_filter('the_content','gzav_article_freshness',12);

function gzav_site_style() {
    if (!gzav_host_allowed()) return;
    wp_register_style('gzav-magazine-home',false,array(),'17.2.0');
    wp_enqueue_style('gzav-magazine-home');
    $css='.gzav-home{--gz-f:#ff4fbc;--gz-l:#d9ff67;--gz-v:#5e24b3;max-width:1200px;margin:auto}'.
       '.gzav-main-title{font-size:clamp(2.4rem,7vw,5.2rem);line-height:1.02;font-weight:950;letter-spacing:-.05em}'.
       '.gzav-kicker{display:inline-block;background:#d9ff67;color:#261238;font-size:.75rem;letter-spacing:.15em;font-weight:900;border-radius:40px;padding:.35em .9em}'.
       '.gzav-deck{font-size:clamp(1.12rem,2vw,1.4rem);max-width:740px;line-height:1.6}'.
       '.gzav-section{margin:3rem 0}.gzav-section>h2{font-size:clamp(1.5rem,3vw,2.35rem);font-weight:900;border-left:6px solid var(--gz-f);padding-left:.7em}'.
       '.gzav-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:1.2rem;margin:1.5rem 0}'.
       '.gzav-story{border:1px solid #9c73af44;border-radius:16px;overflow:hidden;background:rgba(132,60,161,.09)}'.
       '.gzav-story a{display:block;text-decoration:none;color:inherit}.gzav-story h3{font-size:1.1rem;line-height:1.32;font-weight:850;margin:1rem}'.
       '.gzav-story-photo{aspect-ratio:16/10;overflow:hidden}.gzav-story-photo img{width:100%;height:100%;object-fit:cover;display:block}'.
       '.gzav-story-time{font-size:.8rem;opacity:.8;margin:.4rem 1rem 1rem}.gzav-hub-links{display:flex;flex-wrap:wrap;gap:.6rem;margin:1rem 0}'.
       '.gzav-hub-links a{background:#341a52;color:#fff!important;border:1px solid #fd55c9;border-radius:999px;padding:.55em 1em;font-weight:750;text-decoration:none}'.
       '.gzav-empty{padding:1.5rem;border-left:4px solid #ff4fbc;background:rgba(132,60,161,.09);border-radius:12px}'.
       '.gzav-article-age{font-size:.79em;opacity:.8;letter-spacing:.02em;font-weight:700;margin:.8em 0 1.7em}.gzav-widget{margin:1.4rem 0}.gzav-contact{max-width:620px}.gzav-contact label{display:block;font-weight:650}'.
       '.gzav-contact input:not([type=checkbox]),.gzav-contact textarea{display:block;width:100%;max-width:100%;padding:.75em;margin:.5em 0;border:1px solid #977ca7;border-radius:9px}'.
       '.gzav-contact button{background:#d9ff67;color:#251537;padding:.8em 1.5em;font-weight:900;border:0;border-radius:12px}'.
       '.gzav-honeypot{position:absolute!important;left:-10000px!important;max-height:0;opacity:0}'.
       '@media(max-width:680px){.gzav-grid{grid-template-columns:1fr 1fr;gap:.7rem}.gzav-story h3{font-size:.95rem}}'.
       '@media(max-width:440px){.gzav-grid{grid-template-columns:1fr}}';
    wp_add_inline_style('gzav-magazine-home',$css);
}
add_action('wp_enqueue_scripts','gzav_site_style',90);
