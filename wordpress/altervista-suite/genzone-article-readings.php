<?php
if (!defined('ABSPATH')) exit;

/** Remove the exact static Popzine card, including on single-post previews. */
function gzav_remove_pop_fact($html) {
    return preg_replace('~<div class="pz-sidebar-panel">\s*<span class="pz-sidebar-tag">POP FACT ✦</span>\s*<h2>Non perderti il meglio\.</h2>\s*<p>Musica, look, creator, quiz e tutte le novità del momento\.</p>\s*</div>~u','',$html);
}
add_action('template_redirect',static function(){
    if (gzav_host_allowed() && is_singular('post') && !is_feed()) ob_start('gzav_remove_pop_fact');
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
