"""Validated editorial media for GENZONE.

Never downloads media or enables third-party tracking automatically.
WordPress Media Library IDs must be explicitly rights-cleared by an editor.
"""
import html
import re
from urllib.parse import urlsplit

KINDS = frozenset({"inline_image", "audio_interview", "audio_clip", "video_file",
                   "official_video", "official_audio", "official_social_post"})
STATUSES = frozenset({"candidate", "review_needed", "rejected", "cleared", "reviewed"})
HOSTS = {
    "youtube": ("www.youtube.com", "youtube.com", "youtu.be", "m.youtube.com"),
    "vimeo": ("vimeo.com", "www.vimeo.com"),
    "instagram": ("www.instagram.com", "instagram.com"),
    "tiktok": ("www.tiktok.com", "tiktok.com"),
    "spotify": ("open.spotify.com",),
    "soundcloud": ("soundcloud.com", "www.soundcloud.com"),
    "rainews": ("www.rainews.it", "rainews.it"),
    "mediaset": ("mediasetinfinity.mediaset.it",),
    "netflix": ("www.netflix.com",),
}
VIDEO_PROVIDERS = frozenset({"youtube", "vimeo", "instagram", "tiktok", "rainews", "mediaset", "netflix"})
AUDIO_PROVIDERS = frozenset({"spotify", "soundcloud"})
PLACEMENT = re.compile(r"^after_paragraph_([1-9][0-9]?)$")
ID_MEDIA = frozenset({"inline_image", "audio_interview", "audio_clip", "video_file"})
HTML_CREDIT = "font-size:0.77em;opacity:.85;line-height:1.45"


def esc(value):
    return html.escape(str(value), quote=True)


def exact_https(url):
    if not isinstance(url, str):
        return False
    parsed = urlsplit(url)
    return (parsed.scheme == "https" and bool(parsed.hostname) and
            not parsed.username and not parsed.password and
            not parsed.fragment and parsed.port in (None, 443))


def supported_provider_url(provider, url):
    """Host AND post/video-specific path must match an official platform."""
    if provider not in HOSTS or not exact_https(url):
        return False
    parsed = urlsplit(url)
    if parsed.hostname not in HOSTS[provider]:
        return False
    parts = [p for p in parsed.path.split("/") if p]
    if provider == "youtube":
        if parsed.hostname == "youtu.be":
            return len(parts) == 1 and bool(re.fullmatch(r"[\w-]{11}", parts[0]))
        if len(parts) == 1 and parts[0] == "watch":
            from urllib.parse import parse_qs
            vid = parse_qs(parsed.query).get("v", [""])[0]
            return bool(re.fullmatch(r"[\w-]{11}", vid))
        return len(parts) == 2 and parts[0] in ("shorts", "live") and bool(
            re.fullmatch(r"[\w-]{11}", parts[1]))
    if provider == "vimeo":
        return len(parts) >= 1 and parts[0].isdigit()
    if provider == "instagram":
        return len(parts) == 2 and parts[0] in ("p", "reel", "tv") and bool(
            re.fullmatch(r"[\w-]+", parts[1]))
    if provider == "tiktok":
        return (len(parts) >= 3 and parts[0].startswith("@") and
                parts[1] == "video" and parts[2].isdigit())
    if provider == "spotify":
        return len(parts) == 2 and parts[0] in ("episode", "show", "track") and bool(
            re.fullmatch(r"[A-Za-z0-9]+", parts[1]))
    if provider == "soundcloud":
        return len(parts) >= 2 and not parts[0].startswith(("discover", "search"))
    if provider == "rainews":
        return (len(parts) >= 4 and parts[0] in ("video", "tgr") and
                re.search(r"[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}\.html$", parts[-1]) is not None)
    if provider == "mediaset":
        return len(parts) >= 3 and parts[0] in ("video", "news") and ("_SE" in parts[-1] or "_F" in parts[-1])
    if provider == "netflix":
        return len(parts) == 3 and parts[0] in ("it", "en", "it-en") and parts[1] == "title" and parts[2].isdigit()
    return False


def photo_issues(photo):
    if not isinstance(photo, dict):
        return ["photo not an object"]
    if photo.get("status") not in ("none", "candidate", "review_needed", "cleared", "rejected"):
        return ["unknown photograph status"]
    if photo["status"] != "cleared":
        return []
    issues = []
    if type(photo.get("wp_media_id")) is not int or photo["wp_media_id"] <= 0:
        issues.append("cleared photo missing local WordPress media ID")
    if not exact_https(photo.get("source_page", "")):
        issues.append("cleared photo missing https source page")
    for key in ("licence", "credit", "alt"):
        if not str(photo.get(key, "")).strip():
            issues.append("cleared photo missing " + key)
    return issues


