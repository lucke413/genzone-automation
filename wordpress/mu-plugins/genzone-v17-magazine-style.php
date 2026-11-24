<?php
/**
 * Plugin Name: GENZONE V17 — POP magazine typography
 * Description: High-energy editorial typography and responsive photo/media presentation.
 * Version: 17.0.0
 */
if (!defined('ABSPATH')) { exit; }
if (!in_array(wp_parse_url(home_url('/'), PHP_URL_HOST),
              array('genzone-test.local', 'genzone.altervista.org'), true)) { return; }
function gz17_magazine_css() {
    if (!is_singular('post')) { return; }
    ?>
<style id="gz17-pop-magazine-css">
/* Original GENZONE brand, inspired by the readability and punch of youth-pop magazines. */
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) {
  --gzpop-fuchsia:#f84bbd;--gzpop-lime:#d8ff5c;--gzpop-purple:#6d38de;
  font-size:clamp(17px,1.55vw,20px);line-height:1.8;letter-spacing:.005em;
  overflow-wrap:break-word;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) > p {
  margin-block:1.1em 1.35em;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) :is(strong,b) {
  font-weight:850;
  text-decoration-line:underline;
  text-decoration-thickness:.15em;
  text-decoration-color:var(--gzpop-fuchsia);
  text-underline-offset:.22em;
  text-decoration-skip-ink:auto;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) :is(mark,.gz17-highlight) {
  background:linear-gradient(transparent 39%,var(--gzpop-lime) 39%,var(--gzpop-lime) 91%,transparent 91%);
  color:inherit;padding:0 .06em;font-weight:800;box-decoration-break:clone;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) :is(h2,h3) {
  font-weight:900;letter-spacing:-.024em;line-height:1.28;
  border-left:5px solid var(--gzpop-fuchsia);
  padding-left:.65em;margin-block:1.8em .85em;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) blockquote {
  border-left:5px solid var(--gzpop-lime);background:rgba(168,103,217,.12);
  padding:1.2em 1.4em;border-radius:0 16px 16px 0;font-size:1.08em;font-weight:700;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) :is(figure,.gzmedia-inline) {
  max-width:950px;margin:2rem auto;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) img {
  max-width:100%;height:auto;border-radius:14px;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) figcaption {
  font-size:.76em;opacity:.83;line-height:1.5;margin-top:.5em;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) a:not(.button) {
  text-decoration-thickness:2px;text-underline-offset:4px;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) :is(.gzmedia-frame,.gz16-official-video) {
  max-width:100%;margin:1.5em auto;border-radius:18px;overflow:hidden;
}
.single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) .gz17-kicker {
  display:inline-block;background:var(--gzpop-lime);color:#211239;
  font-weight:900;text-transform:uppercase;letter-spacing:.07em;
  font-size:.67em;border-radius:6px;padding:.38em .75em;
}
@media(max-width:680px) {
  .single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content){font-size:17px;line-height:1.7}
  .single-post :is(.entry-content,.wp-block-post-content,.post-content,.pz-article-body,.pz-post-content) :is(h2,h3){font-size:1.33em}
}
</style>
<?php
}
add_action('wp_head','gz17_magazine_css',90);
