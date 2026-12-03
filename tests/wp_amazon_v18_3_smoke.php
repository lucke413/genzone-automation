<?php
/** Standalone tests for the Amazon V18.3 engine. No WordPress DB or network. */
define('ABSPATH',__DIR__);
$GLOBALS['gz183_options']=array();
$GLOBALS['gz183_post']=null;
$GLOBALS['gz183_categories']=array();
function home_url($p='/'){return 'https://genzone.altervista.org'.$p;}
function wp_parse_url($url,$component=-1){return parse_url($url,$component);}
function get_option($name,$fallback=''){return $GLOBALS['gz183_options'][$name]??$fallback;}
function add_filter(){return true;}
function add_action(){return true;}
function sanitize_title($text){return trim((string)preg_replace('/[^a-z0-9]+/','-',strtolower((string)$text)),'-');}
function remove_accents($s){return strtr($s,array('à'=>'a','è'=>'e','é'=>'e','ì'=>'i','ò'=>'o','ù'=>'u'));}
function wp_strip_all_tags($s){return strip_tags((string)$s);}
function esc_url($s){return htmlspecialchars((string)$s,ENT_QUOTES);}
function esc_html($s){return htmlspecialchars((string)$s,ENT_QUOTES);}
function esc_attr($s){return htmlspecialchars((string)$s,ENT_QUOTES);}
function is_admin(){return false;}
function is_feed(){return false;}
function is_singular($type){return $type==='post';}
function in_the_loop(){return true;}
function is_main_query(){return true;}
function get_the_ID(){return 1729;}
function get_post($id){return $GLOBALS['gz183_post'];}
function get_post_meta($id,$key,$single){return '';}
function wp_get_post_terms($id,$tax,$args){return $GLOBALS['gz183_categories'];}
function is_wp_error($obj){return false;}
class WP_Post {
    public $ID=1729,$post_type='post',$post_status='publish',$post_name,$post_title,$post_content='';
    function __construct($slug,$title){$this->post_name=$slug;$this->post_title=$title;}
}
function yes($ok,$what){if (!$ok){fwrite(STDERR,"FAILED: ".$what."\n");exit(1);}echo "PASS ".$what."\n";}
require_once __DIR__.'/../wordpress/mu-plugins/genzone-v18-3-amazon-engine.php';

yes(gz183_extract_tag('genzone-news-21')==='genzone-news-21','valid tag');
yes(gz183_extract_tag('https://www.amazon.it/dp/B0F2J4SYJ2?tag=genzone-news-21')==='genzone-news-21','extract user tag from official AlterVista Copy link');
yes(gz183_extract_tag('gz-blog-21')==='','never hijack AlterVista Acquista test tag');
yes(gz183_extract_tag('https://evil.example/dp/B0F2J4SYJ2?tag=genzone-news-21')==='','reject unknown links');
yes(gz183_extract_tag('http://www.amazon.it/dp/B0F2J4SYJ2?tag=genzone-news-21')==='','reject HTTP links');
yes(gz183_extract_tag('bad<script>-21')==='','reject injection');

yes(gz183_affiliate_url('maglione donna')==='','no affiliate output without activation');
$GLOBALS['gz183_options']['gz16_amazon_affiliate_tag']='genzone-news-21';
yes(gz183_affiliate_url('maglione donna')==='','tag presence alone never enables links');
$GLOBALS['gz183_options']['gz183_affiliate_active']='yes';
$link=gz183_affiliate_url('abito in maglia donna');
yes(strpos($link,'amazon.it/s?k=')!==false && strpos($link,'tag=genzone-news-21')!==false,'tagged Amazon search landing');
yes(gz183_affiliate_url('nintendo','B0F2J4SYJ2')==='https://www.amazon.it/dp/B0F2J4SYJ2?tag=genzone-news-21','verified exact console ASIN');
yes(gz183_affiliate_url('x','UNSAFE')!=='','invalid ASIN falls back to properly labeled search');