def media_issues(media):
    if not isinstance(media, list):
        return ["media must be a list"]
    problems = []
    for idx, item in enumerate(media):
        prefix = "media[" + str(idx) + "]: "
        if not isinstance(item, dict):
            problems.append(prefix + "not an object")
            continue
        kind, status = item.get("type"), item.get("status")
        if kind not in KINDS:
            problems.append(prefix + "unknown media type")
            continue
        if status not in STATUSES:
            problems.append(prefix + "unknown media status")
            continue
        if status in ("candidate", "review_needed", "rejected"):
            continue
        if kind in ID_MEDIA:
            if status != "cleared":
                problems.append(prefix + "local media must be cleared")
            if type(item.get("wp_media_id")) is not int or item.get("wp_media_id", 0) <= 0:
                problems.append(prefix + "missing local WordPress media ID")
            for key in ("credit", "licence"):
                if not str(item.get(key, "")).strip():
                    problems.append(prefix + "missing " + key)
            if not exact_https(item.get("source_page", "")):
                problems.append(prefix + "missing https source page")
            if kind == "inline_image":
                if not str(item.get("alt", "")).strip():
                    problems.append(prefix + "missing image alt text")
            elif kind == "audio_clip":
                if not str(item.get("title", "")).strip():
                    problems.append(prefix + "missing audio title")
            elif kind == "audio_interview":
                for key in ("title", "interviewee", "interviewer", "transcript"):
                    if not str(item.get(key, "")).strip():
                        problems.append(prefix + "missing " + key)
                if item.get("consent_recorded") is not True:
                    problems.append(prefix + "missing interview consent")
            elif kind == "video_file":
                if not str(item.get("title", "")).strip():
                    problems.append(prefix + "missing video title")
                if item.get("presentation", "landscape") not in ("landscape", "reel"):
                    problems.append(prefix + "invalid video presentation")
        else:
            providers = (VIDEO_PROVIDERS if kind == "official_video" else
                         frozenset({"instagram", "tiktok"}) if kind == "official_social_post"
                         else AUDIO_PROVIDERS)
            if status != "reviewed":
                problems.append(prefix + "external links must be reviewed")
            if item.get("provider") not in providers:
                problems.append(prefix + "unsupported provider")
            if not supported_provider_url(item.get("provider"), item.get("url")):
                problems.append(prefix + "invalid official media URL")
            if item.get("official_account_confirmed") is not True:
                problems.append(prefix + "official account not confirmed")
            if not str(item.get("title", "")).strip():
                problems.append(prefix + "missing title")
            if kind in ("official_video", "official_social_post"):
                if item.get("display", "link") not in ("link", "embed"):
                    problems.append(prefix + "invalid video display")
                if item.get("presentation", "landscape") not in ("landscape", "reel"):
                    problems.append(prefix + "invalid video presentation")
                if item.get("display") == "embed" and item.get("provider") not in ("youtube", "vimeo", "instagram", "tiktok"):
                    problems.append(prefix + "publisher video cannot be embedded: use display=link")
        # Every authorized media kind can be placed among paragraphs.
        place = item.get("placement", "after_paragraph_1" if kind == "inline_image" else "end")
        if place != "end" and not PLACEMENT.fullmatch(str(place)):
            problems.append(prefix + "invalid media placement")
    return problems


def official_embed_url(provider, url):
    """Allowlisted provider embed URLs, used ONLY after a reader clicks."""
    from urllib.parse import parse_qs
    parsed = urlsplit(url)
    parts = [p for p in parsed.path.split("/") if p]
    if provider == "youtube":
        if parsed.hostname == "youtu.be":
            vid = parts[0]
        elif len(parts) == 1 and parts[0] == "watch":
            vid = parse_qs(parsed.query)["v"][0]
        else:
            vid = parts[-1]
        return "https://www.youtube-nocookie.com/embed/" + vid
    if provider == "vimeo":
        return "https://player.vimeo.com/video/" + parts[0]
    if provider == "tiktok":
        return "https://www.tiktok.com/embed/v2/" + parts[2]
    if provider == "instagram":
        return "https://www.instagram.com/" + parts[0] + "/" + parts[1] + "/embed/"
    raise RuntimeError("No supported embed for provider")


