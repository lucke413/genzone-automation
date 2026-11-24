#!/usr/bin/env python3
"""GENZONE Altervista: secure, fail-closed WordPress DRAFT transport.

It does not publish posts. It accepts only a reviewed local editorial dossier,
and never copies third-party imagery or embeds unverified social posts.
"""
import argparse
import base64
import html
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = "https://genzone.altervista.org"
API = ROOT + "/wp-json/wp/v2"
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_RESPONSE = 4 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        # An Authorization header must never be forwarded, even to another
        # endpoint on the same site. Fix canonical URL instead.
        return None


def require(value, message):
    if not value:
        raise ValueError(message)


def valid_url(url):
    if not isinstance(url, str) or len(url) > 1000:
        return False
    parsed = urlsplit(url)
    return parsed.scheme == "https" and bool(parsed.hostname) and not (
        parsed.username or parsed.password or parsed.port or parsed.fragment
    )


def check_license(media, field):
    require(isinstance(media, dict), field + " must be a media object")
    media_id = media.get("media_id")
    require(type(media_id) is int and media_id > 0, field + ".media_id missing")
    require(media.get("rights_verified") is True, field + " rights not verified")
    require(media.get("exact_subject_verified") is True, field + " subject not verified")
    require(isinstance(media.get("credit"), str) and media["credit"].strip(), field + " credit missing")
    require(valid_url(media.get("source_page")), field + " source_page must be HTTPS")
    require(isinstance(media.get("license"), str) and media["license"].strip(), field + " license missing")
    require(isinstance(media.get("alt"), str) and len(media["alt"].strip()) >= 8, field + " alt text missing")
    return media_id


def validate_document(doc):
    require(isinstance(doc, dict), "Manifest must contain one editorial dossier object")
    require(doc.get("site") == ROOT, "Wrong WordPress target host")
    slug = doc.get("slug")
    require(isinstance(slug, str) and SLUG.fullmatch(slug) and len(slug) <= 145, "Invalid slug")
    title = doc.get("title")
    require(isinstance(title, str) and 20 <= len(title.strip()) <= 145, "Invalid title")
    require(isinstance(doc.get("excerpt"), str) and len(doc["excerpt"].strip()) >= 40, "Short or missing excerpt")
    flags = doc.get("review")
    require(isinstance(flags, dict), "Editorial approvals missing")
    for flag in ("facts_checked", "primary_sources_verified", "original_text_approved",
                 "media_rights_approved", "title_checked", "editor_approved"):
        require(flags.get(flag) is True, f"Editorial approval missing: {flag}")
    sources = doc.get("sources")
    require(isinstance(sources, list) and len(sources) > 0, "Primary sources missing")
    for item in sources:
        require(isinstance(item, dict) and valid_url(item.get("url")) and
                isinstance(item.get("name"), str) and item["name"].strip(), "Invalid source")
    sections = doc.get("sections")
    require(isinstance(sections, list) and len(sections) >= 4, "At least four editorial text blocks needed")
    full_text = " ".join(x.get("text", "") for x in sections if isinstance(x, dict))
    require(len(full_text.split()) >= 260, "News article needs at least 260 original words")
    for section in sections:
        require(isinstance(section, dict) and section.get("type") in ("paragraph", "h2", "h3")
                and isinstance(section.get("text"), str) and section["text"].strip(),
                "Unsupported or blank article section")
    check_license(doc.get("cover"), "cover")
    inside = doc.get("inside_photo")
    social = doc.get("social")
    if inside is not None:
        check_license(inside, "inside_photo")
    else:
        require(isinstance(social, dict) and valid_url(social.get("url")) and
                social.get("official_account_verified") is True and
                social.get("story_match_verified") is True and
                social.get("tested_playable_on_altervista") is True and
                social.get("inline_embed_tested") is True,
                "Need verified inline photo OR a genuinely playable official social embed")
        # The current draft renderer only embeds photos. Refuse social-only
        # dossiers until the exact platform's in-article renderer is tested.
        raise ValueError("Social-only multimedia drafts are not enabled until an official inline renderer is verified")
    return doc


def render_blocks(sections, inline_photo):
    # Everything editorial goes through HTML escaping: no arbitrary WP HTML.
    blocks = []
    insert_at = max(1, min(3, sum(x["type"] == "paragraph" for x in sections)))
    inserted = False
    paragraph_num = 0
    photo_markup = None
    if inline_photo:
        photo_markup = (
            '<figure class="wp-block-image genzone-licensed-photo" data-gz-licensed="1">'
            '<img src="{src}" alt="{alt}" loading="lazy">'
            '<figcaption>Foto: {credit} · {license}</figcaption></figure>'
        )
    for section in sections:
        name = section["type"]
        safe = html.escape(section["text"])
        if name == "paragraph":
            paragraph_num += 1
            blocks.append("<p>" + safe + "</p>")
            if photo_markup and paragraph_num == insert_at:
                blocks.append(photo_markup)
                inserted = True
        else:
            blocks.append(f"<{name}>{safe}</{name}>")
    if photo_markup and not inserted:
        blocks.append(photo_markup)
    return "\n".join(blocks)


