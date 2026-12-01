<?php
/** Remove the retired Popzine section, independently of older MU modules. */
if (!defined('ABSPATH')) exit;

function gzav_retired_community_frontend() {
    if (is_admin() || is_feed() ||
        (defined('REST_REQUEST') && REST_REQUEST) ||
        (defined('DOING_AJAX') && DOING_AJAX) ||
        (function_exists('wp_doing_ajax') && wp_doing_ajax()) ||
        (function_exists('wp_is_json_request') && wp_is_json_request())) return false;
    return in_array(strtolower((string) wp_parse_url(home_url('/'), PHP_URL_HOST)),
        array('genzone.altervista.org', 'genzone-test.local'), true);
}

function gzav_retired_community_html_response($headers = null) {
    foreach ($headers === null ? headers_list() : $headers as $header) {
        if (stripos($header, 'Content-Type:') !== 0) continue;
        $type = strtolower(trim(explode(';', substr($header, 13), 2)[0]));
        if (!in_array($type, array('text/html', 'application/xhtml+xml'), true)) return false;
    }
    return true; // Ordinary WordPress front-end responses default to HTML.
}

/** Read actual attributes, never a class-looking string inside another value. */
function gzav_retired_community_class($attributes) {
    $offset = 0;
    $pattern = '~\G\s*([^\s"\'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s"\'=<>`]+)))?~A';
    while ($offset < strlen($attributes)) {
        if (!preg_match($pattern, $attributes, $match, PREG_UNMATCHED_AS_NULL, $offset)) return false;
        $offset += strlen($match[0]);
        if (strtolower($match[1]) !== 'class') continue;
        // HTML uses the first occurrence of a duplicated attribute.
        $value = html_entity_decode($match[2] ?? $match[3] ?? $match[4] ?? '', ENT_QUOTES | ENT_HTML5, 'UTF-8');
        return in_array('pz-follow-widget', preg_split('/[\x20\t\r\n\f]+/', $value, -1, PREG_SPLIT_NO_EMPTY), true);
    }
    return false;
}

/** Quote-aware end of one tag; malformed markup is left untouched. */
function gzav_retired_community_tag_end($html, $offset) {
    $quote = '';
    for ($length = strlen($html); $offset < $length; $offset++) {
        $char = $html[$offset];
        if ($quote !== '') {
            if ($char === $quote) $quote = '';
        } elseif ($char === '"' || $char === "'") {
            $quote = $char;
        } elseif ($char === '>') {
            return $offset + 1;
        } elseif ($char === '<') {
            return false;
        }
    }
    return false;
}

/** Delete only balanced section ranges; every retained byte is copied verbatim. */
function gzav_retired_community_strip($html) {
    if (!is_string($html) || stripos($html, '<section') === false) return $html;
    $offset = 0;
    $stack = array();
    $ranges = array();
    $raw = array('script', 'style', 'textarea', 'title', 'xmp', 'iframe', 'noembed', 'noframes', 'noscript');
    while (($start = strpos($html, '<', $offset)) !== false) {
        if (substr($html, $start, 4) === '<!--') {
            $end = strpos($html, '-->', $start + 4);
            if ($end === false) return $html;
            $offset = $end + 3;
            continue;
        }
        if (substr($html, $start, 9) === '<![CDATA[') {
            $end = strpos($html, ']]>', $start + 9);
            if ($end === false) return $html;
            $offset = $end + 3;
            continue;
        }
        if (substr($html, $start, 2) === '<!' || substr($html, $start, 2) === '<?') {
            $offset = gzav_retired_community_tag_end($html, $start + 2);
            if ($offset === false) return $html;
            continue;
        }
        if (!preg_match('~\G<(/?)([a-z][a-z0-9:-]*)(?=[\s/>])~Ai', $html, $tag, 0, $start)) {
            $offset = $start + 1;
            continue;
        }
        $attributes_at = $start + strlen($tag[0]);
        $end = gzav_retired_community_tag_end($html, $attributes_at);
        if ($end === false) return $html;
        $name = strtolower($tag[2]);
        $closing = $tag[1] === '/';
        if (!$closing && $name === 'plaintext') return $html;
        if (!$closing && in_array($name, $raw, true)) {
            if (!preg_match('~</' . $name . '(?=[\s/>])~i', $html, $close, PREG_OFFSET_CAPTURE, $end)) return $html;
            $offset = gzav_retired_community_tag_end($html, $close[0][1] + strlen($close[0][0]));
            if ($offset === false) return $html;
            continue;
        }
        if ($name === 'section') {
            if ($closing) {
                if (!$stack) return $html;
                $section = array_pop($stack);
                if ($section['target']) $ranges[] = array($section['start'], $end);
            } else {
                $attributes = substr($html, $attributes_at, $end - $attributes_at - 1);
                // A self-closing non-void section is ambiguous HTML: do not edit it.
                if (substr(rtrim($attributes), -1) === '/') return $html;
                $stack[] = array('start' => $start, 'target' => gzav_retired_community_class($attributes));
            }
        }
        $offset = $end;
    }
    if ($stack || !$ranges) return $html;
    usort($ranges, static function ($a, $b) { return $a[0] <=> $b[0]; });
    $result = '';
    $offset = 0;
    foreach ($ranges as $range) {
        if ($range[0] < $offset) continue; // An enclosing target already covers this range.
        $result .= substr($html, $offset, $range[0] - $offset);
        $offset = $range[1];
    }
    return $result . substr($html, $offset);
}

function gzav_retired_community_filter($html) {
    return gzav_retired_community_html_response() ? gzav_retired_community_strip($html) : $html;
}

function gzav_retired_community_start() {
    static $started = false;
    if ($started || !gzav_retired_community_frontend() || !gzav_retired_community_html_response()) return;
    $started = true;
    ob_start('gzav_retired_community_filter');
}
add_action('template_redirect', 'gzav_retired_community_start', 0);

function gzav_retired_community_style() {
    if (!gzav_retired_community_frontend() || !gzav_retired_community_html_response()) return;
    echo '<style id="gzav-retired-community" data-version="18.10.16">section.pz-follow-widget{display:none!important}</style>' . "\n";
}
add_action('wp_head', 'gzav_retired_community_style', 99);