$cases=array(
array('moda-inverno-2026-2027-abito-maglia-cappotto-cozy-look','Moda inverno con abito in maglia e cappotto',array('moda'),2),
array('cozy-chic-inverno-2026-outfit-capi-gia-nell-armadio','Cozy chic: cinque idee outfit',array('moda'),2),
array('pinterest-beauty-report-2026-trucco-ghiaccio-manicure','Beauty: trucco ghiacciato e manicure',array('beauty'),2),
array('pinterest-beauty-trend-report-2026-makeup-frost-blush-copper','Beauty trend report makeup frost',array('beauty'),2),
array('booktok-fourth-wing-classifica-europea-2026','Booktok: Fourth Wing il bestseller',array('lifestyle'),1),
array('booktok-2026-fourth-wing-primo-bestseller-europeo-libro-classifica','Fourth Wing',array('lifestyle'),1),
array('nintendo-switch-2-giochi-novembre-2026-pikmin-zelda-metaphor','Nintendo Switch 2 giochi',array('gaming'),2),
array('playstation-plus-novembre-2026-giochi-catalogo','PlayStation Plus giochi catalogo',array('gaming'),1),
array('regali-natale-2026-idee-personali-budget-esperienze','Regali di Natale',array('lifestyle'),2),
array('nintendo-switch-2-tour-inverno-2026-tappe-gratuite','Tour Nintendo Switch 2 tappe gratuite',array('gaming'),0),
array('ghosting-crush-non-risponde-messaggi-cosa-fare-consigli','Ghosting, messaggi crush',array('amore'),0),
array('grande-fratello-vip-2026-valeria-marini-eliminata-televoto','Grande Fratello VIP',array('gossip'),0),
array('rita-ora-compleanno-26-novembre-2026-36-anni-carriera','Rita Ora compleanno',array('musica'),0),
array('game-awards-2026-gta-6-otto-nomination-come-votare','Game Awards GTA6 nomination',array('gaming'),0)
);
$matched=0;
foreach ($cases as $c) {
 $offer=gz183_suggestions($c[0],$c[1],$c[2]);
 yes(count($offer)===$c[3],'editorial relevance for '.$c[0]);
 if ($offer) $matched++;
}
yes($matched===9,'nine eligible sample articles, none on unrelated viral gossip or free events');

$GLOBALS['gz183_post']=new WP_Post($cases[0][0],$cases[0][1]);
$GLOBALS['gz183_categories']=array('moda');
$out=gz183_auto_box('<p>Original news content untouched.</p>');
yes(substr_count($out,'class="gz183-buy-link"')===2,'two tagged contextual product search links');
yes(strpos($out,'nofollow sponsored')!==false,'sponsored link attributes');
yes(strpos($out,'In qualità di Affiliato Amazon')!==false,'affiliate disclosure on every eligible post');
yes(strpos($out,'Original news content untouched.')!==false,'original article preserved');
yes(gz183_auto_box('<p><a href="https://www.amazon.it/dp/B0F2J4SYJ2?tag=genzone-news-21">Manual approved link</a></p>')==='<p><a href="https://www.amazon.it/dp/B0F2J4SYJ2?tag=genzone-news-21">Manual approved link</a></p>','manual AlterVista links never duplicated');


// One grouped box and clickable product mentions in safe paragraphs.
$article='<p>Il nostro abito in maglia è perfetto per i giorni freddi.</p>'.
         '<p>Tra le alternative troviamo cappotti e stivali eleganti.</p>'.
         '<p>Questa è la conclusione originale.</p>'.
         '<details class="gzbr-photo-credits"><p>Crediti</p></details>';
