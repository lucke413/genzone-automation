#!/usr/bin/env python3
"""GENZONE V12 stable local magazine — 20 *real* WordPress posts with safe media.

The 10 older articles are never re-rendered or replaced. Ten new articles are
created once, with original artwork and inline visuals. Missing older covers
are filled with subject-labeled original art, never a fake still. Existing
licensed photos, WordPress IDs, audio/video, categories and poll data survive.

Only a specifically named LocalWP domain is writable; explicit typed consent,
backup BEFORE writes, resumable media uploads and post-commit verification.
"""
import argparse
import html
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request
from urllib.error import HTTPError, URLError

from daily_issue import ROOT, load
from localwp_publish import WordPress, build_content, slugify
from article_media import checked_wp_media_url

BASE = ROOT / "content"
ART_DIR = ROOT / "assets" / "editorial_v12"
BACKUP_DIR = ROOT / "build" / "genzone_v12_backups"
OLD_FILES = sorted((BASE / "drafts").glob("*.json")) + \
            sorted((BASE / "localwp_showcase_additions").glob("*.json"))
NEW_FILES = sorted((BASE / "localwp_stable_additions").glob("*.json"))
PREFIX = "gz-v12-"
MAX_ASSET = 8_000_000
APPROVAL = "PUBBLICA 20 SOLO LOCALWP"
STABLE_MARKER = "<!-- genzone-v12-editorial-post -->"
MEDIA_MARKER = "<!-- genzone-v12-editorial-inline:"
SINGLE_POST_URI = "genzone-test.local"


def assert_site(wp):
    parsed = urlsplit(wp.root)
    if parsed.scheme not in ("http", "https") or parsed.hostname != SINGLE_POST_URI:
        raise RuntimeError("PUBBLICAZIONE BLOCCATA: solo genzone-test.local.")
    site, _ = wp.request("settings", {"context": "edit"})
    page = urlsplit(str(site.get("url", "")))
    if page.hostname != SINGLE_POST_URI or page.scheme != parsed.scheme:
        raise RuntimeError("WordPress settings site mismatch. No changes.")


def articles():
    old = [load(p) for p in OLD_FILES]
    new = [load(p) for p in NEW_FILES]
    if len(old) != 10 or len(new) != 10:
        raise RuntimeError("Expected exactly 10 old and 10 new GENZONE dossiers.")
    all_ids = [a["id"] for a in old + new]
    if len(set(all_ids)) != 20:
        raise RuntimeError("Duplicate editorial slug.")
    for item in old + new:
        if not isinstance(item.get("sources"), list) or not item["sources"]:
            raise RuntimeError("Missing sources: " + item["id"])
        if len(item.get("body", "").split()) < 170:
            raise RuntimeError("Article too short: " + item["id"])
    return old, new


def assets_to_prepare(old, new, existing):
    """Only existing articles without a real assigned cover get original cover art."""
    selected = {}
    for article in old + new:
        slug = article["id"]
        if slug in {x["id"] for x in new} or not existing.get(slug, {}).get("featured_media"):
            selected[slug + ":cover"] = ART_DIR / (PREFIX + slug + "-cover.png")
        selected[slug + ":inline"] = ART_DIR / (PREFIX + slug + "-inline.png")
    for key, filename in selected.items():
        if not filename.is_file():
            raise RuntimeError("Missing packaged editorial image: " + str(filename))
        size = filename.stat().st_size
        if size <= 1000 or size > MAX_ASSET:
            raise RuntimeError("Corrupt or oversized editorial image: " + filename.name)
        with filename.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise RuntimeError("Invalid PNG header: " + filename.name)
    return selected


def all_local_posts(wp):
    result = {}
    for status in ("publish", "draft", "pending", "future", "private"):
        for post in wp.all_posts({"status": status, "context": "edit"}):
            slug = post.get("slug")
            if not isinstance(slug, str):
                continue
            if slug in result:
                raise RuntimeError("Duplicate WordPress post slug: " + slug)
            result[slug] = post
    return result


def post_by_slug(wp, slug):
    found = []
    for status in ("publish", "draft", "pending", "future", "private"):
        rows, _ = wp.request("posts", {"slug": slug, "status": status,
                                       "context": "edit", "per_page": 10})
        if not isinstance(rows, list) or len(rows) > 1:
            raise RuntimeError("Ambiguous article returned for " + slug)
        found.extend(rows)
    if len(found) > 1:
        raise RuntimeError("Two posts share the same slug: " + slug)
    return found[0] if found else None


