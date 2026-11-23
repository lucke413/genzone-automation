#!/usr/bin/env python3
"""GENZONE v9 — opt-in, LocalWP-only magazine refresh and category preview.

Updates the seven existing posts and creates three original sourced articles.
Configures two pages, poll/social shortcodes and parent/child categories.
Never writes to an online domain; never marks editorial review approved.
"""
import argparse
import html
import json
import os
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from daily_issue import ROOT, check, load
from localwp_publish import WordPress, build_content, slugify, refuse_media_regression
from localwp_live_showcase import (
    MANIFEST, media_filename, local_image_record,
)
from article_media import checked_wp_media_url

CORE = ROOT / "content" / "drafts"
NEW = ROOT / "content" / "localwp_showcase_additions"
BACKUPS = ROOT / "build" / "localwp_v9_backups"

CATEGORY_TREE = {
    "flirt-vip-social-rumor-verifica": ("People & Gossip", "Flirt e Coppie"),
    "playlist-concerto-preparazione": ("Musica", "Concerti e Live"),
    "posta-cuore-messaggi-crush": ("Amore & Vita", "Posta del Cuore"),
    "samurai-jay-isobel-amici-coppia-maria-2026": ("People & Gossip", "Flirt e Coppie"),
    "sanremo-giovani-2026-finalisti": ("Musica", "Sanremo e Talent"),
    "the-body-top10-netflix-novembre-2026": ("Cinema & TV", "Serie TV e Streaming"),
    "tiktok-per-te-come-funziona": ("Trend & Viral", "Social e Creator"),
    "tiktok-family-pairing-novembre-2026": ("Trend & Viral", "Social e Creator"),
    "game-awards-2026-candidature-voto": ("Game & Tech", "Videogiochi"),
    "beauty-pinterest-tendenze-inverno-2026": ("Beauty", "Make-up e Tendenze"),
}
POLL_IDS = {
    "the-body-top10-netflix-novembre-2026": "serie",
    "game-awards-2026-candidature-voto": "gaming",
    "beauty-pinterest-tendenze-inverno-2026": "beauty",
}
PAGE_CONTENT = {
    "genzone-categorie": ("GENZONE Categorie", ""),
    "genzone-social": ("GENZONE Social", "[genzone_social]\n\n"
                      "<p>Seguici quando attiveremo i profili ufficiali. "
                      "Non mostriamo follower o post inventati.</p>"),
    "genzone-sondaggi": ("GENZONE Sondaggi", "[genzone_poll id=\"magazine\"]\n\n"
                        "[genzone_poll id=\"serie\"]\n\n"
                        "[genzone_poll id=\"gaming\"]\n\n"
                        "[genzone_poll id=\"beauty\"]"),
}
SHORTCODE_MARKER = "<!-- genzone-local-v9 -->"


def assert_local(wp):
    part = urlsplit(wp.root)
    if part.hostname != "genzone-test.local" or part.scheme not in ("http", "https"):
        raise RuntimeError("Only genzone-test.local is permitted.")
    settings, _ = wp.request("settings", {"context": "edit"})
    candidate = urlsplit(str(settings.get("url", "")))
    if candidate.hostname != "genzone-test.local":
        raise RuntimeError("WordPress settings do not match local preview site.")


def articles_to_show():
    rules = load(ROOT / "config" / "content_policy.json")
    files = list(CORE.glob("*.json")) + list(NEW.glob("*.json"))
    documents = {}
    for path in files:
        article = load(path)
        id = article["id"]
        if id in documents:
            raise RuntimeError("Duplicate article ID " + id)
        issues = check(article, rules)
        if issues:
            raise RuntimeError("Invalid source article " + id + ": " + ", ".join(issues))
        documents[id] = article
    if set(documents) != set(CATEGORY_TREE) or len(documents) != 10:
        raise RuntimeError("Expected exactly ten curated article IDs.")
    return documents


def post_matches(wp, slug, statuses=("draft", "publish", "pending", "future", "private")):
    result = []
    for status in statuses:
        result += wp.all_posts({"slug": slug, "status": status, "context": "edit"})
    if len(result) > 1:
        raise RuntimeError("More than one post has the same slug: " + slug)
    return result[0] if result else None


