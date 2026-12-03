<?php
define('ABSPATH',__DIR__);
$allowed=true;$feed=true;$admin=false;
function gzbr_allowed_site(){return $GLOBALS['allowed'];}
function is_feed(){return $GLOBALS['feed'];}
function is_admin(){return $GLOBALS['admin'];}
function add_filter($a,$b,$c=10){if($a!=='wp_headers'||$b!=='gzbr_feed_search_headers')throw new Exception('wrong hook');}
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-feed-indexing.php';
function same($a,$b,$msg){if($a!==$b)throw new Exception($msg);}
$h=array('Content-Type'=>'application/rss+xml');
same(gzbr_feed_search_headers($h),array('Content-Type'=>'application/rss+xml','X-Robots-Tag'=>'noindex, follow'),'RSS header absent');
same(gzbr_feed_search_headers(array('x-robots-tag'=>'noindex, nofollow')),array('x-robots-tag'=>'noindex, nofollow'),'existing noindex altered');
same(gzbr_feed_search_headers(array('X-Robots-Tag'=>'nofollow')),array('X-Robots-Tag'=>'nofollow, noindex'),'existing nofollow lost');
same(gzbr_feed_search_headers(array('X-Robots-Tag'=>'index, follow')),array('X-Robots-Tag'=>'follow, noindex'),'contradictory index not removed');
$feed=false;same(gzbr_feed_search_headers($h),$h,'non-feed headers altered');
$feed=true;$admin=true;same(gzbr_feed_search_headers($h),$h,'admin headers altered');
$admin=false;$allowed=false;same(gzbr_feed_search_headers($h),$h,'other host headers altered');
echo "GENZONE RSS INDEXING HEADER TESTS PASSED\n";
