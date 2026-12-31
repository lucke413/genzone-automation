<?php
/**
 * Plugin Name: GENZONE V18.3 — Affiliazioni Amazon contestuali
 * Description: Collegamenti Amazon controllati e widget fashion con tracking affiliato configurato dal titolare.
 * Version: 18.9.4
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url('/'),PHP_URL_HOST),array('genzone.altervista.org','genzone-test.local'),true)) { return; }

/**
 * Amazon.it tracking IDs are issued by Amazon, not invented by GENZONE.
 * A URL created in AlterVista > Guadagna > Programma Affiliazione Amazon > Cerca
 * may be pasted to EXTRACT its tag (do not paste the Acquista link with gz-blog-21).
 */
function gz183_extract_tag($raw) {
    $raw=trim((string)$raw);
    if ($raw==='' || strlen($raw)>600) return '';
    if (strpos($raw,'://')!==false) {
        $parts=wp_parse_url($raw);
        if (!is_array($parts) || strtolower((string)($parts['scheme']??''))!=='https' ||
            !in_array(strtolower((string)($parts['host']??'')),array('amazon.it','www.amazon.it'),true)) return '';
        parse_str((string)($parts['query']??''),$params);
        $raw=is_string($params['tag']??null)?$params['tag']:'';
    }
    $raw=strtolower(trim($raw));
    // Amazon.it uses partner tags suffixed -21. Deny AlterVista's test "Acquista" tag.
    if ($raw==='gz-blog-21' || !preg_match('/^[a-z0-9][a-z0-9-]{2,35}-21$/D',$raw)) return '';
    return $raw;
}
function gz183_tag() {
    if (get_option('gz183_affiliate_active','no')!=='yes') return '';
    return gz183_extract_tag(get_option('gz16_amazon_affiliate_tag',''));
}
function gz183_affiliate_url($term,$asin='') {
    $tag=gz183_tag();
    if ($tag==='') return '';
    $asin=strtoupper(trim((string)$asin));
    if ($asin!=='' && preg_match('/^[A-Z0-9]{10}$/D',$asin))
        return 'https://www.amazon.it/dp/'.rawurlencode($asin).'?tag='.rawurlencode($tag);
    if (!is_string($term) || trim($term)==='' || strlen($term)>130) return '';
    // Amazon search landing pages are NOT falsely described as product-detail pages.
    return 'https://www.amazon.it/s?k='.rawurlencode(trim($term)).'&tag='.rawurlencode($tag);
}
/** Deliberately whitelisted editorial context, NOT "any trending celebrity". */
function gz183_suggestions($slug,$title='',$category_slugs=array()) {
    $slug=sanitize_title((string)$slug);
    $text=remove_accents(strtolower(wp_strip_all_tags((string)$title)));
    $category_slugs=array_map('sanitize_title',(array)$category_slugs);
    $fashion=(bool)array_intersect($category_slugs,array('moda','fashion','moda-beauty'));
    $beauty=(bool)array_intersect($category_slugs,array('beauty','moda-beauty'));
    $books=(bool)array_intersect($category_slugs,array('libri','booktok','cultura','lifestyle','manga-libri'));
    $games=(bool)array_intersect($category_slugs,array('gaming','game-tech','gaming-tech','tecnologia'));
    $gifts=(bool)array_intersect($category_slugs,array('lifestyle','shopping','natale','idee-regalo'));
    $item=static function($label,$query,$reason,$asin='') {
        return array('label'=>$label,'query'=>$query,'reason'=>$reason,'asin'=>$asin);
    };

    if ($fashion && strpos($slug,'etichette-lavaggio')!==false)
        return array($item('Sacchetti per lavaggio delicato','sacchetti rete lavaggio delicato','Per proteggere i capi durante il lavaggio'));
    if (preg_match('/spotify.*qualita.audio|qualita.audio.*cuffie/u',$slug))
        return array($item('Cuffie per ascoltare musica','cuffie audio musica','Confronta comfort e caratteristiche audio'));
    if ($games && strpos($slug,'ps5-accessibilita')!==false)
        return array($item('Controller accessibile PS5','PlayStation Access controller PS5','Verifica compatibilità ed esigenze di accessibilità'));
    if (($fashion || strpos($slug,'moda-inverno')!==false || strpos($slug,'cozy-chic')!==false) &&
        preg_match('/(cappott|magli|cardigan|outfit|cozy|stival|abbigliament|streetwear)/u',$slug.' '.$text)) {
        if (preg_match('/(abito|vestit|stival)/u',$slug.' '.$text))
            return array($item('Abiti in maglia','abito in maglia donna inverno','Per comporre un look cozy'),
                         $item('Cappotti e stivali','cappotto donna inverno','Per trovare alternative al look dell’articolo'));
        return array($item('Maglieria cozy','maglione donna oversize inverno','Per sperimentare con i capi citati'),
                     $item('Cardigan e accessori','cardigan donna inverno','Per completare il look senza seguire un outfit identico'));
    }
    if ($beauty && preg_match('/(?:pao|barattolino|periodo.dopo|scadenza)/u',$slug.' '.$text))
        return array($item('Trousse per cosmetici','trousse per cosmetici','Per organizzare i prodotti citati'));
    if (($beauty || strpos($slug,'pinterest-beauty')!==false) &&
        preg_match('/(beauty|trucco|makeup|ombretto|gloss|manicure|smalt|pinterest)/u',$slug.' '.$text)) {
        return array($item('Ombretti color ghiaccio','palette ombretti azzurro chiaro','Per ispirarti alla tendenza descritta'),
                     $item('Smalti per nail art','smalti nail art azzurro argento','Per creare una manicure personale'));
    }
    if (($books || strpos($slug,'booktok')!==false) &&
        preg_match('/fourth-wing|fourth wing/u',$slug.' '.$text)) {
        return array($item('Fourth Wing di Rebecca Yarros','Fourth Wing Rebecca Yarros libro edizione italiana','Il romanzo citato nella notizia'));
    }
    if (($games || strpos($slug,'nintendo-switch-2')!==false) &&
        preg_match('/nintendo.switch.2/u',$slug.' '.$text) &&
        !preg_match('/tour|tappe.gratuite/u',$slug)) {
        // ASIN confirmed against the Amazon.it Nintendo Switch 2 detail page.
        return array($item('Nintendo Switch 2 — console','Nintendo Switch 2','La console di cui parla l’articolo','B0F2J4SYJ2'),
                     $item('Custodie per Switch 2','custodia protezione Nintendo Switch 2','Accessori da confrontare per compatibilità'));
    }
    if (($games || strpos($slug,'playstation-plus')!==false) &&
        preg_match('/playstation.plus|playstation plus/u',$slug.' '.$text) &&
        preg_match('/(giochi|catalogo|controller|ps5)/u',$slug.' '.$text)) {
        return array($item('Controller compatibili con PS5','controller DualSense PS5 originale',
            'Accessorio per chi gioca su PlayStation 5'));
    }
    if (($gifts || strpos($slug,'regali-natale')!==false) &&
        preg_match('/(regal|natale|scrapbook|album.fotograf)/u',$slug.' '.$text)) {
        return array($item('Album fotografici fai da te','album fotografico fai da te scrapbooking',
                     'Una delle idee regalo personali citate'),
                     $item('Kit per regali creativi','kit scrapbooking regalo creativo',
                     'Per personalizzare un regalo senza acquistare un prodotto predefinito'));
    }
    return array();
}
/** Expand coverage only when a specific article topic AND its actual body support the suggestion.
 * No generated ASINs, third-party price lookup, generic celebrity merchandise or inferred endorsement.
 * Search links describe a selection, never an asserted exact available item. */
