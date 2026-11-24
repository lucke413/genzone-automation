<?php
/**
 * Plugin Name: GENZONE - Media editoriali verificati (LocalWP)
 * Description: Rights-cleared artist and news photos, contextual video/social posts and source attribution.
 * Version: 15.0.0
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url('/'), PHP_URL_HOST),
              array('genzone-test.local', 'genzone.altervista.org'), true)) { return; }

function gzmedia_add_editor_box() {
    add_meta_box('gzmedia-article','GENZONE · Fotografie e contenuti social verificati',
       'gzmedia_editor_box','post','normal','high');
}
add_action('add_meta_boxes','gzmedia_add_editor_box');

function gzmedia_editor_box($post) {
    wp_nonce_field('gzmedia_save_'.$post->ID,'gzmedia_nonce');
    $keys=array(
      'cover'=>'Foto di copertina: ID media WordPress (sostituisce la grafica redazionale solo dopo approvazione)',
      'inline'=>'Seconda fotografia: ID media WordPress (dopo il secondo paragrafo)',
      'source'=>'Fonte e credit della copertina (autore e pagina originale)',
      'inline_source'=>'Fonte e credit della fotografia interna (se diversa)',
      'inline_license'=>'Licenza della fotografia interna (se diversa)',
      'inline_alt'=>'Soggetto della fotografia interna (se diverso)',
      'license'=>'Licenza/permesso esplicito di riutilizzo delle fotografie',
      'alt'=>'Soggetto esatto fotografato (alt text)',
      'social'=>'URL del singolo video o post social ufficiale relativo alla notizia',
      'social_source'=>'Fonte e descrizione del video/post (chi lo ha pubblicato)',
    );
    echo '<p>Le immagini devono provenire dalla Libreria Media e avere diritti verificati; ' .
         'non usare foto tratte a caso da Google o dagli articoli di altre testate.</p>';
    foreach ($keys as $key=>$label) {
       $value=get_post_meta($post->ID,'_gzmedia_'.$key,true);
       echo '<p><label for="gzmedia-'.esc_attr($key).'"><strong>'.esc_html($label).
            '</strong></label><br><input class="widefat" type="text" id="gzmedia-'.esc_attr($key).
            '" name="gzmedia_'.esc_attr($key).'" value="'.esc_attr($value).'">' .
            (in_array($key,array('cover','inline'),true) ? '<button type="button" class="button gzmedia-select" data-target="gzmedia-'.esc_attr($key).'">Scegli dalla Libreria Media</button>' : '') . '</p>';
    }
    $approved=get_post_meta($post->ID,'_gzmedia_approved',true)==='yes';
    echo '<p><label><input type="checkbox" name="gzmedia_approved" value="yes" ' .
       checked($approved,true,false) .'> Confermo soggetto esatto, fonte, diritti e pertinenza dei media indicati.</label></p>';
    echo '<p><small>La conferma si applica solo ai media caricati e documentati. ' .
         'Se manca un elemento richiesto, la nuova copertina o il nuovo contenuto non viene pubblicato.</small></p>';
}

function gzmedia_admin_picker($hook) {
    if (!in_array($hook,array('post.php','post-new.php'),true)) return;
    $screen=get_current_screen();
    if (!$screen || $screen->post_type!=='post') return;
    wp_enqueue_media();
    add_action('admin_footer',static function () { ?>
<script>
(function(){
 document.querySelectorAll('.gzmedia-select').forEach(button=>{
  button.addEventListener('click',()=>{
   if(!window.wp || !wp.media)return;
   const field=document.getElementById(button.dataset.target);if(!field)return;
   const dialog=wp.media({title:'Scegli una fotografia con diritti verificati',
      button:{text:'Usa questa fotografia'},multiple:false,library:{type:'image'}});
   dialog.on('select',()=>{const asset=dialog.state().get('selection').first();
      if(asset)field.value=String(asset.get('id'));});
   dialog.open();
  });
 });
})();
</script>
<?php });
}
add_action('admin_enqueue_scripts','gzmedia_admin_picker');

function gzmedia_safe_official_url($url) {
    $parts=wp_parse_url((string)$url);
    if (!is_array($parts) || ($parts['scheme']??'')!=='https' ||
        isset($parts['user']) || isset($parts['pass']) || isset($parts['port']) ||
        isset($parts['fragment'])) return '';
    $host=strtolower((string)($parts['host']??''));
    $path=(string)($parts['path']??'');
    $query=(string)($parts['query']??'');
    $valid=false;
    if (in_array($host,array('youtube.com','www.youtube.com','youtu.be'),true)) {
        $valid = ($host==='youtu.be' && preg_match('~^/[a-zA-Z0-9_-]{11}/?$~',$path))
              || (preg_match('~^/watch/?$~',$path) && preg_match('~(?:^|&)v=[a-zA-Z0-9_-]{11}(?:&|$)~',$query))
              || preg_match('~^/(?:shorts|live)/[a-zA-Z0-9_-]{11}/?$~',$path);
    } elseif (in_array($host,array('www.instagram.com','instagram.com'),true)) {
        $valid=(bool)preg_match('~^/(?:p|reel)/[a-zA-Z0-9_-]+/?$~',$path);
    } elseif (in_array($host,array('www.tiktok.com','tiktok.com'),true)) {
        $valid=(bool)preg_match('~^/@[a-zA-Z0-9_.]+/video/[0-9]+/?$~',$path);
    } elseif (in_array($host,array('vimeo.com','www.vimeo.com'),true)) {
        $valid=(bool)preg_match('~^/[0-9]+/?$~',$path);
    }
    return $valid ? esc_url_raw($url,array('https')) : '';
}

function gzmedia_valid_attachment($id) {
    $id=(int)$id;
    if ($id<1 || !wp_attachment_is_image($id)) return 0;
    $url=wp_get_attachment_url($id);
    if (!$url) return 0;
    $base=wp_get_upload_dir();
    $path=wp_parse_url($url,PHP_URL_PATH);
    $basepath=wp_parse_url($base['baseurl'],PHP_URL_PATH);
    $imageHost=wp_parse_url($url,PHP_URL_HOST);
    $uploadHost=wp_parse_url($base['baseurl'],PHP_URL_HOST);
    if (!$imageHost || $imageHost!==$uploadHost ||
        !is_string($path) || !is_string($basepath) ||
        strpos($path,rtrim($basepath,'/').'/')!==0) return 0;
    return $id;
}

function gzmedia_approved($post_id) {
    return get_post_meta($post_id,'_gzmedia_approved',true)==='yes' &&
       trim((string)get_post_meta($post_id,'_gzmedia_source',true))!=='' &&
       trim((string)get_post_meta($post_id,'_gzmedia_license',true))!=='' &&
       trim((string)get_post_meta($post_id,'_gzmedia_alt',true))!=='';
}

function gzmedia_save($post_id) {
    if (!isset($_POST['gzmedia_nonce']) ||
        !wp_verify_nonce(sanitize_text_field(wp_unslash($_POST['gzmedia_nonce'])),'gzmedia_save_'.$post_id) ||
        (defined('DOING_AUTOSAVE') && DOING_AUTOSAVE) ||
        !current_user_can('edit_post',$post_id)) return;
    foreach (array('cover','inline','source','inline_source','inline_license','inline_alt','license','alt','social','social_source') as $key) {
        $raw=isset($_POST['gzmedia_'.$key]) ? wp_unslash($_POST['gzmedia_'.$key]) : '';
        $val=($key==='cover'||$key==='inline') ? (string)max(0,(int)$raw) : sanitize_text_field($raw);
        update_post_meta($post_id,'_gzmedia_'.$key,$val);
    }
    $confirmed=isset($_POST['gzmedia_approved']) && $_POST['gzmedia_approved']==='yes';
    update_post_meta($post_id,'_gzmedia_approved',$confirmed?'yes':'no');
    // Only an explicit, rights-confirmed decision may change WordPress featured media.
    // Keep existing photo and original file unless a new valid image is supplied.
    if ($confirmed && gzmedia_approved($post_id)) {
        $cover=gzmedia_valid_attachment(get_post_meta($post_id,'_gzmedia_cover',true));
        if ($cover) { set_post_thumbnail($post_id,$cover); }
    }
}
add_action('save_post_post','gzmedia_save');

/** Replace only the generic placeholder cover and only for a cleared attachment. */
function gzmedia_override_cover($html,$post_id,$thumbnail_id,$size,$attr) {
    if (is_admin() || !gzmedia_approved($post_id)) return $html;
    $cover=gzmedia_valid_attachment(get_post_meta($post_id,'_gzmedia_cover',true));
    if (!$cover) return $html;
    $alt=(string)get_post_meta($post_id,'_gzmedia_alt',true);
    return wp_get_attachment_image($cover,$size,false,
          array_merge(is_array($attr)?$attr:array(),array('alt'=>$alt,'loading'=>'lazy')));
}
add_filter('post_thumbnail_html','gzmedia_override_cover',20,5);

