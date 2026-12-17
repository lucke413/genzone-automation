<?php
/**
 * GENZONE Secure Bridge: signed Commons media ingest + publication of fully
 * approved stories. This file is not a standalone WordPress plugin.
 */
if (!defined('ABSPATH')) { exit; }

/** Escaped light editorial accents; no HTML from dossier text is trusted. */
function gzbr_inline_emphasis($text) {
    $safe = esc_html((string)$text);
    // Strong facts, highlighted takeaways and optional fuchsia underline.
    $safe = preg_replace('~\*\*([^*]{2,140})\*\*~u', '<strong>$1</strong>', $safe);
    $safe = preg_replace('~==([^=]{2,140})==~u',
       '<mark style="background:#d9ff67;color:#261238;padding:0 .15em">$1</mark>', $safe);
    $safe = preg_replace('~__([^_]{2,140})__~u',
       '<u style="text-decoration-color:#ff4fc3;text-decoration-thickness:3px;text-underline-offset:3px">$1</u>', $safe);
    return $safe;
}

/** Only canonical Commons file URLs, never an arbitrary host or download URL. */
function gzbr_commons_source($src) {
    if (!is_string($src) || strlen($src) > 500) return false;
    $url = wp_parse_url($src);
    if (!is_array($url) || ($url['scheme'] ?? '') !== 'https' ||
        ($url['host'] ?? '') !== 'commons.wikimedia.org' ||
        isset($url['user']) || isset($url['pass']) || isset($url['port']) ||
        isset($url['query']) || isset($url['fragment'])) return false;
    $path = rawurldecode((string)($url['path'] ?? ''));
    return preg_match('~^/wiki/File:[A-Za-z0-9À-ÿ _().,\x27%-]{5,240}\.(?:jpg|jpeg)$~uiD', $path) === 1;
}

function gzbr_commons_upload(WP_REST_Request $request) {
    if (!gzbr_allowed_site()) return new WP_Error('gzbr_site','Sito non valido.',array('status'=>403));
    $p = $request->get_json_params();
    if (!is_array($p) || ($p['rights_verified'] ?? null) !== true ||
        ($p['exact_subject_verified'] ?? null) !== true ||
        !gzbr_commons_source($p['source_page'] ?? null)) {
        return new WP_Error('gzbr_photo_rights','Fonte o verifiche foto mancanti.',array('status'=>400));
    }
    $allow = gzbr_photo_licenses();
    $license = $p['license'] ?? '';
    if (!is_string($license) || !isset($allow[$license]) ||
        ($p['license_url'] ?? '') !== $allow[$license]) {
        return new WP_Error('gzbr_photo_license','Licenza non ammessa.',array('status'=>400));
    }
    foreach (array('credit','alt','filename','content_base64') as $key) {
        if (!isset($p[$key]) || !is_string($p[$key]) || trim($p[$key]) === '') {
            return new WP_Error('gzbr_photo_required','Dati foto mancanti.',array('status'=>400));
        }
    }
    if (strlen($p['credit']) > 160 || strlen($p['alt']) < 8 || strlen($p['alt']) > 200 ||
        !preg_match('/^[a-z0-9][a-z0-9-]{5,135}\.jpg$/D', $p['filename']) ||
        strlen($p['content_base64']) > 3800000) {
        return new WP_Error('gzbr_photo_invalid','Dati foto non validi.',array('status'=>400));
    }
    $source = $p['source_page'];
    $existing = get_posts(array('post_type'=>'attachment','post_status'=>'inherit',
        'posts_per_page'=>2,'meta_key'=>'_gzbr_commons_source','meta_value'=>$source,
        'fields'=>'ids','suppress_filters'=>true));
    if ($existing) {
        $id = (int)$existing[0];
        if (wp_attachment_is_image($id)) {
            return rest_ensure_response(array('media_id'=>$id,'status'=>'existing','source_page'=>$source));
        }
    }
    $image = base64_decode($p['content_base64'], true);
    if ($image === false || strlen($image) < 20000 || strlen($image) > 2800000) {
        return new WP_Error('gzbr_photo_size','File foto non valido o troppo grande.',array('status'=>400));
    }
    $info = @getimagesizefromstring($image);
    if (!is_array($info) || ($info['mime'] ?? '') !== 'image/jpeg' ||
        ($info[0] ?? 0) < 600 || ($info[1] ?? 0) < 300 ||
        ($info[0] ?? 99999) > 4000 || ($info[1] ?? 99999) > 4000) {
        return new WP_Error('gzbr_photo_type','Servono JPG reali, da 600px e dimensioni sicure.',array('status'=>400));
    }
    $uploaded = wp_upload_bits($p['filename'], null, $image);
    if (!is_array($uploaded) || !empty($uploaded['error']) || empty($uploaded['file'])) {
        return new WP_Error('gzbr_upload_failed','Impossibile salvare foto su WordPress.',array('status'=>500));
    }
    $attachment_id = wp_insert_attachment(array(
        'post_mime_type'=>'image/jpeg',
        'post_title'=>sanitize_text_field($p['alt']),
        'post_content'=>'',
        'post_excerpt'=>'',
        'post_status'=>'inherit',
    ), $uploaded['file'], 0, true);
    if (is_wp_error($attachment_id) || !is_int($attachment_id) || $attachment_id < 1) {
        @unlink($uploaded['file']);
        return new WP_Error('gzbr_attachment_failed','Impossibile registrare allegato.',array('status'=>500));
    }
    require_once ABSPATH.'wp-admin/includes/image.php';
    $metadata = wp_generate_attachment_metadata($attachment_id, $uploaded['file']);
    if (is_array($metadata)) wp_update_attachment_metadata($attachment_id, $metadata);
    update_post_meta($attachment_id,'_gzbr_commons_source',esc_url_raw($source));
    update_post_meta($attachment_id,'_gzbr_commons_credit',sanitize_text_field($p['credit']));
    update_post_meta($attachment_id,'_gzbr_commons_license',sanitize_text_field($license));
    update_post_meta($attachment_id,'_gzbr_commons_license_url',esc_url_raw($p['license_url']));
    update_post_meta($attachment_id,'_gzbr_media_verified','yes');
    update_post_meta($attachment_id,'_wp_attachment_image_alt',sanitize_text_field($p['alt']));
    return new WP_REST_Response(array('media_id'=>$attachment_id,'status'=>'created','source_page'=>$source),201);
}

