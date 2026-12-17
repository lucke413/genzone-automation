#!/usr/bin/env python3
"""Gen Zone media audit + monitor (17/12/2026, free, read-only).

Audits the REAL rendered pages of a day's published posts (WP REST list
+ page HTML), because video player and Amazon box render via
the_content on the single page only: REST content alone proved
misleading on 16/12 (sidebar lookbook counted as article box).

Per article it classifies, never invents:
- cover: og:image present / featured media present
- video: gzbr-social-player count + providers; leftover shortcode
- Amazon: ONLY the real article <aside class="gz183-auto-affiliate">
  element counts as the article box. The class name also occurs in
  the inline <style> on every page and the sidebar lookbook is a
  separate <section>: neither the CSS nor the sidebar (its links,
  disclosure or rel) can satisfy the article-box verdict. A box is
  "specific" only with the engine specific marker/data attribute AND
  a specific search query (>=2 tokens; a bare one-word query such as
  k=Amateur is a mangled-query error, never a specific box).
  Disclosure/rel/tag are checked scoped to the article box links;
  sidebar figures are reported separately. Affiliate tag: present?
  how many DISTINCT values? The tag value is never printed, logged
  or stored (only the k= query terms are reported).
- sensitive topic (same family of terms as the PHP engine): missing
  box is expected, not an alert.

Optional dossier cross-check (--dossiers DIR of *.json): candidates /
embeds / product declared in the dossier vs what rendered.

Monitor mode (--state FILE --log FILE): appends one JSON line per run
to the log and reports only NEW problems vs the previous state
(dedupe), so a Muse cron can alert Luca once per problem, not hourly.

Exit codes: 0 ok - 2 warnings (missing video/box on non-sensitive
article) - 3 errors (Amazon links without disclosure or without
rel sponsored, multiple distinct affiliate tags, leftover shortcode,
page fetch failure). Publication is never blocked by this script;
it only observes and alerts (legge Luca: controlli ridotti).

Network: sequential, 0.5s between pages, one retry on transient
failure, HTTP 429 is a hard stop. No login, no secret, no cost.
"""
import argparse
import html as html_mod
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

ROME = ZoneInfo("Europe/Rome")
SITE = "https://genzone.altervista.org"
UA = {"User-Agent": "GENZONE media audit (read-only monitor)"}
DISCLOSURE = "In qualità di Affiliato Amazon, GenZone riceve un guadagno dagli acquisti idonei."
SPECIFIC_MARKER = "Il prodotto specifico citato"
_SENSITIVE = re.compile(
    r"\b(?:lutt[oi]|morte|morto|morta|decedut\w*|malatti\w*|bullism\w*|"
    r"cyberbullism\w*|suicid\w*|violent\w*|violenz\w*|abuso|truff\w*|"
    r"arrest\w*|incident\w*|diagnos\w*|dipendenz\w*|disturb\w*|dimagr\w*|"
    r"dieta|minoren\w*|infortun\w*|ricover\w*|discriminazion\w*|accus\w*)\b", re.I)


def _plain(text):
    text = unicodedata.normalize("NFKD", html_mod.unescape(text or ""))
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


def fetch(url, timeout=20):
    """GET text; one transient retry; 429 raises immediately."""
    last = None
    for _ in range(2):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(2_000_000).decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            if exc.code == 429 or exc.code < 500:
                raise
            last = exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
        time.sleep(1)
    raise last


_GENERIC_QUERY_TOKENS = {"amateur", "live", "tour", "album", "libro",
                         "romanzo", "manga", "fumetto", "gioco",
                         "videogioco", "film", "bestseller", "nuovo",
                         "nuova", "edizione", "speciale", "forever",
                         "official", "ufficiale", "collection"}


