#!/usr/bin/env python3
"""GENZONE v10: safely repair local post media AFTER v9 (no generic pictures).

- Read-only audit unless explicitly confirmed.
- No uploads, deletes, new posts, changes to poll data or original source files.
- Restore exact licensed Commons photos to existing posts by verified Library IDs.
- Recover native audio/video blocks from pre-v9 WordPress backups or revisions,
  ONLY when local, non-demo, existing and previously attributed.
- Preserve current article HTML and manual additions; never re-render articles.
- Back up the ten current posts before any WordPress update.
"""
import argparse
import html
import json
import os
import re
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from daily_issue import ROOT, load
from localwp_publish import WordPress, slugify
from localwp_v9_apply import (
    CATEGORY_TREE, assert_local, post_matches,
)
from localwp_live_showcase import MANIFEST, local_image_record, media_filename
from article_media import media_markup, checked_wp_media_url, media_issues

BACKUP_DIR = ROOT / "build" / "genzone_v10_media_backups"
POST_BACKUP_GLOBS = (
    "build/localwp_v9_backups/*.json",
    "build/localwp_showcase_backups/*.json",
)
MEDIA_BLOCK = re.compile(
    r'<(?P<tag>figure|aside|section)\b(?P<attrs>[^>]*)>'
    r'(?P<body>.*?)</(?P=tag)>',
    re.I | re.S,
)
MEDIA_SRC = re.compile(
    r'<(?:video|audio)\b[^>]*\bsrc=["\']([^"\']+)["\']',
    re.I | re.S,
)
INLINE_IMG = re.compile(r'<img\b[^>]*\bsrc=["\']([^"\']+)["\']', re.I | re.S)
FIRST_PARAGRAPH_END = re.compile(r"</p\s*>", re.I)
DEMO_MARKERS = ("genzone-demo-", "genzone-demo-multimedia-privato")
MAX_MEDIA_PAGES = 30


def content_raw(post):
    value = post.get("content")
    if isinstance(value, dict):
        return str(value.get("raw") or value.get("rendered") or "")
    return ""


def safe_local_src(wp, src):
    url = urlsplit(html.unescape(src))
    host = urlsplit(wp.root)
    return (
        url.scheme == host.scheme
        and url.hostname == host.hostname
        and url.port == host.port
        and not url.username and not url.password
        and not url.query and not url.fragment
        and url.path.startswith("/wp-content/uploads/")
    )


def local_media_inventory(wp):
    records = []
    for page in range(1, MAX_MEDIA_PAGES + 1):
        results, hdrs = wp.request(
            "media", {"context": "edit", "per_page": 100, "page": page,
                      "orderby": "date", "order": "desc"})
        if not isinstance(results, list):
            raise RuntimeError("Unexpected WordPress Media Library response")
        records.extend(results)
        pages = int(hdrs.get("X-WP-TotalPages", "1"))
        if pages > MAX_MEDIA_PAGES:
            raise RuntimeError("Media Library scan incomplete; no changes performed.")
        if page >= pages:
            break
    by_id, by_path = {}, {}
    for media in records:
        if not isinstance(media, dict) or type(media.get("id")) is not int:
            continue
        by_id[media["id"]] = media
        src = media.get("source_url", "")
        if isinstance(src, str) and safe_local_src(wp, src):
            path = urlsplit(src).path
            if path in by_path:
                # If more than one WP record points to the same path, avoid
                # interpreting it as proof of a single known attachment.
                by_path[path] = None
            else:
                by_path[path] = media
    return by_id, by_path


def old_snapshots():
    snapshots = []
    for pattern in POST_BACKUP_GLOBS:
        for filename in sorted(ROOT.glob(pattern), reverse=True):
            try:
                data = json.loads(filename.read_text(encoding="utf-8"))
            except (OSError, ValueError, UnicodeError):
                continue
            if not isinstance(data, dict) or not isinstance(data.get("posts"), list):
                continue
            posts = [p for p in data["posts"] if isinstance(p, dict)]
            snapshots.append((str(filename), posts))
    return snapshots