function gzbr_photo_licenses() {
    $out=array('CC0'=>'https://creativecommons.org/publicdomain/zero/1.0/');
    foreach(array('2.0','2.5','3.0','4.0') as $v) {
        $out['CC BY '.$v]='https://creativecommons.org/licenses/by/'.$v.'/';
        $out['CC BY-SA '.$v]='https://creativecommons.org/licenses/by-sa/'.$v.'/';
    }
    return $out;
}
function gzbr_attribution($data) {
    $source = (string)$data['source_page'];
    $license = (string)$data['license'];
    $license_url = (string)($data['license_url'] ?? '');
    $allow=gzbr_photo_licenses();
    if (!gzbr_commons_source($source) || !isset($allow[$license])) return '';
    $required=$allow[$license];
    if ($license_url !== $required) return '';
    return '<a href="'.esc_url($source).'" rel="license external noopener" target="_blank">'.
      esc_html($data['credit']).'</a> · <a href="'.esc_url($license_url).
      '" rel="license external noopener" target="_blank">'.esc_html($license).'</a>';
}

function gzbr_publish_approved(WP_REST_Request $request) {
    $p = $request->get_json_params();
    if (!is_array($p) || ($p['publication_authorized'] ?? false) !== true) {
        return new WP_Error('gzbr_no_publish_approval','Autorizzazione pubblicazione mancante.',array('status'=>400));
    }
    $cover = $p['cover'] ?? null;
    $inside = $p['inside_photo'] ?? null;
    // Fix10: cover + up to 3 inside photos, distinct licensed sources.
    $inside_list = $p['inside_photos'] ?? ($inside!==null ? array($inside) : array());
    $inside_ill = $p['inside_illustrations'] ?? array();
    // Luca 17/12: every article carries 2-3 distinct contextual inside
    // images (licensed first, declared pertinent illustration fallback).
    if (!is_array($inside_list) || !is_array($inside_ill) ||
        count($inside_list)+count($inside_ill)<2 ||
        count($inside_list)+count($inside_ill)>3)
        return new WP_Error('gzbr_inside_count','Servono 2-3 immagini interne contestuali distinte.',array('status'=>400));
    $graphic=($p['media_mode']??'')==='editorial_graphic'; // Illustration cover + licensed inside photos: explicitly allowed (17/12 #245).
    if($graphic) {
        if(($p['graphic_override']??false)!==true)return new WP_Error('gzbr_graphic_manual','Grafica solo con autorizzazione esplicita.',array('status'=>400));
        if(!gzbr_graphic_ready($cover,$p))return new WP_Error('gzbr_graphic','Copertina originale non verificata.',array('status'=>400));
    } else {
    $single=($p['media_mode']??'')==='commons_cover';
    if (!is_array($cover) || (!$single && !$inside_list) || !gzbr_attribution($cover)) {
        return new WP_Error('gzbr_credits','Crediti fotografici e licenze mancanti.',array('status'=>400));
    }
    }
    $photo_sources=array();
    foreach (array_merge($graphic?array():array($cover),$inside_list) as $photo) {
        if (!is_array($photo) || !gzbr_attribution($photo) ||
            isset($photo_sources[$photo['source_page']??'']))
            return new WP_Error('gzbr_credits','Foto interna duplicata o senza licenza.',array('status'=>400));
        $photo_sources[$photo['source_page']]=true;
        if (!gzbr_commons_source($photo['source_page'] ?? '')) {
            return new WP_Error('gzbr_source','Origine foto non ammessa.',array('status'=>400));
        }
        $id=$photo['media_id'] ?? 0;
        if (!is_int($id) || get_post_meta($id,'_gzbr_commons_source',true) !== $photo['source_page'] ||
            get_post_meta($id,'_gzbr_media_verified',true) !== 'yes' ||
            get_post_meta($id,'_gzbr_commons_license',true) !== $photo['license']) {
            return new WP_Error('gzbr_media_mismatch','Foto non presente tra le immagini Commons approvate.',array('status'=>400));
        }
    }
    $scheduled = $request->get_route()==='/genzone-bridge/v1/schedule-approved';
    $at = $scheduled ? gzbr_parse_slot($p['schedule_rome']??null) : null;
    if ($scheduled && !$at) return new WP_Error('gzbr_schedule_time','Orario futuro non valido.',array('status'=>400));
    $today=gzbr_today_scheduling_posts();
    $breaking=($p['publication_kind']??'')==='breaking';
    if($breaking){
        $stamp=$p['breaking_verified_at']??'';
        $verified=is_string($stamp)?strtotime($stamp):false;
        $reason=$p['breaking_reason']??'';
        if($scheduled||!$verified||$verified>time()+60||time()-$verified>10800||
            !is_string($reason)||strlen(trim($reason))<30||strlen($reason)>300||
            count($p['sources']??array())<2)
            return new WP_Error('gzbr_breaking_invalid','Notizia straordinaria non verificata o scaduta.',array('status'=>400));
        if(count($today)-gzbr_ordinary_count($today)>=3)
            return new WP_Error('gzbr_breaking_limit','Limite straordinario raggiunto.',array('status'=>409));
    }elseif(gzbr_ordinary_count($today)>=15)
        return new WP_Error('gzbr_daily_limit','Limite quotidiano raggiunto, inclusi programmati.',array('status'=>409));
    if ($scheduled) {
        $gmt=$at->setTimezone(new DateTimeZone('UTC'))->format('Y-m-d H:i:s');
        foreach($today as $other)if($other->post_date_gmt===$gmt)
            return new WP_Error('gzbr_slot_taken','Orario già occupato.',array('status'=>409));
    }
    foreach (array_slice($inside_list,$graphic?1:0) as $candidate) {
        if (!$graphic && gzbr_pending_photo_conflict($cover,$candidate))
            return new WP_Error('gzbr_photo_reserved','Immagine già riservata in un articolo programmato.',array('status'=>409));
    }
    // Validate requested social blocks BEFORE creating any draft.
    // An incorrect account or unrelated TikTok must not leave a stale post.
    $embeds = gzbr_social_approved($p['social_embeds'] ?? array());
    if ($embeds === false) {
        return new WP_Error('gzbr_social_unverified','Post/Reel non verificato per questa storia.',array('status'=>400));
    }
    // A poll is optional for historical dossiers, but new approved issues
    // can carry exactly one verified editorial question and 2-4 choices.
    $poll = null;
    if (array_key_exists('poll', $p)) {
        $poll = gzbr_poll_validate($p['poll']);
        if ($poll === false) {
            return new WP_Error('gzbr_poll_invalid','Sondaggio non valido.',array('status'=>400));
        }
    }
    // Existing validator performs fact-source, original copy, body length,
    // photo existence and duplicate checks. It can ONLY create a draft.
    $created = gzbr_create_draft($request);
    if (is_wp_error($created)) return $created;
    if (!($created instanceof WP_REST_Response)) {
        return new WP_Error('gzbr_draft','Bozza non verificabile.',array('status'=>500));
    }
    $d = $created->get_data();
    $id = (int)($d['id'] ?? 0);
    if ($id < 1 || get_post_status($id) !== 'draft') {
        return new WP_Error('gzbr_draft','Bozza non creata.',array('status'=>500));
    }
    // Approved official posts render automatically inside article.
    $social_html = '';
    foreach ($embeds as $embed) {
        // WordPress parses these shortcodes server-side. Embeds are automatic.
        $social_html .= "\n[genzone_social provider=\"" . esc_attr($embed['provider']) .
          "\" url=\"" . esc_attr($embed['url']) . "\" title=\"" .
          esc_attr(str_replace('"','',$embed['title'])) . "\"]\n";
    }
    // Avoid a prominent photo-sources section; keep legally required CC BY attribution.
    $cover_kind = in_array($p['cover_kind']??'',array('ai_illustration','original_illustration'),true) ? $p['cover_kind'] : 'original_illustration';
    $cover_credit = $cover_kind==='ai_illustration'
      ? 'Immagine generata con intelligenza artificiale (illustrazione, non fotografia dell’evento)'
      : 'Illustrazione editoriale originale GENZONE (non fotografia dell’evento)';
    $credits = $graphic
      ? '<details class="gzbr-photo-credits"><summary aria-label="Informazioni sulle immagini">ⓘ</summary><p>Copertina: <span class="gzbr-original-cover-credit">'.esc_html($cover_credit).'</span> '.
        implode(' ',array_map(static function($photo){return 'Immagine interna: '.gzbr_attribution($photo).'.';},$inside_list)).' '.implode(' ',array_map(static function($ill){return 'Illustrazione interna: '.esc_html($ill['credit']??'Illustrazione editoriale originale GENZONE').'.';},$inside_ill)).'</p></details>'
      : '<details class="gzbr-photo-credits" style="margin:1.5rem 0;font-size:.8rem;opacity:.8">'.
      '<summary aria-label="Autore, origine e licenza delle fotografie" title="Informazioni sulle immagini" style="font-size:1rem;cursor:pointer">ⓘ</summary><p>'.
      'Copertina: '.gzbr_attribution($cover).' · Foto di repertorio, ridimensionata; non necessariamente relativa all’evento. '.
      implode(' ',array_map(static function($photo){return 'Immagine interna: '.gzbr_attribution($photo).'.';},$inside_list)).' '.implode(' ',array_map(static function($ill){return 'Illustrazione interna: '.esc_html($ill['credit']??'Illustrazione editoriale originale GENZONE').'.';},$inside_ill)).'</p></details>';
    $post = get_post($id);
    if (!$post) {
        return new WP_Error('gzbr_post','Articolo non disponibile.',array('status'=>500));
    }
    $post_html = $post->post_content;
    if ($social_html !== '') {
        // Place the original post where the story develops, not after the footer.
        $third = 0; $offset = 0; $at = false;
        while ($third < 3 && ($found = strpos($post_html,'</p>', $offset)) !== false) {
            $at = $found + strlen('</p>');
            $offset = $at;
            $third++;
        }
        if ($at === false) $post_html .= $social_html;
        else $post_html = substr($post_html,0,$at).$social_html.substr($post_html,$at);
    }
    wp_update_post(array('ID'=>$id,'post_content'=>wp_slash($post_html.$credits)));
    if ($poll !== null && !gzbr_poll_install($id,$poll)) {
        return new WP_Error('gzbr_poll_failed','Sondaggio non installato; articolo rimasto in bozza.',array('status'=>500));
    }
    // Optional category slug must refer to a category already present;
    // never create categories through an authenticated write endpoint.
    $slug = isset($p['category_slug']) && is_string($p['category_slug']) ? $p['category_slug'] : '';
    if ($slug && preg_match('/^[a-z0-9-]{3,50}$/D',$slug)) {
        $cat = get_category_by_slug($slug);
        if ($cat) wp_set_post_categories($id,array((int)$cat->term_id));
    }
    if(!gzbr_focus_post_ready($id))return new WP_Error('gzbr_seo_not_ready','Keyword SEO assente o non pertinente; bozza conservata.',array('status'=>409,'post_id'=>$id));
    $focus=gzbr_focus_existing($id,gzbr_focus_provider());
    if ($scheduled) {
        if (!gzbr_parse_slot($p['schedule_rome']??null))return new WP_Error('gzbr_schedule_elapsed','Orario scaduto; bozza non pubblicata.',array('status'=>409));
        $gmt=$at->setTimezone(new DateTimeZone('UTC'))->format('Y-m-d H:i:s');
        // Mark a fully assembled draft before transitioning. A failed transition is recoverable.
        update_post_meta($id,'_gzbr_ready_to_release','yes');
        $published=gzbr_set_future($id,$at);
        if (is_wp_error($published)) return $published;
        update_post_meta($id,'_gzbr_editorial_release','approved-hmac');
        update_post_meta($id,'_gzbr_social_canonical',wp_json_encode($embeds));
        gzbr_store_product_meta($id,$p['product']??null);
        update_post_meta($id,'_gzbr_inside_photos',wp_json_encode(array_map(static function($photo){return array('media_id'=>(int)$photo['media_id'],'source_page'=>$photo['source_page'],'alt'=>$photo['alt']);},$inside_list)));
        return new WP_REST_Response(array('id'=>$id,'status'=>'future','slug'=>get_post_field('post_name',$id),'url'=>get_permalink($id),'schedule_rome'=>$p['schedule_rome'],'focus_keyword'=>$focus),201);
    }
    if($breaking)update_post_meta($id,'_gzbr_publication_kind','breaking');
    $published=wp_update_post(array('ID'=>$id,'post_status'=>'publish'),true);
    if (is_wp_error($published) || get_post_status($id)!=='publish' ||
        !has_post_thumbnail($id)) {
        wp_update_post(array('ID'=>$id,'post_status'=>'draft'));
        return new WP_Error('gzbr_publish_failed','Pubblicazione non confermata: articolo lasciato in bozza.',array('status'=>500));
    }
    update_post_meta($id,'_gzbr_editorial_release','approved-hmac');
    update_post_meta($id,'_gzbr_social_canonical',wp_json_encode($embeds));
        gzbr_store_product_meta($id,$p['product']??null);
        update_post_meta($id,'_gzbr_inside_photos',wp_json_encode(array_map(static function($photo){return array('media_id'=>(int)$photo['media_id'],'source_page'=>$photo['source_page'],'alt'=>$photo['alt']);},$inside_list)));
    return new WP_REST_Response(array('id'=>$id,'status'=>'publish',
        'slug'=>get_post_field('post_name',$id),'url'=>get_permalink($id),'focus_keyword'=>$focus),201);
}


