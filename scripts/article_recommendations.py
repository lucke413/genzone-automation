"""Safe editorial cross-links to published posts on the SAME LocalWP WordPress site.

Pinned spotlight slugs take priority; remaining slots can be filled from
recent articles in the same category. Never link to draft/private posts.
"""
import html
import re
from urllib.parse import urlsplit

MAX_CARDS = 6
SLUG = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,148}[a-z0-9])?$")


def validate_recommendations(value):
    if value is None:
        return []
    if not isinstance(value, dict):
        return ["recommendations must be an object"]
    problems = []
    if type(value.get("max_related", 3)) is not int or not 0 <= value.get("max_related", 3) <= MAX_CARDS:
        problems.append("max_related out of range")
    for key in ("highlight_slugs", "related_slugs"):
        slugs = value.get(key, [])
        if not isinstance(slugs, list) or len(slugs) > MAX_CARDS or any(
            not isinstance(s, str) or not SLUG.fullmatch(s) for s in slugs
        ):
            problems.append(key + " must contain up to six valid WordPress slugs")
    if type(value.get("auto_same_category", True)) is not bool:
        problems.append("auto_same_category must be boolean")
    return problems


def clean_title(post):
    raw = post.get("title", {})
    if not isinstance(raw, dict):
        return ""
    value = str(raw.get("rendered", raw.get("raw", "")))
    return html.unescape(re.sub(r"<[^>]+>", "", value)).strip()[:160]


def published_post(wp, post, excluded_slug):
    if not isinstance(post, dict) or post.get("status") != "publish":
        return None
    slug = post.get("slug")
    if not isinstance(slug, str) or not SLUG.fullmatch(slug) or slug == excluded_slug:
        return None
    root = urlsplit(wp.root)
    link = post.get("link", "")
    url = urlsplit(link)
    if (url.scheme != root.scheme or url.hostname != root.hostname or
        url.port != root.port or url.username or url.password or url.fragment or
        not url.path.startswith("/")):
        return None
    title = clean_title(post)
    if not title:
        return None
    return {"slug": slug, "link": link, "title": title}


def fetch_by_slug(wp, slug, excluded):
    matches, _ = wp.request("posts", {"slug": slug, "status": "publish", "per_page": 10})
    if not isinstance(matches, list):
        raise RuntimeError("Invalid published post search result")
    resolved = [v for post in matches if (v := published_post(wp, post, excluded))
                and v["slug"] == slug]
    return resolved[0] if len(resolved) == 1 else None


def recommendation_cards(wp, article):
    opts = article.get("recommendations")
    if not opts:
        return ""
    issues = validate_recommendations(opts)
    if issues:
        raise RuntimeError("; ".join(issues))
    if wp is None:
        raise RuntimeError("WordPress connection required for related posts")
    spotlight = []
    related = []
    seen = {article.get("id", "")}
    for slug in opts.get("highlight_slugs", []):
        if slug in seen:
            continue
        result = fetch_by_slug(wp, slug, article.get("id", ""))
        if result:
            spotlight.append(result)
            seen.add(slug)
    max_related = opts.get("max_related", 3)
    for slug in opts.get("related_slugs", []):
        if len(related) >= max_related:
            break
        if slug in seen:
            continue
        result = fetch_by_slug(wp, slug, article.get("id", ""))
        if result:
            related.append(result)
            seen.add(slug)
    if (opts.get("auto_same_category", True) and len(related) < max_related
            and article.get("category")):
        cat = wp.category_id(article["category"])
        candidates, _ = wp.request(
            "posts", {"status": "publish", "categories": cat,
                      "per_page": 24, "orderby": "date", "order": "desc"})
        if not isinstance(candidates, list):
            raise RuntimeError("Invalid related-post response")
        for post in candidates:
            if len(related) >= max_related:
                break
            item = published_post(wp, post, article.get("id", ""))
            if item and item["slug"] not in seen:
                related.append(item)
                seen.add(item["slug"])
    if not spotlight and not related:
        return ""
    def section(label, cards, css):
        if not cards:
            return ""
        items = "".join(
            '<li style="list-style:none;margin:0;padding:.65em 0;border-bottom:1px solid #8884">'
            '<a style="font-weight:700;text-decoration:none" href="' +
            html.escape(item["link"], quote=True) + '">' +
            html.escape(item["title"]) + ' <span aria-hidden="true">↗</span></a></li>'
            for item in cards)
        return ('<section class="genzone-recommendations ' + css + '" '
                'style="margin:2em 0;padding:1.15em;border-radius:1em;'
                'border-left:5px solid #d7fb63;background:rgba(203,243,67,0.07)">'
                '<h2 style="margin-top:0;font-size:1.2em">' + label +
                '</h2><ul style="margin:0;padding:0">' + items +
                '</ul></section>')
    return section("Da non perdere", spotlight, "genzone-spotlight") + \
           section("Leggi anche", related, "genzone-related")
