#!/usr/bin/env python3
"""GENZONE definitive pre-scheduling dedupe (17/12/2026).

Before an ordinary dossier is scheduled/published it is checked against
everything already published or scheduled today and in the previous
7 days (plus every future-scheduled post): exact slug, slug base
(WordPress ``-2``/graphic ``-v2`` variants), exact normalized title,
exact focus-keyword topic, and near-identical title topic.

A match skips ONLY that candidate (``DEDUPE_SKIP``); the edition
continues with the next approved dossier, per the editorial law
(controls must never block the 15/day production). Numbers are part of
the topic: titles whose number tokens differ (dates, scores, counts)
are different stories and never match on similarity alone.

Removal planning (``plan_removals``) is deliberately stricter than the
pre-scheduling check: only exact normalized-title groups, a published
post always wins over a scheduled copy, otherwise the earliest
scheduled slot wins. Only ``future`` posts are ever removable; a
published post is never removed, trashed or modified.
"""
import html
import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ROME = ZoneInfo("Europe/Rome")
SITE = "https://genzone.altervista.org"
WINDOW_DAYS = 7
# Mirror of gzbr_focus_stop() in the bridge (keep the two lists equal).
STOPWORDS = frozenset(
    "a ad al alla alle allo agli ai an anche ancora altro altra altri altre "
    "che chi ci cio come con cosa da dal dalla dalle dei del della delle "
    "degli di d dopo dove e ed ecco gli i il in io l la le lo loro ma mi "
    "ne nel nella nelle non o od per perche piu quale quali quanto qui se "
    "si sia sono su sul sulla sulle tra un una uno vi voi oggi ieri "
    "domani nuovo nuova nuovi nuove tutto tutti tutte notizia notizie "
    "scopri guida news cambia cambiato sapere vediamo".split())


def normalize_text(value):
    """Accent/case/punctuation-insensitive normalized text."""
    if not isinstance(value, str):
        return ""
    text = html.unescape(re.sub(r"<[^>]*>", " ", value))
    # Apostrophes separate words (l'élite -> l elite), mirroring the PHP
    # [^a-z0-9] replacement; NFKD/ascii alone would join them (lelite).
    text = re.sub(r"['’‘`´]", " ", text)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", text.casefold()).strip()


def normalize_title(value):
    return normalize_text(value)


def topic_tokens(value):
    return frozenset(t for t in normalize_text(value).split()
                     if t not in STOPWORDS and (len(t) >= 3 or t.isdigit()))


def normalize_slug(value):
    return re.sub(r"[^a-z0-9]+", "-", str(value or "").casefold()).strip("-")


def slug_base(value):
    """Slug without a trailing WordPress/graphic duplicate suffix."""
    slug = normalize_slug(value)
    return re.sub(r"-(?:v)?\d{1,3}$", "", slug)


def _numbers(tokens):
    return frozenset(t for t in tokens if any(c.isdigit() for c in t))


def _similar(a_tokens, b_tokens):
    if min(len(a_tokens), len(b_tokens)) < 4:
        return False
    if _numbers(a_tokens) != _numbers(b_tokens):
        return False
    inter = len(a_tokens & b_tokens)
    if not inter:
        return False
    jaccard = inter / len(a_tokens | b_tokens)
    containment = inter / min(len(a_tokens), len(b_tokens))
    return jaccard >= 0.80 or containment >= 0.90


def check_candidate(candidate, rows):
    """Return {'reason':..., 'keeper':row} if candidate duplicates a row.

    candidate/rows: dicts with slug/title and optional focus_keyword/id/
    status. A row with the candidate's own slug AND id is itself.
    """
    if not isinstance(candidate, dict):
        return None
    c_slug = normalize_slug(candidate.get("slug"))
    c_base = slug_base(candidate.get("slug"))
    c_title = normalize_title(candidate.get("title"))
    c_tokens = topic_tokens(candidate.get("title"))
    c_focus = normalize_text(candidate.get("focus_keyword"))
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        if candidate.get("id") and row.get("id") == candidate.get("id"):
            continue
        r_slug = normalize_slug(row.get("slug"))
        if c_slug and r_slug == c_slug:
            return {"reason": "slug", "keeper": row}
        r_title = normalize_title(row.get("title"))
        if c_title and r_title and r_title == c_title:
            return {"reason": "title", "keeper": row}
        r_tokens = topic_tokens(row.get("title"))
        if (c_base and slug_base(row.get("slug")) == c_base
                and _similar(c_tokens, r_tokens)):
            return {"reason": "slug_base_topic", "keeper": row}
        r_focus = normalize_text(row.get("focus_keyword"))
        if c_focus and r_focus and r_focus == c_focus and _similar(c_tokens, r_tokens):
            return {"reason": "topic_focus", "keeper": row}
        if r_title and _similar(c_tokens, r_tokens):
            return {"reason": "topic_title", "keeper": row}
    return None


