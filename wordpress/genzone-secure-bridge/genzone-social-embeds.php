<?php
/**
 * GENZONE in-article official Instagram/TikTok embeds.
 * This is a module of GENZONE Secure Bridge, not a standalone WP plugin.
 * Verified official posts are rendered directly; external platforms may set cookies.
 */
if (!defined('ABSPATH')) { exit; }

function gzbr_social_parse($provider, $url) {
    if (!is_string($provider) || !is_string($url) || strlen($url)>260) return false;
    $parsed = wp_parse_url($url);
    if (!is_array($parsed) || ($parsed['scheme'] ?? '') !== 'https' ||
        isset($parsed['user']) || isset($parsed['pass']) || isset($parsed['port']) ||
        ($provider!=='youtube' && !empty($parsed['query'])) || !empty($parsed['fragment'])) return false;
    $path = $parsed['path'] ?? '';
    $host = strtolower((string)($parsed['host'] ?? ''));
    if ($provider === 'youtube' && $host==='www.youtube.com' && $path==='/watch' &&
        preg_match('/^v=([A-Za-z0-9_-]{11})$/D',(string)($parsed['query']??''),$m))
        return array('provider'=>'youtube','url'=>'https://www.youtube.com/watch?v='.$m[1],'kind'=>'video','id'=>$m[1]);
    if ($provider === 'instagram' && in_array($host, array('www.instagram.com','instagram.com'), true)) {
        if (!preg_match('~^/(p|reel|tv)/([A-Za-z0-9_-]{6,30})/?$~D', $path, $m)) return false;
        return array('provider'=>'instagram',
           'url'=>'https://www.instagram.com/'.$m[1].'/'.$m[2].'/',
           'kind'=>$m[1],'id'=>$m[2]);
    }
    if ($provider === 'tiktok' && in_array($host, array('www.tiktok.com','tiktok.com'), true)) {
        if (!preg_match('~^/@([A-Za-z0-9._]{2,45})/video/([0-9]{14,25})/?$~D', $path, $m)) return false;
        return array('provider'=>'tiktok',
           'url'=>'https://www.tiktok.com/@'.$m[1].'/video/'.$m[2],
           'kind'=>'video','id'=>$m[2]);
    }
    return false;
}

/** In markup, shortcode preserves link to canonical post and never clones third-party media. */
function gzbr_social_shortcode($atts=array()) {
    $a=shortcode_atts(array('provider'=>'','url'=>'','title'=>''), $atts, 'genzone_social');
    $item=gzbr_social_parse($a['provider'],$a['url']);
    if (!$item) return '';
    $provider=$item['provider'];
    $title=trim(sanitize_text_field($a['title']));
    if ($title==='') $title=($provider==='instagram'?'Post Instagram ufficiale':'Video TikTok ufficiale');
    $host=$provider==='youtube'?'YouTube':($provider==='instagram'?'Instagram':'TikTok');
    return '<section class="gzbr-social-player" data-gz-provider="'.esc_attr($provider).
       '" data-gz-url="'.esc_attr($item['url']).'" data-gz-kind="'.esc_attr($item['kind']).'" data-gz-id="'.esc_attr($item['id']).
       '" aria-label="'.esc_attr($title).'">'.
       '<div class="gzbr-social-intro"><span class="gzbr-social-label">'.esc_html($host).'</span>'.
       '<p class="gzbr-social-title">'.esc_html($title).'</p>'.
       '</div><div class="gzbr-social-stage" aria-live="polite"></div>'.
       '<p class="gzbr-social-fallback"><a href="'.esc_url($item['url']).
       '" target="_blank" rel="noopener noreferrer external">Apri il contenuto originale su '.
       esc_html($host).'</a></p></section>';
}
add_shortcode('genzone_social','gzbr_social_shortcode');

