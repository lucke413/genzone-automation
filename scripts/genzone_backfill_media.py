#!/usr/bin/env python3
"""Fix10 retroactive media backfill for already-published Gen Zone posts.

Default is DRY-RUN: reads public WP REST posts and reports, per article,
what is present/missing (inside photos, social embeds, Amazon box) and
what could be repaired from verifiable data only. Nothing is invented:
- Amazon box: automatic via the updated mu-plugin the_content filter
  (product meta for new posts, contextual rules for old ones) — this
  script only reports presence on the rendered page when --pages is set.
- Video: apply only embeds supplied in a reviewed manifest JSON
  ({"post_id": [embed, ...]}) through the signed repair-social endpoint;
  embeds must pass the same promotion gate as new articles.
- Inside photos: apply only media already approved Commons uploads
  supplied in the manifest ({"post_id": {"inside_photos": [...]}})
  through the signed repair-inside-photos endpoint (idempotent, backup
  meta written server-side).

Apply requires GENZONE_BRIDGE_SECRET in the environment (never printed)
and an explicit --apply flag. Run dry-run first and review the report.
"""
import argparse
import json
import os
import re
import sys
import urllib.request

SITE = "https://genzone.altervista.org"
UA = {"User-Agent": "GENZONE backfill audit (dry-run default)"}


def fetch_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read(2_000_000))


def fetch_text(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(1_500_000).decode("utf-8", "replace")


def audit_post(post, page_html=None):
    content = (post.get("content") or {}).get("rendered", "")
    title = re.sub(r"<[^>]+>", "", (post.get("title") or {}).get("rendered", ""))
    report = {
        "id": post.get("id"),
        "date": (post.get("date") or "")[:10],
        "url": post.get("link"),
        "title": title,
        "inside_photos_in_content": content.count("gzbr-inside-photo"),
        "licensed_figures": content.count("genzone-licensed-photo"),
        "social_shortcode": content.count("[genzone_social"),
        "social_links_in_content": len(re.findall(
            r"https://(?:www\.)?(?:instagram\.com/(?:p|reel|tv)/|"
            r"tiktok\.com/@[^/]+/video/|youtube\.com/watch\?v=)", content)),
        "amazon_links_in_content": len(re.findall(
            r"https://(?:www\.)?amazon\.it/", content)),
        "actions": [],
    }
    if page_html is not None:
        # Box/embed render via the_content on the single page only.
        report["amazon_box_rendered"] = 'class="gz183-auto-affiliate' in page_html
        report["social_player_rendered"] = 'class="gzbr-social-player"' in page_html
        report["inside_photos_rendered"] = page_html.count("gzbr-inside-photo")
    if report["inside_photos_in_content"] == 0:
        report["actions"].append(
            "inside_photos: none in content; repair only with verified "
            "Commons media supplied in manifest")
    if report["social_shortcode"] == 0 and report["social_links_in_content"]:
        report["actions"].append(
            "video: social link present in content; verify account/story "
            "before repair-social")
    elif report["social_shortcode"] == 0:
        report["actions"].append(
            "video: no verified embed source in content; do not invent")
    if not report.get("amazon_box_rendered"):
        report["actions"].append(
            "amazon: box depends on updated mu-plugin filter + product "
            "meta/contextual rules; check rendered page after PHP update")
    return report


def bridge_apply(endpoint, payload, key):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from genzone_bridge import request
    return request(endpoint, payload, key)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--pages", action="store_true",
                    help="also fetch rendered pages (Amazon box/embed presence)")
    ap.add_argument("--manifest", default="",
                    help="reviewed JSON: {post_id: {social_embeds:[], inside_photos:[]}}")
    ap.add_argument("--apply", action="store_true",
                    help="actually call signed repair endpoints (default dry-run)")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    posts = fetch_json(
        f"{SITE}/wp-json/wp/v2/posts?per_page={min(max(args.limit,1),100)}"
        "&_fields=id,date,link,title,content")
    manifest = {}
    if args.manifest:
        with open(args.manifest, encoding="utf-8") as fh:
            manifest = json.load(fh)

    from genzone_media_enrichment import promote_social_candidates
    reports = []
    for post in posts:
        page = None
        if args.pages and post.get("link"):
            try:
                page = fetch_text(post["link"])
            except Exception as exc:  # report, never guess
                page = ""
                print("PAGE FETCH FAILED", post.get("id"), type(exc).__name__)
        report = audit_post(post, page)
        entry = manifest.get(str(post.get("id"))) or {}
        embeds = promote_social_candidates(
            entry.get("social_embeds"),
            [e.get("evidence_url") for e in entry.get("social_embeds") or []
             if isinstance(e, dict)],
            report["title"])
        inside = entry.get("inside_photos") or []
        report["manifest_embeds_verified"] = len(embeds)
        report["manifest_inside_photos"] = len(inside)
        if args.apply:
            key = os.environ.get("GENZONE_BRIDGE_SECRET", "").strip()
            if not key:
                raise SystemExit("GENZONE_BRIDGE_SECRET missing; nothing applied")
            if embeds:
                report["repair_social"] = bridge_apply(
                    "repair-social",
                    {"post_id": post["id"], "social_embeds": embeds}, key)
            if inside:
                report["repair_inside_photos"] = bridge_apply(
                    "repair-inside-photos",
                    {"post_id": post["id"], "inside_photos": inside}, key)
        reports.append(report)

    summary = {
        "mode": "apply" if args.apply else "dry-run",
        "posts": len(reports),
        "with_inside_photos": sum(1 for r in reports
                                  if r["inside_photos_in_content"]),
        "with_social_shortcode": sum(1 for r in reports
                                     if r["social_shortcode"]),
        "reports": reports,
    }
    text = json.dumps(summary, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
