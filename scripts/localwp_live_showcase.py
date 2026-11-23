#!/usr/bin/env python3
"""GENZONE: curated REAL media + published LocalWP-only editorial showroom.

No production publishing, no unreviewed photos downloaded from social media.
Current editorial JSON approval flags are NOT changed. Manual opt-in required.
"""
import argparse
import json
import os
import re
import mimetypes
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode, urlsplit, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from daily_issue import ROOT, check, load
from localwp_publish import WordPress, build_content, slugify
from article_media import checked_wp_media_url
from article_recommendations import validate_recommendations

MANIFEST = ROOT / "config" / "localwp_real_media_2026-11-23.json"
BACKUPS = ROOT / "build" / "localwp_showcase_backups"
MEDIA_PREFIX = "genzone-editorial-"
BYTES_MAX = 8_000_000
COMMONS_USER_AGENT = "GENZONE-LocalWP-Preview/1.0 (only manually curated Wikimedia Commons files)"


def exact_host_site(wp):
    parts = urlsplit(wp.root)
    if parts.hostname != "genzone-test.local" or parts.scheme not in ("http", "https"):
        raise RuntimeError("This showcase is ONLY for genzone-test.local. No localhost or live domains.")
    # REST settings check: prevents accidental redirection to another WordPress install.
    site, _ = wp.request("settings", {"context": "edit"})
    original = urlsplit(str(site.get("url", "")))
    if original.hostname != "genzone-test.local":
        raise RuntimeError("WordPress settings do not identify genzone-test.local; abort.")


