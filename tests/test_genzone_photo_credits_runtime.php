<?php
/** Regression test for photo-credit rendering in existing live articles. */
define('ABSPATH','/tmp/');
function add_action($tag,$callback){}
function add_filter($tag,$callback,$priority=10){}
function is_singular($type){return $type==='post';}
function in_the_loop(){return true;}
function is_main_query(){return true;}
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-publication.php';
function insist($condition,$why){if(!$condition){fwrite(STDERR,$why."\n");exit(1);}}
$credit='<section class="gzbr-photo-credits">'."\n".
 '<h2>Crediti fotografici</h2>'."\n".
 '<p>Copertina: <a href="https://commons.wikimedia.org">Ferdinando Traversa</a> &middot; '.
 '<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a></p>'."\n".
 '</section>';
$article='<p>Storia</p>'.$credit.'<p>Segue</p>';
$converted=gzbr_compact_legacy_photo_credits($article);
insist(strpos($converted,'<h2>Crediti fotografici</h2>')===false,'Legacy credits heading not removed');
insist(strpos($converted,'<details class="gzbr-photo-credits"')!==false,'Compact credits not rendered');
insist(strpos($converted,'<summary aria-label=')!==false,'Accessible credit info control absent');
insist(strpos($converted,'Attribuzioni immagini')===false,'Prominent photo sources label remains');
insist(strpos($converted,'Ferdinando Traversa')!==false,'Photographer attribution lost');
insist(strpos($converted,'creativecommons.org/licenses')!==false,'Creative Commons license link lost');
insist(strpos($converted,'<p>Storia</p>')!==false,'Article text changed');
insist(gzbr_compact_legacy_photo_credits($converted)===$converted,'Repeated rendering changed the output');
echo "GENZONE legacy photographic attribution rendering: PASS\n";