class WordPressClient:
    def __init__(self, username, password):
        require(username and password, "Missing WP username or application password in GitHub Secrets")
        self.auth = "Basic " + base64.b64encode((username + ":" + password).encode("utf-8")).decode("ascii")
        self.opener = build_opener(NoRedirect())

    def request(self, route, body=None):
        require(route.startswith("/") and not route.startswith("//"), "Invalid WP route")
        url = API + route
        require(urlsplit(url).hostname == "genzone.altervista.org", "Unsafe WP destination")
        headers = {"Authorization": self.auth, "Accept": "application/json",
                   "User-Agent": "GENZONE-DraftUploader/1.0"}
        method = "GET" if body is None else "POST"
        payload = None
        if body is not None:
            headers["Content-Type"] = "application/json; charset=utf-8"
            payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        try:
            with self.opener.open(Request(url, data=payload, headers=headers, method=method), timeout=25) as response:
                result = response.read(MAX_RESPONSE + 1)
            require(len(result) <= MAX_RESPONSE, "WP response is unexpectedly large")
            return json.loads(result)
        except HTTPError as ex:
            raise RuntimeError(f"WordPress HTTP {ex.code} at {route}; no unsafe redirect followed") from None
        except URLError:
            raise RuntimeError(f"WordPress connection failed at {route}") from None

    def confirm_image(self, data):
        result = self.request(f"/media/{data['media_id']}?context=edit")
        require(isinstance(result, dict) and str(result.get("mime_type", "")).startswith("image/"),
                "WP attachment must be a real image")
        url = result.get("source_url")
        require(valid_url(url) and urlsplit(url).hostname == "genzone.altervista.org",
                "Image must be uploaded to this GENZONE WordPress")
        return url

    def create_draft(self, doc, content):
        slug = quote(doc["slug"])
        existing = self.request(f"/posts?slug={slug}&status=draft,pending,private,publish&context=edit&per_page=5")
        require(isinstance(existing, list), "WordPress slug check returned unexpected result")
        require(not existing, "A WordPress post with this slug already exists. No write performed.")
        payload = {
            "status": "draft",
            "slug": doc["slug"],
            "title": doc["title"].strip(),
            "excerpt": doc["excerpt"].strip(),
            "content": content,
            "featured_media": doc["cover"]["media_id"],
            "comment_status": "closed",
        }
        created = self.request("/posts", payload)
        require(isinstance(created, dict) and created.get("status") == "draft",
                "WordPress did not confirm draft status; check post manually")
        return {"id": created.get("id"), "status": created.get("status"), "slug": created.get("slug")}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--mode", choices=("check", "create-draft"), default="check")
    opts = parser.parse_args(argv)
    candidate = Path(opts.manifest).resolve()
    approved = (Path.cwd() / "editorial" / "approved").resolve()
    require(candidate.is_relative_to(approved), "Manifest path must remain inside editorial/approved/")
    require(candidate.is_file() and candidate.suffix == ".json", "Reviewed JSON dossier not found")
    doc = validate_document(json.loads(candidate.read_text(encoding="utf-8")))
    print("Editorial dossier: validated; original text, sources and licenses declared.")
    if opts.mode == "check":
        print("DRY RUN: no site requests; no WordPress posts or media modified.")
        return 0
    bridge_key = os.getenv("GENZONE_BRIDGE_SECRET", "").strip()
    if bridge_key:
        from genzone_bridge import request as signed_bridge_request
        result = signed_bridge_request("create-draft", doc, bridge_key)
        require(isinstance(result, dict) and result.get("status") == "draft" and
                type(result.get("id")) is int, "WordPress Bridge did not confirm a private draft")
        print("SIGNED BRIDGE DRAFT CREATED:", json.dumps(result))
        print("WordPress public publishing remains disabled.")
        return 0
    wp = WordPressClient(os.getenv("WP_USERNAME", ""), os.getenv("WP_APP_PASSWORD", ""))
    cover_url = wp.confirm_image(doc["cover"])
    inline_url = wp.confirm_image(doc["inside_photo"])
    html_text = render_blocks(doc["sections"], doc["inside_photo"])
    html_text = html_text.replace(
        '<img src="{src}" alt="{alt}" loading="lazy">',
        '<img src="' + html.escape(inline_url, quote=True) + '" alt="' +
        html.escape(doc["inside_photo"]["alt"], quote=True) + '" loading="lazy">')
    html_text = html_text.replace("{credit}", html.escape(doc["inside_photo"]["credit"]))
    html_text = html_text.replace("{license}", html.escape(doc["inside_photo"]["license"]))
    result = wp.create_draft(doc, html_text)
    print("DRAFT CREATED:", json.dumps(result))
    print("This script NEVER sets status=publish. Cover image:", doc["cover"]["media_id"])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, json.JSONDecodeError) as e:
        print("GENZONE DRAFT BLOCKED:", str(e), file=sys.stderr)
        sys.exit(1)