/** Fix10: specific named product for the Amazon affiliate box.
 * Name/brand/model/category only: price, ASIN and URLs are never stored. */
function gzbr_store_product_meta($id,$product) {
    if (!is_array($product)) { delete_post_meta($id,'_gzbr_product'); return; }
    $clean=array();
    foreach (array('name','brand','model','category','search_term') as $key) {
        $value=isset($product[$key])&&is_string($product[$key])?trim(sanitize_text_field($product[$key])):'';
        if ($value!=='' && strlen($value)<=130 && !preg_match('~https?://|[<>€$£]~u',$value)) $clean[$key]=$value;
    }
    if (empty($clean['name']) || strlen($clean['name'])<3) { delete_post_meta($id,'_gzbr_product'); return; }
    if (empty($clean['search_term'])) $clean['search_term']=$clean['name'];
    update_post_meta($id,'_gzbr_product',wp_slash(wp_json_encode($clean,JSON_UNESCAPED_UNICODE)));
}

/** Fix10 backfill: add verified inside photos to a signed GENZONE post.
 * Idempotent via _gzbr_inside_photos meta; media must already be approved
 * Commons uploads. Dry-run is handled client-side before calling this. */
function gzbr_repair_inside_photos(WP_REST_Request $request) {
    // Top-up repair (17/12): adds only missing distinct inside images
    // (licensed Commons and/or declared pertinent illustrations) until
    // the post carries 2-3; idempotent by media_id/source, backup once.
    $data=$request->get_json_params();
    $id=is_array($data)?(int)($data['post_id']??0):0;
    $photos=is_array($data)?($data['inside_photos']??array()):array();
    $ills=is_array($data)?($data['inside_illustrations']??array()):array();
    if ($id<1 || !is_array($photos) || !is_array($ills) ||
        (!$photos && !$ills) || count($photos)+count($ills)>3)
        return new WP_Error('gzbr_repair_bad_request','Dati foto interne non validi.',array('status'=>400));
    $post=get_post($id);
    if (!$post || $post->post_type!=='post' ||
        get_post_meta($id,'_gzbr_editorial_release',true)!=='approved-hmac')
        return new WP_Error('gzbr_repair_not_managed','Post non pubblicato dal Bridge GENZONE.',array('status'=>403));
    $existing=json_decode((string)get_post_meta($id,'_gzbr_inside_photos',true),true);
    if (!is_array($existing)) $existing=array();
    $have_ids=array();$have_sources=array();
    foreach ($existing as $row) {
        if (isset($row['media_id'])) $have_ids[(int)$row['media_id']]=true;
        if (!empty($row['source_page'])) $have_sources[$row['source_page']]=true;
    }
    $in_content=substr_count($post->post_content,'gzbr-inside-photo');
    $total=max(count($existing),$in_content);
    if ($total>=3)
        return new WP_REST_Response(array('id'=>$id,'status'=>'already','inside_photos'=>$total),200);
    $figures='';$added=array();
    foreach ($photos as $photo) {
        if ($total+count($added)>=3) break;
        if (!is_array($photo) || !gzbr_attribution($photo) || empty($photo['alt']))
            return new WP_Error('gzbr_repair_unverified','Foto interna senza licenza o alt.',array('status'=>400));
        $media_id=$photo['media_id']??0;
        if (!is_int($media_id) || isset($have_ids[$media_id]) ||
            isset($have_sources[$photo['source_page']??''])) continue;
        if (get_post_meta($media_id,'_gzbr_commons_source',true)!==$photo['source_page'] ||
            get_post_meta($media_id,'_gzbr_media_verified',true)!=='yes')
            return new WP_Error('gzbr_repair_unverified','Foto non tra le Commons approvate.',array('status'=>400));
        $url=wp_get_attachment_url($media_id);
        if (!$url) return new WP_Error('gzbr_repair_unverified','Media non disponibile.',array('status'=>400));
        $figures.='<figure class="wp-block-image genzone-licensed-photo gzbr-inside-photo" data-gz-caption="keep">'.
            '<img src="'.esc_url($url).'" alt="'.esc_attr($photo['alt']).'" loading="lazy">'.
            '<figcaption>'.esc_html($photo['alt']).' <span class="gzbr-inside-credit">'.gzbr_attribution($photo).'</span></figcaption></figure>';
        $added[]=array('media_id'=>$media_id,'source_page'=>$photo['source_page'],'alt'=>$photo['alt']);
        $have_ids[$media_id]=true;$have_sources[$photo['source_page']]=true;
    }
    foreach ($ills as $ill) {
        if ($total+count($added)>=3) break;
        if (!is_array($ill) || !is_int($ill['media_id']??null) ||
            empty($ill['alt']) || empty($ill['caption']) || empty($ill['credit']) ||
            !is_string($ill['slug']??null) ||
            !preg_match('/^[a-z0-9]+(?:-[a-z0-9]+)*-inside-[1-3]$/D',$ill['slug']))
            return new WP_Error('gzbr_repair_unverified','Illustrazione interna non valida.',array('status'=>400));
        $media_id=$ill['media_id'];
        if (isset($have_ids[$media_id])) continue;
        if (get_post_meta($media_id,'_gzbr_graphic_slug',true)!==$ill['slug'] ||
            get_post_meta($media_id,'_gzbr_graphic_title',true)!==sanitize_text_field($post->post_title) ||
            get_post_meta($media_id,'_gzbr_graphic_sha256',true)!==($ill['sha256']??'') ||
            get_post_meta($media_id,'_gzbr_media_verified',true)!=='yes' ||
            get_post_meta($media_id,'_gzbr_commons_source',true)!=='')
            return new WP_Error('gzbr_repair_unverified','Illustrazione interna non verificata.',array('status'=>400));
        $url=wp_get_attachment_url($media_id);
        if (!$url) return new WP_Error('gzbr_repair_unverified','Media non disponibile.',array('status'=>400));
        $figures.='<figure class="wp-block-image gzbr-inside-photo gzbr-inside-illustration" data-gz-caption="keep">'.
            '<img src="'.esc_url($url).'" alt="'.esc_attr($ill['alt']).'" loading="lazy">'.
            '<figcaption>'.esc_html($ill['caption']).' <span class="gzbr-inside-credit">'.
            esc_html($ill['credit']).'</span></figcaption></figure>';
        $added[]=array('media_id'=>$media_id,'source_page'=>'','alt'=>$ill['alt']);
        $have_ids[$media_id]=true;
    }
    if (!$added)
        return new WP_REST_Response(array('id'=>$id,'status'=>'already','inside_photos'=>$total),200);
    $html=$post->post_content;
    $at=strpos($html,'<details class="gzbr-photo-credits"');
    $new=$at===false ? $html.$figures : substr_replace($html,$figures,$at,0);
    if (!get_post_meta($id,'_gzbr_backfill_backup',true))
        update_post_meta($id,'_gzbr_backfill_backup',wp_slash($html));
    $updated=wp_update_post(array('ID'=>$id,'post_content'=>wp_slash($new),
        'post_date'=>$post->post_date,'post_date_gmt'=>$post->post_date_gmt,
        'edit_date'=>true),true);
    if (is_wp_error($updated)) return $updated;
    update_post_meta($id,'_gzbr_inside_photos',wp_json_encode(array_merge($existing,$added)));
    return new WP_REST_Response(array('id'=>$id,'status'=>'repaired',
        'inside_photos'=>$total+count($added),'added'=>count($added)),200);
}