def previous_versions(wp, post, backup_rows):
    """Load local snapshots first; WordPress revisions only when no media found."""
    slug, id = post["slug"], post["id"]
    output = []
    for filename, rows in backup_rows:
        for previous in rows:
            if (previous.get("id") == id and previous.get("slug") == slug
                    and previous.get("status") in ("publish", "draft")):
                output.append((filename, previous))
    needs_revisions = not any(
        ("genzone-media" in content_raw(p) and
         ("<video" in content_raw(p) or "<audio" in content_raw(p)))
        for _, p in output)
    if needs_revisions:
        try:
            versions, _ = wp.request(
                "posts/" + str(id) + "/revisions",
                {"per_page": 25, "context": "edit", "orderby": "date", "order": "desc"})
            if isinstance(versions, list):
                for rev in versions:
                    if not isinstance(rev, dict):
                        continue
                    old = {"id": id, "slug": slug, "status": post.get("status"),
                           "content": rev.get("content", {})}
                    output.append(("WordPress revision " + str(rev.get("id", "?")), old))
        except Exception as exc:
            print("REVISION CHECK SKIPPED", id, str(exc)[:120])
    return output


def trusted_native_blocks(wp, post, versions, by_path):
    """Restore only local non-demo audio/video once used in THIS same post.

    The old WP-generated block must have an explicit credit and licence.
    Interviews need manual consent review: never silently restore them.
    """
    current_html = content_raw(post)
    found = []
    seen_paths = set()
    for origin, old in versions:
        source = content_raw(old)
        for match in MEDIA_BLOCK.finditer(source):
            block = match.group(0)
            attrs = match.group("attrs")
            if not ("genzone-video" in attrs or "genzone-reel" in attrs or
                    "genzone-audio-clip" in attrs):
                continue
            if ("<script" in block.lower() or "javascript:" in block.lower()
                    or re.search(r"\bon\w+\s*=", block, re.I)):
                continue
            if "Crediti:" not in block or ("licenza" not in block and "origine" not in block):
                continue
            src = MEDIA_SRC.search(block)
            if not src:
                continue
            raw_url = html.unescape(src.group(1))
            if not safe_local_src(wp, raw_url):
                continue
            path = urlsplit(raw_url).path
            if any(bad in path for bad in DEMO_MARKERS):
                continue
            attachment = by_path.get(path)
            if not isinstance(attachment, dict):
                continue
            expected = "audio" if "genzone-audio-clip" in attrs else "video"
            try:
                checked_wp_media_url(wp, attachment, expected)
            except RuntimeError:
                continue
            if path in seen_paths or raw_url in current_html:
                continue
            # The metadata was already on a prior revision of this article,
            # not a similar post or a public video scraped from another site.
            seen_paths.add(path)
            found.append({"html": block, "path": path, "source": origin,
                          "type": expected, "id": attachment["id"]})
    return found


def historical_cover(wp, post, manifest_photos, by_id, snapshots):
    """Return an exact licensed subject-matched file, or None."""
    allowed = [x for x in manifest_photos if x["placement"] == "cover"]
    if not allowed:
        return None
    photo = allowed[0]
    wanted = media_filename(post["slug"], photo)
    before_ext = wanted.rsplit(".", 1)[0]
    suffix = "." + wanted.rsplit(".", 1)[1]
    candidates = {}
    for item in by_id.values():
        source = str(item.get("source_url", ""))
        filename = urlsplit(source).path.rsplit("/", 1)[-1]
        # WordPress may have appended "-1" for a duplicate upload.
        if filename == wanted or re.fullmatch(
                re.escape(before_ext) + r"-[1-9][0-9]*" + re.escape(suffix), filename):
            try:
                checked_wp_media_url(wp, item, "image")
            except RuntimeError:
                continue
            candidates[item["id"]] = item
    if len(candidates) == 1:
        item = next(iter(candidates.values()))
        return local_image_record(photo, item["id"], "cover")
    if len(candidates) > 1:
        old_ids = {
            past.get("featured_media")
            for _, rows in snapshots for past in rows
            if past.get("id") == post["id"] and past.get("slug") == post["slug"]
        }
        matches = [item for id, item in candidates.items() if id in old_ids]
        if len(matches) == 1:
            return local_image_record(photo, matches[0]["id"], "cover")
        print("AMBIGUOUS LICENSED COVER", post["slug"], list(candidates))
    return None


