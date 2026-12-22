#!/usr/bin/env python3
"""LocalWP publisher. Safe by default: --mode check never writes to WordPress."""
import argparse
import base64
import html
import json
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, build_opener
from urllib.parse import urlencode, urlsplit
from urllib.request import Request
from zoneinfo import ZoneInfo

from daily_issue import ROOT, approval, check, load
from article_media import (photo_issues, media_issues, media_blocks, place_media_in_body)
from article_recommendations import recommendation_cards
from article_amazon import amazon_blocks

ROME = ZoneInfo("Europe/Rome")
MAX_PAGES = 50

def site_root(raw):
    p = urlsplit(raw)
    if p.username or p.password or p.query or p.fragment or p.path.rstrip("/"):
        raise ValueError("Set WP_URL to the site origin, without paths or credentials")
    if p.scheme not in ("https", "http") or not p.hostname:
        raise ValueError("Invalid WP_URL")
    if p.hostname not in ("localhost", "127.0.0.1", "genzone-test.local"):
        raise ValueError("Only genzone-test.local or localhost development sites are allowed")
    return raw.rstrip("/")

def slugify(text):
    import unicodedata
    s = unicodedata.normalize("NFKD", text)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:150]

# Restrained editorial accents; safe to render inside WordPress HTML.
# Source content is always HTML-escaped before markup is introduced.
INLINE_PATTERN = re.compile(r"\*\*([^*\n]+)\*\*|==([^=\n]+)==|__([^_\n]+)__|\[\[source:([0-9]+)\|([^\]\n]+)\]\]")

def render_inline(source, sources=None):
    fragments = []
    last = 0
    for match in INLINE_PATTERN.finditer(source):
        fragments.append(html.escape(source[last:match.start()]))
        if match.group(1) is not None:
            fragments.append(
                '<strong style="font-weight:800;text-decoration:underline;'
                'text-decoration-color:#cfff42;text-decoration-thickness:0.16em;'
                'text-underline-offset:0.13em">' +
                html.escape(match.group(1)) + '</strong>')
        elif match.group(2) is not None:
            fragments.append(
                '<mark style="background-color:#d7fb63;color:#23142d;'
                'padding:0 0.14em;border-radius:0.14em">' +
                html.escape(match.group(2)) + '</mark>')
        elif match.group(3) is not None:
            fragments.append(
                '<u style="text-decoration-color:#fa4eb7;'
                'text-decoration-thickness:0.15em;text-underline-offset:0.12em">' +
                html.escape(match.group(3)) + '</u>')
        else:
            index = int(match.group(4))
            if sources is None or index >= len(sources):
                raise RuntimeError("Editorial source link references a missing source")
            source_info = sources[index]
            url = source_info.get("url", "")
            parsed = urlsplit(url)
            if (parsed.scheme != "https" or not parsed.hostname or
                    parsed.username or parsed.password):
                raise RuntimeError("Editorial source link uses an invalid URL")
            fragments.append('<a href="' + html.escape(url, quote=True) +
                             '" target="_blank" rel="noopener noreferrer">' +
                             html.escape(match.group(5)) + '</a>')
        last = match.end()
    fragments.append(html.escape(source[last:]))
    return "".join(fragments)

def render(text, sources=None):
    """Render limited Markdown with safe editorial emphasis, not raw HTML."""
    blocks = []
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        s = paragraph.strip()
        if not s:
            continue
        level = len(s) - len(s.lstrip("#"))
        if level in (1, 2, 3) and s[level:level+1] == " ":
            heading = render_inline(s[level+1:], sources)
            if level == 1:
                # WordPress already renders the post title. This is its deck.
                blocks.append(
                    '<p style="font-size:1.19em;font-weight:750;'
                    'line-height:1.52;margin:0.55em 0 1.25em">' +
                    heading + '</p>')
            else:
                accent = ('border-left:4px solid #b8f334;padding-left:0.65em;'
                          'font-weight:800;line-height:1.3')
                blocks.append(f'<h{level} style="{accent}">{heading}</h{level}>')
        else:
            body = render_inline(s, sources).replace("\n", "<br>")
            # Source-written editorial takeaways get a quiet pull-quote,
            # rather than inventing claims or selecting them automatically.
            if re.match(r"\*\*(?:In sintesi|La regola d.oro|Il risultato migliore|Da ricordare)", s, re.I):
                blocks.append(
                    '<blockquote style="border-left:5px solid #d7fb63;'
                    'padding:0.7em 1em;margin:1.5em 0;'
                    'background-color:rgba(203,243,67,0.08)">' +
                    body + '</blockquote>')
            else:
                blocks.append('<p>' + body + '</p>')
    return "\n".join(blocks)

class RefuseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("WordPress redirect refused; use the canonical LocalWP URL")