def _element(html_text, tag, class_name):
    """Inner+outer HTML of the first real <tag class=...class_name...>
    element, or ''. Style/script contents are stripped first, so a
    CSS selector mentioning the class never counts as a rendered box."""
    cleaned = re.sub(r"<(style|script)\b[^>]*>.*?</\1\s*>", " ",
                     html_text or "", flags=re.I | re.S)
    m = re.search(r"<" + tag + r"\b[^>]*class=\"[^\"]*\b" +
                  re.escape(class_name) + r"\b[^\"]*\"[^>]*>.*?</" +
                  tag + r"\s*>", cleaned, re.I | re.S)
    return m[0] if m else ""


def _amazon_links(fragment):
    """[(query_terms, has_sponsored_rel, tag_present, distinct_tag)].
    Tag values stay in memory only for the distinct count."""
    out = []
    for anchor in re.findall(r"<a\b[^>]*>", fragment or "", re.I):
        href = re.search(r'href="([^"]*)"', anchor, re.I)
        if not href or "amazon.it" not in href[1]:
            continue
        q = parse_qs(urlsplit(html_mod.unescape(href[1])).query)
        out.append({
            "query": (q.get("k") or [""])[0],
            "rel_sponsored": bool(re.search(
                r'rel="[^"]*\bsponsored\b', anchor, re.I)),
            "tag": (q.get("tag") or [""])[0],
        })
    return out


def _query_is_specific(query):
    tokens = [t for t in re.split(r"[^0-9a-zà-ÿ]+", _plain(query)) if t]
    if len(tokens) < 2:
        return False
    # "Amateur album" (generic title + category, no creator) is still
    # a mangled query; a specific one carries a distinctive token.
    distinctive = [t for t in tokens if t not in _GENERIC_QUERY_TOKENS]
    return len(distinctive) >= 2 or (len(tokens) >= 3 and bool(distinctive))


def audit_page(page_html, title=""):
    """Classify one rendered article page. Pure: unit-tested offline."""
    h = page_html or ""
    players = re.findall(r'class="gzbr-social-player"[^>]*data-gz-provider="(\w+)"', h)
    if not players:
        players = ["?"] * h.count('class="gzbr-social-player"')
    # Article box: the real <aside> element only. Sidebar: separate
    # <section>, reported apart, never counted as the article box.
    box = _element(h, "aside", "gz183-auto-affiliate")
    sidebar = _element(h, "section", "gz183-lookbook-shopping")
    box_links = _amazon_links(box)
    sidebar_links = _amazon_links(sidebar)
    box_queries = [link["query"] for link in box_links if link["query"]]
    declared_specific = ('data-gz183-box="specific"' in box
                         or SPECIFIC_MARKER in box)
    mangled = declared_specific and bool(box_links) and not any(
        _query_is_specific(q) for q in box_queries)
    specific = bool(box) and declared_specific and not mangled \
        and bool(box_links)
    tags = {link["tag"] for link in box_links if link["tag"]}
    all_tags = tags | {link["tag"] for link in sidebar_links if link["tag"]}
    og = re.search(r'property="og:image"\s+content="([^"]+)"', h)
    sensitive = bool(_SENSITIVE.search(_plain(title)))
    report = {
        "cover_og_image": bool(og),
        "video_players": len(players),
        "video_providers": sorted(players),
        "shortcode_leftover": "[genzone_social" in h,
        "amazon_box_article": bool(box),
        "amazon_box_specific": specific,
        "amazon_box_contextual": bool(box) and not specific,
        "amazon_box_queries": box_queries,
        "amazon_query_mangled": mangled,
        "amazon_sidebar_lookbook_only": not box and bool(sidebar),
        "amazon_sidebar_links": len(sidebar_links),
        "amazon_disclosure_in_box": DISCLOSURE in box,
        "amazon_links_total": len(box_links),
        "amazon_links_without_sponsored_rel": sum(
            1 for link in box_links if not link["rel_sponsored"]),
        "amazon_tag_present": bool(tags),
        "amazon_distinct_tags": len(tags),
        "amazon_distinct_tags_page": len(all_tags),
        "sensitive_topic": sensitive,
        "problems": [],
    }
    p = report["problems"]
    if report["shortcode_leftover"]:
        p.append(("error", "shortcode_social_non_renderizzato"))
    if mangled:
        p.append(("error", "box_specifico_query_storpiata"))
    if box_links and not report["amazon_disclosure_in_box"]:
        # Sidebar disclosure does NOT cover the article box.
        p.append(("error", "link_amazon_senza_disclosure"))
    if report["amazon_links_without_sponsored_rel"]:
        p.append(("error", "link_amazon_senza_rel_sponsored"))
    if len(all_tags) > 1:
        p.append(("error", "tag_affiliato_multipli_distinti"))
    if box_links and not tags:
        p.append(("error", "link_amazon_senza_tag"))
    if not players:
        p.append(("warn", "video_assente"))
    if not box and not sensitive:
        p.append(("warn", "box_amazon_articolo_assente"
                  + ("_solo_sidebar" if report["amazon_sidebar_lookbook_only"] else "")))
    if box and not specific and not sensitive:
        # Contextual/generic box (or mangled specific) never satisfies
        # the specific-product requirement.
        p.append(("warn", "box_amazon_non_specifico"))
    if not og:
        p.append(("warn", "copertina_og_image_assente"))
    return report


