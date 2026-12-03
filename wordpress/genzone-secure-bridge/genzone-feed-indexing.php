<?php
/** Preserve working RSS feeds; explicitly exclude feed documents from search indexing. */
if (!defined('ABSPATH')) exit;
function gzbr_feed_search_headers($headers) {
    // WordPress calls wp_headers after the query (WP >= 6.1). Never affect normal pages,
    // robots.txt, sitemaps, article images, REST responses or admin.
    if (!gzbr_allowed_site() || !is_feed() || is_admin()) return $headers;
    foreach ($headers as $key => $value) {
        if (strtolower((string)$key) !== 'x-robots-tag') continue;
        if (is_string($value) && preg_match('/(?:^|[\s,])(?:noindex|none)(?:$|[\s,])/i',$value)) return $headers;
        if (!is_string($value)) return $headers; // Do not corrupt an unexpected header.
        $headers[$key] = trim(preg_replace('/(?:^|,\s*)index(?=\s*,|$)/i','',$value),' ,');
        $headers[$key] = $headers[$key] === '' ? 'noindex, follow' : $headers[$key].', noindex';
        return $headers;
    }
    $headers['X-Robots-Tag']='noindex, follow';
    return $headers;
}
add_filter('wp_headers','gzbr_feed_search_headers',99);