/** Inline contextual image and official source link; never fabricate source content. */
function gzmedia_append_article_media($content) {
    if (is_admin() || is_feed() || !is_singular('post') ||
        !in_the_loop() || !is_main_query()) return $content;
    $id=get_the_ID();
    if (get_post_meta($id,'_gzmedia_approved',true)!=='yes') return $content;
    $credit=get_post_meta($id,'_gzmedia_inline_source',true);
    if (!$credit) { $credit=get_post_meta($id,'_gzmedia_source',true); }
    $license=get_post_meta($id,'_gzmedia_inline_license',true);
    if (!$license) { $license=get_post_meta($id,'_gzmedia_license',true); }
    $alt=get_post_meta($id,'_gzmedia_inline_alt',true);
    if (!$alt) { $alt=get_post_meta($id,'_gzmedia_alt',true); }
    $inline=gzmedia_valid_attachment(get_post_meta($id,'_gzmedia_inline',true));
    if ($inline && gzmedia_approved($id) && strpos($content,'data-gzmedia-inline="1"')===false) {
        $pic='<figure class="gzmedia-inline" data-gzmedia-inline="1">' .
             wp_get_attachment_image($inline,'large',false,array('alt'=>$alt,'loading'=>'lazy')) .
             '<figcaption>'.esc_html($credit).' · '.esc_html($license).'</figcaption></figure>';
        $parts=preg_split('~(</p>)~i',$content,-1,PREG_SPLIT_DELIM_CAPTURE);
        $out=''; $count=0; $done=false;
        foreach ($parts as $part) {
            $out.=$part;
            if (strtolower($part)==='</p>' && ++$count===2) { $out.=$pic; $done=true; }
        }
        $content=$done?$out:$content.$pic;
    }
    $raw=get_post_meta($id,'_gzmedia_social',true);
    $url=gzmedia_safe_official_url($raw);
    $who=trim((string)get_post_meta($id,'_gzmedia_social_source',true));
    if (!$url || $who==='' || strpos($content,'data-gzmedia-social="1"')!==false) return $content;
    // Link first; YouTube/Vimeo embed is click-to-load, Instagram/TikTok use official post links.
    $host=strtolower((string)wp_parse_url($url,PHP_URL_HOST));
    $frame='';
    if (in_array($host,array('youtube.com','www.youtube.com','youtu.be','vimeo.com','www.vimeo.com','instagram.com','www.instagram.com','tiktok.com','www.tiktok.com'),true)) {
        $frame='<div class="gzmedia-frame" data-gzmedia-embed="'.esc_attr($url).'">' .
          '<button type="button" class="gzmedia-play">▶ Riproduci il video ufficiale</button></div>';
    }
    return $content.'<aside class="gzmedia-official" data-gzmedia-social="1">' .
        '<h3>Il contenuto originale</h3><p>'.esc_html($who).'</p>'.$frame.
        '<p><a href="'.esc_url($url).'" rel="noopener noreferrer" target="_blank">Apri il post o video ufficiale</a></p></aside>';
}
add_filter('the_content','gzmedia_append_article_media',85);