function gz183_contextual_suggestions($slug,$title,$body,$terms) {
    $topic=remove_accents(strtolower(wp_strip_all_tags((string)$title).' '.str_replace('-',' ',(string)$slug)));
    $body=remove_accents(strtolower(html_entity_decode(wp_strip_all_tags((string)$body),ENT_QUOTES|ENT_HTML5,'UTF-8')));
    if(trim($body)==='' || preg_match('~\b(?:lutt[oi]|morte|morto|morta|decedut\w*|malatti\w*|bullism\w*|cyberbullism\w*|suicid\w*|violent\w*|violenz\w*|abuso|truff\w*|arrest\w*|incident\w*|diagnos\w*|dipendenz\w*|disturb\w*|dimagr\w*|dieta|minoren\w*|infortun\w*|ricover\w*|discriminazion\w*|accus\w*)\b~iu',$topic))return array();
    // [categories, topic trigger, evidence in article (also a safe inline match),
    // label, specific Amazon search, editorial explanation].
    $rules=array(
      array(array('moda','fashion','moda-beauty'),'~\b(?:sneakers?|scarpe da ginnastica|streetwear)\b~iu','~\b(?:sneakers?|scarpe da ginnastica)\b~iu','Sneakers','sneakers casual streetwear','Per confrontare modelli nello stile trattato.'),
      array(array('moda','fashion','moda-beauty'),'~\b(?:bors[ae]|tracoll[ae]|accessori)\b~iu','~\b(?:bors[ae] a tracolla|tracoll[ae]|bors[ae])\b~iu','Borse e tracolle','borse a tracolla moda','Per esplorare gli accessori descritti.'),
      array(array('moda','fashion','moda-beauty'),'~\b(?:denim|jeans)\b~iu','~\b(?:denim|jeans)\b~iu','Capi in denim','jeans denim moda','Per confrontare tagli e materiali.'),
      array(array('moda','fashion','moda-beauty'),'~\b(?:giacca|giacche|blazer)\b~iu','~\b(?:giacch[ae]|blazer)\b~iu','Giacche e blazer','blazer giacca moda','Per trovare alternative al capo di cui si parla.'),
      array(array('moda','fashion','moda-beauty'),'~\b(?:sashiko|boro|ricamo|rammendo)\b~iu','~\b(?:sashiko|rammendo|ricam\w*)\b~iu','Materiali per il ricamo e rammendo','kit ricamo sashiko aghi filo','Per sperimentare la tecnica descritta.'),
      array(array('moda','fashion','moda-beauty','lifestyle','manga-libri','quiz-curiosita'),'~\b(?:quilt|patchwork)\b~iu','~\b(?:quilt|patchwork)\b~iu','Materiali per il patchwork','kit patchwork tessuti cotone','Per provare a realizzare i motivi illustrati.'),
      array(array('moda','fashion','moda-beauty'),'~\b(?:sartoria|modellistica|vionnet|taglio sbieco)\b~iu','~\b(?:sbieco|sartoria|modellistica)\b~iu','Manuali di modellistica e sartoria','libri modellistica sartoriale taglio sbieco','Per approfondire la tecnica di costruzione dei capi.'),
      array(array('beauty','moda-beauty','moda'),'~\b(?:pennell\w*|make up|makeup|trucco)\b~iu','~\b(?:pennell\w* (?:per|da|del) trucco|pennell\w*)\b~iu','Pennelli da trucco','set pennelli trucco','Per confrontare gli strumenti descritti, senza promesse sui risultati.'),
      array(array('beauty','moda-beauty'),'~\b(?:manicure|nail art|smalt\w*)\b~iu','~\b(?:manicure|nail art|smalt\w*)\b~iu','Accessori per nail art','accessori nail art manicure smalti','Per confrontare materiali e colori della tendenza.'),
      array(array('beauty','moda-beauty'),'~\b(?:rossett\w*|gloss|labbra)\b~iu','~\b(?:rossett\w*|gloss)\b~iu','Rossetti e gloss','rossetti gloss labbra','Per esplorare le texture e i colori trattati.'),
      array(array('beauty','moda-beauty','lifestyle'),'~\b(?:profum\w*|fragranze)\b~iu','~\b(?:profum\w*|fragranze)\b~iu','Libri sulla profumeria','libri profumi storia profumeria','Per approfondire la cultura delle fragranze; non è il profumo di una celebrità.'),
      array(array('musica','trend-viral','people-gossip','cinema-tv'),'~\b(?:vinil\w*|giradischi)\b~iu','~\b(?:vinil\w*|giradischi)\b~iu','Accessori per vinili','accessori cura dischi vinile','Per chi vuole esplorare il formato musicale raccontato.'),
      array(array('musica','trend-viral','people-gossip','cinema-tv','game-tech'),'~\b(?:cuffi\w*|auricolar\w*|audio)\b~iu','~\b(?:cuffi\w*|auricolar\w*)\b~iu','Cuffie per la musica','cuffie audio ascolto musica','Per confrontare caratteristiche e comfort.'),
      array(array('musica','reality-talent','lifestyle','trend-viral'),'~\b(?:chitarr\w*|ukulele|strumenti musicali)\b~iu','~\b(?:chitarr\w*|ukulele)\b~iu','Accessori per strumenti a corda','accessori chitarra ukulele accordatore','Per approfondire lo strumento trattato.'),
      array(array('reality-talent','cinema-tv','lifestyle'),'~\b(?:masterchef|bake off|ricett\w*|pasticcer\w*|cucin\w*)\b~iu','~\b(?:stampi (?:per|da) (?:tort\w*|dolc\w*)|stampo|bilancia da cucina|frusta|spatola)\b~iu','Utensili da cucina e pasticceria','utensili cucina pasticceria stampi fruste','Per chi vuole cimentarsi con la tecnica culinaria raccontata.'),
      array(array('reality-talent','cinema-tv','musica','lifestyle'),'~\b(?:danza|ballo|coreografi\w*)\b~iu','~\b(?:scarp\w* da ballo|scarp\w* da danza|scarpette da danza)\b~iu','Calzature per danza','scarpe danza ballo','Per confrontare le calzature specifiche, senza attribuirle ai concorrenti.'),
      array(array('game-tech','gaming','gaming-tech','trend-viral'),'~\b(?:ps5|playstation 5|dualsense)\b~iu','~\b(?:ps5|playstation 5|dualsense)\b~iu','Accessori PlayStation 5','accessori compatibili PlayStation 5 DualSense','Per esplorare accessori per la piattaforma; verifica la compatibilità.'),
      array(array('game-tech','gaming','gaming-tech','trend-viral'),'~\b(?:game boy|retrogaming|retro gaming)\b~iu','~\b(?:game boy|retrogaming|retro gaming)\b~iu','Guide sul retrogaming','libri storia videogiochi retrogaming Game Boy','Per conoscere meglio la storia del dispositivo, senza prometterne la disponibilità.'),
      array(array('game-tech','gaming','gaming-tech','trend-viral','lifestyle'),'~\b(?:creator|video|fotografia|fotograf\w*|streaming)\b~iu','~\b(?:treppied\w*|cavallett\w*|ring light)\b~iu','Supporti per riprese e foto','treppiede smartphone supporto video','Per confrontare gli strumenti effettivamente citati.'),
      array(array('game-tech','gaming','gaming-tech','trend-viral','lifestyle'),'~\b(?:creator|podcast|streaming|video|registrazion\w*)\b~iu','~\b(?:microfon\w*|microfono usb)\b~iu','Microfoni per registrazioni','microfono usb registrazioni podcast','Per esplorare l’attrezzatura menzionata.'),
      array(array('manga-libri','libri','booktok','lifestyle','quiz-curiosita'),'~\b(?:manga|fumett\w*)\b~iu','~\b(?:manga|fumett\w*)\b~iu','Manga e fumetti in italiano','manga fumetti edizioni italiane','Per esplorare le letture affini al tema, non una specifica edizione non verificata.'),
      array(array('manga-libri','libri','booktok','lifestyle','quiz-curiosita'),'~\b(?:ex libris|segnalibr\w*|biblioteca personale)\b~iu','~\b(?:ex libris|segnalibr\w*)\b~iu','Ex libris e segnalibri','timbri ex libris segnalibri','Per personalizzare o organizzare la propria biblioteca.'),
      array(array('manga-libri','libri','booktok','lifestyle','quiz-curiosita','cinema-tv'),'~\b(?:zootropio|animazione|stop motion)\b~iu','~\b(?:zootropio|stop motion)\b~iu','Libri sull’animazione','libri storia animazione stop motion','Per approfondire i principi dell’animazione descritti.'),
      array(array('manga-libri','libri','booktok','lifestyle','quiz-curiosita','moda'),'~\b(?:cianotipia|cyanotype)\b~iu','~\b(?:cianotipia|cyanotype)\b~iu','Guide sulla cianotipia','libri guida cianotipia fotografia','Per approfondire il procedimento fotografico.'),
      array(array('lifestyle','manga-libri','quiz-curiosita','moda'),'~\b(?:telaio|tessitura|jacquard)\b~iu','~\b(?:tessitura|telaio|jacquard)\b~iu','Manuali sulla tessitura','libri tessitura telaio jacquard','Per conoscere la tecnica tessile trattata.'),
      // Fix8: specific products actually named in the article body.
      array(array('game-tech','gaming','gaming-tech','trend-viral','lifestyle'),'~\b(?:iphone|smartphone|galaxy|pixel)\b~iu','~\b(?:iphone|smartphone|galaxy|pixel)\b~iu','Accessori per smartphone','accessori smartphone cover caricatore','Per confrontare accessori per il dispositivo citato; verifica il modello.'),
      array(array('game-tech','gaming','gaming-tech','trend-viral'),'~\b(?:nintendo switch|switch 2|console)\b~iu','~\b(?:nintendo switch|switch 2|console)\b~iu','Accessori per console','accessori console controller custodia','Per esplorare accessori per la console citata; verifica la compatibilità.'),
      array(array('musica','people-gossip','cinema-tv','trend-viral'),'~\b(?:album|disco|vinile)\b~iu','~\b(?:vinile|lp)\b~iu','Vinili e dischi','vinili lp musica','Per cercare edizioni in vinile affini al tema.'),
      array(array('manga-libri','libri','booktok','cinema-tv','people-gossip'),'~\b(?:libro|romanzo|volume)\b~iu','~\b(?:libro|romanzo)\b~iu','Libri e romanzi','libri romanzi bestseller italiani','Per esplorare letture affini; verifica edizione e autore.')
    );
    $terms=array_map('sanitize_title',(array)$terms);
    $out=array();
    foreach($rules as $rule) {
        if(!array_intersect($terms,$rule[0])||!preg_match($rule[1],$topic)||!preg_match($rule[2],$body))continue;
        // For related reading/accessories (rather than the object itself),
        // use the explicit labelled end-of-story recommendation, not a misleading
        // hyperlink on the object's name.
        $related=array('kit ricamo sashiko aghi filo','kit patchwork tessuti cotone',
            'libri modellistica sartoriale taglio sbieco','libri profumi storia profumeria',
            'accessori cura dischi vinile','accessori chitarra ukulele accordatore',
            'accessori compatibili PlayStation 5 DualSense','libri storia videogiochi retrogaming Game Boy',
            'libri storia animazione stop motion','libri guida cianotipia fotografia',
            'libri tessitura telaio jacquard');
        $out[]=array('label'=>$rule[3],'query'=>$rule[4],'reason'=>$rule[5],'asin'=>'',
            'pattern'=>in_array($rule[4],$related,true)?'':$rule[2],'evidence_pattern'=>$rule[2]);
    }
    return $out;
}

