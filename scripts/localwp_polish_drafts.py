#!/usr/bin/env python3
"""Safely refresh styling on existing GENZONE LocalWP draft posts only.

Never creates posts, never publishes, never downloads unlicensed photographs.
Explicit opt-in and a local JSON backup are required for any change.
"""
import argparse
import html
import json
import os
from datetime import datetime
from pathlib import Path

from localwp_publish import (
    ROOT, WordPress, build_content, eligible, load, slugify,
)

BACKUP_DIR = ROOT / "build" / "localwp_draft_backups"


def post_title(post):
    title = post.get("title", {})
    if not isinstance(title, dict):
        raise RuntimeError("Unexpected WordPress title")
    value = title.get("raw", title.get("rendered", ""))
    return html.unescape(html.unescape(str(value))).strip()


def cleared_featured_media(wp, article):
    """Only select an already-uploaded, individually cleared local media item."""
    photo = article.get("photo") or {}
    if photo.get("status") != "cleared":
        return None
    media_id = photo.get("wp_media_id")
    required = ("source_page", "licence", "credit", "alt")
    if (type(media_id) is not int or media_id <= 0 or
            any(not str(photo.get(key, "")).strip() for key in required)):
        raise RuntimeError(
            "Photo is marked cleared but lacks wp_media_id or audit metadata: " +
            article["id"])
    media, _ = wp.request(f"media/{media_id}", {"context": "edit"})
    if (not isinstance(media, dict) or media.get("id") != media_id or
            media.get("media_type") != "image"):
        raise RuntimeError("Unverified local WordPress image ID: " + str(media_id))
    return media_id


def inspect_drafts(wp, articles):
    """Read and validate all intended targets before considering any writes."""
    plans = []
    for article in articles:
        slug = slugify(article["id"])
        matches = wp.all_posts({"slug": slug, "status": "draft", "context": "edit"})
        if not matches:
            print("SKIP not imported as a draft:", slug)
            continue
        if len(matches) != 1:
            raise RuntimeError("Ambiguous draft slug; no updates: " + slug)
        post_id = matches[0].get("id")
        if type(post_id) is not int or post_id <= 0:
            raise RuntimeError("Invalid draft ID: " + slug)
        post, _ = wp.request(f"posts/{post_id}", {"context": "edit"})
        if (post.get("status") != "draft" or post.get("slug") != slug or
                post.get("id") != post_id):
            raise RuntimeError("Draft status/identity changed: " + slug)
        if post_title(post) != html.unescape(article["headline"]).strip():
            print("SKIP title changed manually; will not overwrite:", slug)
            continue
        content = post.get("content", {})
        if not isinstance(content, dict) or "raw" not in content:
            raise RuntimeError("WordPress did not return editable draft content: " + slug)
        new_html = build_content(article)
        featured = cleared_featured_media(wp, article)
        data = {"content": new_html, "status": "draft"}
        if featured is not None:
            data["featured_media"] = featured
        if content["raw"] == new_html and (
            featured is None or post.get("featured_media") == featured
        ):
            print("SKIP already styled:", slug)
            continue
        plans.append((article, post, data))
        print("READY to refresh draft:", post_id, article["headline"])
        if featured is None and not post.get("featured_media"):
            print("  Foto assente: nessuna immagine con diritti verificati associata.")
    return plans


def write_backup(plans, directory=BACKUP_DIR):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    destination = directory / f"genzone-drafts-before-styling-{timestamp}.json"
    snapshot = {
        "reason": "Backup prima di aggiornare lo stile delle sole bozze GENZONE",
        "posts": [post for _, post, _ in plans],
    }
    destination.write_text(
        json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8")
    print("BACKUP", destination)
    return destination


def refresh(wp, articles, *, apply=False, backup_dir=BACKUP_DIR, ask=input):
    plans = inspect_drafts(wp, articles)
    if not plans:
        print("Nessuna bozza da aggiornare.")
        return 0
    if not apply:
        print("DRY RUN: no changes. Re-run with --apply to ask for confirmation.")
        return 0
    answer = ask(
        f"Aggiornare {len(plans)} bozze esistenti (testi e stile, NON pubblicare)? [s/N]: "
    ).strip().lower()
    if answer not in ("s", "si", "sì"):
        print("Annullato: nessuna bozza modificata.")
        return 0
    write_backup(plans, backup_dir)
    updated = 0
    for article, post, payload in plans:
        post_id = post["id"]
        # Recheck status immediately before each write; never update published posts.
        current, _ = wp.request(f"posts/{post_id}", {"context": "edit"})
        if (current.get("status") != "draft" or
                current.get("slug") != slugify(article["id"]) or
                post_title(current) != html.unescape(article["headline"]).strip() or
                current.get("modified_gmt") != post.get("modified_gmt")):
            print("SKIP modified since inspection:", post_id)
            continue
        result, _ = wp.request(f"posts/{post_id}", payload=payload)
        if result.get("id") != post_id or result.get("status") != "draft":
            raise RuntimeError("WordPress did not confirm updated draft: " + str(post_id))
        print("UPDATED", post_id, "draft")
        updated += 1
    print("Bozze aggiornate:", updated, "Nessun articolo pubblicato.")
    return updated


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=os.getenv("WP_URL"))
    parser.add_argument("--username", default=os.getenv("WP_USER"))
    parser.add_argument("--password", default=os.getenv("WP_APP_PASSWORD"))
    parser.add_argument("--drafts", default=str(ROOT / "content/drafts"))
    parser.add_argument("--apply", action="store_true",
                        help="Ask confirmation before modifying existing drafts")
    args = parser.parse_args()
    if not args.url or not args.username or not args.password:
        raise RuntimeError("WP_URL, WP_USER, WP_APP_PASSWORD are required")
    rules = load(ROOT / "config/content_policy.json")
    articles = list(eligible(args.drafts, rules, "draft"))
    wp = WordPress(args.url, args.username, args.password)
    wp.confirm_identity()
    refresh(wp, articles, apply=args.apply)


if __name__ == "__main__":
    main()