def inline_exact_photos(wp, post, manifest_photos, by_id):
    """Restore only verified Commons photos linked to this same article."""
    result = []
    existing = content_raw(post)
    for photo in manifest_photos:
        position = photo["placement"]
        if position == "cover":
            continue
        filename = media_filename(post["slug"], photo)
        candidates = [
            item for item in by_id.values()
            if urlsplit(str(item.get("source_url", ""))).path.rsplit("/", 1)[-1] == filename
        ]
        if len(candidates) != 1:
            continue
        item = candidates[0]
        try:
            checked_wp_media_url(wp, item, "image")
            record = local_image_record(photo, item["id"], position)
            if media_issues([record]):
                continue
            if str(item["source_url"]) in existing:
                continue
            result.append({"html": media_markup(wp, record),
                           "placement": position, "source": "curated Commons",
                           "type": "image", "id": item["id"]})
        except RuntimeError as exc:
            print("SKIP UNVERIFIED PHOTO", filename, str(exc))
    return result


def sourced_social_embeds(post, existing, article):
    """Show only exact, reviewed original post IDs; never show a random feed."""
    from article_media import supported_provider_url
    additions = []
    for item in article.get("media", []):
        if not isinstance(item, dict):
            continue
        provider = item.get("provider")
        if (item.get("status") != "reviewed" or
                item.get("official_account_confirmed") is not True or
                provider not in ("instagram", "tiktok", "youtube")):
            continue
        url = item.get("url", "")
        if not supported_provider_url(provider, url):
            continue
        # The post must already be cited in this very article's rendered HTML.
        # Do not add a media block merely because a URL exists in a JSON dossier.
        if url.replace("&", "&amp;") not in existing and url not in existing:
            continue
        path = urlsplit(url).path.strip("/").split("/")
        if provider == "instagram":
            kind, media_id = path
        elif provider == "tiktok":
            kind, media_id = "video", path[-1]
        else:
            kind, media_id = "video", path[-1] if path[0] != "watch" else ""
        if provider == "youtube":
            from urllib.parse import parse_qs
            if path[0] == "watch":
                media_id = parse_qs(urlsplit(url).query).get("v", [""])[0]
        if not re.fullmatch(r"[a-zA-Z0-9_-]{4,80}", media_id):
            continue
        token = "genzone-social-player-" + provider + "-" + media_id
        if token in existing:
            continue
        title = re.sub(r"[\[\]\x00-\x1f]", "", str(item.get("title", "Post ufficiale")))[:100]
        # Simple attribute syntax; no arbitrary HTML from external sources.
        shortcode = (
            "<!-- " + token + " -->\n[genzone_media_embed platform=\"" +
            provider + "\" id=\"" + media_id + "\" type=\"" + kind +
            "\" title=\"" + title.replace('"', "'") + "\"]"
        )
        additions.append({"html": shortcode, "type": "social", "source": url,
                          "id": media_id, "url": url})
    return additions


def insert_social_near_source(content, media):
    """Keep a real post alongside the EXACT existing source hyperlink."""
    raw_url = media.get("url", "")
    blocks = list(MEDIA_BLOCK.finditer(content))
    for match in blocks:
        block = match.group(0)
        if "genzone-official-link" not in match.group("attrs"):
            continue
        if raw_url in block or raw_url.replace("&", "&amp;") in block:
            return content[:match.start()] + "\n" + media["html"] + "\n" + content[match.start():]
    return insert_before_end(content, media["html"])


