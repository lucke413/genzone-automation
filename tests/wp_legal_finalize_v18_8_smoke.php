<?php
/** V18.8: preview both exact legal pages without modifying WordPress. */
define('ABSPATH',__DIR__);
define('OBJECT','OBJECT');
function home_url($path=''){return 'https://genzone.altervista.org'.$path;}
function wp_parse_url($url,$component){return parse_url($url,$component);}
function add_action(){return true;}
function is_email($x){return filter_var($x,FILTER_VALIDATE_EMAIL)!==false;}
function esc_html($x){return htmlspecialchars((string)$x,ENT_QUOTES,'UTF-8');}
function esc_url($x){return esc_html($x);}
function esc_attr($x){return esc_html($x);}
function sanitize_email($x){return filter_var($x,FILTER_SANITIZE_EMAIL);}
function antispambot($x){return $x;}
function wp_date($x){return '25/11/2026';}
function get_page_by_path($slug) {return $GLOBALS['page_data'][$slug]??null;}
function get_post_meta($id,$key,$one) {return $GLOBALS['meta'][$id][$key]??'';}
function gz18_legal_data(){return $GLOBALS['identity'];}
function yes($ok,$reason){if(!$ok){fwrite(STDERR,"FAILED: ".$reason."\n");exit(1);}echo "PASS: ".$reason."\n";}
require __DIR__.'/../wordpress/mu-plugins/genzone-v18-8-legal-finalize.php';
$GLOBALS['identity']=['owner'=>'Titolare Test','email'=>'privacy@example.test'];
$GLOBALS['page_data']=[
 'privacy-policy'=>(object)['ID'=>101,'post_status'=>'draft'],
 'cookie-policy'=>(object)['ID'=>102,'post_status'=>'draft'],
 'note-legali'=>(object)['ID'=>103,'post_status'=>'publish'],
];
$GLOBALS['meta']=[
 101=>['_gzav_managed_page'=>'yes','_gz18_legal_generated'=>'yes'],
 102=>['_gzav_managed_page'=>'yes','_gz18_legal_generated'=>'yes'],
 103=>['_gzav_managed_page'=>'yes','_gz18_legal_generated'=>'yes'],
];
yes(gz188_legal_status(gz18_legal_data())==='','managed drafts pass preflight');
foreach(['privacy-policy','cookie-policy'] as $slug) {
 $doc=gz188_legal_content($slug,gz18_legal_data());
 yes(strlen($doc)>1500,'content sufficiently detailed: '.$slug);
 yes(strpos($doc,'privacy@example.test')!==false,'dynamic contact included: '.$slug);
 yes(strpos($doc,'Titolare Test')!==false,'dynamic owner included: '.$slug);
 yes(strpos($doc,'**')===false,'no markdown artifacts: '.$slug);
 yes(strpos($doc,'DA COMPLETARE')===false,'no old placeholder: '.$slug);
 yes(strpos($doc,'<h2>')!==false,'native HTML sections: '.$slug);
}
$cookie=gz188_legal_content('cookie-policy',gz18_legal_data());
yes(strpos($cookie,'Ricognizione tecnica ancora da completare')!==false,'honest inventory limitation retained');
yes(strpos($cookie,'non è ancora collegato')!==false,'AdSense inactive explicitly disclosed');
yes(strpos($cookie,'banner Iubenda')!==false && strpos($cookie,'devono ancora essere verificati')!==false,'Iubenda visible but CMP runtime verification limitation explicit');
yes(gz188_legal_content('note-legali',gz18_legal_data())==='','Note legali never rendered for overwrite');
$GLOBALS['meta'][101]['_gzav_managed_page']='';
yes(gz188_legal_status(gz18_legal_data())!=='','unmanaged draft blocked');
$GLOBALS['meta'][101]['_gzav_managed_page']='yes';
$GLOBALS['page_data']['privacy-policy']->post_status='publish';
yes(gz188_legal_status(gz18_legal_data())!=='','owner published page cannot be overwritten');
$GLOBALS['meta'][101]['_gz188_legal_finalized']='yes';
yes(gz188_legal_status(gz18_legal_data())==='','idempotent finalized page allowed');
$GLOBALS['identity']['email']='not-an-email';
yes(gz188_legal_status(gz18_legal_data())!=='','invalid contact blocks publishing');
echo "GENZONE V18.8 LEGAL AUTOMATION TESTS ALL PASS\n";