def local_media_records(wp):
    data = []
    for page in range(1, 31):
        rows, headers = wp.request("media", {"context": "edit", "per_page": 100,
                                             "page": page, "orderby": "date",
                                             "order": "desc"})
        if not isinstance(rows, list):
            raise RuntimeError("Invalid WordPress media records")
        data.extend(rows)
        total = int(headers.get("X-WP-TotalPages", "1"))
        if total > 30:
            raise RuntimeError("Media Library too large to scan safely")
        if page >= total:
            break
    records = {}
    for row in data:
        if not isinstance(row, dict):
            continue
        src = row.get("source_url")
        if not isinstance(src, str):
            continue
        url = urlsplit(src)
        root = urlsplit(wp.root)
        if url.scheme != root.scheme or url.hostname != root.hostname or \
           not url.path.startswith("/wp-content/uploads/"):
            continue
        basename = url.path.rsplit("/", 1)[-1]
        if basename.startswith(PREFIX):
            if basename in records:
                raise RuntimeError("Duplicate GENZONE editorial image " + basename)
            records[basename] = row
    return records


def media_id_verified(wp, row, filename):
    if type(row.get("id")) is not int:
        raise RuntimeError("Invalid WordPress media ID for " + filename)
    checked_wp_media_url(wp, row, "image", filename)
    if row.get("mime_type", "image/png") != "image/png":
        raise RuntimeError("GENZONE file not classified PNG: " + filename)
    return row["id"]


def upload_png(wp, file):
    payload = file.read_bytes()
    req = Request(wp.root + "/media", data=payload, method="POST", headers={
        "Authorization": wp.auth, "Accept": "application/json",
        "Content-Type": "image/png",
        "Content-Disposition": 'attachment; filename="' + file.name + '"',
    })
    try:
        with wp.opener.open(req, timeout=90) as response:
            result = json.load(response)
    except (TimeoutError, URLError, HTTPError, OSError) as exc:
        # A WordPress upload may complete AFTER the client gives up. NEVER
        # retry it blindly; stop. A later run searches the filename first.
        raise RuntimeError(
            "Upload interrotto/incerto per " + file.name +
            ". Non duplico il file. Riavvia il comando: il nuovo controllo "
            "cercherà l'allegato già creato."
        ) from exc
    if not isinstance(result, dict) or type(result.get("id")) is not int:
        raise RuntimeError("Upload accepted without valid media ID: " + file.name)
    detail, _ = wp.request("media/" + str(result["id"]), {"context": "edit"})
    id = media_id_verified(wp, detail, file.name)
    # Discreet metadata, no unnecessary caption under the image.
    wp.request("media/" + str(id), payload={
        "alt_text": "Grafica editoriale originale GENZONE relativa all'articolo",
        "caption": "",
        "description": "Grafica editoriale originale GENZONE. Non è una fotografia "
                       "del soggetto, un fotogramma ufficiale o un post social.",
    })
    return id, str(detail["source_url"])


def make_media_registry(wp, assets):
    library = local_media_records(wp)
    out = {}
    for key, file in assets.items():
        old = library.get(file.name)
        if old:
            id = media_id_verified(wp, old, file.name)
            url = old["source_url"]
            print("REUSE ART", file.name, "MEDIA", id)
        else:
            id, url = upload_png(wp, file)
            print("UPLOAD ART", file.name, "MEDIA", id)
        out[key] = {"id": id, "url": url}
    return out


def intro_inline(content, url, slug):
    key = MEDIA_MARKER + slug + " -->"
    if key in content:
        return content, False
    image = ('\n' + key + '\n<figure class="genzone-media genzone-v12-original-visual" '
             'style="margin:2em auto;max-width:100%">'
             '<img loading="lazy" decoding="async" src="' +
             html.escape(url, quote=True) +
             '" alt="Infografica editoriale originale GENZONE, '
             'non è una fotografia del soggetto" '
             'style="max-width:100%;width:100%;height:auto;border-radius:16px">'
             '</figure>\n')
    # Keep existing content intact; insert after a paragraph within the
    # original text, not inside an HTML tag, shortcode or social embed.
    boundaries = list(re.finditer(r"</p\s*>", content, re.I))
    if len(boundaries) >= 3:
        point = boundaries[2].end()
        return content[:point] + image + content[point:], True
    anchor = '<section class="genzone-local-interactions"'
    point = content.find(anchor)
    if point >= 0:
        return content[:point] + image + content[point:], True
    return content + image, True