def insert_before_end(content, markup):
    # Preserve existing article and link sections. Put media above the poll
    # so the final section still reads naturally.
    cut = content.find('<section class="genzone-local-interactions"')
    if cut < 0:
        cut = content.find('<section class="genzone-recommendations"')
    if cut < 0:
        cut = len(content)
    return content[:cut] + "\n" + markup + "\n" + content[cut:]


def insert_at_paragraph(content, position, markup):
    match = re.fullmatch(r"after_paragraph_([1-9]\d*)", position)
    if not match:
        return insert_before_end(content, markup)
    count = int(match.group(1))
    paragraphs = list(FIRST_PARAGRAPH_END.finditer(content))
    if len(paragraphs) < count:
        return insert_before_end(content, markup)
    index = paragraphs[count - 1].end()
    return content[:index] + "\n" + markup + "\n" + content[index:]


def photo_file_name(item):
    return urlsplit(str(item.get("source_url", ""))).path.rsplit("/", 1)[-1]


def make_plan(wp, docs=None):
    assert_local(wp)
    manifest = load(MANIFEST)
    if docs is None:
        docs = CATEGORY_TREE
    originals = old_snapshots()
    media_id, media_paths = local_media_inventory(wp)
    rows = []
    print("MEDIA LIBRARY:", len(media_id), "file;",
          sum(1 for m in media_id.values() if str(m.get("mime_type", "")).startswith("audio/")),
          "audio;",
          sum(1 for m in media_id.values() if str(m.get("mime_type", "")).startswith("video/")),
          "video")
    for slug in docs:
        post = post_matches(wp, slugify(slug))
        if not post:
            print("MISSING ARTICLE (no creation):", slug)
            continue
        if post.get("status") != "publish":
            print("NOT PUBLIC, preserved:", slug, post.get("status"))
            continue
        history = previous_versions(wp, post, originals)
        photos = manifest["photos"].get(slug, [])
        matched_cover = historical_cover(wp, post, photos, media_id, originals)
        images = inline_exact_photos(wp, post, photos, media_id)
        earlier = trusted_native_blocks(wp, post, history, media_paths)
        article_path = ROOT / "content" / "drafts" / (slug + ".json")
        if not article_path.is_file():
            article_path = ROOT / "content" / "localwp_showcase_additions" / (slug + ".json")
        source = load(article_path) if article_path.is_file() else {"media": []}
        official = sourced_social_embeds(post, content_raw(post), source)
        current_cover = int(post.get("featured_media") or 0)
        new_cover = current_cover
        if matched_cover and current_cover != matched_cover["wp_media_id"]:
            new_cover = matched_cover["wp_media_id"]
        if slug == "the-body-top10-netflix-novembre-2026" and current_cover:
            wrong_media = media_id.get(current_cover)
            if wrong_media and ("genzone-editorial-the-body" in
                                photo_file_name(wrong_media)):
                new_cover = 0
                print("REMOVING PRIOR INCORRECT GENERIC COVER FROM THE BODY", current_cover)
        new_content = content_raw(post)
        for media in images:
            new_content = insert_at_paragraph(new_content, media["placement"], media["html"])
        for media in earlier:
            new_content = insert_before_end(new_content, media["html"])
        for media in official:
            new_content = insert_social_near_source(new_content, media)
        row = {
            "slug": slug, "wp_id": post["id"],
            "headline": html.unescape(str(post.get("title", {}).get("rendered", slug))),
            "before": {"featured_media": current_cover,
                       "images": len(INLINE_IMG.findall(content_raw(post))),
                       "audio": len(re.findall(r"<audio\b", content_raw(post), re.I)),
                       "video": len(re.findall(r"<video\b", content_raw(post), re.I))},
            "source_media": [{"source": m["source"], "type": m["type"], "id": m["id"]}
                             for m in images + earlier + official],
            "after": {"featured_media": new_cover,
                      "images": len(INLINE_IMG.findall(new_content)),
                      "audio": len(re.findall(r"<audio\b", new_content, re.I)),
                      "video": len(re.findall(r"<video\b", new_content, re.I))},
            "changed": current_cover != new_cover or content_raw(post) != new_content,
            "_post": post, "_content": new_content, "_cover": new_cover,
        }
        print("AUDIT", post["id"], slug, row["before"], "=>", row["after"],
              "recoverable =", len(row["source_media"]))
        rows.append(row)
    return rows