function gzbr_social_assets() {
    if (!is_singular('post')) return;
    wp_register_style('gzbr-social-style',false,array(),'1.2');
    wp_enqueue_style('gzbr-social-style');
    wp_add_inline_style('gzbr-social-style',
      '.gzbr-social-player{max-width:590px;margin:2.2rem auto;padding:1.2rem;border:1px solid #a95aa6;border-radius:18px;background:linear-gradient(135deg,#21122e,#3d1859);color:#fff;box-shadow:0 8px 28px rgba(37,14,55,.16)}'.
      '.gzbr-social-intro{padding:.2rem .2rem .9rem}.gzbr-social-label{display:inline-block;font:800 .75rem/1.2 system-ui;letter-spacing:.08em;text-transform:uppercase;background:#d9ff67;color:#23132f;padding:.38rem .7rem;border-radius:99px}'.
      '.gzbr-social-title{font:800 1.2rem/1.3 system-ui;margin:.9rem 0 .5rem;color:#fff}'.
            '.gzbr-social-stage{display:flex;justify-content:center;width:100%;max-width:100%}.gzbr-social-stage iframe{display:block;width:100%;max-width:540px;border:0;border-radius:12px;background:#fff}'.
      '.gzbr-social-player[data-gz-provider="instagram"][data-gz-kind="p"] .gzbr-social-stage iframe{height:clamp(760px,106vw,860px)!important;min-height:clamp(760px,106vw,860px)!important;max-height:none!important}'.
      '.gzbr-social-player[data-gz-provider="instagram"][data-gz-kind="reel"] .gzbr-social-stage iframe,.gzbr-social-player[data-gz-provider="instagram"][data-gz-kind="tv"] .gzbr-social-stage iframe{height:clamp(850px,98vw,1160px)!important;min-height:clamp(850px,98vw,1160px)!important;max-height:none!important}'.
      '.gzbr-social-player[data-gz-provider="tiktok"] .gzbr-social-stage iframe{aspect-ratio:9/16;height:auto}'.
      '.gzbr-social-stage .instagram-media{min-width:0!important;max-width:540px!important;width:100%!important;margin:0 auto!important}'.
      '.gzbr-social-hero{width:100%;max-width:640px;margin:1rem auto 2rem;overflow:visible!important;height:auto!important;aspect-ratio:auto!important}' .
      '.gzbr-social-hero-headline{font:900 clamp(1.2rem,3vw,1.65rem)/1.25 system-ui;margin:.3rem 0 1rem}.gzbr-social-hero-note{font:.86rem/1.5 system-ui;margin:1rem auto;opacity:.8}' .
      '.single-post.postid-61 .post-thumbnail:has(.gzbr-social-hero),.single-post.postid-61 .featured-image:has(.gzbr-social-hero){height:auto!important;max-height:none!important;aspect-ratio:auto!important;overflow:visible!important}' .
      '.gzbr-social-fallback{margin:1rem .2rem .25rem;font:.9rem/1.5 system-ui}'.
      '.gzbr-social-fallback a{color:#d9ff67!important;text-decoration:underline!important}'
    );
    wp_register_script('gzbr-social-script',false,array(),'1.2',true);
    wp_enqueue_script('gzbr-social-script');
    $js=<<<'JS'
(function(){
"use strict";
function loadInstagram() {
  return new Promise(function(resolve,reject){
    if(window.instgrm && window.instgrm.Embeds){resolve();return;}
    var old=document.querySelector('script[data-gz-instagram]');
    if(old){old.addEventListener('load',resolve,{once:true});old.addEventListener('error',reject,{once:true});return;}
    var s=document.createElement('script');
    s.src='https://www.instagram.com/embed.js';
    s.async=true;s.dataset.gzInstagram='1';
    s.addEventListener('load',resolve,{once:true});
    s.addEventListener('error',reject,{once:true});
    document.body.appendChild(s);
  });
}
function renderPost(box){
  if(box.dataset.gzLoaded==='1')return;
  var provider=box.dataset.gzProvider,original=box.dataset.gzUrl,id=box.dataset.gzId;
  var stage=box.querySelector('.gzbr-social-stage');
  if(!stage)return;
  box.dataset.gzLoaded='1';
  if(provider==='youtube' && /^[A-Za-z0-9_-]{11}$/.test(id)){
    var frame=document.createElement('iframe');
    frame.src='https://www.youtube-nocookie.com/embed/'+id;
    frame.title=box.getAttribute('aria-label')||'Video YouTube';
    frame.allow='encrypted-media; picture-in-picture; fullscreen';
    frame.setAttribute('allowfullscreen','');frame.loading='lazy';
    frame.style.aspectRatio='16/9';frame.style.height='auto';stage.appendChild(frame);
  }else if(provider==='tiktok' && /^[0-9]{14,25}$/.test(id)){
    var iframe=document.createElement('iframe');
    iframe.src='https://www.tiktok.com/player/v1/'+id+'?autoplay=0&controls=1&description=0&music_info=0';
    iframe.title=box.getAttribute('aria-label')||'Video TikTok';
    iframe.allow='fullscreen; encrypted-media; picture-in-picture';
    iframe.setAttribute('allowfullscreen','');
    iframe.loading='lazy';
    stage.appendChild(iframe);
  }else if(provider==='instagram' && new RegExp('^https://www[.]instagram[.]com/(p|reel|tv)/[A-Za-z0-9_-]{6,30}/$').test(original)){
    var quote=document.createElement('blockquote');
    quote.className='instagram-media';
    quote.setAttribute('data-instgrm-permalink',original);
    quote.setAttribute('data-instgrm-version','14');
    quote.setAttribute('data-instgrm-captioned','');
    stage.appendChild(quote);
    loadInstagram().then(function(){
      if(window.instgrm&&window.instgrm.Embeds){
        window.instgrm.Embeds.process();
      }else{stage.textContent='Anteprima non disponibile. Apri il post originale qui sotto.';}
    }).catch(function(){
      stage.textContent='Anteprima Instagram non disponibile. Apri il post originale qui sotto.';
    });
  }else{stage.textContent='Collegamento non riconosciuto.';}
}
function init(){
 var seen=Object.create(null);
 document.querySelectorAll('.gzbr-social-player').forEach(function(box){
   var key=box.dataset.gzProvider+'|'+box.dataset.gzUrl;
   if(seen[key]){box.remove();return;}
   seen[key]=true;
   renderPost(box);
 });
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});
else init();
})();
JS;
    wp_add_inline_script('gzbr-social-script',$js);
}
add_action('wp_enqueue_scripts','gzbr_social_assets');

