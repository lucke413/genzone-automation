<?php
/**
 * Plugin Name: GENZONE V16 · Schede Amazon contestuali (LocalWP)
 * Description: Link di prodotto Amazon verificati, senza prezzi inventati e con disclosure.
 * Version: 16.0.0
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url('/'), PHP_URL_HOST),
              array('genzone-test.local', 'genzone.altervista.org'), true)) { return; }

/**
 * [gz_amazon_pick asin="B012345678" title="Prodotto pertinente" context="Perché può servire"]
 * The user configures an affiliate tag via WordPress option gz16_amazon_affiliate_tag,
 * or passes a compliant tag via controlled shortcode authored by the editor.
 * No product photo, dynamic price or unapproved marketing script is injected.
 */
function gz16_amazon_pick($atts) {
    $a=shortcode_atts(array('asin'=>'','title'=>'','context'=>'','tag'=>'','approved'=>'no'),
        $atts,'gz_amazon_pick');
    $asin=strtoupper(trim((string)$a['asin']));
    $name=trim((string)$a['title']);
    $reason=trim((string)$a['context']);
    $tag=trim((string)$a['tag']);
    if ($tag==='') { $tag=(string)get_option('gz16_amazon_affiliate_tag',''); }
    if (!preg_match('/^[A-Z0-9]{10}$/D',$asin) || $name==='' || $reason==='' ||
        strlen($name)>160 || strlen($reason)>300 || $a['approved']!=='yes' ||
        ($tag!=='' && !preg_match('/^[a-z0-9-]{4,40}$/D',$tag))) return '';
    $url='https://www.amazon.it/dp/' . rawurlencode($asin);
    if ($tag!=='') { $url .= '?tag=' . rawurlencode($tag); }
    return '<aside class="gz16-product" aria-label="Prodotto citato nell’articolo">' .
      '<span class="gz16-product-kicker">NELLA STORIA · PRODOTTO CORRELATO</span>' .
      '<h3>'.esc_html($name).'</h3><p>'.esc_html($reason).'</p>' .
      '<a href="'.esc_url($url).'" target="_blank" rel="nofollow sponsored noopener noreferrer">' .
      'Scopri il prodotto su Amazon</a><small>' .
      ($tag!=='' ? 'Link di affiliazione: potremmo ricevere una commissione sugli acquisti idonei, senza costi aggiuntivi per te.' :
        'Link informativo al prodotto su Amazon. Nessun prezzo o sconto dichiarato.') .
      '</small></aside>';
}
add_shortcode('gz_amazon_pick','gz16_amazon_pick');
function gz16_amazon_css() {
    echo '<style>.gz16-product{max-width:780px;margin:1.8rem auto;padding:22px;' .
      'background:#190e27;border:1px solid #d643bb;border-radius:18px;color:#fff}' .
      '.gz16-product h3,.gz16-product p{color:#fff!important}.gz16-product a{' .
      'display:inline-block;background:#dcff64;color:#231138!important;font-weight:800;' .
      'padding:12px 18px;border-radius:40px;text-decoration:none}' .
      '.gz16-product-kicker{display:block;color:#dcff64;font-size:.78rem;font-weight:800}' .
      '.gz16-product small{display:block;color:#f2dfef;margin-top:12px;font-size:.76rem}' .
      '</style>';
}
add_action('wp_head','gz16_amazon_css');