def ensure_title(post, article):
    if not post:
        return
    raw = post.get("title", {})
    txt = str(raw.get("raw", raw.get("rendered", ""))) if isinstance(raw, dict) else ""
    if html.unescape(html.unescape(txt)).strip() != article["headline"].strip():
        raise RuntimeError("Existing title changed, refusing overwrite: " + article["id"])


def get_parent_child(wp, articles):
    """Reuse verified existing WP categories even if names were duplicated.

    Prefer the exact GENZONE v9 slug and parent ID over a name-only match.
    A known previous local category (Videogiochi ID 80) is an optional
    fallback ONLY after its name and parent have been verified. Unknown
    ambiguities remain fatal, not silently assigned to another taxonomy.
    Resolve ALL categories first, BEFORE creating any missing category.
    """
    cached = wp.all_categories()
    from_name = {}
    from_slug = {}
    from_id = {}
    for term in cached:
        if not isinstance(term, dict) or type(term.get("id")) is not int:
            raise RuntimeError("Invalid WordPress category record")
        key = (wp.category_name_key(term.get("name")), int(term.get("parent", 0)))
        from_name.setdefault(key, []).append(term)
        from_slug.setdefault(str(term.get("slug", "")), []).append(term)
        if term["id"] in from_id:
            raise RuntimeError("Duplicate category ID in REST response: " + str(term["id"]))
        from_id[term["id"]] = term

    chosen = {}
    missing = {}
    for article in articles:
        parent_name = article["category"]
        parent_key = (wp.category_name_key(parent_name), 0)
        parents = from_name.get(parent_key, [])
        if len(parents) != 1:
            raise RuntimeError("Cannot uniquely identify existing parent category: " + parent_name)
        parent = parents[0]
        child_name = article.get("subcategory", "")
        if not child_name:
            raise RuntimeError("New article missing subcategory: " + article["id"])
        canonical_slug = "genzone-" + slugify(parent_name) + "-" + slugify(child_name)
        match = from_slug.get(canonical_slug, [])
        if len(match) > 1:
            raise RuntimeError("Duplicate canonical category slug: " + canonical_slug)
        if match:
            child = match[0]
            if (int(child.get("parent", 0)) != parent["id"] or
                    wp.category_name_key(child.get("name")) !=
                    wp.category_name_key(child_name)):
                raise RuntimeError("Canonical category has different name/parent: " +
                                   canonical_slug)
            print("REUSE EXISTING SUBCATEGORY:", child_name, "ID", child["id"],
                  "canonical slug", canonical_slug)
            chosen[article["id"]] = [parent["id"], child["id"]]
            continue

        key = (wp.category_name_key(child_name), parent["id"])
        matches = from_name.get(key, [])
        if len(matches) == 1:
            print("REUSE EXISTING SUBCATEGORY:", child_name, "ID", matches[0]["id"])
            chosen[article["id"]] = [parent["id"], matches[0]["id"]]
            continue
        if len(matches) > 1:
            # LocalWP v9 previously created Videogiochi ID 80 under
            # Game & Tech ID 51 (verified in the user's installation log).
            # Never trust this ID unless the REST record confirms BOTH its
            # exact name and exact parent in the CURRENT WordPress install.
            known_id = (80 if parent_name == "Game & Tech" and
                        child_name == "Videogiochi" else None)
            known = from_id.get(known_id) if known_id is not None else None
            if known in matches and int(known.get("parent", 0)) == parent["id"]:
                print("REUSE VERIFIED V9 CATEGORY:", child_name, "ID", known["id"],
                      "(duplicate display names:", [v["id"] for v in matches], ")")
                chosen[article["id"]] = [parent["id"], known["id"]]
                continue
            raise RuntimeError(
                "Ambiguous subcategory: " + child_name +
                " -> existing IDs " + str([term["id"] for term in matches]) +
                ". Cannot safely choose a category.")
        missing[key] = {"name": child_name, "slug": canonical_slug,
                        "parent": parent["id"]}
        chosen[article["id"]] = [parent["id"], None]

    # Only now make writes. Every ambiguity is already resolved.
    created_by_key = {}
    for key, data in missing.items():
        created, _ = wp.request("categories", payload={
            "name": data["name"], "slug": data["slug"],
            "parent": data["parent"]})
        if (not isinstance(created, dict) or
                type(created.get("id")) is not int or
                created.get("slug") != data["slug"] or
                int(created.get("parent", 0)) != data["parent"]):
            raise RuntimeError("WordPress did not confirm subcategory: " + data["name"])
        created_by_key[key] = created["id"]
        print("CREATE LOCAL SUBCATEGORY", data["name"],
              "ID", created["id"], "parent", data["parent"])

    for article in articles:
        pair = chosen[article["id"]]
        if pair[1] is None:
            key = (wp.category_name_key(article["subcategory"]), pair[0])
            pair[1] = created_by_key[key]
    return chosen

