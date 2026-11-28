<?php
define('ABSPATH',__DIR__);
function add_filter(...$a){}
function add_action(...$a){}
function esc_html($s){return htmlspecialchars($s,ENT_QUOTES|ENT_HTML5,'UTF-8');}
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-editorial-sources.php';
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-archive-repairs.php';
function check($ok,$msg){if(!$ok){fwrite(STDERR,"FAIL ".$msg."\n");exit(1);}}
$body='<p>**Un esempio** &amp; dettagli.</p><h2>Contesto</h2><p>Secondo paragrafo.</p><p>==Terzo paragrafo.==</p>';
$fixed=gzbr_legacy_emphasis_repair($body);
check(strpos($fixed,'<strong>Un esempio</strong>')!==false,'bold');
check(strpos($fixed,'<mark>Terzo paragrafo.</mark>')!==false,'mark');
check(gzbr_editorial_fingerprint($fixed)===gzbr_editorial_fingerprint($body,true),'content preserved');
check(gzbr_legacy_emphasis_repair('<p><a href="/x">**Un link**</a></p>')==='<p><a href="/x">**Un link**</a></p>','do not alter linked markup');
$panel='<div><p>SEGUICI SUI SOCIAL</p><h3>La community GENZONE sta arrivando</h3><h4>◎ Instagram</h4><p>Foto, Stories, gossip e backstage.</p><h4>♪ TikTok</h4><p>Reel, trend, video brevi e sfide.</p><p>Nessun follower o profilo inventato. I post reali negli articoli aprono il loro permalink ufficiale.</p></div>';
if(class_exists('DOMDocument')){
    $hash=gzbr_editorial_fingerprint($fixed);
    $r=gzbr_archive_remove_social_placeholder($fixed.$panel,$hash);
    check(is_string($r)&&strpos($r,'community GENZONE')===false,'exact placeholder removed');
    check(gzbr_archive_remove_social_placeholder($fixed.$panel,str_repeat('0',64))===null,'mismatch fails closed');
    check(gzbr_archive_remove_social_placeholder($fixed.str_replace('</div>','<iframe src="https://example.com"></iframe></div>',$panel),$hash)===null,'real media retained');
} else {
    check(gzbr_archive_remove_social_placeholder($fixed.$panel,gzbr_editorial_fingerprint($fixed))===null,'DOM unavailable fail closed');
    echo "DOM unavailable: widget removal not exercised\n";
}
echo "Archive repair formatting and safety tests passed\n";