class WordPress:
    def __init__(self, root, username, password):
        self.root = site_root(root) + "/wp-json/wp/v2"
        self.auth = "Basic " + base64.b64encode((username + ":" + password).encode()).decode()
        self.opener = build_opener(RefuseRedirect())
        # LocalWP may take longer while WordPress builds media-rich posts.
        # Per-run timeout can be raised by the resumable v9 updater.
        self.request_timeout = 20

    def request(self, route, params=None, payload=None):
        url = self.root + "/" + route
        if params:
            url += "?" + urlencode(params)
        headers = {"Authorization": self.auth, "Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode() if payload is not None else None
        try:
            with self.opener.open(Request(url, data=body, headers=headers, method="POST" if body is not None else "GET"), timeout=self.request_timeout) as response:
                return json.load(response), response.headers
        except HTTPError as exc:
            # REST errors contain helpful codes, e.g. rest_invalid_param/status.
            # Read only a bounded response and never print credentials or Authorization.
            try:
                detail = json.loads(exc.read(4096).decode("utf-8", errors="replace"))
                code = str(detail.get("code", "unknown"))[:80]
                message = str(detail.get("message", ""))[:200]
                params = detail.get("data", {}).get("params", {})
                if isinstance(params, dict) and params.get("status"):
                    message += " (status: " + str(params["status"])[:120] + ")"
            except (ValueError, AttributeError, TypeError):
                code, message = "unknown", ""
            raise RuntimeError(f"WordPress HTTP {exc.code} at {route}: {code} {message}".strip()) from exc
        except URLError as exc:
            raise RuntimeError(f"Cannot connect to LocalWP: {exc.reason}") from exc

    def all_posts(self, params):
        found = []
        for page in range(1, MAX_PAGES + 1):
            data, headers = self.request("posts", {**params, "per_page": 100, "page": page})
            if not isinstance(data, list):
                raise RuntimeError("Unexpected WordPress post response")
            found.extend(data)
            pages = int(headers.get("X-WP-TotalPages", "1"))
            if pages > MAX_PAGES:
                raise RuntimeError("Too many pages to audit safely")
            if page >= pages:
                return found
        raise RuntimeError("Incomplete WordPress pagination")

    def confirm_identity(self):
        # Public post lists do not prove that the Application Password is working.
        user, _ = self.request("users/me", {"context": "edit"})
        if not isinstance(user, dict) or not isinstance(user.get("id"), int):
            raise RuntimeError("WordPress Application Password authentication was not confirmed")
        print("WordPress REST authenticated: account ID", user["id"])

    def all_categories(self):
        if hasattr(self, "_cached_categories"):
            return self._cached_categories
        collected = []
        for page in range(1, MAX_PAGES + 1):
            terms, headers = self.request(
                "categories", {"page": page, "per_page": 100, "hide_empty": "false"})
            if not isinstance(terms, list):
                raise RuntimeError("Unexpected WordPress category response")
            collected.extend(terms)
            pages = int(headers.get("X-WP-TotalPages", "1"))
            if pages > MAX_PAGES:
                raise RuntimeError("Too many WordPress category pages")
            if page >= pages:
                self._cached_categories = collected
                return collected
        raise RuntimeError("Incomplete WordPress category list")

    @staticmethod
    def category_name_key(name):
        # REST category names may contain &amp;, smart quotes or extra spaces.
        return " ".join(html.unescape(html.unescape(str(name))).split()).casefold()

    def prepare_categories(self, names, offer_create=False):
        categories = self.all_categories()
        resolved = {}
        missing = []
        for name in sorted(set(names)):
            wanted_slug = slugify(name)
            matches = [c for c in categories if
                       self.category_name_key(c.get("name", "")) == self.category_name_key(name)
                       or c.get("slug", "").casefold() == wanted_slug]
            ids = {c.get("id") for c in matches}
            if len(ids) > 1:
                raise RuntimeError("Ambiguous WordPress category: " + name +
                                   " -> " + str(sorted(ids)))
            if len(ids) == 1:
                resolved[name] = next(iter(ids))
            else:
                missing.append(name)
        if missing:
            catalog = ", ".join(
                html.unescape(str(c.get("name", ""))) + " [" + str(c.get("slug", "")) + "]"
                for c in categories[:35])
            print("Categorie WordPress disponibili:", catalog or "(nessuna)")
            print("Categorie GENZONE mancanti:", ", ".join(missing))
            if not offer_create:
                raise RuntimeError(
                    "Categorie non trovate; nessun articolo creato. "
                    "Verificare la tassonomia prima di creare o mappare categorie.")
            print("Solo su LocalWP, posso creare queste categorie senza modificare quelle esistenti.")
            response = input("Creare le categorie mancanti in WordPress? [s/N]: ").strip().lower()
            if response not in ("s", "si", "sì"):
                raise RuntimeError("Creazione categorie non autorizzata; nessun articolo creato.")
            for name in missing:
                expected_slug = slugify(name)
                if not expected_slug:
                    raise RuntimeError("Invalid category slug: " + name)
                created, _ = self.request(
                    "categories", payload={"name": name, "slug": expected_slug})
                if (not isinstance(created, dict) or
                    not isinstance(created.get("id"), int) or
                    created.get("slug") != expected_slug):
                    raise RuntimeError("WordPress did not confirm category: " + name)
                resolved[name] = created["id"]
                print("CREATED CATEGORY", name, "ID", created["id"])
        self._category_ids = resolved
        for name in sorted(resolved):
            print("CATEGORY", name, "ID", resolved[name])

    def category_id(self, name):
        if name not in getattr(self, "_category_ids", {}):
            self.prepare_categories([name], offer_create=False)
        return self._category_ids[name]

def eligible(directory, rules, mode):
    """Draft sync accepts structurally valid, unapproved texts; publishing never does."""
    for path in sorted(Path(directory).glob("*.json")):
        article = load(path)
        errors = check(article, rules)
        if errors:
            print("SKIP invalid", path.name, "; ".join(errors))
            continue
        if mode == "publish":
            ok, errors = approval(article, rules)
            if not ok:
                print("SKIP not approved", path.name, "; ".join(errors))
                continue
        yield article

def refuse_media_regression(existing_post, proposed_content, proposed_featured_media):
    """Fail closed if a publisher would silently delete previously saved media.

    This is a safety guard, not a media recovery mechanism. An intentional
    editorial removal requires a separate explicit reviewed action.
    """
    if not existing_post or not isinstance(existing_post, dict):
        return
    old = existing_post.get("content", {})
    old_html = (str(old.get("raw") or old.get("rendered") or "")
                if isinstance(old, dict) else "")
    new_html = str(proposed_content)
    old_cover = int(existing_post.get("featured_media") or 0)
    new_cover = int(proposed_featured_media or 0)
    if old_cover > 0 and new_cover == 0:
        raise RuntimeError(
            "BLOCCATO: copertina WordPress esistente non presente nel nuovo "
            "articolo. Il sistema non può rimuoverla automaticamente.")
    for tag in ("img", "video", "audio", "iframe"):
        before = len(re.findall(r"<" + tag + r"\b", old_html, flags=re.I))
        after = len(re.findall(r"<" + tag + r"\b", new_html, flags=re.I))
        if before > after:
            raise RuntimeError(
                "BLOCCATO: il nuovo articolo eliminerebbe " + str(before - after) +
                " elementi " + tag + " già presenti nel post WordPress.")
    for fragment in ("genzone-social-player-", "genzone-v10-social-embed"):
        if fragment in old_html and fragment not in new_html:
            raise RuntimeError(
                "BLOCCATO: il nuovo articolo eliminerebbe un player social già presente.")


def build_content(article, wp=None):
    """Render readable magazine copy with in-text source links and cleared media.

    Source URLs stay in the article dossier; only explicit source references
    appear in the article body. No automatically appended 'Fonti' section.
    """
    sources = article.get("sources", [])
    content = render(article["body"], sources)
    items = article.get("media", [])
    problems = media_issues(items)
    if problems:
        raise RuntimeError("; ".join(problems))
    if items and any(m.get("status") in ("cleared", "reviewed") for m in items):
        if wp is None:
            raise RuntimeError("A WordPress connection is required to render cleared media")
        placements, extras = media_blocks(wp, article)
        content = place_media_in_body(content, placements, extras)
    photo = article.get("photo") or {"status": "none"}
    if photo.get("status") == "cleared":
        errors = photo_issues(photo)
        if errors:
            raise RuntimeError("; ".join(errors))
        licence = str(photo.get("licence", "")).lower()
        if not (licence.startswith("cc0") or
                "pubblico dominio" in licence or "public domain" in licence):
            link = photo.get("license_url")
            licence_link = (
                ' · <a href="' + html.escape(link, quote=True) +
                '" rel="noopener noreferrer">licenza</a>' if
                isinstance(link, str) and link.startswith("https://creativecommons.org/")
                else "")
            content += (
                '\n<p class="genzone-cover-credit"><small>Foto: ' +
                html.escape(photo["credit"]) + ' · ' +
                html.escape(photo["licence"]) + ' · ' +
                '<a href="' + html.escape(photo["source_page"], quote=True) +
                '" target="_blank" rel="noopener noreferrer">fonte</a>' +
                licence_link + '</small></p>')
    # Approved Amazon product cards only: no prices or remote product photos.
    if article.get("amazon"):
        content += "\n" + amazon_blocks(article["amazon"])
    # Recommendations always appear at the very bottom, after photo credits.
    if article.get("recommendations"):
        content += "\n" + recommendation_cards(wp, article)
    return content



def cleared_featured_media(wp, article):
    """Use a local WordPress image only after individual human rights review."""
    photo = article.get("photo") or {}
    if photo.get("status") != "cleared":
        return None
    media_id = photo.get("wp_media_id")
    required = ("source_page", "licence", "credit", "alt")
    if (type(media_id) is not int or media_id <= 0 or
            any(not str(photo.get(key, "")).strip() for key in required)):
        raise RuntimeError(
            "Photo marked cleared but lacks wp_media_id or audit metadata: " +
            article["id"])
    media, _ = wp.request(f"media/{media_id}", {"context": "edit"})
    if (not isinstance(media, dict) or media.get("id") != media_id or
            media.get("media_type") != "image"):
        raise RuntimeError("Unverified local WordPress image ID: " + str(media_id))
    return media_id


def publish_one(wp, article, day, daily_count, limit, mode):
    slug = slugify(article["id"])
    if not slug:
        raise RuntimeError("Missing slug")
    # Some WordPress installations reject status=any or mixed status filters.
    # Check each supported status separately; fail closed on any API error.
    duplicates = []
    for status in ("publish", "draft", "pending", "future", "private"):
        duplicates = wp.all_posts({"slug": slug, "status": status})
        if duplicates:
            break
    if duplicates:
        print("SKIP already exists:", slug)
        return daily_count
    if mode == "publish" and daily_count >= limit:
        print("Daily limit reached:", limit)
        return daily_count
    category_id = wp.category_id(article["category"])
    data = {"title": article["headline"], "slug": slug, "content": build_content(article, wp),
            "excerpt": article["excerpt"], "categories": [category_id],
            "status": "draft" if mode == "draft" else "publish"}
    # No image is attached unless rights are cleared and local media ID verified.
    media_id = cleared_featured_media(wp, article)
    if media_id is not None:
        data["featured_media"] = media_id
    result, _ = wp.request("posts", payload=data)
    if not result.get("id") or result.get("status") != data["status"]:
        raise RuntimeError("WordPress did not confirm requested status")
    print("CREATED", result["id"], result.get("link", ""), result["status"])
    return daily_count + (1 if mode == "publish" else 0)

def run(args):
    cfg = load(ROOT / "config/editions.json")
    rules = load(ROOT / "config/content_policy.json")
    policy = cfg["publication"]
    from genzone_edition_policy import daily_target
    limit = daily_target(datetime.now(ROME).date())
    if limit not in (8,10,15):  # 8/day regime from 23 Dec 2026
        raise RuntimeError("Unexpected editorial limit")
    preview = list(eligible(args.drafts, rules, "draft"))
    approved = list(eligible(args.drafts, rules, "publish"))
    if args.mode == "check":
        print(f"CHECK ONLY: {len(preview)} valid draft candidates, {len(approved)} fully approved.")
        print("No WordPress connection or write.")
        return
    selected = preview if args.mode == "draft" else approved
    if not args.url or not args.username or not args.password:
        raise RuntimeError("WP_URL, WP_USER, WP_APP_PASSWORD must be set for WordPress operations")
    wp = WordPress(args.url, args.username, args.password)
    if selected:
        wp.confirm_identity()
        wp.prepare_categories(
            [article["category"] for article in selected],
            offer_create=args.mode == "draft" and getattr(args, "offer_create_categories", False))
    today = datetime.now(ROME).date()
    # Count ALL posts published today, including manually published posts.
    after = (datetime.combine(today, datetime.min.time(), ROME)).isoformat()
    before = (datetime.combine(today, datetime.max.time(), ROME)).isoformat()
    count = 0
    if args.mode == "publish":
        if not args.confirm_live:
            raise RuntimeError("Publishing requires --confirm-live")
        posts = wp.all_posts({"status": "publish", "after": after, "before": before})
        count = len(posts)
        print("Published today on the entire WordPress site:", count, "of", limit)
        if count >= limit:
            print("Publication cap already reached; no new articles can be published today.")
            return
    else:
        print("DRAFT MODE: daily publication cap does not restrict private previews.")
    for article in selected:
        count = publish_one(wp, article, today, count, limit, args.mode)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--drafts", default=str(ROOT / "content/drafts"))
    parser.add_argument("--mode", choices=["check", "draft", "publish"], default="check")
    parser.add_argument("--confirm-live", action="store_true")
    parser.add_argument("--offer-create-categories", action="store_true",
                        help="Ask before creating missing categories on LocalWP, only in draft mode")
    parser.add_argument("--url", default=os.getenv("WP_URL"))
    parser.add_argument("--username", default=os.getenv("WP_USER"))
    parser.add_argument("--password", default=os.getenv("WP_APP_PASSWORD"))
    args = parser.parse_args()
    run(args)

if __name__ == "__main__":
    main()
