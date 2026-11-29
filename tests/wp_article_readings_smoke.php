<?php
define('ABSPATH',__DIR__);
function add_action(...$args){}
function add_filter(...$args){}
require __DIR__.'/../wordpress/altervista-suite/genzone-article-readings.php';
function expect($value){if (!$value) exit(1);}
$card='<div class="pz-sidebar-panel"><span class="pz-sidebar-tag">POP FACT ✦</span><h2>Non perderti il meglio.</h2><p>Musica, look, creator, quiz e tutte le novità del momento.</p></div>';
expect(gzav_remove_pop_fact('before'.$card.'after')==='beforeafter');
$other=str_replace('Non perderti il meglio.','Ultime notizie',$card);
expect(gzav_remove_pop_fact($other)===$other);