def output_report(rows):
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    filename = BACKUP_DIR / (
        "audit-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".json")
    clean = [{k: v for k, v in row.items() if not k.startswith("_")}
             for row in rows]
    filename.write_text(json.dumps(
        {"site": "genzone-test.local", "scope": "10 local articles",
         "report": clean}, indent=2, ensure_ascii=False) + "\n",
         encoding="utf-8")
    print("MEDIA AUDIT FILE:", filename)
    return filename


def restore(wp, *, apply=False, ask=input):
    rows = make_plan(wp)
    output_report(rows)
    changes = [r for r in rows if r["changed"]]
    print("ARTICLES RECOVERABLE:", len(changes), "of", len(rows))
    if not apply:
        print("AUDIT ONLY. No WordPress changes.")
        return len(changes)
    if not changes:
        print("NO VERIFIED LOCAL MEDIA LEFT TO RESTORE. Existing posts preserved.")
        return 0
    if ask("Scrivi RIPRISTINA SOLO LOCALWP per riparare solo i media verificati: ").strip() != "RIPRISTINA SOLO LOCALWP":
        print("Annullato; nessun articolo modificato.")
        return 0
    # Make a full copy of the existing posts immediately before writes.
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dest = BACKUP_DIR / (
        "before-media-restore-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        + ".json")
    dest.write_text(json.dumps(
        {"posts": [r["_post"] for r in rows]}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print("BACKUP BEFORE WRITES:", dest)
    count = 0
    for row in changes:
        # Refuse overwrite if another editor changed it after the audit.
        current = post_matches(wp, row["slug"])
        if (not current or current["id"] != row["wp_id"] or
                content_raw(current) != content_raw(row["_post"]) or
                int(current.get("featured_media") or 0) != row["before"]["featured_media"]):
            raise RuntimeError(
                "Article changed during audit, refusing overwrite: " + row["slug"])
        payload = {}
        if row["_cover"] != row["before"]["featured_media"]:
            payload["featured_media"] = row["_cover"]
        if row["_content"] != content_raw(row["_post"]):
            payload["content"] = row["_content"]
        if not payload:
            continue
        try:
            updated, _ = wp.request("posts/" + str(row["wp_id"]), payload=payload)
        except TimeoutError:
            after = post_matches(wp, row["slug"])
            if (not after or after["id"] != row["wp_id"] or
                    (payload.get("featured_media") is not None and
                     after.get("featured_media") != payload["featured_media"])):
                raise RuntimeError("WordPress timeout, cannot verify post " + row["slug"])
            print("SAVE MAY BE COMPLETE AFTER TIMEOUT:", row["slug"])
        else:
            if updated.get("id") != row["wp_id"] or updated.get("status") != "publish":
                raise RuntimeError("WordPress did not confirm article " + row["slug"])
        count += 1
        print("RESTORED ARTICLE", row["wp_id"], row["slug"])
    print("REPAIR FINISHED:", count, "articles; existing poll data untouched.")
    return count


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--apply", action="store_true")
    p.add_argument("--url", default=os.getenv("WP_URL"))
    p.add_argument("--username", default=os.getenv("WP_USER"))
    p.add_argument("--password", default=os.getenv("WP_APP_PASSWORD"))
    a = p.parse_args()
    if not all((a.url, a.username, a.password)):
        raise RuntimeError("Local WordPress URL, username and app password required")
    wp = WordPress(a.url, a.username, a.password)
    wp.request_timeout = 75
    wp.confirm_identity()
    restore(wp, apply=a.apply)


if __name__ == "__main__":
    main()