/** Replace an anonymous/graphic cover with a declared pertinent original
 * illustration (subject+title on the image) when no licensed repertory
 * exists. Managed posts only; backup once; dates/status preserved. */
function gzbr_repair_cover_illustration(WP_REST_Request $request) {
    $p=$request->get_json_params();
    if (!is_array($p) || !is_int($p['post_id']??null) ||
        !is_int($p['media_id']??null) || !is_string($p['slug']??null) ||
        !preg_match('/^[a-z0-9]+(?:-[a-z0-9]+)*$/D',$p['slug']) ||
        !is_string($p['sha256']??null) || !preg_match('/^[0-9a-f]{64}$/D',$p['sha256']))
        return new WP_Error('gzbr_cover_input','Dati copertina non validi.',array('status'=>400));
    $post=get_post($p['post_id']);
    if (!$post || $post->post_type!=='post' || $post->post_name!==$p['slug'] ||
        !in_array($post->post_status,array('publish','future'),true) ||
        get_post_meta($post->ID,'_gzbr_editorial_release',true)!=='approved-hmac')
        return new WP_Error('gzbr_cover_scope','Post non gestito dal Bridge GENZONE.',array('status'=>403));
    $id=(int)$post->ID;$media=$p['media_id'];$old=(int)get_post_thumbnail_id($id);
    if ($old===$media)
        return new WP_REST_Response(array('ok'=>true,'id'=>$id,'status'=>'already','media_id'=>$media),200);
    $graphic_slug=get_post_meta($media,'_gzbr_graphic_slug',true);
    if (!in_array($graphic_slug,array($p['slug'],$p['slug'].'-cover',$p['slug'].'-cover-v2'),true) ||
        get_post_meta($media,'_gzbr_graphic_title',true)!==sanitize_text_field($post->post_title) ||
        get_post_meta($media,'_gzbr_graphic_sha256',true)!==$p['sha256'] ||
        get_post_meta($media,'_gzbr_media_verified',true)!=='yes' ||
        get_post_meta($media,'_gzbr_commons_source',true)!=='' ||
        get_post_mime_type($media)!=='image/jpeg')
        return new WP_Error('gzbr_cover_unverified','Illustrazione copertina non verificata.',array('status'=>400));
    if (($p['mode']??'apply')==='check')
        return rest_ensure_response(array('ok'=>true,'id'=>$id,'old_media_id'=>$old));
    if (!get_post_meta($id,'_gzbr_cover_illustration_backup',true))
        update_post_meta($id,'_gzbr_cover_illustration_backup',
            array('thumbnail'=>$old,'content'=>$post->post_content));
    set_post_thumbnail($id,$media);
    if ((int)get_post_thumbnail_id($id)!==$media)
        return new WP_Error('gzbr_cover_thumbnail','Copertina non salvata.',array('status'=>500));
    update_post_meta($id,'_gzbr_media_mode','editorial_graphic');
    update_post_meta($id,'_gzbr_cover_kind','original_illustration');
    update_post_meta($id,'_gzbr_photo_credit','Illustrazione editoriale originale GENZONE (non fotografia dell’evento)');
    update_post_meta($id,'_gzbr_photo_license','original_illustration');
    clean_post_cache($id);
    return new WP_REST_Response(array('ok'=>true,'id'=>$id,'status'=>'repaired',
        'media_id'=>$media,'old_media_id'=>$old,'new_url'=>wp_get_attachment_url($media)),200);
}