def _keeper_key(row):
    # Published beats scheduled; then earliest Rome slot; then lowest id.
    return (0 if row.get("status") == "publish" else 1,
            str(row.get("rome") or "9999"), int(row.get("id") or 0))


def plan_removals(rows):
    """Exact-title duplicate groups -> removable scheduled copies only.

    Returns [{'remove':row,'keeper':row,'reason':...}]. Published posts
    are keepers or untouched, never in 'remove'. Drafts/trash ignored.
    """
    groups = {}
    for row in rows or []:
        if not isinstance(row, dict) or row.get("status") not in ("publish", "future"):
            continue
        key = normalize_title(row.get("title"))
        if key:
            groups.setdefault(key, []).append(row)
    plan = []
    for key in sorted(groups):
        group = sorted(groups[key], key=_keeper_key)
        if len(group) < 2:
            continue
        keeper = group[0]
        for row in group[1:]:
            if row.get("status") != "future":
                continue  # a second published copy is reported, never removed
            reason = ("duplicate_of_published" if keeper.get("status") == "publish"
                      else "duplicate_scheduled_keep_earliest")
            plan.append({"remove": row, "keeper": keeper, "reason": reason})
    return sorted(plan, key=lambda p: (str(p["remove"].get("rome") or ""),
                                       int(p["remove"].get("id") or 0)))


def fetch_public_recent(days=WINDOW_DAYS, now=None, opener=urlopen):
    """Published posts of the last `days` days via public WP REST (read-only).

    Fallback used until the installed bridge advertises dedupe_revision=1:
    it still catches a scheduled copy of an already-published title.
    """
    now = (now or datetime.now(ROME)).astimezone(ROME)
    after = (now - timedelta(days=days)).astimezone(timezone.utc)
    rows = []
    for page in (1, 2, 3):
        params = {"per_page": 100, "page": page, "orderby": "date", "order": "desc",
                  "after": after.strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "_fields": "id,slug,title,date_gmt,status"}
        req = Request(SITE + "/wp-json/wp/v2/posts?" + urlencode(params),
                      headers={"User-Agent": "GENZONE-Dedupe/1.0",
                               "Accept": "application/json"})
        with opener(req, timeout=20) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise RuntimeError("WordPress response unexpectedly large")
        posts = json.loads(raw)
        if not isinstance(posts, list):
            raise RuntimeError("WordPress did not return public posts list")
        for post in posts:
            title = post.get("title") or {}
            rows.append({"id": post.get("id"), "slug": post.get("slug"),
                         "title": title.get("rendered") if isinstance(title, dict) else title,
                         "status": post.get("status") or "publish",
                         "rome": None, "date_gmt": post.get("date_gmt")})
        if len(posts) < 100:
            break
    return rows


def load_dedupe_rows(secret, ping, inventory, request_fn, public_fetcher=None):
    """Rows to dedupe against + source label. Never raises: on any failure
    it degrades to whatever is known (inventory slugs/titles, public
    recent) and the caller logs DEDUPE_DEGRADED instead of aborting the
    edition. With dedupe_revision=1 the bridge is authoritative: today
    published+scheduled, previous 7 days published, all future posts,
    with titles and focus keywords."""
    if isinstance(ping, dict) and ping.get("dedupe_revision") == 1 and secret:
        try:
            data = request_fn("dedupe-inventory", {}, secret, timeout=25)
            if isinstance(data, dict) and data.get("ok") is True \
                    and isinstance(data.get("rows"), list):
                return data["rows"], "bridge"
        except Exception as exc:  # degrade, never abort the edition
            print("DEDUPE_DEGRADED bridge inventory failed:",
                  str(exc)[:160], flush=True)
    rows, seen = [], set()
    inv = inventory if isinstance(inventory, dict) else {}
    for row in list(inv.get("rows") or []) + list(inv.get("pending") or []):
        if isinstance(row, dict) and row.get("slug") not in seen:
            seen.add(row.get("slug"))
            rows.append(row)
    try:
        for row in (public_fetcher or fetch_public_recent)():
            if row.get("slug") not in seen:
                seen.add(row.get("slug"))
                rows.append(row)
    except Exception as exc:
        print("DEDUPE_DEGRADED public recent failed:", str(exc)[:160], flush=True)
    scheduled_titles = any(r.get("status") == "future" and r.get("title") for r in rows)
    return rows, ("inventory+public" if scheduled_titles
                  else "inventory+public (scheduled titles unknown until bridge update)")


def dedupe_skip(candidate, rows):
    """Log + return the match, or None. Single log format everywhere."""
    match = check_candidate(candidate, rows)
    if match:
        keeper = match["keeper"]
        print("DEDUPE_SKIP:", candidate.get("slug"), "reason=" + match["reason"],
              "keeper_id=", keeper.get("id"), "keeper_status=", keeper.get("status"),
              "keeper_slug=", keeper.get("slug"),
              "keeper_rome=", keeper.get("rome"), flush=True)
    return match