$placed=gz183_auto_box($article);
yes(substr_count($placed,'class="gz183-context-link"')===2,'two contextual text links');
yes(substr_count($placed,'class="gz183-auto-affiliate"')===1,'one grouped affiliate box');
yes(substr_count($placed,'class="gz183-buy-link"')===2,'two product cards');
yes(strpos($placed,'Questa è la conclusione')<strpos($placed,'class="gz183-auto-affiliate"'),'box after story');
yes(strpos($placed,'class="gz183-auto-affiliate"')<strpos($placed,'<details class="gzbr-photo-credits"'),'box before Bridge poll insertion point');
yes(substr_count($placed,'In qualità di Affiliato Amazon')===1,'one disclosure');
yes(gz183_auto_box($placed)===$placed,'repeated rendering never duplicates boxes');
$formatted=gz183_auto_box('<p>Il nostro <strong>abito in maglia</strong>.</p>');
yes(strpos($formatted,'<strong><a class="gz183-context-link"')!==false,'product mention in bold remains clickable');
$quoted='<blockquote><p>Abito in maglia</p></blockquote>'.
        '<ul><li><p>Cappotto e stivali</p></li></ul>'.
        '<p><a href="https://example.org">Abito in maglia</a></p>';
$protected=gz183_auto_box($quoted);
yes(substr_count($protected,'class="gz183-context-link"')===1 && strpos($protected,'gz183-product-reference')!==false,'no nested, quoted or list text links');
yes(strpos($protected,$quoted)===0,'original protected HTML preserved');
// The public sidebar uses ONLY the real owner's Affiliate ID.
$GLOBALS['gz183_options']['gz16_amazon_affiliate_tag']='lavocdelweb-21';
$sidebar=gz183_widget_lookbook('<div>OLD Crea la tua moda tiles</div>');
yes(substr_count($sidebar,'<h2>Crea la tua Moda')===1,'single Crea la tua Moda heading');
yes(strpos($sidebar,'SHOP THE LOOK')===false && strpos($sidebar,'OLD Crea la tua moda')===false,
    'old sidebar tiles and previous SHOP THE LOOK label removed');
yes(substr_count($sidebar,'role="tab"')===4,'four interactive fashion styles');
yes(strpos($sidebar,'aria-selected="true"')!==false && strpos($sidebar,'id="gz183-panel-cozy"')!==false,'accessible tab panel markup');
yes(substr_count($sidebar,'class="gz183-look-item"')===8,'eight style product links');
preg_match_all('~href="([^"]+)"~',$sidebar,$affiliate_hrefs);
yes(count($affiliate_hrefs[1])===8,'only eight affiliate hrefs in shopping panel');
foreach ($affiliate_hrefs[1] as $href) {
  $href=html_entity_decode($href,ENT_QUOTES);
  yes(strpos($href,'tag=lavocdelweb-21')!==false &&
      strpos($href,'tag=gz-blog-21')===false,'all fashion links use the owners tag');
}
$GLOBALS['gz183_options']['gz16_amazon_affiliate_tag']='another-shop-21';
yes(gz183_widget_lookbook('')==='','a different valid tag must not generate shopping links');
$GLOBALS['gz183_options']['gz16_amazon_affiliate_tag']='gz-blog-21';
yes(gz183_widget_lookbook('')==='','AlterVista test tag never reaches shopping links');
$GLOBALS['gz183_options']['gz16_amazon_affiliate_tag']='lavocdelweb-21';
$GLOBALS['gz183_options']['gz183_affiliate_active']='no';
yes(gz183_widget_lookbook('')==='','no shopping link while affiliate option disabled');