add_action('rest_api_init',static function(){
    register_rest_route('genzone-bridge/v1','/upload-commons-photo',array(
        'methods'=>'POST','permission_callback'=>'gzbr_validate_signature',
        'callback'=>'gzbr_commons_upload',
    ));
    register_rest_route('genzone-bridge/v1','/publish-approved',array(
        'methods'=>'POST','permission_callback'=>'gzbr_validate_signature',
        'callback'=>'gzbr_publish_approved',
    ));
    register_rest_route('genzone-bridge/v1','/repair-inside-photos',array(
        'methods'=>'POST','permission_callback'=>'gzbr_validate_signature',
        'callback'=>'gzbr_repair_inside_photos',
    ));
    register_rest_route('genzone-bridge/v1','/repair-cover-illustration',array(
        'methods'=>'POST','permission_callback'=>'gzbr_validate_signature',
        'callback'=>'gzbr_repair_cover_illustration',
    ));
});

/**
 * Compact old credits generated by previous bridge versions at display time.
 * Attribution hyperlinks remain available for Creative Commons compliance;
 * published post content and source metadata remain untouched.
 */
function gzbr_compact_legacy_photo_credits($content) {
    if (!is_string($content) || !is_singular('post') ||
        !in_the_loop() || !is_main_query() ||
        strpos($content, 'gzbr-photo-credits') === false) return $content;
    $pattern = '~<section class="gzbr-photo-credits">\\s*<h2>Crediti fotografici</h2>\\s*(<p>.*?</p>)\s*</section>~si';
    $updated = preg_replace_callback($pattern, static function($match) {
        return '<details class="gzbr-photo-credits" style="margin:1.5rem 0;font-size:.8rem;opacity:.8">' .
               '<summary aria-label="Autore, origine e licenza delle fotografie" title="Informazioni sulle immagini" style="font-size:1rem;cursor:pointer">ⓘ</summary>' . $match[1] . '</details>';
    }, $content);
    return is_string($updated) ? $updated : $content;
}
add_filter('the_content', 'gzbr_compact_legacy_photo_credits', 34);

/**
 * Remove previously visible photo captions only on signed GENZONE posts.
 * Photographer and Creative Commons license links remain inside the small
 * disclosure icon (gzbr-photo-credits); image alt text remains untouched.
 */
function gzbr_hide_photo_captions($content) {
    if (!is_string($content) || !is_singular('post') ||
        !in_the_loop() || !is_main_query() ||
        strpos($content,'genzone-licensed-photo')===false) return $content;
    $post=get_post();
    if (!$post || get_post_meta($post->ID,'_gzbr_editorial_release',true)!=='approved-hmac') return $content;
    return preg_replace_callback(
       '~<figure\\b[^>]*class="[^"]*genzone-licensed-photo[^"]*"[^>]*>.*?</figure>~si',
       static function($match) {
           return preg_replace('~<figcaption\\b[^>]*>.*?</figcaption>~si','',$match[0]);
       },$content);
}
add_filter('the_content','gzbr_hide_photo_captions',37);