/** WordPress Tools panel: transparent per-post media coverage, no fabricated assets. */
function gzmedia_register_audit() {
    add_management_page('GENZONE · Controllo media','GENZONE · Controllo media',
      'edit_posts','genzone-media-audit','gzmedia_audit_page');
}
add_action('admin_menu','gzmedia_register_audit');

/**
 * Audit pre-existing WordPress media as present, not automatically rights-cleared.
 * Detection is intentionally conservative and never modifies original content.
 */
function gzmedia_inventory_item($post) {
    $id = (int) $post->ID;
    $approved = gzmedia_approved($id);
    $cover = $approved && gzmedia_valid_attachment(get_post_meta($id,'_gzmedia_cover',true));
    $inline = $approved && gzmedia_valid_attachment(get_post_meta($id,'_gzmedia_inline',true));
    $url = gzmedia_safe_official_url(get_post_meta($id,'_gzmedia_social',true));
    $source = trim((string)get_post_meta($id,'_gzmedia_social_source',true));
    $video = get_post_meta($id,'_gzmedia_approved',true)==='yes' && $url && $source!=='';
    $original_cover = (int) get_post_thumbnail_id($id);
    $body = (string) $post->post_content;
    $body_image = (bool)preg_match('~<img\\b|<!--\\s*wp:image\\b|\\[gallery\\b~i',$body);
    $body_embed = (bool)preg_match('~<iframe\\b|<video\\b|<!--\\s*wp:embed\\b|\\[embed\\b|\\[video\\b|genzone-social-player-|genzone-v10-social-embed~i',$body);
    $social_link = (bool)preg_match('~https?://(?:www\\.)?(?:instagram\\.com/(?:p|reel)/|tiktok\\.com/@[^/\\s]+/video/|youtube\\.com/watch\\?|youtu\\.be/|vimeo\\.com/\\d+)~i',$body);
    $cover_state = $cover ? 'Verificata V15' : ($original_cover ? 'Esistente · diritti da verificare' : 'Assente');
    $inline_state = $inline ? 'Verificata V15' : ($body_image ? 'Immagine presente · diritti da verificare' : 'Assente');
    $video_state = $video ? 'Verificato V15' : ($body_embed ? 'Embed presente · pertinenza da verificare' :
        ($social_link ? 'Link social presente · da verificare' : 'Assente'));
    $title = get_the_title($post);
    $is_demo = (bool)preg_match('~^\\s*(?:\\[DEMO\\]|TEST\\s+PRIVATO)~iu', $title);
    return array(
        'priority'=>$is_demo ? 'Test / demo' : 'Articolo editoriale',
        'id'=>$id,'title'=>$title,'slug'=>$post->post_name,
        'date'=>get_the_date('Y-m-d',$id),'status'=>$post->post_status,
        'thumbnail_id'=>$original_cover,
        'cover'=>$cover_state,'inline'=>$inline_state,'video'=>$video_state,
    );
}