/** Fail closed: story media links must identify a precise original post and its subject. */
function gzbr_social_approved($embeds) {
    if (!is_array($embeds) || count($embeds)>3) return false;
    $out=array();
    foreach ($embeds as $embed) {
        if (!is_array($embed) ||
            ($embed['official_account_verified']??false)!==true ||
            ($embed['story_match_verified']??false)!==true ||
            ($embed['public_post_verified']??false)!==true) return false;
        $parsed=gzbr_social_parse($embed['provider']??null,$embed['url']??null);
        $title=$embed['title']??'';
        $evidence=$embed['evidence_url']??'';
        $account=$embed['account']??'';
        if (!$parsed || !is_string($title) || strlen($title)<10 || strlen($title)>160 ||
            !is_string($evidence) || wp_parse_url($evidence,PHP_URL_SCHEME)!=='https' ||
            !wp_http_validate_url($evidence) ||
            !is_string($account) || !preg_match('/^@[A-Za-z0-9._]{2,45}$/D',$account)) return false;
        if ($parsed['provider']==='tiktok') {
            $tt_user=explode('/video/',explode('/@',$parsed['url'])[1])[0];
            if (strtolower($account)!=='@'.strtolower($tt_user)) return false;
        }
        $out[]=array('provider'=>$parsed['provider'],'url'=>$parsed['url'],'title'=>sanitize_text_field($title));
    }
    return $out;
}