def category_index(wp):
    items = wp.all_categories()
    by_slug = {}
    for cat in items:
        key = cat.get("slug")
        if key in by_slug:
            raise RuntimeError("Duplicate category slug " + str(key))
        by_slug[key] = cat
    return by_slug


def ensure_category(wp, lookup, name, parent=0, nested_slug=None):
    slug = nested_slug or slugify(name)
    if not slug:
        raise RuntimeError("Empty category slug")
    result = lookup.get(slug)
    if not result and not nested_slug:
        # Reuse an existing parent with a different legacy slug but the same
        # exact visible name. Do not create a second parent.
        matches = [v for v in lookup.values()
                   if int(v.get("parent", 0)) == int(parent) and
                   html.unescape(str(v.get("name", ""))).casefold() == name.casefold()]
        if len(matches) > 1:
            raise RuntimeError("Ambiguous existing category: " + name)
        result = matches[0] if matches else None
    if result:
        if int(result.get("parent", 0)) != int(parent):
            raise RuntimeError("Category belongs to another parent: " + slug)
        if (html.unescape(str(result.get("name", ""))).casefold() !=
                name.casefold()):
            raise RuntimeError("Unexpected category name for slug " + slug)
        return result["id"]
    created, _ = wp.request(
        "categories", payload={"name": name, "slug": slug, "parent": int(parent)})
    if (not isinstance(created, dict) or type(created.get("id")) is not int or
            created.get("slug") != slug or
            int(created.get("parent", 0)) != int(parent)):
        raise RuntimeError("Category creation was not confirmed " + slug)
    lookup[slug] = created
    print("CREATED LOCAL CATEGORY", name, "ID", created["id"], "parent", parent)
    return created["id"]


def prepare_categories(wp):
    lookup = category_index(wp)
    assignments = {}
    for id, (parent_name, child_name) in CATEGORY_TREE.items():
        parent_id = ensure_category(wp, lookup, parent_name)
        child_slug = "genzone-" + slugify(parent_name) + "-" + slugify(child_name)
        child_id = ensure_category(wp, lookup, child_name,
                                   parent=parent_id, nested_slug=child_slug)
        assignments[id] = [parent_id, child_id]
    wp._category_ids = {parent: assignments[id][0]
                        for id, (parent, child) in CATEGORY_TREE.items()}
    return assignments


def find_local_media(wp):
    """Collect existing v8 Commons files once; no new unlicensed downloads."""
    results = []
    for page in range(1, 20):
        items, headers = wp.request("media", {
            "context": "edit", "per_page": 100, "page": page,
            "orderby": "date", "order": "desc"})
        if not isinstance(items, list):
            raise RuntimeError("Unexpected Media Library response")
        results.extend(items)
        total = int(headers.get("X-WP-TotalPages", "1"))
        if total > 19:
            raise RuntimeError("Media Library too large for complete duplicate-safe scan")
        if page >= total:
            break
    by_filename = {}
    for item in results:
        name = urlsplit(str(item.get("source_url", ""))).path.rsplit("/", 1)[-1]
        if not name.startswith("genzone-editorial-"):
            continue
        if name in by_filename:
            raise RuntimeError("Duplicate curated local media: " + name)
        by_filename[name] = item
    return by_filename


def prepare_article_media(article, manifest, library, wp):
    article = json.loads(json.dumps(article))
    images = manifest["photos"].get(article["id"], [])
    article["photo"] = {"status": "none"}
    for photo in images:
        filename = media_filename(article["id"], photo)
        item = library.get(filename)
        if item is None:
            print("NO EXACT IMAGE FOUND (skip rather than substitute):", article["id"],
                  photo["file"])
            continue
        checked_wp_media_url(wp, item, "image", filename)
        record = local_image_record(photo, item["id"], photo["placement"])
        if photo["placement"] == "cover":
            article["photo"] = record
        else:
            article.setdefault("media", []).append(record)
    # The Body intentionally has no cover until Netflix provides a licensed,
    # actual image of the named show. The old generic TV picture is removed.
    if article["id"] == "the-body-top10-netflix-novembre-2026":
        article["photo"] = {"status": "none"}
    return article