def safe_imageinfo(cfile):
    """Use MediaWiki API, verify chosen title, MIME, license and source domains."""
    name = str(cfile["file"])
    if not name.endswith(".jpg") and not name.endswith(".jpeg") and not name.endswith(".png"):
        raise RuntimeError("Unsupported Commons file extension")
    api = ("https://commons.wikimedia.org/w/api.php?" +
           urlencode({"action": "query", "prop": "imageinfo",
                      "titles": "File:" + name, "iiprop": "url|mime|extmetadata",
                      "iiurlwidth": "1000", "format": "json"}))
    req = Request(api, headers={"User-Agent": COMMONS_USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=30) as response:
        document = json.load(response)
    pages = list(document.get("query", {}).get("pages", {}).values())
    if len(pages) != 1 or not pages[0].get("imageinfo"):
        raise RuntimeError("Wikimedia Commons returned no image metadata for " + name)
    info = pages[0]["imageinfo"][0]
    mime = info.get("mime")
    if mime != "image/jpeg" and mime != "image/png":
        raise RuntimeError("Unexpected Commons image type: " + str(mime))
    expected = cfile["license"]
    lic = str(info.get("extmetadata", {}).get("LicenseShortName", {}).get("value", ""))
    norm = lambda value: re.sub(r"[^a-z0-9]", "", value.lower())
    if not lic or (norm(lic) != norm(expected) and not (
            expected == "CC0 1.0" and norm(lic) in ("cc0", "cc01", "cc010"))):
        raise RuntimeError("Wikimedia license differs: " + name +
                           " expected=" + expected + " returned=" + lic)
    uri = info.get("thumburl") or info.get("url")
    host = urlsplit(uri or "").hostname
    if urlsplit(uri or "").scheme != "https" or host not in (
        "upload.wikimedia.org", "thumb.wikimedia.org"):
        raise RuntimeError("Unexpected Commons image host")
    return uri, mime


def download_commons(cfile):
    uri, mime = safe_imageinfo(cfile)
    req = Request(uri, headers={"User-Agent": COMMONS_USER_AGENT})
    with urlopen(req, timeout=40) as response:
        actual = response.geturl()
        if urlsplit(actual).hostname not in ("upload.wikimedia.org", "thumb.wikimedia.org"):
            raise RuntimeError("Unexpected image download redirect")
        data = response.read(BYTES_MAX + 1)
    if len(data) > BYTES_MAX or len(data) < 1000:
        raise RuntimeError("Commons image oversized or empty")
    if mime == "image/jpeg" and not data.startswith(b"\xff\xd8\xff"):
        raise RuntimeError("Invalid JPEG bytes")
    if mime == "image/png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("Invalid PNG bytes")
    return data, mime


def media_filename(article_id, image):
    base = slugify(article_id)[:90]
    original = str(image["file"]).lower().split(".")[-1]
    pos = str(image.get("placement", "cover"))
    return MEDIA_PREFIX + base + "-" + pos.replace("_", "-") + "." + original


def wp_existing_media(wp, name):
    """Read-only lookup, no duplicate uploads when retrying the same local showcase."""
    records = []
    for page in range(1, 11):
        items, headers = wp.request(
            "media", {"context": "edit", "page": page, "per_page": 100,
                      "orderby": "date", "order": "desc"})
        if not isinstance(items, list):
            raise RuntimeError("Invalid media library response")
        records.extend(items)
        pages = int(headers.get("X-WP-TotalPages", "1"))
        if pages > 10:
            raise RuntimeError("Too many media pages; avoid duplicate uploads")
        if page >= pages:
            break
    matching = [a for a in records if urlsplit(a.get("source_url", "")).path.endswith("/" + name)]
    if len(matching) > 1:
        raise RuntimeError("Duplicate media name in WordPress: " + name)
    if not matching:
        return None
    result = matching[0]
    if type(result.get("id")) is not int:
        raise RuntimeError("Existing media has invalid ID")
    checked_wp_media_url(wp, result, "image", name)
    return result["id"]


def upload_to_wp(wp, image, filename, raw, mime):
    headers = {"Authorization": wp.auth, "Accept": "application/json",
               "Content-Type": mime, "Content-Disposition": 'attachment; filename="' + filename + '"'}
    req = Request(wp.root + "/media", data=raw, headers=headers, method="POST")
    try:
        with wp.opener.open(req, timeout=45) as response:
            result = json.load(response)
    except HTTPError as exc:
        raise RuntimeError("WordPress image upload HTTP " + str(exc.code) +
                           " for " + filename) from exc
    if not isinstance(result, dict) or type(result.get("id")) is not int:
        raise RuntimeError("WordPress did not confirm image upload: " + filename)
    media_id = result["id"]
    detail, _ = wp.request("media/" + str(media_id), {"context": "edit"})
    checked_wp_media_url(wp, detail, "image", filename)
    # Metadata is set on WordPress but original Commons attribution is also
    # rendered in the article by build_content(), not dependent on WP theme.
    wp.request("media/" + str(media_id), payload={
        "alt_text": image["alt"], "caption": image["caption"],
        "description": ("Foto: " + image["author"] + " · " + image["license"] +
                        " · origine: " + image["source_page"] +
                        " · licenza: " + image["license_url"])})
    return media_id


def local_image_record(image, media_id, placement):
    d = {"status": "cleared", "wp_media_id": media_id,
         "source_page": image["source_page"],
         "licence": image["license"],
         "credit": image["author"],
         "alt": image["alt"],
         "license_url": image["license_url"],
         "note": "Curated Commons file, verified on 2026-11-23"}
    if placement == "cover":
        return d
    return {"type": "inline_image", **d,
            "caption": image["caption"], "placement": placement}


def load_articles_and_posts(wp, rules, config):
    from localwp_publish import eligible
    articles = list(eligible(ROOT / "content" / "drafts", rules, "draft"))
    expected = set(config["photos"])
    ids = {a["id"] for a in articles}
    if ids != expected or len(articles) != 7:
        raise RuntimeError("Seven curated article IDs do not match WordPress source drafts")
    targets = []
    for article in articles:
        slug = slugify(article["id"])
        matches = []
        for status in ("draft", "publish"):
            matches += wp.all_posts({"slug": slug, "status": status, "context": "edit"})
        if len(matches) != 1:
            raise RuntimeError("One existing local WordPress draft/post required: " + slug)
        post = matches[0]
        if post.get("status") not in ("draft", "publish") or post.get("slug") != slug:
            raise RuntimeError("Post does not match curated article")
        raw = post.get("title", {}).get("raw", post.get("title", {}).get("rendered", ""))
        from html import unescape
        if unescape(unescape(str(raw))).strip() != article["headline"].strip():
            raise RuntimeError("WordPress title differs from source; refusing overwrite: " + slug)
        if type(post.get("id")) is not int:
            raise RuntimeError("Post has invalid ID")
        targets.append((article, post))
    return targets


def backup_posts(targets):
    BACKUPS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    dest = BACKUPS / ("before-local-showcase-" + stamp + ".json")
    dest.write_text(json.dumps({"reason":"LocalWP-only article preview promotion",
                                "posts":[post for _, post in targets]},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("BACKUP FILE", dest)
    return dest


def make_showcase(wp, targets, config, *, apply=False, ask=input):
    print("Solo genzone-test.local: 7 articoli, foto REALI con licenze Commons,")
    print("post Instagram autentici, video RaiNews, articoli correlati.")
    print("Le notizie sono datate; le guide evergreen non vengono spacciate per notizie di oggi.")
    print("Gli stati editoriali GitHub NON saranno modificati o approvati.")
    for a, post in targets:
        photos = config["photos"][a["id"]]
        print("READY", post["id"], post["status"], a["headline"],
              "- Foto Commons:", len(photos), "- media social/video:", len(a.get("media", [])))
    if not apply:
        print("DRY RUN: nessun file scaricato e nessuna modifica WordPress.")
        return 0
    response = ask("Scrivi PUBBLICA SOLO IN LOCALE per aggiornare e mostrare i 7 articoli: ")
    if response.strip() != "PUBBLICA SOLO IN LOCALE":
        print("Operazione annullata. Nessun articolo pubblicato.")
        return 0

    # Audit source media and prepare image bytes BEFORE ANY WordPress mutations.
    prepared = {}
    for article, _ in targets:
        for image in config["photos"][article["id"]]:
            name = media_filename(article["id"], image)
            existing = wp_existing_media(wp, name)
            if existing is not None:
                prepared[name] = (existing, None, None)
                print("REUSE REAL PHOTO", name, "WP ID", existing)
            else:
                raw, mime = download_commons(image)
                prepared[name] = (None, raw, mime)
                print("READY REAL PHOTO", image["file"], "bytes", len(raw))

    backup_posts(targets)
    wp.prepare_categories([a["category"] for a,_ in targets], offer_create=False)
    # WordPress images may already exist from a previous interrupted attempt.
    for a, _ in targets:
        for image in config["photos"][a["id"]]:
            name = media_filename(a["id"], image)
            existing, raw, mime = prepared[name]
            if existing is None:
                prepared[name] = (upload_to_wp(wp, image, name, raw, mime), None, None)
                print("UPLOADED REAL PHOTO", name, "WP ID", prepared[name][0])

    staged = []
    for source, post in targets:
        article = json.loads(json.dumps(source))
        for image in config["photos"][source["id"]]:
            name = media_filename(source["id"], image)
            media_id = prepared[name][0]
            if image["placement"] == "cover":
                article["photo"] = local_image_record(image, media_id, "cover")
            else:
                article.setdefault("media", []).append(local_image_record(image, media_id, image["placement"]))
        # No automatic approval and no fake facts.
        issues = check(article, load(ROOT / "config" / "content_policy.json"))
        if issues:
            raise RuntimeError("Curated article failed checks: " + article["id"] + " " + str(issues))
        staged.append((article, post))

    # First pass: status="publish" is permitted ONLY on the checked local host
    # with explicit typed opt-in. Recommendations are filled on second pass.
    published = 0
    for article, post in staged:
        temp = {**article, "recommendations": None}
        data = {
            "title": article["headline"], "slug": slugify(article["id"]),
            "excerpt": article["excerpt"],
            "content": build_content(temp, wp),
            "featured_media": article["photo"].get("wp_media_id", 0),
            "categories": [wp.category_id(article["category"])],
            "status": "publish",
        }
        item, _ = wp.request("posts/" + str(post["id"]), payload=data)
        if item.get("status") != "publish" or item.get("id") != post["id"]:
            raise RuntimeError("LocalWP did not confirm locally published post " + str(post["id"]))
        published += 1
        print("LOCAL ARTICLE VISIBLE", post["id"], article["headline"])

    # Second pass: now all seven can be linked as published content.
    for article, post in staged:
        rendered = build_content(article, wp)
        payload = {"content": rendered, "status": "publish"}
        item, _ = wp.request("posts/" + str(post["id"]), payload=payload)
        if item.get("id") != post["id"] or item.get("status") != "publish":
            raise RuntimeError("Could not refresh related links on post " + str(post["id"]))
        print("RELATED LINKS UPDATED", post["id"])
    print("DONE:", published, "articoli visibili SOLO sul sito LocalWP.")
    print("Apri il sito locale:", wp.root.partition("/wp-json/")[0] + "/")
    return published


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=os.getenv("WP_URL"))
    parser.add_argument("--username", default=os.getenv("WP_USER"))
    parser.add_argument("--password", default=os.getenv("WP_APP_PASSWORD"))
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not all((args.url, args.username, args.password)):
        raise RuntimeError("Missing WordPress local URL / user / application password")
    wp = WordPress(args.url, args.username, args.password)
    exact_host_site(wp)
    wp.confirm_identity()
    config = load(MANIFEST)
    targets = load_articles_and_posts(wp, load(ROOT / "config" / "content_policy.json"), config)
    make_showcase(wp, targets, config, apply=args.apply)


if __name__ == "__main__":
    main()
