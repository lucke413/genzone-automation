#!/usr/bin/env python3
"""Backfill today's live Gen Zone articles: pertinent cover + 2-3 inside.

Luca 17/12/2026 (e.g. the Jeans article): covers never anonymous.
Per live post of the Rome day, dry-run by default:
  cover  tier1 licensed exact-subject repertory -> tier2 licensed
         category-context repertory (declared illustrative) ->
         tier3 declared original illustration (subject+title).
         A graphic cover is replaced via replace-original-cover when a
         licensed photo is found, else via repair-cover-illustration
         (only if ping declares cover_illustration_revision=1).
  inside top up to 2-3 distinct contextual images (licensed first,
         pertinent illustrations fallback) via repair-inside-photos.
Every post has its own hard deadline; one slow post never blocks the
others. No AI, no invented facts: titles/categories come from WP REST.
Apply requires --apply and GENZONE_BRIDGE_SECRET (never printed).
"""
import argparse
import base64
import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SITE = "https://genzone.altervista.org"
ROME = ZoneInfo("Europe/Rome")
UA = {"User-Agent": "GENZONE backfill covers/inside (dry-run default)"}
CATEGORY_SLUGS = {"people-gossip", "reality-talent", "cinema-tv", "musica",
                  "moda", "beauty", "trend-viral", "game-tech", "manga-libri",
                  "lifestyle", "quiz-curiosita", "amore-vita"}


def fetch_json(url, deadline=None):
    timeout = deadline.cap(15) if deadline else 15
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA),
                                timeout=timeout) as r:
        return json.loads(r.read(2_000_000))


def today_posts(day, deadline=None):
    after = f"{day}T00:00:00"
    before = f"{day}T23:59:59"
    url = (f"{SITE}/wp-json/wp/v2/posts?per_page=100&status=publish"
           f"&after={after}&before={before}"
           "&_fields=id,date,link,slug,title,content,categories,featured_media"
           "&_embed=wp:featuredmedia,wp:term")
    return fetch_json(url, deadline)


def audit(post):
    content = (post.get("content") or {}).get("rendered", "")
    title = re.sub(r"<[^>]+>", "", (post.get("title") or {}).get("rendered", ""))
    media = ((post.get("_embedded") or {}).get("wp:featuredmedia") or [{}])[0]
    alt = media.get("alt_text", "") or ""
    caption = re.sub(r"<[^>]+>", "", (media.get("caption") or {}).get("rendered", ""))
    terms = [t for group in ((post.get("_embedded") or {}).get("wp:term") or [])
             for t in group if isinstance(t, dict)]
    category = next((t["slug"] for t in terms if t.get("slug") in CATEGORY_SLUGS),
                    "trend-viral")
    wrong_context = bool(re.search(
        r"contesto:\s*(?:\d{4}|italia|italy|episodi?|stagione|sky|now)\b",
        alt, re.I))
    graphic_cover = ("illustrazione" in (alt + caption).casefold()
                     or "grafica" in (alt + caption).casefold()
                     or wrong_context
                     or not post.get("featured_media"))
    return {
        "id": post.get("id"), "slug": post.get("slug"), "title": title.strip(),
        "url": post.get("link"), "category_slug": category,
        "featured_media": post.get("featured_media"),
        "cover_alt": alt[:160], "graphic_or_missing_cover": graphic_cover,
        "wrong_context_cover": wrong_context,
        "inside_figures": content.count("gzbr-inside-photo"),
        "headings": re.findall(r"<h[23][^>]*>(.*?)</h[23]>", content)[:3],
    }


def doc_for(info):
    sections = [{"type": "h2", "text": re.sub(r"<[^>]+>", "", h)}
                for h in info["headings"]]
    return {"slug": info["slug"], "title": info["title"],
            "category_slug": info["category_slug"], "sections": sections}


def plan_post(info, deadline, reserved):
    """Resolve cover/inside candidates within the post deadline."""
    from genzone_real_photo import resolve_many
    from genzone_graphic_cover import inside_illustration, subject_of
    from genzone_image_audit import source_key
    doc = doc_for(info)
    plan = {"id": info["id"], "slug": info["slug"], "title": info["title"],
            "cover_action": "keep", "inside_commons": 0,
            "inside_illustrations": 0, "subject": subject_of(doc)}
    cover_photo = None
    if info["graphic_or_missing_cover"] and not deadline.expired(5):
        found = resolve_many(doc, 1, reserved=reserved,
                             deadline=deadline.child(40, "cover"), role="cover")
        if found:
            cover_photo = found[0]
            reserved.add(source_key(cover_photo[0]["source_page"]))
            plan["cover_action"] = "licensed:" + cover_photo[0].get("tier", "")
            plan["cover_source"] = cover_photo[0]["source_page"]
        else:
            plan["cover_action"] = "pertinent_illustration"
    need_inside = max(0, 2 - info["inside_figures"])
    inside = []
    if need_inside and not deadline.expired(5):
        inside = resolve_many(doc, need_inside, reserved=reserved,
                              deadline=deadline.child(30, "inside"), role="inside")
        for photo, _ in inside:
            reserved.add(source_key(photo["source_page"]))
    illustrations = []
    focuses = [re.sub(r"<[^>]+>", "", h) for h in info["headings"]]
    while len(inside) + len(illustrations) < need_inside:
        idx = info["inside_figures"] + len(inside) + len(illustrations) + 1
        illustrations.append(inside_illustration(
            doc, idx, focuses[idx - 1] if idx - 1 < len(focuses) else ""))
    plan["inside_commons"] = len(inside)
    plan["inside_illustrations"] = len(illustrations)
    return plan, cover_photo, inside, illustrations


