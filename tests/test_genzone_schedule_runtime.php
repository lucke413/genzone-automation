<?php
define('ABSPATH',__DIR__);
function add_action($a,$b){}
require __DIR__.'/../wordpress/genzone-secure-bridge/genzone-scheduling.php';
$now=new DateTimeImmutable('2026-11-26 08:40:00',new DateTimeZone('Europe/Rome'));
assert(count(gzbr_rome_slots())===15);
if(!gzbr_parse_slot('2026-11-26T09:30:00',$now))throw new Exception('Valid future slot rejected');
foreach(array('2026-11-25T09:30:00','2026-11-27T09:30:00','2026-11-26T09:31:00','2026-11-26T08:00:00','2026-11-26T09:30:00Z') as $bad)
    if(gzbr_parse_slot($bad,$now))throw new Exception('Invalid slot accepted');
$summer=new DateTimeImmutable('2027-07-01 08:40:00',new DateTimeZone('Europe/Rome'));
if(gzbr_parse_slot('2027-07-01T09:30:00',$summer)->setTimezone(new DateTimeZone('UTC'))->format('H:i')!=='07:30')throw new Exception('DST error');
echo "NATIVE SCHEDULE DATE TESTS OK\n";
