<?php
/** Narrow archive repairs based on the 28 Nov live audit; never edits a changed body blindly. */
if (!defined('ABSPATH')) exit;

function gzbr_legacy_emphasis_repair($html) {
    return preg_replace_callback('~(<p\b[^>]*>)([^<]*)(</p>)~iu',static function($m) {
        if(strpos($m[2],'**')===false && strpos($m[2],'==')===false)return $m[0];
        $text=html_entity_decode($m[2],ENT_QUOTES|ENT_HTML5,'UTF-8');
        $safe=esc_html($text);
        $safe=preg_replace('~\*\*([^*]{2,500})\*\*~u','<strong>$1</strong>',$safe);
        $safe=preg_replace('~==([^=]{2,500})==~u','<mark>$1</mark>',$safe);
        return $m[1].$safe.$m[3];
    },$html);
}

function gzbr_archive_repair_target($post) {
    $targets=array(
        179=>'spotify-wrapped-2026-come-preparare-profilo-escludere-brani-playlist',
        99=>'arisa-tour-teatri-novembre-dicembre-2026-date-canzoni',
        123=>'cesare-cremonini-amatour-palco-centrale-ancona-video-24-novembre-2026',
        323=>'genzone-63aa37fd5021de3697d5');
    return $post && $post->post_type==='post' && $post->post_status==='publish' &&
        isset($targets[(int)$post->ID]) && $targets[(int)$post->ID]===$post->post_name;
}

/** Apply formatting on public HTML and REST even before an editor saves the legacy text. */
function gzbr_archive_render_emphasis($content) {
    $post=get_post();
    if(!gzbr_archive_repair_target($post)||!in_array((int)$post->ID,array(179,99),true))return $content;
    $entry=gzbr_archive_source_entry($post->post_name);
    if(!$entry||!hash_equals($entry['fingerprint'],gzbr_editorial_fingerprint($post->post_content,true)))return $content;
    return gzbr_legacy_emphasis_repair($content);
}
add_filter('the_content','gzbr_archive_render_emphasis',29);

/** Read visible editorial blocks, excluding the existing known widget/media containers. */
function gzbr_archive_reader_blocks($root) {
    $parts=array();
    $skip=array('script','style','iframe','figure','aside','nav','footer','form','button','details','noscript','svg');
    $prefixes=array('gzbr-photo-credits','gzbr-editorial-sources','gzbr-social','gzbr-poll','gz18-','gz183-','gzmedia-','gzpop-','gz-poll','wp-block-embed','wp-block-image','genzone-licensed-photo','sharedaddy','related-post');
    $walk=static function($node) use (&$walk,&$parts,$skip,$prefixes) {
        if(!($node instanceof DOMElement))return;
        $tag=strtolower($node->tagName);
        if(in_array($tag,$skip,true))return;
        foreach(preg_split('/\s+/',trim($node->getAttribute('class'))) as $c)
            foreach($prefixes as $prefix)if(strpos($c,$prefix)===0)return;
        if(in_array($tag,array('p','h2','h3','h4','li','blockquote'),true)) {
            $t=trim(preg_replace('/\s+/u',' ',$node->textContent));
            if($t!=='')$parts[]=$tag.':'.$t;
            return;
        }
        foreach($node->childNodes as $child)$walk($child);
    };
    foreach($root->childNodes as $child)$walk($child);
    return $parts;
}

/** Remove only the precisely observed obsolete social placeholder, and only if
 * the resulting article still matches the approved dossier. Never remove real media. */