def dossier_index(dossiers_dir):
    """slug -> declared candidates/embeds/product from dossier JSONs."""
    out = {}
    if not dossiers_dir:
        return out
    for path in sorted(Path(dossiers_dir).rglob("*.json")):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        docs = doc if isinstance(doc, list) else [doc]
        for d in docs:
            if isinstance(d, dict) and d.get("slug"):
                out[d["slug"]] = {
                    "candidates": len(d.get("social_candidates") or []),
                    "embeds": len(d.get("social_embeds") or []),
                    "product": (d.get("product") or {}).get("name", "")
                    if isinstance(d.get("product"), dict) else "",
                }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.now(ROME).date().isoformat(),
                    help="Rome date YYYY-MM-DD (default today)")
    ap.add_argument("--expected", type=int, default=15)
    ap.add_argument("--min-published", type=int, default=0,
                    help="alert error if fewer published (checkpoint threshold)")
    ap.add_argument("--dossiers", default="")
    ap.add_argument("--out", default="", help="write JSON report here")
    ap.add_argument("--md-out", default="", help="write Markdown summary here")
    ap.add_argument("--state", default="", help="monitor state JSON (dedupe)")
    ap.add_argument("--log", default="", help="append one JSON line per run")
    ap.add_argument("--max-posts", type=int, default=30)
    args = ap.parse_args()

    after = f"{args.date}T00:00:00"
    before = f"{args.date}T23:59:59"
    url = (f"{SITE}/wp-json/wp/v2/posts?per_page={min(args.max_posts, 100)}"
           f"&after={after}&before={before}"
           "&_fields=id,date,link,slug,title,featured_media")
    try:
        posts = json.loads(fetch(url))
    except Exception as exc:
        print(f"AUDIT_ERROR rest_list {type(exc).__name__}")
        return 3
    dossiers = dossier_index(args.dossiers)
    reports = []
    for post in posts:
        title = re.sub(r"<[^>]+>", "", (post.get("title") or {}).get("rendered", ""))
        title = html_mod.unescape(title)
        try:
            page = fetch(post["link"])
            rep = audit_page(page, title)
        except Exception as exc:
            rep = {"problems": [("error", f"pagina_non_leggibile_{type(exc).__name__}")],
                   "video_players": 0, "amazon_box_article": False}
            if isinstance(exc, urllib.error.HTTPError) and exc.code == 429:
                reports.append({"id": post.get("id"), "slug": post.get("slug"),
                                "title": title, "url": post.get("link"), **rep})
                print("AUDIT_STOP http_429")
                break
        rep.update({"id": post.get("id"), "slug": post.get("slug"),
                    "title": title, "url": post.get("link"),
                    "featured_media": bool(post.get("featured_media"))})
        dos = dossiers.get(post.get("slug"))
        if dos:
            rep["dossier"] = dos
            if dos["embeds"] and not rep.get("video_players"):
                rep["problems"].append(("error", "dossier_embed_non_renderizzato"))
            if dos["product"] and not rep.get("amazon_box_specific"):
                rep["problems"].append(("warn", "dossier_prodotto_box_non_specifico"))
        reports.append(rep)
        time.sleep(0.5)

    summary = {
        "date": args.date, "expected": args.expected,
        "min_published": args.min_published,
        "published": len(reports),
        "with_video": sum(1 for r in reports if r.get("video_players")),
        "with_amazon_box": sum(1 for r in reports if r.get("amazon_box_article")),
        "with_specific_box": sum(1 for r in reports if r.get("amazon_box_specific")),
        "with_contextual_box": sum(1 for r in reports if r.get("amazon_box_contextual")),
        "with_sidebar_only": sum(1 for r in reports if r.get("amazon_sidebar_lookbook_only")),
        "with_cover": sum(1 for r in reports if r.get("cover_og_image")),
        "errors": sum(1 for r in reports for s, _ in r["problems"] if s == "error"),
        "warnings": sum(1 for r in reports for s, _ in r["problems"] if s == "warn"),
        "checked_at_rome": datetime.now(ROME).isoformat(timespec="seconds"),
        "reports": reports,
    }
    if len(reports) < args.min_published:
        summary["errors"] += 1
        summary["edition_problem"] = (
            f"pubblicati_{len(reports)}_sotto_soglia_{args.min_published}")
    # Monitor dedupe: only problems not seen in the previous state alert.
    current = {f"edition:{summary['edition_problem']}"} \
        if summary.get("edition_problem") else set()
    current |= {f"{r['slug']}:{code}" for r in reports
               for sev, code in r["problems"] if sev in ("error", "warn")}
    new_problems = sorted(current)
    if args.state:
        state_path = Path(args.state)
        previous = set()
        if state_path.exists():
            try:
                previous = set(json.loads(state_path.read_text()).get("problems", []))
            except Exception:
                previous = set()
        new_problems = sorted(current - previous)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(
            {"date": args.date, "problems": sorted(current),
             "checked_at_rome": summary["checked_at_rome"]},
            ensure_ascii=False, indent=2))
    summary["new_problems"] = new_problems
    if args.log:
        log_path = Path(args.log)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({k: summary[k] for k in
                                 ("date", "published", "expected", "with_video",
                                  "with_amazon_box", "with_specific_box",
                                  "with_contextual_box", "with_sidebar_only",
                                  "errors", "warnings", "new_problems",
                                  "checked_at_rome")}, ensure_ascii=False) + "\n")
    text = json.dumps(summary, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
    if args.md_out:
        lines = [f"# Audit media Gen Zone {args.date} "
                 f"({summary['checked_at_rome']} Roma)", "",
                 f"Pubblicati {summary['published']}/{args.expected} · "
                 f"video {summary['with_video']} · box Amazon specifico "
                 f"{summary['with_specific_box']}/{summary['published']} "
                 f"(contestuale {summary['with_contextual_box']}, "
                 f"solo sidebar {summary['with_sidebar_only']}) · copertina "
                 f"{summary['with_cover']} · errori {summary['errors']} · "
                 f"avvisi {summary['warnings']}", ""]
        for r in reports:
            probs = ", ".join(f"{s}:{c}" for s, c in r["problems"]) or "ok"
            lines.append(f"- [{r['id']}] {r['title']} — video "
                         f"{r.get('video_players', 0)} "
                         f"{','.join(r.get('video_providers', []))} · box "
                         f"{'specifico' if r.get('amazon_box_specific') else 'contestuale' if r.get('amazon_box_article') else 'assente'}"
                         f" · {probs} · {r['url']}")
        if new_problems:
            lines += ["", "Nuovi problemi da segnalare:"] + \
                     [f"- {x}" for x in new_problems]
        Path(args.md_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md_out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(text)
    if summary["errors"]:
        return 3
    return 2 if summary["warnings"] else 0


if __name__ == "__main__":
    sys.exit(main())