/**
 * On the verified pilot article, replace the archive-only thumbnail with the
 * ORIGINAL Instagram carousel as the primary visual. No Instagram photos are
 * copied or rehosted. Public cards outside the article retain the licensed
 * thumbnail. If the theme does not render a thumbnail, the body embed remains.
 */
function gzbr_exact_story_social_hero($html, $post_id) {
    if ((int)$post_id !== 61 || !is_singular('post') ||
        !in_the_loop() || !is_main_query() ||
        (int)get_queried_object_id() !== 61 ||
        get_post_meta(61, '_gzbr_editorial_release', true) !== 'approved-hmac') {
        return $html;
    }
    $raw=get_post_meta(61, '_gzbr_social_canonical', true);
    $items=is_string($raw) ? json_decode($raw, true) : null;
    if (!is_array($items) || count($items)!==1) return $html;
    $item=$items[0];
    if (!is_array($item) || ($item['provider']??'')!=='instagram' ||
        ($item['url']??'')!=='https://www.instagram.com/p/DgC3NffiKGN/') {
        return $html;
    }
    $player=gzbr_social_shortcode(array(
        'provider'=>'instagram',
        'url'=>$item['url'],
        'title'=>'Le foto originali di Samurai Jay e Isobel Kinnear pubblicate su Instagram'
    ));
    if ($player==='') return $html;
    $GLOBALS['gzbr_pilot_social_hero_rendered']=true;
    return '<div class="gzbr-social-hero" aria-label="Post ufficiale con le foto della coppia">' .
       '<p class="gzbr-social-hero-headline">Le foto originali della coppia</p>' .
       $player .
       '</div>';
}
add_filter('post_thumbnail_html', 'gzbr_exact_story_social_hero', 20, 2);

/**
 * Update the dated archive-photo explanation on this exact, signed article at
 * render time. The opening official post now shows the couple; the two Commons
 * photographs still show only Samurai Jay at Sanremo 2026.
 */
function gzbr_pilot_media_explanation($content) {
    if (!is_string($content) || !is_singular('post') ||
        !in_the_loop() || !is_main_query()) return $content;
    $post=get_post();
    if (!$post || (int)$post->ID!==61 ||
        get_post_meta(61, '_gzbr_editorial_release', true)!=='approved-hmac') return $content;
    $old='Le fotografie presenti in questa pagina ritraggono Samurai Jay durante il Festival di Sanremo 2026';
    if (strpos($content,$old)===false) return $content;
    $replacement='<p>Le fotografie di repertorio presenti nel corpo di questo articolo mostrano Samurai Jay al Festival di Sanremo 2026: non documentano la storia con Isobel Kinnear. ' .
       '<strong>Le immagini autentiche della coppia sono nel post Instagram originale di @samuraijay, mostrato in apertura.</strong> ' .
       'Il carosello resta ospitato da Instagram; le fotografie di repertorio sono attribuite al loro autore con la relativa licenza.</p>';
    $content=str_replace('<h2>Le immagini di questo articolo</h2>',
       '<h2>Foto originali e immagini di repertorio</h2>',$content);
    $result=preg_replace('~<p>\\s*Le fotografie presenti in questa pagina ritraggono Samurai Jay durante il Festival di Sanremo 2026.*?</p>~si',
       $replacement,$content,1);
    return is_string($result) ? $result : $content;
}
add_filter('the_content','gzbr_pilot_media_explanation',30);

/**
 * Render the verified exact-story social post from signed WordPress postmeta.
 * Some managed WordPress setups remove custom shortcodes when saved by REST;
 * server-side rendering from reviewed metadata bypasses that loss safely.
 */