function gzbr_archive_remove_social_placeholder($html,$expected) {
    if(!class_exists('DOMDocument')||strpos($html,'La community GENZONE sta arrivando')===false)return null;
    $dom=new DOMDocument('1.0','UTF-8');
    $previous=libxml_use_internal_errors(true);
    try {
        $ok=$dom->loadHTML('<!doctype html><html><head><meta charset="UTF-8"></head><body><div id="gzbr-repair-root">'.$html.'</div></body></html>',LIBXML_NONET|LIBXML_NOERROR|LIBXML_NOWARNING);
    } finally {libxml_clear_errors();libxml_use_internal_errors($previous);}
    if(!$ok)return null;
    $root=$dom->getElementById('gzbr-repair-root');
    if(!$root)return null;
    $wanted=array('p:SEGUICI SUI SOCIAL','h3:La community GENZONE sta arrivando','h4:◎ Instagram','p:Foto, Stories, gossip e backstage.','h4:♪ TikTok','p:Reel, trend, video brevi e sfide.','p:Nessun follower o profilo inventato. I post reali negli articoli aprono il loro permalink ufficiale.');
    $xpath=new DOMXPath($dom);$candidates=array();
    foreach($xpath->query('.//div|.//section|.//aside',$root) as $node) {
        if($xpath->query('.//iframe|.//video|.//audio|.//img|.//blockquote|.//script|.//a[@href]',$node)->length)continue;
        $blocks=array();
        foreach($xpath->query('.//p|.//h2|.//h3|.//h4|.//li',$node) as $block)
            $blocks[]=strtolower($block->tagName).':'.trim(preg_replace('/\s+/u',' ',$block->textContent));
        if($blocks!==$wanted)continue;
        // The entire candidate must be exactly the observed placeholder, not a larger article region.
        $plain=trim(preg_replace('/\s+/u',' ',$node->textContent));
        $target=implode('',array_map(static function($b){return substr($b,strpos($b,':')+1);},$wanted));
        if(preg_replace('/\s+/u','',$plain)!==preg_replace('/\s+/u','',$target))continue;
        $candidates[]=$node;
    }
    if(!$candidates)return null;
    $node=end($candidates);
    $node->parentNode->removeChild($node);
    if(!hash_equals($expected,hash('sha256',implode("\n",gzbr_archive_reader_blocks($root)))))return null;
    $out='';foreach($root->childNodes as $child)$out.=$dom->saveHTML($child);
    return $out;
}
/** Exact retired panel observed in the public REST response. No actual media or links. */
function gzbr_retired_social_panel() {
    return '<section class="gz-box gz-social"><p class="gz-label">SEGUICI SUI SOCIAL</p><h3>La community GENZONE sta arrivando</h3><div class="gz-social-grid"><article class="gz-social-card"><h4>◎ Instagram</h4><p>Foto, Stories, gossip e backstage.</p><span class="gz-social-state">Account non collegato</span></article><article class="gz-social-card"><h4>♪ TikTok</h4><p>Reel, trend, video brevi e sfide.</p><span class="gz-social-state">Account non collegato</span></article></div><p style="font-size:.8rem;margin:8px 0 0">Nessun follower o profilo inventato. I post reali negli articoli aprono il loro permalink ufficiale.</p></section>';
}
function gzbr_strip_retired_social_panel($html) {
    return str_replace(gzbr_retired_social_panel(),'',$html);
}

/** The legacy shortcode and secure media shortcode shared the same name. */
function gzbr_route_verified_social_shortcode($return,$tag,$attr,$match) {
    if($tag!=='genzone_social')return $return;
    if(!is_array($attr)||empty($attr['provider'])||empty($attr['url']))return '';
    if(!function_exists('gzbr_social_shortcode'))return $return;
    return gzbr_social_shortcode($attr);
}
add_filter('pre_do_shortcode_tag','gzbr_route_verified_social_shortcode',PHP_INT_MAX,4);