def click_to_load_player(item):
    """Zero external requests until the user clicks inside the srcdoc frame.

    WordPress themes may filter iframe/srcdoc; the adjacent official link is
    the guaranteed fallback in that case.
    """
    provider = item["provider"]
    target = official_embed_url(provider, item["url"])
    label = esc(item["title"])
    portrait = item.get("presentation") == "reel" or provider in ("tiktok", "instagram")
    ratio = "9 / 16" if portrait else "16 / 9"
    maxwidth = "340px" if portrait else "740px"
    frame_document = ('<!doctype html><html><head><meta charset="utf-8">'
                      '<style>body{margin:0;background:#22122d;color:#fff;'
                      'font:700 17px system-ui;display:grid;place-items:center;'
                      'height:100vh}a{color:#d7fb63;text-align:center;'
                      'border:2px solid #d7fb63;padding:1.1em;'
                      'text-decoration:none;border-radius:1em}</style></head>'
                      '<body><a href="' + esc(target) +
                      '" target="_self">▶ Tocca per riprodurre</a></body></html>')
    return ('<div class="genzone-click-to-load" style="width:100%;'
            'max-width:' + maxwidth + ';aspect-ratio:' + ratio + '">'
            '<iframe title="' + label + '" srcdoc="' + esc(frame_document) +
            '" sandbox="allow-scripts allow-same-origin allow-presentation '
            'allow-popups" allow="fullscreen; encrypted-media; picture-in-picture" '
            'loading="lazy" referrerpolicy="no-referrer" '
            'style="width:100%;height:100%;border:0;border-radius:1em" '
            'allowfullscreen></iframe></div>')


def pending_media(media):
    """Pending media blocks publication until reviewed, without blocking draft preview."""
    return [m for m in (media if isinstance(media, list) else [])
            if isinstance(m, dict) and m.get("status") in
            ("candidate", "review_needed")]


def checked_wp_media_url(wp, data, expected_type, filename=None):
    """Confirm MIME, local origin and upload path, tolerating generic WP media_type=file.

    Some installations classify MP4 as 'file' although their MIME is
    'video/mp4'. MIME must still agree with the expected media kind.
    """
    if not isinstance(data, dict) or type(data.get("id")) is not int:
        raise RuntimeError("WordPress returned no valid media ID")
    kind = str(data.get("media_type", ""))
    mime = str(data.get("mime_type", ""))
    valid_mime = (mime.startswith(expected_type + "/") and
                  mime not in (expected_type + "/",))
    if not ((kind == expected_type and (not mime or valid_mime)) or
            (kind == "file" and valid_mime)):
        raise RuntimeError(
            "WordPress media type not recognized: ID=" + str(data["id"]) +
            " expected=" + expected_type +
            " media_type=" + repr(kind) + " mime_type=" + repr(mime))
    url = data.get("source_url")
    root = urlsplit(wp.root)
    parsed = urlsplit(url or "")
    if (parsed.scheme != root.scheme or parsed.hostname != root.hostname or
        parsed.port != root.port or parsed.username or parsed.password or
        parsed.query or parsed.fragment or
        not parsed.path.startswith("/wp-content/uploads/")):
        raise RuntimeError("WordPress media URL is outside the local site's uploads")
    if filename is not None and parsed.path.rsplit("/", 1)[-1] != filename:
        raise RuntimeError("WordPress returned an unexpected media filename: " +
                           repr(parsed.path.rsplit("/", 1)[-1]))
    return url


def safe_local_media_url(wp, item, expected_type):
    data, _ = wp.request("media/" + str(item["wp_media_id"]), {"context": "edit"})
    if not isinstance(data, dict) or data.get("id") != item["wp_media_id"]:
        raise RuntimeError("WordPress media ID mismatch")
    return checked_wp_media_url(wp, data, expected_type)


def attribution(item):
    lic_link = item.get("license_url")
    if lic_link and not exact_https(lic_link):
        raise RuntimeError("Invalid photograph license link")
    license_html = (' · <a href="' + esc(lic_link) +
                    '" target="_blank" rel="noopener noreferrer">testo della licenza</a>'
                    if lic_link else "")
    return ('<small style="' + HTML_CREDIT + '">Crediti: ' +
            esc(item["credit"]) + ' · ' + esc(item["licence"]) +
            ' · <a href="' + esc(item["source_page"]) +
            '" target="_blank" rel="noopener noreferrer">origine e crediti</a>' +
            license_html + '</small>')