def local_ui(article):
    poll = POLL_IDS.get(article["id"], "magazine")
    return (
        "\n" + SHORTCODE_MARKER + "\n"
        "<section class=\"genzone-local-interactions\">"
        "<h2>La parola ai lettori</h2>"
        "[genzone_poll id=\"" + poll + "\"]"
        "[genzone_social]"
        '<p><a href="/genzone-categorie/">Esplora tutte le sottocategorie GENZONE</a></p>'
        "</section>"
    )


def site_page(wp, slug):
    found = []
    for status in ("publish", "draft", "private", "future"):
        items, _ = wp.request("pages", {
            "slug": slug, "status": status, "context": "edit", "per_page": 10})
        if not isinstance(items, list):
            raise RuntimeError("Unexpected WordPress pages response")
        found.extend(items)
    if len(found) > 1:
        raise RuntimeError("Ambiguous page slug " + slug)
    return found[0] if found else None


def categories_page(wp):
    cats, _ = wp.request("categories", {"per_page": 100, "hide_empty": "false"})
    if not isinstance(cats, list):
        raise RuntimeError("Cannot retrieve WordPress categories for preview page")
    names = {slugify(parent) for parent, _ in CATEGORY_TREE.values()}
    cards = []
    parent_by_id = {c.get("id"): c for c in cats}
    for category in cats:
        slug = str(category.get("slug", ""))
        if not slug.startswith("genzone-"):
            continue
        parent = parent_by_id.get(category.get("parent"))
        if not parent or slugify(html.unescape(str(parent.get("name", "")))) not in names:
            continue
        link = str(category.get("link", ""))
        url = urlsplit(link)
        origin = urlsplit(wp.root)
        if (url.scheme != origin.scheme or url.hostname != origin.hostname or
                url.username or url.password or not url.path.startswith("/")):
            raise RuntimeError("Category URL not on LocalWP site")
        cards.append(
            '<article style="padding:1em;border:1px solid #b34ed7;'
            'background:#241132;border-radius:14px;margin:.6em 0">'
            '<p style="font-size:.8em;color:#d7fa62;margin:0">' +
            html.escape(str(parent.get("name", ""))) + '</p><h3>'
            '<a style="color:white" href="' + html.escape(link, quote=True) +
            '">' + html.escape(str(category.get("name", ""))) +
            '</a></h3></article>')
    return ('<p>Le sottocategorie GENZONE sono cliccabili: verifica dove sono '
            'collocati gli articoli, senza cambiare la homepage.</p>' +
            "".join(cards) if cards else
            '<p>Nessuna sottocategoria pronta: controlla WordPress.</p>')


def create_pages(wp):
    for slug, (title, content) in PAGE_CONTENT.items():
        if slug == "genzone-categorie":
            content = categories_page(wp)
        existing = site_page(wp, slug)
        if existing:
            print("PAGE ALREADY EXISTS (preserved):", slug)
            continue
        page, _ = wp.request("pages", payload={
            "slug": slug, "title": title, "status": "publish",
            "content": content})
        if page.get("status") != "publish" or type(page.get("id")) is not int:
            raise RuntimeError("WordPress did not confirm created page " + slug)
        print("CREATED LOCAL PAGE", title, page.get("link", ""))