function gzbr_archive_rendered_hash($html) {
    if(!class_exists('DOMDocument'))return '';
    $dom=new DOMDocument('1.0','UTF-8');
    $previous=libxml_use_internal_errors(true);
    try {
        $ok=$dom->loadHTML('<!doctype html><html><head><meta charset="UTF-8"></head><body><div id="gzbr-repair-root">'.$html.'</div></body></html>',LIBXML_NONET|LIBXML_NOERROR|LIBXML_NOWARNING);
    } finally {libxml_clear_errors();libxml_use_internal_errors($previous);}
    if(!$ok)return '';
    $root=$dom->getElementById('gzbr-repair-root');
    return $root?hash('sha256',implode("\n",gzbr_archive_reader_blocks($root))):'';
}
function gzbr_archive_render_social_repair($content) {
    $post=get_post();
    if(!$post || $post->post_type!=='post' || $post->post_status!=='publish')return $content;
    $fixed=gzbr_strip_retired_social_panel($content);
    if(!gzbr_archive_repair_target($post)||(int)$post->ID!==123)return $fixed;
    $entry=gzbr_archive_source_entry($post->post_name);
    if(!$entry)return $fixed;
    if(strpos($fixed,'La community GENZONE sta arrivando')!==false){
        $fallback=gzbr_archive_remove_social_placeholder($fixed,$entry['fingerprint']);
        if($fallback!==null)$fixed=$fallback;
    }
    if(strpos($fixed,'gzbr-editorial-sources')!==false)return $fixed;
    $raw=gzbr_strip_retired_social_panel($post->post_content);
    $raw=preg_replace('~<p\b[^>]*>\s*\[genzone_social\s*\]\s*</p>~i','',$raw);
    $raw=preg_replace('~\[genzone_social\s*\]~i','',$raw);
    $rendered=gzbr_archive_rendered_hash($fixed);
    $rawhash=gzbr_editorial_fingerprint($raw);
    if(!hash_equals($entry['fingerprint'],$rendered)&&!hash_equals($entry['fingerprint'],$rawhash))return $fixed;
    return $fixed.gzbr_editorial_reference_html(gzbr_editorial_source_rows($entry['sources']));
}
add_filter('the_content','gzbr_archive_render_social_repair',PHP_INT_MAX);

/** Persistent, admin-only, individually checked repairs; no public write endpoint. */
function gzbr_archive_apply_one($id) {
    $post=get_post($id);
    if(!gzbr_archive_repair_target($post)||!current_user_can('edit_post',$id))return 'skipped: target mismatch';
    if(get_post_meta($id,'_gzbr_archive_repair_20261128_backup',true))return 'already processed (backup retained)';
    $entry=gzbr_archive_source_entry($post->post_name);
    if(!$entry)return 'skipped: approved dossier missing';
    $legacy=in_array($id,array(179,99),true);
    $hash=gzbr_editorial_fingerprint($post->post_content,$legacy);
    if(!$hash||!hash_equals($entry['fingerprint'],$hash))return 'skipped: article changed';
    $new=$post->post_content;$title=$post->post_title;
    if($legacy) {
        $new=gzbr_legacy_emphasis_repair($new);
        if($new===$post->post_content||!hash_equals($entry['fingerprint'],gzbr_editorial_fingerprint($new)))return 'skipped: formatting not isolated';
    } elseif($id===323) {
        if($title!=='Infinity Nikki sbarca su PS5 con l’aggiornamento 3.0 tra nuove città e magia')return 'skipped: headline changed';
        $title='Infinity Nikki 3.0 su PS5: cosa cambia per chi torna a giocare';
        $revised='Il nuovo sistema di combattimento affianca armi e magie alle attività di esplorazione e ai costumi. Infold Games annuncia anche miglioramenti dei riflessi e delle ombre sui dispositivi compatibili con il ray tracing. Sono informazioni diffuse dallo sviluppatore, non il risultato di un nostro test delle prestazioni.';
        $n=0;
        $new=preg_replace_callback('~<p\b[^>]*>.*?</p>~isu',static function($m)use(&$n,$revised) {
            if(strpos(gzbr_editorial_plain($m[0]),'Dal punto di vista tecnico, l\'aggiornamento migliora il ray-tracing su PS5')===false)return $m[0];
            $n++;return '<p>'.esc_html($revised).'</p>';
        },$new);
        if($n!==1)return 'skipped: technical paragraph not isolated';
        $extra='<h2>Devi ricominciare se hai lasciato il gioco?</h2><p>'.esc_html('Secondo l’annuncio di Infold Games, chi è nuovo o torna dopo una pausa può raggiungere Cicia direttamente, usare il tutorial di transizione e scegliere il capitolo da cui partire. Se vuoi evitare spoiler, riprendi da un capitolo coerente con la tua storia; se ti interessano soprattutto le nuove attività urbane, valuta la partenza diretta.').'</p><p>'.esc_html('Prima di spendere, controlla nel gioco le condizioni delle singole ricompense e la distinzione tra omaggi e promozioni legate agli acquisti. Le 160 estrazioni e i 19 set annunciati sono il totale dei premi della campagna: non una promessa di riceverli tutti immediatamente al primo accesso.').'</p>';
        $pos=strpos($new,'<details class="gzbr-photo-credits"');
        $new=$pos===false?$new.$extra:substr_replace($new,$extra,$pos,0);
        if(!gzbr_editorial_fingerprint($new))return 'skipped: revised body not validated';
    } else return 'display repair only';
    // Store exact prior content/title once; do not touch slug, status, date, photo or social metadata.
    $backup=array('title'=>$post->post_title,'content'=>$post->post_content,'modified_gmt'=>$post->post_modified_gmt);
    if(!add_post_meta($id,'_gzbr_archive_repair_20261128_backup',wp_slash($backup),true))return 'skipped: backup unavailable';
    $result=wp_update_post(array('ID'=>$id,'post_title'=>wp_slash($title),'post_content'=>wp_slash($new)),true);
    $saved=get_post($id);
    if(is_wp_error($result)||!$saved||$saved->post_status!=='publish'||$saved->post_name!==$post->post_name||
        $saved->post_title!==$title||gzbr_editorial_fingerprint($saved->post_content)!==gzbr_editorial_fingerprint($new))return 'check required: original backup retained';
    gzbr_store_editorial_sources($id,$entry['sources']);
    return 'updated; original backed up';
}

