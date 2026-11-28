<?php
/** Visible editorial references for exact approved bodies, not photo credits. */
if (!defined('ABSPATH')) exit;

function gzbr_editorial_plain($text) {
    $text=html_entity_decode(strip_tags($text),ENT_QUOTES|ENT_HTML5,'UTF-8');
    return trim(preg_replace('/\s+/u',' ',$text));
}

function gzbr_editorial_fingerprint($html) {
    // Remove only the two known bridge-managed media/credit components.
    $html=preg_replace('~<figure\b[^>]*class=["\x27][^"\x27]*genzone-licensed-photo[^"\x27]*["\x27][^>]*>.*?</figure>~is','',$html);
    $html=preg_replace('~<(details|section)\b[^>]*class=["\x27][^"\x27]*gzbr-photo-credits[^"\x27]*["\x27][^>]*>.*?</\1>~is','',$html);
    if(!is_string($html))return '';
    preg_match_all('~<(p|h2|h3)\b[^>]*>(.*?)</\1>~is',$html,$matches,PREG_SET_ORDER);
    $parts=array();
    foreach($matches as $m) $parts[]=strtolower($m[1]).':'.gzbr_editorial_plain($m[2]);
    // Do not attribute a changed or extended article using the old dossier.
    $remainder=preg_replace('~<(p|h2|h3)\b[^>]*>.*?</\1>~is','',$html);
    if(count($parts)<4 || gzbr_editorial_plain($remainder)!=='')return '';
    return hash('sha256',implode("\n",$parts));
}

function gzbr_editorial_source_rows($sources) {
    if(!is_array($sources)||!$sources||count($sources)>12)return array();
    $rows=array();
    foreach($sources as $s) {
        if(!is_array($s)||!is_string($s['name']??null)||!is_string($s['url']??null))return array();
        $name=trim(wp_strip_all_tags($s['name']));
        $url=$s['url'];
        if($name===''||strlen($name)>500||wp_parse_url($url,PHP_URL_SCHEME)!=='https'||!wp_http_validate_url($url))return array();
        $rows[$url]=array('name'=>$name,'url'=>$url);
    }
    return array_values($rows);
}

function gzbr_store_editorial_sources($id,$sources) {
    $rows=gzbr_editorial_source_rows($sources);
    $post=get_post($id);
    $hash=$post?gzbr_editorial_fingerprint($post->post_content):'';
    if($hash && $rows)update_post_meta($id,'_gzbr_editorial_sources_v1',array('fingerprint'=>$hash,'sources'=>$rows));
}

function gzbr_show_editorial_sources($content) {
    $post=get_post();
    if(!$post || $post->post_type!=='post' || $post->post_status!=='publish' ||
       strpos($content,'gzbr-editorial-sources')!==false)return $content;
    // No hidden crawler-only content; the same filter serves public HTML and REST.
    $hash=gzbr_editorial_fingerprint($post->post_content);
    if(!$hash)return $content;
    $entry=get_post_meta($post->ID,'_gzbr_editorial_sources_v1',true);
    if(!$entry) {
        static $archive=null;
        if($archive===null) {
            $file=__DIR__.'/genzone-editorial-source-index.php';
            $archive=is_readable($file)?require $file:array();
            if(!is_array($archive))$archive=array();
        }
        $entry=$archive[$post->post_name]??null;
    }
    if(!is_array($entry)||!is_string($entry['fingerprint']??null)||!hash_equals($entry['fingerprint'],$hash))return $content;
    $rows=gzbr_editorial_source_rows($entry['sources']??null);
    if(!$rows)return $content;
    $html='<section class="gzbr-editorial-sources" aria-label="Riferimenti editoriali"><h2>Riferimenti editoriali</h2><ul>';
    foreach($rows as $s)$html.='<li><a href="'.esc_url($s['url']).'" rel="external noopener">'.esc_html($s['name']).'</a></li>';
    return $content.$html.'</ul></section>';
}
add_filter('the_content','gzbr_show_editorial_sources',30);