def media_markup(wp, item):
    kind = item["type"]
    if kind in ID_MEDIA:
        typ = {"inline_image": "image", "audio_interview": "audio",
               "audio_clip": "audio", "video_file": "video"}[kind]
        url = safe_local_media_url(wp, item, typ)
        if kind == "inline_image":
            # Clean editorial look: no descriptive caption by default.
            # Attribution still appears where the reuse licence requires it.
            lic = str(item.get("licence", "")).lower()
            credit_required = not (lic.startswith("cc0") or "pubblico dominio" in lic or
                                   "public domain" in lic)
            caption_parts = []
            if item.get("show_caption") is True and item.get("caption"):
                caption_parts.append(esc(item["caption"]))
            if credit_required:
                caption_parts.append(attribution(item))
            caption = ('<figcaption style="font-size:.76em;opacity:.8">' +
                       ' · '.join(caption_parts) + '</figcaption>') if caption_parts else ""
            return ('<figure class="genzone-media genzone-photo" style="margin:1.7em 0">'
                    '<img loading="lazy" decoding="async" src="' + esc(url) +
                    '" alt="' + esc(item["alt"]) + '" style="width:100%;height:auto;'
                    'border-radius:0.85em">' + caption + '</figure>')
        if kind == "audio_interview":
            transcript = ('<details><summary>Leggi la trascrizione dell’intervista</summary>'
                          '<p>' + esc(item["transcript"]).replace("\n", "<br>") +
                          '</p></details>')
            return ('<section class="genzone-media genzone-interview" '
                    'style="padding:1.2em;border-left:5px solid #c5ef3b;margin:1.6em 0">'
                    '<h3>🎙 Intervista audio: ' + esc(item["title"]) + '</h3>'
                    '<p>Con ' + esc(item["interviewee"]) +
                    ' · intervista di ' + esc(item["interviewer"]) + '</p>'
                    '<audio controls preload="none" src="' + esc(url) +
                    '">Ascolta l’intervista</audio>' + transcript +
                    '<p>' + attribution(item) + '</p></section>')
        if kind == "audio_clip":
            return ('<aside class="genzone-media genzone-audio-clip" '
                    'style="padding:1em;border-left:5px solid #c5ef3b;margin:1.6em 0">'
                    '<p><strong>🎧 ' + esc(item["title"]) + '</strong></p>'
                    '<audio controls preload="none" src="' + esc(url) + '">'
                    'Ascolta l’audio</audio><p>' + attribution(item) +
                    '</p></aside>')
        reel = item.get("presentation") == "reel"
        cls = "genzone-reel" if reel else "genzone-video"
        width = "max-width:340px;aspect-ratio:9/16" if reel else "width:100%;max-width:760px"
        return ('<figure class="genzone-media ' + cls + '" '
                'style="margin:1.6em 0"><figcaption><strong>' +
                esc(item["title"]) + '</strong></figcaption>'
                '<video controls preload="none" playsinline '
                'style="' + width + ';height:auto;border-radius:0.8em" src="' + esc(url) + '">'
                'Guarda il video</video><figcaption>' +
                attribution(item) + '</figcaption></figure>')
    word = "Scopri" if kind == "official_social_post" else "Guarda" if kind == "official_video" else "Ascolta"
    embed = ""
    if kind in ("official_video", "official_social_post") and item.get("display") == "embed":
        # The official post permalink is always used as the click-through.
        # A platform may refuse embeds in the visitor's browser; never substitute
        # a different post or silently redirect to a profile/feed.
        embed = click_to_load_player(item)
    # The official source remains linked in case external embedding is refused
    # by a platform or WordPress filters srcdoc.
    return ('<aside class="genzone-media genzone-official-link" '
            'style="padding:.8em 1em;border-left:4px solid #ec4fbd;margin:1.3em 0">'
            '<strong>' + word + ' il contenuto ufficiale: ' +
            esc(item["title"]) + '</strong>' + embed +
            '<p><a href="' + esc(item["url"]) +
            '" target="_blank" rel="noopener noreferrer">Apri su ' +
            esc(item["provider"]) + '</a></p></aside>')


def media_blocks(wp, article):
    placements = {}
    extras = []
    items = article.get("media", [])
    issues = media_issues(items)
    if issues:
        raise RuntimeError("; ".join(issues))
    for item in items:
        status = item["status"]
        if status not in ("cleared", "reviewed"):
            continue
        rendered = media_markup(wp, item)
        position = item.get("placement",
                            "after_paragraph_1" if item["type"] == "inline_image" else "end")
        if position == "end":
            extras.append(rendered)
        else:
            n = int(PLACEMENT.fullmatch(position).group(1))
            placements.setdefault(n, []).append(rendered)
    return placements, extras


def place_media_in_body(body_html, placements, extras):
    # Body comes from our own escaped Markdown renderer, so paragraph boundaries
    # are never attacker-supplied HTML.
    chunks = re.split(r"(</p>)", body_html)
    out = []
    paragraph = 0
    for chunk in chunks:
        out.append(chunk)
        if chunk == "</p>":
            paragraph += 1
            out.extend(placements.get(paragraph, []))
    unexpected = [n for n in placements if n > paragraph]
    if unexpected:
        raise RuntimeError("Media placement beyond number of paragraphs: " + str(unexpected))
    return "".join(out) + ("\n" + "\n".join(extras) if extras else "")