function gz183_norm_text($text) {
    $text=remove_accents(strtolower(html_entity_decode((string)$text,ENT_QUOTES|ENT_HTML5,'UTF-8')));
    $text=preg_replace('~[^a-z0-9]+~u',' ',$text);
    return ' '.trim(preg_replace('~\s+~',' ',$text)).' ';
}
function gz183_name_in_text($name,$text) {
    $needle=trim(gz183_norm_text($name));
    if ($needle==='' || strlen($needle)<3) return false;
    return strpos(gz183_norm_text($text),' '.$needle.' ')!==false;
}

/**
 * Definitive specific-product gate (18/12). The stored meta is trusted
 * only when it renders a SPECIFIC search for the product cited in the
 * article body. Live failure this kills: album "Amateur" by Cesare
 * Cremonini stored as name=Amateur/search_term=Amateur, rendered as
 * Amazon k=Amateur (bare ambiguous word, no creator, no category).
 * Rules: name occurs in the BODY (never title-only, so no query is
 * ever derived from a mangled title); search_term contains every name
 * token in order, has >=2 tokens, and a one-token name needs >=3
 * tokens (creator + name + category). No URL/price/ASIN in the term.
 * Invalid meta returns no spec at all: a generic contextual box must
 * never mask a cited product whose specific box failed.
 */
