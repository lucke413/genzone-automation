<?php
/** GENZONE definitive dedupe (17/12/2026).
 *
 * Pre-scheduling guard: slug, slug base, exact normalized title,
 * focus-keyword topic and near-identical title topic are checked
 * against published+scheduled today, published in the previous
 * 7 days, and every future-scheduled post. A duplicate is refused
 * BEFORE insertion with gzbr_duplicate_topic (409): the publisher
 * skips only that candidate (exit 26) and the edition continues.
 *
 * Removal endpoint: ONLY a future-scheduled exact normalized-title
 * duplicate of a keeper (a published post, or the earliest scheduled
 * copy) can be moved to the WordPress trash, after a backup meta is
 * stored on the post and its publish_future_post cron is cleared.
 * A published post is never removed, trashed or modified; passing a
 * published/keeper/unknown id refuses the whole request before any
 * write. Normalization/stopwords mirror scripts/genzone_dedupe.py.
 */
if (!defined('ABSPATH')) exit;

function gzbr_dedupe_normalize($value) {
    if (!is_string($value)) return '';
    $text = html_entity_decode(preg_replace('~<[^>]*>~u', ' ', $value), ENT_QUOTES | ENT_HTML5, 'UTF-8');
    $text = strtolower(remove_accents($text));
    return trim(preg_replace('/[^a-z0-9]+/', ' ', $text));
}
function gzbr_dedupe_tokens($value) {
    $out = array();
    foreach (explode(' ', gzbr_dedupe_normalize($value)) as $token) {
        if ($token === '' || gzbr_focus_stop($token)) continue;
        if (strlen($token) >= 3 || ctype_digit($token)) $out[$token] = true;
    }
    return $out;
}
function gzbr_dedupe_slug_base($slug) {
    return preg_replace('/-(?:v)?\d{1,3}$/', '', (string)$slug);
}
function gzbr_dedupe_similar($a, $b) {
    if (min(count($a), count($b)) < 4) return false;
    $numbers = static function ($tokens) {
        $out = array();
        foreach (array_keys($tokens) as $t) if (preg_match('/\d/', $t)) $out[$t] = true;
        return $out;
    };
    if ($numbers($a) != $numbers($b)) return false; // dates/scores differ: other story
    $inter = count(array_intersect_key($a, $b));
    if (!$inter) return false;
    $union = count($a) + count($b) - $inter;
    return $inter / $union >= 0.80 || $inter / min(count($a), count($b)) >= 0.90;
}
/** Today published+scheduled, previous 7 days published, all future. */
function gzbr_dedupe_rows() {
    $zone = new DateTimeZone('Europe/Rome');
    $utc = new DateTimeZone('UTC');
    $from = (new DateTimeImmutable('today', $zone))->modify('-7 days');
    $recent = get_posts(array('post_type' => 'post', 'post_status' => array('publish', 'future'),
        'posts_per_page' => 501, 'no_found_rows' => true, 'suppress_filters' => true,
        'date_query' => array(array('column' => 'post_date_gmt',
            'after' => $from->setTimezone($utc)->format('Y-m-d H:i:s'), 'inclusive' => true))));
    $future = get_posts(array('post_type' => 'post', 'post_status' => 'future',
        'posts_per_page' => 501, 'no_found_rows' => true, 'suppress_filters' => true));
    if (count($recent) > 500 || count($future) > 500) return false;
    $provider = gzbr_focus_provider();
    $rows = array();
    foreach (array_merge($recent, $future) as $post) {
        $id = (int)$post->ID;
        if (isset($rows[$id])) continue;
        $stamp = new DateTimeImmutable($post->post_date_gmt, $utc);
        $rows[$id] = array('id' => $id, 'slug' => $post->post_name,
            'title' => $post->post_title, 'status' => $post->post_status,
            'kind' => get_post_meta($id, '_gzbr_publication_kind', true) === 'breaking' ? 'breaking' : 'ordinary',
            'rome' => $stamp->setTimezone($zone)->format('Y-m-d\TH:i:s'),
            'focus_keyword' => $provider ? gzbr_focus_existing($id, $provider) : null);
    }
    return array_values($rows);
}
function gzbr_dedupe_match($slug, $title, $focus, $rows) {
    $c_title = gzbr_dedupe_normalize($title);
    $c_tokens = gzbr_dedupe_tokens($title);
    $c_focus = gzbr_dedupe_normalize(is_string($focus) ? $focus : '');
    $c_base = gzbr_dedupe_slug_base($slug);
    foreach ($rows as $row) {
        if ($row['slug'] === $slug) return array('reason' => 'slug', 'keeper' => $row);
        $r_title = gzbr_dedupe_normalize($row['title']);
        if ($c_title !== '' && $r_title === $c_title)
            return array('reason' => 'title', 'keeper' => $row);
        $r_tokens = gzbr_dedupe_tokens($row['title']);
        if ($c_base !== '' && gzbr_dedupe_slug_base($row['slug']) === $c_base
            && gzbr_dedupe_similar($c_tokens, $r_tokens))
            return array('reason' => 'slug_base_topic', 'keeper' => $row);
        $r_focus = gzbr_dedupe_normalize(is_string($row['focus_keyword'] ?? null) ? $row['focus_keyword'] : '');
        if ($c_focus !== '' && $r_focus === $c_focus && gzbr_dedupe_similar($c_tokens, $r_tokens))
            return array('reason' => 'topic_focus', 'keeper' => $row);
        if ($r_title !== '' && gzbr_dedupe_similar($c_tokens, $r_tokens))
            return array('reason' => 'topic_title', 'keeper' => $row);
    }
    return null;
}
/** Guard called by gzbr_create_draft before any insertion. */
function gzbr_dedupe_guard($doc) {
    if (($doc['publication_kind'] ?? '') === 'breaking') return true;
    $rows = gzbr_dedupe_rows();
    if ($rows === false)
        return new WP_Error('gzbr_duplicate_unverified', 'Inventario dedupe troppo grande: nessuna creazione.', array('status' => 409));
    $match = gzbr_dedupe_match($doc['slug'] ?? '', $doc['title'] ?? '', $doc['focus_keyword'] ?? null, $rows);
    if ($match)
        return new WP_Error('gzbr_duplicate_topic',
            'Duplicato di articolo pubblicato/programmato (' . $match['reason'] . '): nessuna creazione.',
            array('status' => 409, 'keeper_id' => $match['keeper']['id'],
                  'keeper_status' => $match['keeper']['status']));
    return true;
}
/** Exact-title groups: published keeper wins, else earliest future. */
function gzbr_dedupe_plan($rows) {
    $groups = array();
    foreach ($rows as $row) {
        $key = gzbr_dedupe_normalize($row['title']);
        if ($key !== '') $groups[$key][] = $row;
    }
    $plan = array();
    foreach ($groups as $group) {
        if (count($group) < 2) continue;
        usort($group, static function ($a, $b) {
            $ka = array($a['status'] === 'publish' ? 0 : 1, $a['rome'], $a['id']);
            $kb = array($b['status'] === 'publish' ? 0 : 1, $b['rome'], $b['id']);
            return $ka <=> $kb;
        });
        $keeper = $group[0];
        foreach (array_slice($group, 1) as $row) {
            if ($row['status'] !== 'future') continue; // published: never removed
            $plan[] = array('remove' => $row, 'keeper' => $keeper,
                'reason' => $keeper['status'] === 'publish'
                    ? 'duplicate_of_published' : 'duplicate_scheduled_keep_earliest');
        }
    }
    return $plan;
}
function gzbr_dedupe_inventory(WP_REST_Request $request) {
    $rows = gzbr_dedupe_rows();
    if ($rows === false)
        return new WP_Error('gzbr_duplicate_unverified', 'Inventario dedupe troppo grande.', array('status' => 409));
    return rest_ensure_response(array('ok' => true, 'dedupe_revision' => 1,
        'window_days' => 7, 'rows' => $rows, 'plan' => gzbr_dedupe_plan($rows)));
}
/** Trash ONLY validated future duplicates; validate ALL before any write. */
function gzbr_dedupe_remove_scheduled(WP_REST_Request $request) {
    $p = $request->get_json_params();
    $ids = is_array($p) ? ($p['ids'] ?? null) : null;
    if (($p['confirm'] ?? '') !== 'trash-future-duplicates' || !is_array($ids)
        || count($ids) < 1 || count($ids) > 10
        || count(array_unique($ids)) !== count($ids))
        return new WP_Error('gzbr_dedupe_scope', 'Rimozione fuori perimetro.', array('status' => 400));
    foreach ($ids as $id)
        if (!is_int($id) || $id < 1)
            return new WP_Error('gzbr_dedupe_scope', 'Id non valido.', array('status' => 400));
    $rows = gzbr_dedupe_rows();
    if ($rows === false)
        return new WP_Error('gzbr_duplicate_unverified', 'Inventario dedupe troppo grande.', array('status' => 409));
    $planned = array();
    foreach (gzbr_dedupe_plan($rows) as $item) $planned[$item['remove']['id']] = $item;
    $chosen = array();
    foreach ($ids as $id) {
        // Published, keeper, draft, trash and unknown ids all refuse
        // the WHOLE request here, before a single write.
        if (!isset($planned[$id]) || get_post_status($id) !== 'future'
            || in_array($planned[$id]['keeper']['id'], $ids, true))
            return new WP_Error('gzbr_dedupe_refused',
                'Id non rimovibile (pubblicato/keeper/non duplicato): nessuna rimozione.',
                array('status' => 409, 'post_id' => $id));
        $chosen[] = $planned[$id];
    }
    $removed = array(); $keepers = array();
    foreach ($chosen as $item) {
        $id = $item['remove']['id']; $keeper = $item['keeper'];
        if (get_post_status($id) !== 'future'
            || !in_array(get_post_status($keeper['id']), array('publish', 'future'), true))
            return new WP_Error('gzbr_dedupe_state_changed',
                'Stato cambiato durante la rimozione: fermo, verificare.',
                array('status' => 409, 'post_id' => $id, 'removed_ids' => $removed));
        // Backup on the post itself (survives trash) before touching it.
        add_post_meta($id, '_gzbr_dedupe_backup', wp_json_encode(array(
            'trashed_rome' => (new DateTimeImmutable('now', new DateTimeZone('Europe/Rome')))->format('Y-m-d\TH:i:s'),
            'reason' => $item['reason'], 'keeper_id' => $keeper['id'],
            'keeper_status' => $keeper['status'], 'slug' => $item['remove']['slug'],
            'title' => $item['remove']['title'], 'rome' => $item['remove']['rome'])));
        wp_clear_scheduled_hook('publish_future_post', array($id));
        $trashed = wp_trash_post($id);
        if (!$trashed || get_post_status($id) !== 'trash')
            return new WP_Error('gzbr_dedupe_trash_failed',
                'Cestinamento non confermato: fermo, verificare.',
                array('status' => 500, 'post_id' => $id, 'removed_ids' => $removed));
        $removed[] = $id;
        $keepers[$keeper['id']] = array('id' => $keeper['id'],
            'status' => get_post_status($keeper['id']), 'slug' => $keeper['slug']);
    }
    return rest_ensure_response(array('ok' => true, 'removed_ids' => $removed,
        'keepers' => array_values($keepers)));
}
add_action('rest_api_init', static function () {
    register_rest_route('genzone-bridge/v1', '/dedupe-inventory', array(
        'methods' => 'POST', 'permission_callback' => 'gzbr_validate_signature',
        'callback' => 'gzbr_dedupe_inventory'));
    register_rest_route('genzone-bridge/v1', '/dedupe-remove-scheduled', array(
        'methods' => 'POST', 'permission_callback' => 'gzbr_validate_signature',
        'callback' => 'gzbr_dedupe_remove_scheduled'));
});