/** Protect exported spreadsheet users against CSV formula injection in post titles. */
function gzmedia_csv_safe($value) {
    $value=(string)$value;
    return preg_match('/^[\\s]*[=+@-]/u',$value) ? "'" . $value : $value;
}

/** Private, read-only CSV inventory to make bulk editorial research possible. */
function gzmedia_export_inventory() {
    if (!current_user_can('edit_posts')) { wp_die('Accesso non autorizzato.'); }
    check_admin_referer('gzmedia_export_inventory');
    $filename = 'genzone-audit-media-' . gmdate('Ymd-His') . '.csv';
    nocache_headers();
    header('Content-Type: text/csv; charset=utf-8');
    header('Content-Disposition: attachment; filename="' . $filename . '"');
    $stream = fopen('php://output','w');
    if (!$stream) { wp_die('Impossibile aprire il report.'); }
    fputcsv($stream,array('post_id','slug','titolo','data','stato','id_copertina_attuale',
        'copertina','immagine_interna','video_social','tipo'));
    for ($page=1; $page<=100; $page++) {
        $q = new WP_Query(array('post_type'=>'post',
           'post_status'=>array('publish','draft','pending','future','private'),
           'posts_per_page'=>100,'paged'=>$page,'orderby'=>'ID','order'=>'ASC'));
        foreach ($q->posts as $post) {
            $item=gzmedia_inventory_item($post);
            fputcsv($stream,array($item['id'],$item['slug'],gzmedia_csv_safe($item['title']),
              $item['date'],$item['status'],$item['thumbnail_id'],
              $item['cover'],$item['inline'],$item['video'],$item['priority']));
        }
        if ($page >= $q->max_num_pages) { break; }
    }
    fclose($stream);
    exit;
}
add_action('admin_post_gzmedia_export_inventory','gzmedia_export_inventory');