// New rules must be grounded in both article topic and body, not just category.
$checks=array(
  array('genzone-abcdef01','Le sneakers dello streetwear: come cambia il look','<p>Le sneakers sono il punto di partenza del look.</p>',array('moda'),1),
  array('genzone-abcdef02','Game Boy Camera: come si scattava','<p>Il Game Boy era una console portatile.</p>',array('game-tech'),1),
  array('genzone-abcdef03','Il mondo dei manga a Kyoto','<p>Nel museo si possono leggere manga e fumetti.</p>',array('manga-libri'),1),
  array('genzone-abcdef04','MasterChef, il nuovo verdetto','<p>La decisione dei giudici cambia la gara.</p>',array('reality-talent'),0),
  array('genzone-abcdef05','MasterChef: la sfida di pasticceria','<p>Una frusta e uno stampo servono per il dolce.</p>',array('reality-talent'),1),
  array('genzone-abcdef06','Creator: registrare video e podcast','<p>Un treppiede stabilizza lo smartphone e un microfono registra la voce.</p>',array('trend-viral'),2),
  array('genzone-abcdef07','Gossip: una nuova coppia','<p>La coppia ha confermato la relazione.</p>',array('people-gossip'),0),
  array('genzone-abcdef08','Moda: le sneakers dopo un incidente','<p>Le sneakers compaiono nel racconto.</p>',array('moda'),0),
  array('genzone-abcdef09','Beauty: un nuovo trend','<p>La notizia descrive un evento.</p>',array('beauty'),0),
  array('genzone-abcdef10','Moda: il ritorno del denim','<p>Il look comprende jeans.</p>',array('moda'),1),
  array('genzone-abcdef11','Manga: incontro con un autore','<p>L’autore parla della sua famiglia.</p>',array('manga-libri'),0)
);
foreach($checks as $c) {
    $offer=gz183_contextual_suggestions($c[0],$c[1],$c[2],$c[3]);
    yes(count($offer)===$c[4],'expanded context '.$c[0]);
    foreach($offer as $spec)yes($spec['asin']===''&&preg_match($spec['evidence_pattern'],wp_strip_all_tags($c[2])),'no invented ASIN, matching article evidence');
}
$GLOBALS['gz183_options']['gz183_affiliate_active']='yes';
$GLOBALS['gz183_options']['gz16_amazon_affiliate_tag']='lavocdelweb-21';
$GLOBALS['gz183_post']=new WP_Post('genzone-abcdef01','Le sneakers dello streetwear: come cambia il look');
$GLOBALS['gz183_post']->post_content='<p>Le sneakers sono il punto di partenza del look.</p>';
$GLOBALS['gz183_categories']=array('moda');
$new=gz183_auto_box($GLOBALS['gz183_post']->post_content);
yes(strpos($new,'class="gz183-context-link"')!==false,'new topic generates text hyperlink');
yes(strpos($new,'</a> <small class="gz183-affiliate-note gz183-article-note">(link affiliato)</small>')!==false,'visible disclosure immediately near contextual anchor');
yes(strpos($new,'tag=lavocdelweb-21')!==false,'existing owner tag retained');
yes(strpos($new,'In qualità di Affiliato Amazon')!==false,'site affiliate statement retained');
yes(gz183_auto_box($new)===$new,'expanded links remain idempotent');
$GLOBALS['gz183_post']=new WP_Post('genzone-abcdef02','Game Boy Camera: come si scattava');
$GLOBALS['gz183_post']->post_content='<p>Il Game Boy era una console portatile.</p>';
$GLOBALS['gz183_categories']=array('game-tech');
$related=gz183_auto_box($GLOBALS['gz183_post']->post_content);
yes(strpos($related,'<p>Il Game Boy era una console portatile.</p>')===0,'related book search does not turn Game Boy hardware into a misleading inline link');
yes(strpos($related,'gz183-product-reference')!==false && strpos($related,'Guide sul retrogaming')!==false,'related book search clearly labelled at the end');
$GLOBALS['gz183_post']=new WP_Post('genzone-abcdef04','MasterChef, il nuovo verdetto');
$GLOBALS['gz183_post']->post_content='<p>La decisione dei giudici cambia la gara.</p>';
$GLOBALS['gz183_categories']=array('reality-talent');
yes(gz183_auto_box($GLOBALS['gz183_post']->post_content)===$GLOBALS['gz183_post']->post_content,'no forced purchase prompt for verdict');
echo "GENZONE AMAZON V18.6 SINGLE LOOKBOOK AND TRACKING TESTS ALL PASS\n";