function gz183_specific_spec($named,$title,$body) {
    if (!is_array($named) || empty($named['name']) || empty($named['search_term']) ||
        !is_string($named['name']) || !is_string($named['search_term'])) return null;
    $name=trim(preg_replace('~\s+~',' ',$named['name']));
    $term=trim(preg_replace('~\s+~',' ',$named['search_term']));
    if (strlen($name)<3 || strlen($name)>80 || strlen($term)>130 ||
        preg_match('~https?://|[<>\x{20AC}$\x{00A3}]~u',$name.$term)) return null;
    $name_tokens=array_values(array_filter(explode(' ',trim(gz183_norm_text($name)))));
    $term_tokens=array_values(array_filter(explode(' ',trim(gz183_norm_text($term)))));
    if (!$name_tokens || count($term_tokens)<2) return null;
    $exact_pre=!(isset($named['exact_available'])&&$named['exact_available']===false)&&!(isset($named['search_match'])&&$named['search_match']===false);
    if ($exact_pre && count($name_tokens)===1 && count($term_tokens)<3) return null;
    // Every cited-name token must survive in the term, in order.
    if ($exact_pre && strpos(' '.implode(' ',$term_tokens).' ',
               ' '.implode(' ',$name_tokens).' ')===false) return null;
    $generic=array('amateur','live','tour','album','libro','romanzo','manga',
        'fumetto','gioco','videogioco','film','bestseller','nuovo','nuova',
        'edizione','speciale','forever','official','ufficiale','collection');
    $distinctive=array_diff($term_tokens,$generic);
    if (count($distinctive)<2 && !(count($term_tokens)>=3 && $distinctive)) return null;
    if (!gz183_name_in_text($name,wp_strip_all_tags((string)$body))) return null;
    $exact=!(isset($named['exact_available'])&&$named['exact_available']===false)
        && !(isset($named['search_match'])&&$named['search_match']===false);
    $brand=trim((string)($named['brand']??$named['creator']??''));
    $generic_category=trim((string)($named['generic_category']??''));
    if($generic_category==='' && preg_match('~scarpe|sneakers~iu',(string)($named['category']??''))) $generic_category='scarpe';
    if(!$exact && $brand!=='' && $generic_category!==''){
        $generic=trim($generic_category.' '.$brand);
        return array('label'=>$generic,'inline_label'=>$brand,'query'=>$generic,
            'reason'=>'Scopri una selezione di '.$generic.' su Amazon e confronta modelli e disponibilità.',
            'asin'=>'','pattern'=>'','evidence_pattern'=>'','specific'=>true,'generic'=>true);
    }
    return array('label'=>$name,'inline_label'=>$name,'query'=>$term,
        'reason'=>!empty($named['description'])&&strlen((string)$named['description'])>=40?(string)$named['description']:'Verifica edizione, formato e disponibilità su Amazon prima dell’acquisto.',
        'asin'=>'','pattern'=>'','evidence_pattern'=>'','specific'=>true);
}
function gz183_for_post($post) {
    if (!$post instanceof WP_Post || !in_array($post->post_status,array('publish','future'),true) || $post->post_type!=='post') return array();
    $terms=wp_get_post_terms($post->ID,'category',array('fields'=>'slugs'));
    if (is_wp_error($terms)) $terms=array();
    // Suppress commercial insertions on sensitive news and personal hardship.
    $topic=remove_accents(strtolower($post->post_title.' '.str_replace('-',' ',$post->post_name)));
    if(preg_match('~\b(?:lutt[oi]|morte|morto|morta|decedut\w*|malatti\w*|bullism\w*|cyberbullism\w*|suicid\w*|violent\w*|violenz\w*|abuso|truff\w*|arrest\w*|incident\w*|diagnos\w*|dipendenz\w*|disturb\w*|dimagr\w*|dieta|minoren\w*|infortun\w*|ricover\w*|discriminazion\w*|accus\w*)\b~iu',$topic))return array();
    // Fix10: specific product named by the article (stored by the Bridge
    // from the approved dossier). Search link only, never invented ASIN/price;
    // same disclosure/rel sponsored rendering as every other spec.
    $named=json_decode((string)get_post_meta($post->ID,'_gzbr_product',true),true);
    if (is_array($named) && (!empty($named['name']) || !empty($named['search_term']))) {
        $spec=gz183_specific_spec($named,$post->post_title,(string)$post->post_content);
        // Cited product present: specific box or NO box. Never fall
        // through to a generic contextual/sidebar-style suggestion
        // that would mask the failed specific query in audits.
        return $spec ? array($spec) : array();
    }
    // Definitive rule (Luca, 18/12, Napoli case): NO box when no
    // product is cited exactly in the article body. The old
    // contextual/suggestion fallback invented a box from slug, title
    // or category (jeans, sneakers, generic accessories) on articles
    // that cite no product at all: that box leads nowhere inherent
    // to the article. Specific cited product above, or nothing.
    return array();
}
function gz183_disclosure() {
    return 'In qualità di Affiliato Amazon, GenZone riceve un guadagno dagli acquisti idonei.';
}
function gz183_link($spec,$css_class='gz183-buy-link') {
    if (!is_array($spec) || !isset($spec['label'],$spec['query'],$spec['reason'])) return '';
    $url=gz183_affiliate_url($spec['query'],$spec['asin']??'');
    if ($url==='') return '';
    $direct=!empty($spec['asin']);
    return '<a class="'.esc_attr($css_class).'" href="'.esc_url($url).
       '" rel="nofollow sponsored noopener noreferrer" target="_blank" aria-label="'.
       esc_attr(($direct?'Visualizza':'Cerca').' '.(string)$spec['label'].' su Amazon').'">'.
       '<span>'.esc_html($spec['label']).'</span><small>'.esc_html($spec['reason']).'</small>'.
       '<strong>'.($direct?'Vedi su Amazon':'Cerca su Amazon').' ↗</strong><small class="gz183-affiliate-note'.($css_class==='gz183-buy-link'?' gz183-article-note':'').'">Link affiliato</small></a>';
}
/**
 * Match only a product actually mentioned in the paragraph. No keyword stuffing:
 * if the article does not identify the product in its body, use the end-of-article box.
 */