function gzmedia_audit_page() {
    if (!current_user_can('edit_posts')) { wp_die('Accesso non autorizzato.'); }
    $paged=isset($_GET['paged']) ? max(1,(int)$_GET['paged']) : 1;
    $query=new WP_Query(array('post_type'=>'post','post_status'=>array('publish','draft'),
      'posts_per_page'=>30,'paged'=>$paged,'orderby'=>'date','order'=>'DESC'));
    echo '<div class="wrap"><h1>GENZONE · Fotografie, copertine e video</h1>' .
      '<p>Qui sono elencati i media effettivamente confermati per ogni articolo. ' .
      'Un media già presente non è automaticamente una fotografia verificata: controlla soggetto, autore e diritti.</p>' .
      '<p><a class="button button-primary" href="' .
      esc_url(wp_nonce_url(admin_url('admin-post.php?action=gzmedia_export_inventory'),'gzmedia_export_inventory')) .
      '">Esporta report CSV completo</a> <small>Report in sola lettura: non cambia gli articoli.</small></p>' .
      '<table class="widefat striped"><thead><tr><th>Articolo</th><th>Tipo</th><th>Foto copertina verificata</th>' .
      '<th>Foto nel testo</th><th>Social o video ufficiale</th><th>Intervento</th></tr></thead><tbody>';
    foreach ($query->posts as $post) {
        $item=gzmedia_inventory_item($post);
        echo '<tr><td><strong>'.esc_html($item['title']).'</strong><br><small>' .
          esc_html($item['date']).'</small></td><td>' .
          esc_html($item['priority']).'</td><td>' .
          esc_html($item['cover']) . '</td><td>' .
          esc_html($item['inline']) . '</td><td>' .
          esc_html($item['video']) .
          '</td><td><a href="'.esc_url(get_edit_post_link($post->ID)).'">Gestisci media</a></td></tr>';
    }
    echo '</tbody></table>';
    if ($query->max_num_pages > 1) {
        $base=add_query_arg('paged','%#%',menu_page_url('genzone-media-audit',false));
        echo '<div class="tablenav"><div class="tablenav-pages">' .
          paginate_links(array('base'=>$base,'format'=>'','current'=>$paged,
            'total'=>$query->max_num_pages)) . '</div></div>';
    }
    echo '</div>';
}

/** Restricted API for an approved automated media-ingestion workflow.
 * No anonymous endpoint and no remote image downloads in PHP.
 * The caller must upload a licensed image to WordPress Media Library first.
 */
function gzmedia_register_rest() {
    register_rest_route('genzone/v1','/article-media/(?P<id>[0-9]+)',array(
        'methods'=>'POST',
        'permission_callback'=>static function ($request) {
            return current_user_can('edit_post',(int)$request['id']);
        },
        'callback'=>'gzmedia_rest_apply',
    ));
}
add_action('rest_api_init','gzmedia_register_rest');

function gzmedia_rest_apply($request) {
    $id=(int)$request['id'];
    if (get_post_type($id)!=='post' || !current_user_can('edit_post',$id)) {
        return new WP_Error('gzmedia_forbidden','Articolo non autorizzato',array('status'=>403));
    }
    $cover=absint($request->get_param('cover'));
    $inline=absint($request->get_param('inline'));
    $source=sanitize_text_field((string)$request->get_param('source'));
    $license=sanitize_text_field((string)$request->get_param('license'));
    $alt=sanitize_text_field((string)$request->get_param('alt'));
    $inlineSource=sanitize_text_field((string)$request->get_param('inline_source'));
    $inlineLicense=sanitize_text_field((string)$request->get_param('inline_license'));
    $inlineAlt=sanitize_text_field((string)$request->get_param('inline_alt'));
    $social=trim((string)$request->get_param('social'));
    $socialSource=sanitize_text_field((string)$request->get_param('social_source'));
    if ($request->get_param('approved')!==true ||
        (($cover || $inline) && (!$source || !$license || !$alt)) ||
        (!$cover && !$inline && !$social) ||
        ($cover && !gzmedia_valid_attachment($cover)) ||
        ($inline && !gzmedia_valid_attachment($inline)) ||
        ($social!=='' && (!gzmedia_safe_official_url($social) || !$socialSource))) {
        return new WP_Error('gzmedia_invalid',
            'Media incompleti: servono ID locali validi, fonte, licenza e approvazione.',
            array('status'=>400));
    }
    $values=array('cover'=>$cover,'inline'=>$inline,'source'=>$source,'license'=>$license,
       'alt'=>$alt,'inline_source'=>$inlineSource,'inline_license'=>$inlineLicense,
       'inline_alt'=>$inlineAlt,'social'=>$social,'social_source'=>$socialSource);
    foreach ($values as $key=>$value) { update_post_meta($id,'_gzmedia_'.$key,$value); }
    update_post_meta($id,'_gzmedia_approved','yes');
    if ($cover) { set_post_thumbnail($id,$cover); }
    return array('post_id'=>$id,'approved'=>true,'featured_media'=>$cover,
                 'inline_media'=>$inline,'social'=>($social!==''));
}

function gzmedia_assets() {
    wp_enqueue_style('gzmedia-style',plugin_dir_url(__FILE__).'genzone-v13-assets/article-media.css',array(),'15.0.0');
    wp_enqueue_script('gzmedia-script',plugin_dir_url(__FILE__).'genzone-v13-assets/article-media.js',array(),'15.0.0',true);
}
add_action('wp_enqueue_scripts','gzmedia_assets',75);