def backup(originals, filename):
    BACKUPS.mkdir(parents=True, exist_ok=True)
    file = BACKUPS / (filename + "-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".json")
    file.write_text(json.dumps({"posts": originals}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("BACKUP", file)
    return file


def publish_local(wp, docs, *, apply=False, ask=input):
    assert_local(wp)
    manifest = load(MANIFEST)
    if set(manifest["photos"]) != set(CATEGORY_TREE).difference({
            "tiktok-family-pairing-novembre-2026",
            "game-awards-2026-candidature-voto",
            "beauty-pinterest-tendenze-inverno-2026"}):
        raise RuntimeError("Unexpected editorial media manifest IDs")

    old = []
    for id, a in docs.items():
        post = post_matches(wp, slugify(id))
        if post:
            title = post.get("title", {})
            raw = title.get("raw", title.get("rendered", ""))
            if html.unescape(html.unescape(str(raw))).strip() != a["headline"]:
                raise RuntimeError("Edited WordPress title, refuse overwrite: " + id)
            old.append(post)
        print("READY", "UPDATE" if post else "NEW", id,
              "=>", " / ".join(CATEGORY_TREE[id]))
    if not apply:
        print("DRY RUN. No categories, pages or posts modified.")
        return 0
    answer = ask("Digita ATTIVA SOLO LOCALWP per aggiornare 10 articoli e i widget: ")
    if answer.strip() != "ATTIVA SOLO LOCALWP":
        print("Annullato: nessuna modifica.")
        return 0
    # Save the existing article snapshots before any WordPress mutations.
    backup(old, "genzone-v9-before")
    assignments = prepare_categories(wp)
    library = find_local_media(wp)
    staged = []
    for id, a in docs.items():
        entry = prepare_article_media(a, manifest, library, wp)
        entry["category"] = CATEGORY_TREE[id][0]
        issues = check(entry, load(ROOT / "config/content_policy.json"))
        if issues:
            raise RuntimeError("Article validation failed " + id + ": " + str(issues))
        staged.append((entry, post_matches(wp, slugify(id))))
    create_pages(wp)
    # First pass: create/update on the checked local host. Existing post IDs retained.
    for entry, post in staged:
        content = build_content({**entry, "recommendations": None}, wp) + local_ui(entry)
        values = {
            "title": entry["headline"], "slug": slugify(entry["id"]),
            "excerpt": entry["excerpt"], "categories": assignments[entry["id"]],
            "content": content, "status": "publish",
            "featured_media": entry["photo"].get("wp_media_id", 0),
        }
        refuse_media_regression(post, content, values["featured_media"])
        endpoint = "posts/" + str(post["id"]) if post else "posts"
        result, _ = wp.request(endpoint, payload=values)
        if type(result.get("id")) is not int or result.get("status") != "publish":
            raise RuntimeError("Local post was not confirmed: " + entry["id"])
        entry["_wp_id"] = result["id"]
        print("LOCAL PUBLISHED", entry["id"], "ID", result["id"],
              "categories", assignments[entry["id"]])

    # Second pass: only now are all related links resolvable to published posts.
    for entry, _ in staged:
        html_content = build_content(entry, wp) + local_ui(entry)
        current = post_matches(wp, slugify(entry["id"]))
        refuse_media_regression(current, html_content, entry["photo"].get("wp_media_id", 0))
        result, _ = wp.request("posts/" + str(entry["_wp_id"]),
                               payload={"content": html_content, "status": "publish"})
        if result.get("id") != entry["_wp_id"] or result.get("status") != "publish":
            raise RuntimeError("Related links refresh failed: " + entry["id"])
    print("DONE: 10 locally published articles, category hierarchy and social/polls.")
    print("SOCIAL PAGE:", wp.root.partition("/wp-json/")[0] + "/genzone-social/")
    print("POLLS PAGE:", wp.root.partition("/wp-json/")[0] + "/genzone-sondaggi/")
    print("CATEGORY PAGE:", wp.root.partition("/wp-json/")[0] + "/genzone-categorie/")
    return 10


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--apply", action="store_true")
    p.add_argument("--url", default=os.getenv("WP_URL"))
    p.add_argument("--username", default=os.getenv("WP_USER"))
    p.add_argument("--password", default=os.getenv("WP_APP_PASSWORD"))
    args = p.parse_args()
    if not all((args.url, args.username, args.password)):
        raise RuntimeError("Missing local WordPress address, user, or app password")
    wp = WordPress(args.url, args.username, args.password)
    assert_local(wp)
    wp.confirm_identity()
    publish_local(wp, articles_to_show(), apply=args.apply)


if __name__ == "__main__":
    main()
