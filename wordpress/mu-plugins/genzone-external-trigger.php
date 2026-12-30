<?php
/**
 * Plugin Name: Gen Zone External Trigger (30/12/2026)
 * Redundant trigger independent of GitHub schedule: on throttled
 * pageviews + WP-Cron, dispatch editorial 06/12/18, watchdog +25m,
 * Instagram 08/13/19:30 Europe/Rome if no GitHub run since slot.
 * Token: define GENZONE_GITHUB_DISPATCH_TOKEN in wp-config.php
 * (fine-grained PAT, only lucke413/genzone-automation, Actions RW).
 * Never store the token in the database or in this file.
 */
if (!defined('ABSPATH')) exit;

function gzxt_slots() {
    return array(
        array('genzone-gemini-editorial.yml', 360, array('limit'=>'8','mode'=>'daily','recover_now'=>true,'private_research'=>false)),
        array('genzone-editorial-watchdog.yml', 385, null),
        array('genzone-gemini-editorial.yml', 720, array('limit'=>'8','mode'=>'daily','recover_now'=>true,'private_research'=>false)),
        array('genzone-editorial-watchdog.yml', 745, null),
        array('genzone-instagram.yml', 480, null),
        array('genzone-instagram.yml', 780, null),
        array('genzone-gemini-editorial.yml', 1080, array('limit'=>'8','mode'=>'daily','recover_now'=>true,'private_research'=>false)),
        array('genzone-editorial-watchdog.yml', 1105, null),
        array('genzone-instagram.yml', 1170, null),
    );
}
function gzxt_check() {
    if (!defined('GENZONE_GITHUB_DISPATCH_TOKEN') || !GENZONE_GITHUB_DISPATCH_TOKEN) return;
    if (get_transient('gzxt_throttle')) return;
    set_transient('gzxt_throttle', 1, 300);
    $tz = new DateTimeZone('Europe/Rome');
    $now = new DateTimeImmutable('now', $tz);
    $minute = (int)$now->format('H') * 60 + (int)$now->format('i');
    foreach (gzxt_slots() as $slot) {
        list($file, $at, $inputs) = $slot;
        $delta = $minute - $at;
        if ($delta < 10 || $delta >= 55) continue;
        $key = 'gzxt_' . md5($file . $now->format('Y-m-d') . $at);
        if (get_transient($key)) continue;
        set_transient($key, 1, 7200); // lock before dispatch: no duplicates
        $since = $now->setTime(intdiv($at,60), $at%60)->getTimestamp();
        $headers = array('Authorization'=>'Bearer '.GENZONE_GITHUB_DISPATCH_TOKEN,
            'Accept'=>'application/vnd.github+json','User-Agent'=>'GENZONE-trigger');
        $runs = wp_remote_get("https://api.github.com/repos/lucke413/genzone-automation/actions/workflows/$file/runs?branch=main&per_page=10",
            array('headers'=>$headers,'timeout'=>15));
        if (is_wp_error($runs)) continue;
        $data = json_decode(wp_remote_retrieve_body($runs), true);
        $exists = false;
        foreach (($data['workflow_runs'] ?? array()) as $r) {
            if (strtotime($r['created_at'] ?? '') >= $since) { $exists = true; break; }
        }
        if ($exists) continue;
        $body = array('ref'=>'main'); if ($inputs) $body['inputs'] = $inputs;
        wp_remote_post("https://api.github.com/repos/lucke413/genzone-automation/actions/workflows/$file/dispatches",
            array('headers'=>array_merge($headers,array('Content-Type'=>'application/json')),
                  'body'=>wp_json_encode($body),'timeout'=>15));
    }
}
add_action('init', 'gzxt_check');
add_action('gzxt_cron', 'gzxt_check');
if (!wp_next_scheduled('gzxt_cron')) wp_schedule_event(time()+300, 'hourly', 'gzxt_cron');