def backup_current(posts):
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    target = BACKUP_DIR / ("original-posts-" + stamp + ".json")
    target.write_text(json.dumps({"posts": posts, "site": SINGLE_POST_URI},
                                ensure_ascii=False, indent=2), encoding="utf-8")
    print("BACKUP BEFORE CHANGES", target)
    return target


def publish_new(wp, article, cover, interior, cats):
    slug = article["id"]
    existing = post_by_slug(wp, slug)
    if existing:
        ensure_title(existing, article)
        if existing.get("status") == "publish" and STABLE_MARKER in (
                existing.get("content", {}).get("raw") or ""):
            print("SKIP ALREADY CREATED", existing["id"], slug)
            return existing
        # If another user/automation created a post, do not overwrite it.
        raise RuntimeError("Existing post not created by GENZONE V12: " + slug)
    body = build_content({**article, "recommendations": None, "photo": {"status":"none"}}, wp)
    body, _ = intro_inline(body, interior["url"], slug)
    body = STABLE_MARKER + "\n" + body
    payload = {
        "title": article["headline"], "slug": slug,
        "excerpt": article["excerpt"], "categories": cats,
        "featured_media": cover["id"], "content": body,
        "status": "publish",
    }
    try:
        result, _ = wp.request("posts", payload=payload)
    except (TimeoutError, URLError, OSError) as exc:
        # Never blindly create a second copy: WordPress may have committed.
        after = post_by_slug(wp, slug)
        if after and after.get("status") == "publish" and (
                STABLE_MARKER in str(after.get("content", {}).get("raw") or "")):
            print("RECOVERED POST AFTER TIMEOUT", after["id"], slug)
            return after
        raise RuntimeError("Creazione incerta per " + slug +
                           "; nessun secondo POST. Riprova il comando.") from exc
    if result.get("status") != "publish" or type(result.get("id")) is not int:
        raise RuntimeError("New post not confirmed: " + slug)
    print("LOCAL NEW ARTICLE", slug, "ID", result["id"])
    return result


def safely_enrich_old(wp, article, existing, media):
    """Add-only changes. Do not re-render or delete any preexisting media."""
    if not existing or existing.get("status") != "publish":
        raise RuntimeError("Existing original article missing: " + article["id"])
    content = existing.get("content", {}).get("raw")
    if not isinstance(content, str):
        raise RuntimeError("Existing content not readable: " + article["id"])
    if "genzone-v12-original-visual" in content and (
            MEDIA_MARKER + article["id"] + " -->") not in content:
        raise RuntimeError("Ambiguous existing V12 visual; no overwrite: " + article["id"])
    new_content, changed = intro_inline(content, media["inline"]["url"], article["id"])
    original_cover = existing.get("featured_media") or 0
    payload = {}
    if changed:
        payload["content"] = new_content
    if not original_cover:
        payload["featured_media"] = media["cover"]["id"]
    if not payload:
        print("SKIP EXISTING MEDIA COMPLETE", article["id"])
        return
    current = post_by_slug(wp, article["id"])
    if (not current or current.get("id") != existing.get("id") or
        current.get("content", {}).get("raw") != content or
        (current.get("featured_media") or 0) != original_cover):
        raise RuntimeError("Post changed since initial audit; refusing overwrite: " + article["id"])
    try:
        updated, _ = wp.request("posts/" + str(existing["id"]), payload=payload)
    except (TimeoutError, URLError, OSError) as exc:
        after = post_by_slug(wp, article["id"])
        if after and after.get("id") == existing["id"] and (
            (not changed or new_content == (after.get("content", {}).get("raw") or "")) and
            ("featured_media" not in payload or
             after.get("featured_media") == payload["featured_media"])):
            print("RECOVERED OLD POST AFTER TIMEOUT", existing["id"])
            return
        raise RuntimeError("WordPress save uncertain; rerun after verifying " + article["id"]) from exc
    if updated.get("id") != existing["id"] or updated.get("status") != "publish":
        raise RuntimeError("WordPress did not confirm additive edit " + article["id"])
    print("ENRICHED EXISTING", article["id"], "ID", existing["id"])