function gzbr_archive_repair_admin_page() {
    if(!current_user_can('manage_options'))return;
    echo '<div class="wrap"><h1>GENZONE – revisione archivio</h1><p>Corregge soltanto gli articoli 179, 99 e 323 dopo confronto esatto con il dossier storico. Conserva una copia del titolo e del testo precedenti. Il riquadro social del 123 viene rimosso in visualizzazione solo se isolabile e verificabile. Nessun articolo viene cancellato o ripubblicato.</p>';
    $result=get_transient('gzbr_archive_result_'.get_current_user_id());
    if(is_array($result)){echo '<ul>';foreach($result as $id=>$msg)echo '<li>'.esc_html($id.': '.$msg).'</li>';echo '</ul>';delete_transient('gzbr_archive_result_'.get_current_user_id());}
    echo '<form method="post" action="'.esc_url(admin_url('admin-post.php')).'"><input type="hidden" name="action" value="gzbr_apply_archive_repairs">';
    wp_nonce_field('gzbr_apply_archive_repairs');
    submit_button('Applica le correzioni verificate');echo '</form></div>';
}
add_action('admin_menu',static function(){
    if(gzbr_allowed_site())add_management_page('GENZONE revisione archivio','GENZONE revisione archivio','manage_options','genzone-archive-review','gzbr_archive_repair_admin_page');
});
add_action('admin_post_gzbr_apply_archive_repairs',static function(){
    if(!current_user_can('manage_options')||!gzbr_allowed_site())wp_die('Non autorizzato.');
    check_admin_referer('gzbr_apply_archive_repairs');
    $results=array();foreach(array(179,99,323) as $id)$results[$id]=gzbr_archive_apply_one($id);
    set_transient('gzbr_archive_result_'.get_current_user_id(),$results,600);
    wp_safe_redirect(admin_url('tools.php?page=genzone-archive-review'));exit;
});
