<?php
if (!defined('ABSPATH')) exit;

/** Remove the exact static Popzine card, including on single-post previews. */
function gzav_remove_pop_fact($html) {
    return preg_replace('~<div class="pz-sidebar-panel">\s*<span class="pz-sidebar-tag">POP FACT ✦</span>\s*<h2>Non perderti il meglio\.</h2>\s*<p>Musica, look, creator, quiz e tutte le novità del momento\.</p>\s*</div>~u','',$html);
}
add_action('template_redirect',static function(){
    if (gzav_host_allowed() && is_singular('post') && !is_feed()) ob_start('gzav_remove_pop_fact');
});

function gzav_readings_request($request) {
    global $wpdb;
    $id=(int)$request['id'];
    $post=get_post($id);
    if (!$post || $post->post_type!=='post' || $post->post_status!=='publish' || $post->post_password!=='') {
        return new WP_Error('missing','Articolo non disponibile.',array('status'=>404));
    }
    $key='gzav_readings_'.$id;
    if ($request->get_method()==='POST') {
        $origin=$request->get_header('origin');
        $site=wp_parse_url(home_url('/'));
        $expected=$site['scheme'].'://'.$site['host'].(isset($site['port'])?':'.$site['port']:'');
        if ($origin!==$expected || $request->get_header('x-genzone-read')!=='1')
            return new WP_Error('origin','Origine non valida.',array('status'=>403));
        $ok=$wpdb->query($wpdb->prepare("INSERT INTO {$wpdb->options} (option_name,option_value,autoload) VALUES (%s,'1','no') ON DUPLICATE KEY UPDATE option_value=CAST(option_value AS UNSIGNED)+1",$key));
        if ($ok===false) return new WP_Error('unavailable','Conteggio non disponibile.',array('status'=>503));
    }
    $count=$wpdb->get_var($wpdb->prepare("SELECT option_value FROM {$wpdb->options} WHERE option_name=%s",$key));
    if ($wpdb->last_error) return new WP_Error('unavailable','Conteggio non disponibile.',array('status'=>503));
    $response=rest_ensure_response(array('count'=>(int)$count));
    $response->header('Cache-Control','no-store');
    return $response;
}
add_action('rest_api_init',static function(){
    if (gzav_host_allowed()) register_rest_route('genzone/v1','/readings/(?P<id>[1-9][0-9]*)',array(
        'methods'=>array('GET','POST'),'permission_callback'=>'__return_true','callback'=>'gzav_readings_request'));
});
add_filter('the_content',static function($content){
    if (!gzav_host_allowed() || is_admin() || !is_singular('post') || !in_the_loop() || !is_main_query()
        || is_feed() || is_preview() || get_post_status()!=='publish' || post_password_required()
        || (defined('REST_REQUEST') && REST_REQUEST)) return $content;
    $id=get_the_ID();
    return '<small hidden class="gzav-readings" data-url="'.esc_url(rest_url('genzone/v1/readings/'.$id)).'" data-countable="'.(current_user_can('edit_post',$id)?'0':'1').'" title="Visite con almeno 8 secondi di pagina visibile, dal giorno di attivazione"></small>'.$content;
},25);
add_action('wp_enqueue_scripts',static function(){
    if (!gzav_host_allowed() || !is_singular('post') || is_preview()) return;
    wp_enqueue_script('gzav-readings',plugins_url('genzone-readings.js',__FILE__),array(),'18.10.13',true);
    wp_register_style('gzav-readings',false,array(),'18.10.13');
    wp_enqueue_style('gzav-readings');
    wp_add_inline_style('gzav-readings','.gzav-readings:not([hidden]){display:table;margin:0 0 1rem;padding:.25rem .7rem;border:1px solid currentColor;border-radius:1rem;font:inherit;font-size:.82rem}');
});

// Private inventory of stored legacy markup. Check drafts and scheduled posts as well.
add_action('admin_menu',static function(){
    if (!gzav_host_allowed()) return;
    add_management_page('Residui nei contenuti','GENZONE · Residui nei contenuti','manage_options','gzav-content-residue',static function(){
        global $wpdb;
        if (!current_user_can('manage_options')) return;
        $markers=array('La community GENZONE sta arrivando','Account non collegato','gz18-social-pending','[genzone_social]','Configura un widget pubblicitario','POP FACT ✦');
        $likes=array_map(static function($s) use ($wpdb){ return '%'.$wpdb->esc_like($s).'%'; },$markers);
        $condition=implode(' OR ',array_fill(0,count($likes),'post_content LIKE %s'));
        $rows=$wpdb->get_results($wpdb->prepare("SELECT ID,post_title,post_status FROM {$wpdb->posts} WHERE post_type='post' AND post_status IN ('publish','draft','pending','future','private') AND ($condition) ORDER BY ID DESC",$likes));
        echo '<div class="wrap"><h1>Residui nei contenuti</h1>';
        if ($wpdb->last_error) {echo '<p>Verifica non disponibile.</p></div>';return;}
        echo '<p>Articoli e bozze con testo o marcatori da verificare: '.count($rows).'</p><ul>';
        foreach ($rows as $row) echo '<li><a href="'.esc_url(get_edit_post_link($row->ID)).'">'.esc_html($row->post_title).'</a> · '.esc_html($row->post_status).'</li>';
        echo '</ul></div>';
    });
});