def verify(wp, old, new):
    all_articles = old + new
    posts = all_local_posts(wp)
    success = 0
    report = []
    for a in all_articles:
        id = a["id"]
        p = posts.get(id)
        reasons = []
        if not p:
            reasons.append("not found")
        else:
            if p.get("status") != "publish":
                reasons.append("not published")
            if not isinstance(p.get("featured_media"), int) or p["featured_media"] <= 0:
                reasons.append("no cover")
            content = str(p.get("content", {}).get("raw") or "")
            if '<img' not in content:
                reasons.append("no inside image")
            if id in {x["id"] for x in new} and STABLE_MARKER not in content:
                reasons.append("missing v12 marker")
            if not p.get("categories"):
                reasons.append("no category")
        if not reasons:
            success += 1
        report.append({"slug": id, "post_id": p.get("id") if p else None,
                       "errors": reasons})
        print("VERIFIED" if not reasons else "CHECK FAILED", id,
              "WP ID", p.get("id") if p else "-", ", ".join(reasons))
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dest = BACKUP_DIR / "GENZONE-V12-VERIFICA-20-ARTICOLI.json"
    dest.write_text(json.dumps({"site": SINGLE_POST_URI,
                                "verified": success, "expected": 20,
                                "articles": report}, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print("FINAL VERIFICATION REPORT", dest)
    if success != 20:
        raise RuntimeError("VERIFICA INCOMPLETA " + str(success) +
                           "/20. Non dichiaro successo: guarda il report.")
    print("SUCCESS: 20/20 GENZONE articles published with cover and inline visual "
          "on LocalWP only. No previous media were removed.")
    return success


def publish_stable(wp, *, apply=False, ask=input):
    assert_site(wp)
    old, new = articles()
    posts = all_local_posts(wp)
    old_map = {a["id"]: posts.get(a["id"]) for a in old}
    missing = [id for id, post in old_map.items()
               if not post or post.get("status") != "publish"]
    if missing:
        raise RuntimeError("The original ten published posts must be present: " +
                           ", ".join(missing))
    for a in new:
        target = posts.get(a["id"])
        if target and (target.get("status") != "publish" or
                       STABLE_MARKER not in str(target.get("content", {}).get("raw") or "")):
            raise RuntimeError("Conflicting unrecognized post: " + a["id"])
    selected = assets_to_prepare(old, new, old_map)
    print("LOCAL EDITORIAL PREFLIGHT: 10 existing + 10 new = 20 total")
    print("Original artwork assets:", len(selected), "| source articles:", len(old)+len(new))
    for a in new:
        print("NEW:", a["headline"], "=>", a["category"], "/", a["subcategory"])
    if not apply:
        print("DRY RUN ONLY: no writes.")
        return 0
    if ask("Scrivi " + APPROVAL + " per completare il magazine sul PC: ").strip() != APPROVAL:
        print("Annullato; nessuna scrittura.")
        return 0
    backup_current([post for post in posts.values() if post.get("slug") in
                    {a["id"] for a in old+new}])
    assignment = get_parent_child(wp, new)
    registry = make_media_registry(wp, selected)
    for a in old:
        key = a["id"]
        m = {"inline": registry[key + ":inline"]}
        if key + ":cover" in registry:
            m["cover"] = registry[key + ":cover"]
        safely_enrich_old(wp, a, old_map[key], m)
    for a in new:
        key = a["id"]
        publish_new(wp, a, registry[key + ":cover"],
                    registry[key + ":inline"], assignment[key])
    return verify(wp, old, new)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--url", default=os.getenv("WP_URL"))
    parser.add_argument("--username", default=os.getenv("WP_USER"))
    parser.add_argument("--password", default=os.getenv("WP_APP_PASSWORD"))
    args = parser.parse_args()
    if not all((args.url, args.username, args.password)):
        raise RuntimeError("Sito/utente/password applicativa WordPress mancanti.")
    wp = WordPress(args.url, args.username, args.password)
    wp.request_timeout = 90
    wp.confirm_identity()
    publish_stable(wp, apply=args.apply)


if __name__ == "__main__":
    main()
