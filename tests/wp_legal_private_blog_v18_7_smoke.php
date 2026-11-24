<?php
/** Regression tests: a private GENZONE blog never requires publishing home address. */
define('ABSPATH',__DIR__);
function home_url($path=''){return 'https://genzone.altervista.org'.$path;}
function wp_parse_url($url,$component){return parse_url($url,$component);}
function add_action(){return true;}
function is_email($x){return filter_var($x,FILTER_VALIDATE_EMAIL) !== false;}
function esc_html($x){return htmlspecialchars((string)$x,ENT_QUOTES,'UTF-8');}
function esc_url($x){return esc_html($x);}
function esc_attr($x){return esc_html($x);}
function antispambot($x){return $x;}
function wp_date($f){return '24/11/2026';}
function yes($ok,$reason){if(!$ok){fwrite(STDERR,"FAILED ".$reason."\n");exit(1);}echo "PASS ".$reason."\n";}
require_once __DIR__.'/../wordpress/mu-plugins/genzone-v18-legal-setup.php';
$data=[
    'owner'=>'Mario Rossi (nome di test)',
    'address'=>'',
    'email'=>'privacy@example.test',
    'legal_bases'=>'Finalità e basi giuridiche verificate in test',
    'retention'=>'Log verificati in test',
    'providers'=>'Provider e trasferimenti verificati in test',
    'cookie_inventory'=>'Inventario cookie verificato in test',
    'cookie_consent'=>'CMP verificato in test'
];
yes(gz18_legal_complete($data),'real owner and contact can be complete without private home address');
foreach (['privacy-policy','cookie-policy','note-legali'] as $slug) {
    $html=gz18_legal_markup($slug,$data);
    yes(strpos($html,'Mario Rossi (nome di test)')!==false,'owner visible in '.$slug);
    yes(strpos($html,'privacy@example.test')!==false,'contact visible in '.$slug);
    yes(strpos($html,', .')===false && strpos($html,'Sede/recapito: .')===false,'no empty address placeholder in '.$slug);
}
$legal=gz18_legal_markup('note-legali',$data);
yes(strpos($legal,'blog personale indipendente')!==false,'private blog clearly described');
yes(strpos($legal,'non è una testata giornalistica registrata')!==false,'not registered as a newspaper');
$data['owner']='';
yes(!gz18_legal_complete($data),'missing legal owner prevents publication');
$data['owner']='Mario Rossi (nome di test)';
$data['email']='not-an-email';
yes(!gz18_legal_complete($data),'invalid email prevents publication');
$data['email']='privacy@example.test';
$data['cookie_inventory']='';
yes(!gz18_legal_complete($data),'missing verified cookie inventory prevents publication');
$data['cookie_inventory']='Verificato in test';
$data['address']='Recapito professionale di test';
yes(gz18_legal_complete($data),'real optional professional address remains supported');
yes(strpos(gz18_legal_markup('privacy-policy',$data),'Recapito professionale di test')!==false,
    'optional professional address rendered only when explicitly supplied');
echo "GENZONE PRIVATE BLOG LEGAL WIZARD TESTS ALL PASS\n";
