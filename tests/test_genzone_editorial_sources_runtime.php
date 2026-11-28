<?php
define('ABSPATH',__DIR__);
function add_filter(...$a){}
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-editorial-sources.php';
function verify($condition,$name){if(!$condition){fwrite(STDERR,"FAIL ".$name."\n");exit(1);}}
$body='<p>Un testo &amp; altri dettagli.</p><h2>Il contesto</h2><p><strong>Un esempio</strong> concreto.</p><p>Ultimo paragrafo.</p>';
$expected=hash('sha256',"p:Un testo & altri dettagli.\nh2:Il contesto\np:Un esempio concreto.\np:Ultimo paragrafo.");
verify(gzbr_editorial_fingerprint($body)===$expected,'normalization');
verify(gzbr_editorial_fingerprint($body.'<details class="gzbr-photo-credits"><p>Credito</p></details>')===$expected,'credit exclusion');
verify(gzbr_editorial_fingerprint($body.'<figure class="wp-block-image genzone-licensed-photo"><img src="photo.jpg"></figure>')===$expected,'figure exclusion');
verify(gzbr_editorial_fingerprint($body.'<p>New factual claim</p>')!==$expected,'modified body mismatch');
verify(gzbr_editorial_fingerprint($body.'<div>Unknown text</div>')==='','unknown text fails closed');
echo "Editorial sources fingerprint tests passed\n";