function gz183_product_paragraph_pattern($spec) {
    if(!empty($spec['pattern'])&&is_string($spec['pattern']))return $spec['pattern'];
    if(!empty($spec['inline_label']))return '/'.preg_quote($spec['inline_label'],'/').'/iu';
    if(!empty($spec['label']))return '/'.preg_quote($spec['label'],'/').'/iu';
    $patterns=array(
      'sacchetti rete lavaggio delicato'=>'~\\b(?:sacchett\\w*|lavaggio delicato)\\b~iu',
      'trousse per cosmetici'=>'~\btrousse\b~iu',
      'cuffie audio musica'=>'~\\bcuffi\\w*\\b~iu',
      'PlayStation Access controller PS5'=>'~\\b(?:controller|access)\\b~iu',
      'abito in maglia donna inverno'=>'~\b(?:abit[oi]|vestit[oi])\b.{0,32}\bmaglia\b~iu',
      'cappotto donna inverno'=>'~\b(?:cappott\w*|stival\w*)\b~iu',
      'maglione donna oversize inverno'=>'~\b(?:maglion\w*|maglieria|pullover|maglia)\b~iu',
      'cardigan donna inverno'=>'~\bcardigan\b~iu',
      'palette ombretti azzurro chiaro'=>'~\b(?:ombret\w*|palette)\b~iu',
      'smalti nail art azzurro argento'=>'~\b(?:smalt\w*|manicure|nail[\s-]?art)\b~iu',
      'Fourth Wing Rebecca Yarros libro edizione italiana'=>'~\bfourth[\s-]+wing\b~iu',
      'Nintendo Switch 2'=>'~\b(?:nintendo\s+)?switch\s*2\b~iu',
      'custodia protezione Nintendo Switch 2'=>'~\b(?:custodi\w*|cover|protezione)\b.{0,65}\b(?:switch|console)\b~iu',
      'controller DualSense PS5 originale'=>'~\b(?:controller|dualsense|gamepad|joypad)\b~iu',
      'album fotografico fai da te scrapbooking'=>'~\b(?:album|fotografi\w*)\b~iu',
      'kit scrapbooking regalo creativo'=>'~\b(?:scrapbook\w*|kit.{0,30}creativ\w*)\b~iu'
    );
    if (!empty($spec['specific']) && !empty($spec['label'])) {
        // 23/12 Luca: inline hyperlink on the FIRST natural exact-name
        // occurrence in a paragraph, not only the end box/reference.
        return '~\\b'.preg_quote((string)$spec['label'],'~').'\\b~iu';
    }
    return $patterns[(string)($spec['query']??'')]??'';
}
/** Avoid inserting an aside inside a quote, list item, caption or embedded player. */
function gz183_safe_paragraph_parent($html,$offset) {
    $prefix=substr($html,0,$offset);
    preg_match_all('~</?([a-z][a-z0-9:-]*)\b[^>]*>~i',$prefix,$tags,PREG_SET_ORDER);
    $depth=array();
    foreach ($tags as $match) {
        $name=strtolower($match[1]);
        if (in_array($name,array('br','hr','img','input','meta','link','source','track','wbr'),true) ||
            preg_match('~/\s*>$~',$match[0])) continue;
        $is_close=(substr($match[0],1)==='/');
        $depth[$name]=max(0,($depth[$name]??0)+($is_close?-1:1));
    }
    foreach (array('blockquote','figure','figcaption','li','a','pre','code','table',
                   'script','style','form','button') as $blocked) {
        if (($depth[$blocked]??0)>0) return false;
    }
    return true;
}
function gz183_article_affiliate_box($specs,$inline=false) {
    $links='';
    foreach ($specs as $spec) $links.=gz183_link($spec);
    if ($links==='') return '';
    $class='gz183-auto-affiliate'.($inline?' gz183-inline-affiliate':'');
    $specific=false;foreach ($specs as $spec) if (!empty($spec['specific'])) $specific=true;
    $title='Pubblicità';
    $intro='Scopri una selezione su Amazon e confronta modelli e disponibilità.';
    return '<aside class="'.esc_attr($class).'" data-gz183-box="'.($specific?'specific':'contextual').'" aria-label="Pubblicità">'.
        '<span class="gz183-kicker">Pubblicità</span><h2>'.esc_html($title).'</h2>'.
        '<p>'.esc_html($intro).'</p><p class="gz183-disclosure">'.esc_html(gz183_disclosure()).'</p><div class="gz183-product-links">'.$links.'</div></aside>';
}
function gz183_auto_box($content) {
    if (is_admin() || is_feed() || !is_singular('post') || !in_the_loop() ||
        !is_main_query() || gz183_tag()==='') return $content;
    $post=get_post(get_the_ID());
    if (!$post || get_post_meta($post->ID,'_gz183_disable_amazon',true)==='yes') return $content;
    // Never duplicate an existing manual affiliate product/shortcode in the article.
    if (strpos($content,'gz183-auto-affiliate')!==false ||
        stripos($content,'[gz_amazon_pick')!==false ||
        preg_match('~href=["\x27][^"\x27]*https?://(?:www\.)?amazon\.it/~i',$content)) return $content;
    $specs=gz183_for_post($post);
    if (!$specs) return $content;

    // Find all replacements against the original HTML. Apply in descending
    // order so inserting an anchor never changes later offsets or parent checks.
    $edits=array();
    $paragraphs=array();
    preg_match_all('~<p\b[^>]*>(.*?)</p\s*>~is',$content,$blocks,PREG_SET_ORDER|PREG_OFFSET_CAPTURE);
    foreach ($blocks as $block) {
        foreach (preg_split('~(<[^>]+>)~',$block[1][0],-1,PREG_SPLIT_OFFSET_CAPTURE|PREG_SPLIT_NO_EMPTY) as $part) {
            $offset=$block[1][1]+$part[1];
            if (!gz183_safe_paragraph_parent($content,$offset)) continue;
            $paragraphs[]=array($part[0],$offset);
        }
    }
    foreach ($specs as $spec) {
        $pattern=gz183_product_paragraph_pattern($spec);
        $url=gz183_affiliate_url($spec['query'],$spec['asin']??'');
        if ($pattern==='' || $url==='') continue;
        foreach ($paragraphs as $paragraph) {
            $body=$paragraph[0];
            if (!preg_match_all($pattern,$body,$matches,PREG_OFFSET_CAPTURE)) continue;
            foreach ($matches[0] as $match) {
                $word=$match[0];$offset=$paragraph[1]+$match[1];$length=strlen($word);
                if (strpos($word,'&')!==false || strpos($word,';')!==false) continue;
                $overlap=false;
                foreach ($edits as $edit) {
                    if ($offset<$edit['offset']+$edit['length'] && $offset+$length>$edit['offset']) {$overlap=true;break;}
                }
                if ($overlap) continue;
                $label=empty($spec['asin'])?'Cerca su Amazon (link affiliato)':'Vedi su Amazon (link affiliato)';
                $link='<a class="gz183-context-link gz-amazon-inline" href="'.esc_url($url).'" rel="nofollow sponsored noopener noreferrer" target="_blank" title="'.esc_attr($label).'">'.$word.'</a> <small class="gz183-affiliate-note gz183-article-note">(link affiliato)</small>';
                $edits[]=array('offset'=>$offset,'length'=>$length,'link'=>$link);
                break 2;
            }
        }
    }
    usort($edits,static function($a,$b){return $b['offset']<=>$a['offset'];});
    foreach ($edits as $edit) $content=substr_replace($content,$edit['link'],$edit['offset'],$edit['length']);
    // 30/12 Luca: NO forced final reference paragraph (tangential bug,
    // e.g. Spotify "Stai ascoltando"). Box mid-article, right after the
    // paragraph that cites the exact product; fallback middle paragraph.
    $box=gz183_article_affiliate_box($specs,false);
    $box=str_replace('gz183-auto-affiliate','gz183-auto-affiliate gz-amazon-box',$box);
    preg_match_all('~</p\s*>~i',$content,$ends,PREG_OFFSET_CAPTURE);
    $positions=array_map(static function($m){return $m[1]+strlen($m[0]);},$ends[0]);
    if ($positions) {
        $label=(string)($specs[0]['inline_label']??$specs[0]['label']??'');
        $at=null;
        foreach ($positions as $i=>$pos) {
            $start=$i===0?0:$positions[$i-1];
            $para=substr($content,$start,$pos-$start);
            if ($label!=='' && gz183_name_in_text($label,wp_strip_all_tags($para))
                && $i<count($positions)-1) { $at=$pos; break; }
        }
        if ($at===null) $at=$positions[max(0,intdiv(count($positions),2)-1)];
        $content=substr_replace($content,$box,$at,0);
    } else {
        $content.=$box;
    }
    return $content;
}
add_filter('the_content','gz183_auto_box',18);
function gz183_widget_lookbook($html) {
    // The affiliate tag lives ONLY in the WordPress option saved by the
    // owner (never hardcoded in source, never printed). Inactive or
    // invalid option = no shopping links at all, no substitution.
    if (gz183_tag()==='') return '';
    // Napoli rule (18/12): the generic fashion lookbook must not ride
    // on articles that are not fashion/beauty. On a sports/news post
    // (Napoli in ritiro, Napoli-Fiorentina) sneakers/bags/makeup boxes
    // lead nowhere inherent to the article. Homepage and fashion/
    // beauty articles keep the widget.
    if (is_single()) {
        $cats=wp_get_post_terms(get_the_ID(),'category',array('fields'=>'slugs'));
        if (is_wp_error($cats)) $cats=array();
        if (!array_intersect(array_map('sanitize_title',(array)$cats),
                array('moda','fashion','moda-beauty','beauty'))) return '';
    }

    $sets=array(
      'Streetwear'=>array(
        array('label'=>'Sneakers casual','query'=>'sneakers streetwear donna','reason'=>'Per uno stile urbano'),
        array('label'=>'Borse a tracolla','query'=>'borsa a tracolla casual donna','reason'=>'Accessori da abbinare')),
      'Cozy'=>array(
        array('label'=>'Abiti in maglia','query'=>'abito in maglia donna inverno','reason'=>'Per un look caldo e comodo'),
        array('label'=>'Cardigan oversize','query'=>'cardigan oversize donna','reason'=>'Per giocare con gli strati')),
      'Party'=>array(
        array('label'=>'Accessori da sera','query'=>'borsa piccola elegante donna','reason'=>'Un dettaglio per uscire'),
        array('label'=>'Orecchini eleganti','query'=>'orecchini eleganti donna','reason'=>'Per completare il look')),
      'Beauty'=>array(
        array('label'=>'Palette ombretti','query'=>'palette ombretti azzurro','reason'=>'Per provare il trend ghiaccio'),
        array('label'=>'Smalti creativi','query'=>'smalti nail art','reason'=>'Per personalizzare la manicure'))
    );
    $out='<section class="gz183-lookbook-shopping" aria-label="Crea la tua Moda">'.
      '<h2>Crea la tua Moda <span>✦</span></h2><p>Scegli uno stile e scopri prodotti da confrontare su Amazon.</p>'.
      '<div class="gz183-style-tabs" role="tablist" aria-label="Scegli stile">';
    $keys=array_keys($sets);
    foreach ($keys as $idx=>$name) {
        $key=sanitize_title($name);
        $out.='<button type="button" role="tab" id="gz183-tab-'.esc_attr($key).'" aria-controls="gz183-panel-'.esc_attr($key).
          '" aria-selected="'.($idx===0?'true':'false').'" data-gz183-tab="'.esc_attr($key).
          '" tabindex="'.($idx===0?'0':'-1').'">'.esc_html($name).'</button>';
    }
    $out.='</div>';
    foreach ($sets as $name=>$offers) {
       $key=sanitize_title($name);
       $out.='<div class="gz183-style-panel" role="tabpanel" id="gz183-panel-'.esc_attr($key).
         '" aria-labelledby="gz183-tab-'.esc_attr($key).'"'.($name!==$keys[0]?' hidden':'').'>';
       foreach ($offers as $spec) $out.=gz183_link($spec,'gz183-look-item');
       $out.='</div>';
    }
    return $out.'<p class="gz183-disclosure">'.esc_html(gz183_disclosure()).'</p></section>';
}
add_filter('gz18_lookbook_extra','gz183_widget_lookbook',10,1);
function gz183_front_assets() {
    if (is_admin() || is_feed()) return;
    wp_register_style('gz183-amazon',false,array(),'18.6.3');wp_enqueue_style('gz183-amazon');
    $css=<<<'CSS'
.gz183-auto-affiliate,.gz183-lookbook-shopping{box-sizing:border-box;color:#fff;background:linear-gradient(135deg,#241034,#451560);border:1px solid #a45bc5;border-radius:17px;padding:20px;margin:28px 0}
.gz183-auto-affiliate h2,.gz183-lookbook-shopping h2{color:#fff!important;margin:8px 0!important;line-height:1.2!important}
.gz183-auto-affiliate h2{font-size:1.38rem!important}
.gz183-affiliate-note{font-size:.84em;font-weight:600;white-space:normal;color:inherit}.gz183-buy-link .gz183-affiliate-note,.gz183-look-item .gz183-affiliate-note{color:#f2dfef!important}.gz183-context-link{color:inherit;text-decoration:underline;text-decoration-color:#9c61bd;text-underline-offset:.18em}.gz183-context-link:hover,.gz183-context-link:focus-visible{color:#9c61bd;text-decoration-thickness:2px}
.gz183-inline-affiliate{margin:12px 0 22px;padding:14px 16px;border-radius:13px}
.gz183-inline-affiliate h2{font-size:1.06rem!important}
.gz183-inline-affiliate .gz183-buy-link{min-height:88px}
.gz183-auto-affiliate p,.gz183-lookbook-shopping p{color:#f1dffb!important;font-size:1rem;line-height:1.6}
.gz183-kicker{font-weight:850;letter-spacing:.085em;color:#dcff68;font-size:.74rem}
.gz183-product-links{display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:10px;margin:16px 0}
.gz183-buy-link,.gz183-look-item{display:flex;flex-direction:column;gap:7px;border:1px solid #ffffff69;background:#ffffff12;border-radius:12px;padding:14px;min-height:120px;color:#fff!important;text-decoration:none!important;transition:transform .16s ease,background .16s}
.gz183-buy-link:hover,.gz183-look-item:hover{transform:translateY(-2px);background:#ffffff22}
.gz183-buy-link:focus-visible,.gz183-look-item:focus-visible{outline:3px solid #ddff67}
.gz183-buy-link>span,.gz183-look-item>span{font-weight:850;color:#fff!important;line-height:1.2}
.gz183-buy-link>small,.gz183-look-item>small{font-size:.92rem;color:#fff}
.gz183-buy-link>strong,.gz183-look-item>strong{color:#21122e!important;background:#d9ff6c;border-radius:8px;padding:10px 12px;text-align:center;margin-top:auto;font-size:.95rem}
.gz183-disclosure{font-size:.86rem!important;color:#fff!important;margin:9px 0 0!important;line-height:1.4}
.gz183-lookbook-shopping{padding:14px 12px;margin:14px 0 0;border-color:#d9ff6c6c;background:#180d28}
.gz183-lookbook-shopping h2{font-size:1.2rem!important;letter-spacing:.01em}
.gz183-lookbook-shopping h2 span{color:#d9ff6c}
.gz183-style-tabs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin:12px 0 10px}
.gz183-style-tabs button{padding:9px 5px;font-weight:800;font-size:.77rem;color:#fff;background:#5b267a;border:1px solid #ffffff77;border-radius:9px;cursor:pointer;min-height:42px}
.gz183-style-tabs button[aria-selected="true"]{background:#dcff64;color:#28143b;border-color:#dcff64}
.gz183-style-tabs button:focus-visible{outline:3px solid #fff}
.gz183-style-panel{display:grid;grid-template-columns:minmax(0,1fr);gap:8px}
.gz183-style-panel[hidden]{display:none!important}
.gz183-look-item{min-height:85px;padding:11px;gap:5px}
@media(max-width:620px){.gz183-auto-affiliate{padding:15px}.gz183-product-links{grid-template-columns:1fr}}
@media(prefers-reduced-motion:reduce){.gz183-buy-link,.gz183-look-item{transition:none}}
CSS;
    wp_add_inline_style('gz183-amazon',$css);
    wp_register_script('gz183-interaction',false,array(),'18.3.0',true);wp_enqueue_script('gz183-interaction');
    $js=<<<'JS'
(function(){
"use strict";
function ready(){
 document.querySelectorAll('.gz183-style-tabs').forEach(function(tabs){
  var buttons=[].slice.call(tabs.querySelectorAll('[data-gz183-tab]'));
  function choose(button){
   var container=tabs.closest('.gz183-lookbook-shopping');
   if(!container)return;
   buttons.forEach(function(b){
     var active=(b===button),id=b.getAttribute('aria-controls');
     b.setAttribute('aria-selected',active?'true':'false');b.tabIndex=active?0:-1;
     var panel=container.querySelector('#'+id);
     if(panel)panel.hidden=!active;
   });
  }
  buttons.forEach(function(button,idx){
   button.addEventListener('click',function(){choose(button);});
   button.addEventListener('keydown',function(e){
     if(e.key!=='ArrowRight'&&e.key!=='ArrowLeft'&&e.key!=='Home'&&e.key!=='End')return;
     e.preventDefault();
     var n=e.key==='Home'?0:e.key==='End'?buttons.length-1:
       (idx+(e.key==='ArrowRight'?1:buttons.length-1))%buttons.length;
     choose(buttons[n]);buttons[n].focus();
   });
  });
 });
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ready,{once:true});else ready();
})();
JS;
    wp_add_inline_script('gz183-interaction',$js);
}
add_action('wp_enqueue_scripts','gz183_front_assets',100);

/** Admin-only setup. Never assume that a separately linked AlterVista account grants our plugin a tag. */
function gz183_settings_page() {
    if (!current_user_can('manage_options')) wp_die('Non autorizzato.');
    $tag=gz183_extract_tag(get_option('gz16_amazon_affiliate_tag',''));
    $on=(get_option('gz183_affiliate_active','no')==='yes' && $tag!=='');
    echo '<div class="wrap"><h1>GENZONE — Affiliazione Amazon</h1>'.
      '<p>Se hai già collegato Amazon da <strong>Guadagna → Programma Affiliazione Amazon → Collegamento</strong>, non serve ricollegarlo. Per permettere a GENZONE di creare automaticamente i link pertinenti serve una sola volta lo <strong>stesso Tracking ID</strong> oppure un link creato con <strong>Cerca → Copia link</strong>.</p>'.
      '<p>Non usare il link “Acquista” di prova: potrebbe contenere il tag AlterVista <code>gz-blog-21</code> anziché il tuo.</p>';
    $notice=get_transient('gz183_amazon_result_'.get_current_user_id());
    if ($notice){echo '<div class="notice notice-info"><p>'.esc_html($notice).'</p></div>';delete_transient('gz183_amazon_result_'.get_current_user_id());}
    echo '<p><strong>Stato GenZone:</strong> '.($on?'Pronto per creare link affiliati':'Non ancora attivato').'</p>';
    echo '<form method="post" action="'.esc_url(admin_url('admin-post.php')).'">';
    wp_nonce_field('gz183_affiliate_save','gz183_affiliate_nonce');
    echo '<input type="hidden" name="action" value="gz183_affiliate_save">'.
      '<p><label for="gz183_tag">Tracking ID Amazon.it o URL affiliato creato da AlterVista</label></p>'.
      '<p><input class="large-text" type="text" id="gz183_tag" name="gz183_tag" value="" autocomplete="off" placeholder="'.($tag!==''?'Tracking ID già salvato: lascia vuoto per mantenerlo':'esempio-21 oppure URL affiliato creato da AlterVista').'"></p>'.
      '<p><label><input type="checkbox" name="gz183_active" value="yes"'.checked($on,true,false).'> Attiva collegamenti automatici contestuali sugli articoli idonei e sul lookbook</label></p>';
    submit_button('Salva configurazione Amazon');
    echo '</form><h2>Anteprima degli articoli idonei già pubblicati</h2><p>Nessun articolo viene modificato nel database. I box sono mostrati dinamicamente solo dopo l’attivazione e con prodotti pertinenti.</p>';
    $posts=get_posts(array('post_type'=>'post','post_status'=>'publish','posts_per_page'=>100,'orderby'=>'date','order'=>'DESC'));
    $count=0;$out='<table class="widefat striped"><thead><tr><th>Articolo</th><th>Suggerimenti contestuali</th></tr></thead><tbody>';
    foreach ($posts as $post) {
        $items=gz183_for_post($post);if (!$items)continue;$count++;
        $out.='<tr><td><a href="'.esc_url(get_permalink($post)).'" target="_blank" rel="noopener">'.
          esc_html(get_the_title($post)).'</a></td><td>'.esc_html(implode(' · ',array_column($items,'label'))).'</td></tr>';
    }
    echo '<p>Articoli idonei trovati: <strong>'.(int)$count.'</strong> su '.count($posts).' esaminati.</p>';
    echo $out.'</tbody></table>';
    echo '<p>Per escludere un singolo articolo impostare il meta WordPress <code>_gz183_disable_amazon</code> a <code>yes</code>. I link creati dal pulsante ufficiale AlterVista hanno la precedenza e non vengono duplicati.</p>';
    echo '<p>Non mostriamo prezzi, false immagini prodotto, recensioni o disponibilità non verificate. Il formato “banner con immagine/prezzo” richiede l’integrazione ufficiale Amazon di AlterVista o le API Amazon autorizzate.</p></div>';
}
function gz183_save_settings() {
    if (!current_user_can('manage_options')) wp_die('Non autorizzato.');
    check_admin_referer('gz183_affiliate_save','gz183_affiliate_nonce');
    $raw=isset($_POST['gz183_tag']) && is_string($_POST['gz183_tag']) ?
        wp_unslash($_POST['gz183_tag']):'';
    $tag=gz183_extract_tag($raw);
    if ($tag==='' && trim($raw)==='')
        $tag=gz183_extract_tag(get_option('gz16_amazon_affiliate_tag',''));
    $want=isset($_POST['gz183_active']) && $_POST['gz183_active']==='yes';
    if ($tag!=='') {
        update_option('gz16_amazon_affiliate_tag',$tag,false);
        update_option('gz183_affiliate_active',$want?'yes':'no',false);
        $msg='Tracking ID nel formato valido salvato. '.($want?'Link automatici attivati.':'Link automatici disattivati.');
    } else {
        // Fail closed; do not replace the old verified tag with wrong or test values.
        update_option('gz183_affiliate_active','no',false);
        $msg='Tracking ID non valido o assente: nessun link affiliato automatico attivato. Usa il tuo tag Amazon.it oppure URL di “Copia link” da AlterVista.';
    }
    set_transient('gz183_amazon_result_'.get_current_user_id(),$msg,4*MINUTE_IN_SECONDS);
    wp_safe_redirect(admin_url('options-general.php?page=gz183-amazon'));exit;
}
add_action('admin_post_gz183_affiliate_save','gz183_save_settings');
add_action('admin_menu',static function(){
    add_options_page('GENZONE — Amazon','GENZONE — Amazon','manage_options',
      'gz183-amazon','gz183_settings_page');
});