def apply_post(info, plan, cover_photo, inside, illustrations, key, ping, deadline):
    from genzone_bridge import request
    from genzone_graphic_cover import render
    import hashlib
    out = dict(plan)
    doc = doc_for(info)
    if cover_photo:
        photo, blob = cover_photo
        data = {k: v for k, v in photo.items() if k not in ("image_url", "tier", "caption")}
        data["content_base64"] = base64.b64encode(blob).decode("ascii")
        up = request("upload-commons-photo", data, key, timeout=deadline.cap(25, 5))
        data.pop("content_base64"); data["media_id"] = up["media_id"]
        inv = request("real-cover-inventory", {}, key, timeout=deadline.cap(20, 5))
        row = next((r for r in inv.get("rows", []) if r.get("post_id") == info["id"]), None)
        if not row and info.get("wrong_context_cover"):
            out["cover_result"] = request("replace-wrong-cover", {
                "post_id": info["id"], "old_media_id": info["featured_media"],
                "slug": info["slug"], "mode": "apply", "photo": data,
                "reason": "generic_context_alt"}, key,
                timeout=deadline.cap(25, 5))
        elif not row:
            out["cover_result"] = "uploaded_but_no_graphic_inventory_row"
        else:
            out["cover_result"] = request("replace-original-cover", {
                "post_id": info["id"], "old_media_id": row["old_media_id"],
                "slug": info["slug"], "mode": "apply", "photo": data},
                key, timeout=deadline.cap(25, 5))
    elif plan["cover_action"] == "pertinent_illustration":
        if ping.get("cover_illustration_revision") != 1:
            out["cover_result"] = "deferred_bridge_revision_missing"
        else:
            data = render(doc)
            payload = {"slug": info["slug"][:130] + "-cover-v2",
                       "title": info["title"],
                       "category_slug": info["category_slug"],
                       "media_kind": "original_illustration",
                       "sha256": hashlib.sha256(data).hexdigest(),
                       "content_base64": base64.b64encode(data).decode("ascii")}
            up = request("upload-editorial-graphic", payload, key,
                         timeout=deadline.cap(25, 5))
            out["cover_result"] = request("repair-cover-illustration", {
                "post_id": info["id"], "media_id": up["media_id"],
                "slug": info["slug"], "sha256": payload["sha256"], "mode": "apply"},
                key, timeout=deadline.cap(25, 5))
    if inside or illustrations:
        photos = []
        for photo, blob in inside:
            data = {k: v for k, v in photo.items()
                    if k not in ("image_url", "tier", "caption")}
            data["content_base64"] = base64.b64encode(blob).decode("ascii")
            up = request("upload-commons-photo", data, key,
                         timeout=deadline.cap(25, 5))
            data.pop("content_base64"); data["media_id"] = up["media_id"]
            photos.append(data)
        ills = []
        if illustrations and ping.get("inside_illustrations_revision") == 1:
            for ill in illustrations:
                payload = {k: ill[k] for k in
                           ("slug", "title", "category_slug", "media_kind",
                            "sha256", "content_base64")}
                up = request("upload-editorial-graphic", payload, key,
                             timeout=deadline.cap(25, 5))
                ills.append({"media_id": up["media_id"], "slug": ill["slug"],
                             "sha256": ill["sha256"], "alt": ill["alt"],
                             "caption": ill["caption"], "credit": ill["credit"]})
        elif illustrations:
            out["inside_illustrations_deferred"] = len(illustrations)
        if photos or ills:
            out["inside_result"] = request("repair-inside-photos", {
                "post_id": info["id"], "inside_photos": photos,
                "inside_illustrations": ills}, key, timeout=deadline.cap(25, 5))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.now(ROME).date().isoformat())
    ap.add_argument("--match", default="", help="only slugs/titles containing this")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--per-post-seconds", type=int, default=90)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    from genzone_media_budget import Deadline
    posts = today_posts(args.date)
    infos = [audit(p) for p in posts]
    if args.match:
        needle = args.match.casefold()
        infos = [i for i in infos if needle in (i["slug"] + i["title"]).casefold()]
    key = os.environ.get("GENZONE_BRIDGE_SECRET", "").strip()
    ping = {}
    if args.apply:
        if not key:
            raise SystemExit("GENZONE_BRIDGE_SECRET missing; nothing applied")
        from genzone_bridge import request
        ping = request("ping", {}, key, timeout=20)
    reserved, reports = set(), []
    for info in infos:
        deadline = Deadline(max(30, min(180, args.per_post_seconds)),
                            "backfill:" + str(info["slug"]))
        try:
            plan, cover, inside, ills = plan_post(info, deadline, reserved)
            if args.apply and (plan["cover_action"] != "keep" or inside or ills):
                plan = apply_post(info, plan, cover, inside, ills, key, ping, deadline)
            reports.append({**info, **plan})
        except Exception as exc:  # isolation: next post still processed
            reports.append({**info, "error": type(exc).__name__ + ": " + str(exc)[:200]})
            print("BACKFILL POST FAILED, continuing:", info["slug"], type(exc).__name__, flush=True)
    summary = {"mode": "apply" if args.apply else "dry-run", "date": args.date,
               "posts": len(reports), "reports": reports}
    text = json.dumps(summary, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