function gzbr_social_from_signed_meta($content) {
    if (!is_string($content) || !is_singular('post') || !in_the_loop() || !is_main_query()) {
        return $content;
    }
    $post = get_post();
    if (!$post || !isset($post->ID) ||
        get_post_meta($post->ID,'_gzbr_editorial_release',true)!=='approved-hmac' ||
        strpos($content,'data-gz-provider=')!==false ||
        ((int)$post->ID===61 && !empty($GLOBALS['gzbr_pilot_social_hero_rendered']))) return $content;
    $raw = get_post_meta($post->ID,'_gzbr_social_canonical',true);
    if (!is_string($raw) || $raw==='') return $content;
    $items=json_decode($raw,true);
    if (!is_array($items) || count($items)>3) return $content;
    $markup='';
    foreach ($items as $item) {
        if (!is_array($item)) continue;
        $parsed=gzbr_social_parse($item['provider']??null,$item['url']??null);
        $title=$item['title']??null;
        if (!$parsed || !is_string($title) || trim($title)==='') continue;
        $markup.=gzbr_social_shortcode(array(
            'provider'=>$parsed['provider'], 'url'=>$parsed['url'], 'title'=>$title
        ));
    }
    if ($markup==='') return $content;
    // Some themes bypass the thumbnail filter. Keep the original couple post
    // visually first in the article in that case, never three paragraphs down.
    if ((int)$post->ID===61) {
        return '<div class="gzbr-social-hero gzbr-social-body-first">' .
          '<p class="gzbr-social-hero-headline">Le foto originali della coppia</p>' .
          $markup . '</div>' . $content;
    }
    $offset=0;$place=false;$count=0;
    while ($count<3 && ($found=strpos($content,'</p>',$offset))!==false) {
        $place=$found+4; $offset=$place; $count++;
    }
    return $place===false ? $content.$markup :
        substr($content,0,$place).$markup.substr($content,$place);
}
add_filter('the_content','gzbr_social_from_signed_meta',32);

/**
 * Narrow signed maintenance endpoint: attach reviewed social evidence
 * to a post previously created by this exact GENZONE signed Bridge.
 * It cannot change the article text, author, title or publish status.
 */
function gzbr_repair_social(WP_REST_Request $request) {
    $data=$request->get_json_params();
    if (!is_array($data) || !isset($data['post_id']) || !is_int($data['post_id']) ||
        $data['post_id']<1 || !isset($data['slug']) || !is_string($data['slug'])) {
        return new WP_Error('gzbr_repair_bad_request','Dati di ripristino non validi.',array('status'=>400));
    }
    $id=$data['post_id'];
    $post=get_post($id);
    if (!$post || $post->post_type!=='post' || !in_array($post->post_status,array('publish','future'),true) ||
        $post->post_name!==$data['slug'] ||
        get_post_meta($id,'_gzbr_editorial_release',true)!=='approved-hmac') {
        return new WP_Error('gzbr_repair_not_managed','Post non pubblicato dal Bridge GENZONE.',array('status'=>403));
    }
    $embeds=gzbr_social_approved($data['social_embeds']??null);
    if (!is_array($embeds) || count($embeds)<1) {
        return new WP_Error('gzbr_repair_unverified','Account, post o fonti non verificati.',array('status'=>400));
    }
    $existing=json_decode((string)get_post_meta($id,'_gzbr_social_canonical',true),true);
    $merged=array();
    foreach(array_merge(is_array($existing)?$existing:array(),$embeds) as $item){
        if(!is_array($item)||!gzbr_social_parse($item['provider']??null,$item['url']??null))continue;
        $merged[$item['url']]=$item;
    }
    if(count($merged)>3)return new WP_Error('gzbr_repair_limit','Troppi player.',array('status'=>409));
    update_post_meta($id,'_gzbr_social_canonical',wp_json_encode(array_values($merged)));
    return rest_ensure_response(array('ok'=>true,'post_id'=>$id,'social_count'=>count($embeds),'status'=>'ready'));
}
add_action('rest_api_init',static function(){
    register_rest_route('genzone-bridge/v1','/repair-social',array(
        'methods'=>'POST','permission_callback'=>'gzbr_validate_signature',
        'callback'=>'gzbr_repair_social',
    ));
});
