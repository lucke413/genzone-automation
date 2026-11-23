#!/usr/bin/env python3
"""Create ONE private preview draft in LocalWP with ORIGINAL demo media.

Explicit approval required. Never publishes. Never edits existing articles.
Creates media only when the demo draft is absent, to avoid duplicate uploads.
"""
import argparse
import json
import mimetypes
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request

from daily_issue import ROOT
from localwp_publish import WordPress, build_content
from article_media import checked_wp_media_url

DEMO_SLUG = "genzone-demo-multimedia-privato"
DEMO_FILES = (
    ("cover", "genzone-demo-cover.png", "image"),
    ("photo1", "genzone-demo-photo1.png", "image"),
    ("photo2", "genzone-demo-photo2.png", "image"),
    ("landscape", "genzone-demo-video.mp4", "video"),
    ("reel", "genzone-demo-reel.mp4", "video"),
    ("audio", "genzone-demo-audio.wav", "audio"),
)


def get_existing(wp):
    for status in ("draft", "publish", "pending", "future", "private"):
        matches = wp.all_posts({"slug": DEMO_SLUG, "status": status})
        if matches:
            if len(matches) != 1:
                raise RuntimeError("Duplicate multimedia test posts: no changes made")
            return matches[0]
    return None


DEMO_MIMES = {
    "image": {"image/png"},
    "video": {"video/mp4"},
    "audio": {"audio/x-wav", "audio/wav", "audio/wave", "audio/vnd.wave"},
}


def verify_demo_media(wp, item, file, expected):
    """Require correct original filename, media kind, MIME and local uploads URL."""
    if not isinstance(item, dict) or type(item.get("id")) is not int:
        raise RuntimeError("WordPress did not return a media ID for " + file.name)
    media_id = item["id"]
    mime = item.get("mime_type")
    if mime not in DEMO_MIMES[expected]:
        raise RuntimeError(
            "WordPress does not classify " + file.name + " as " + expected +
            ": ID=" + str(media_id) +
            " media_type=" + repr(item.get("media_type")) +
            " mime_type=" + repr(mime) +
            ". The file may already be uploaded; check Media Library.")
    checked_wp_media_url(wp, item, expected, file.name)
    return media_id


def find_demo_media(wp, file, expected):
    """Resume interrupted test using EXACT existing WordPress demo filenames."""
    result, headers = wp.request(
        "media", {"search": file.stem, "context": "edit", "per_page": 100})
    if not isinstance(result, list):
        raise RuntimeError("WordPress media search did not return a list")
    if int(headers.get("X-WP-TotalPages", "1")) > 1:
        raise RuntimeError("WordPress media search incomplete; aborting to avoid duplicates")
    matches = []
    for item in result:
        if not isinstance(item, dict):
            continue
        url = item.get("source_url") or ""
        if isinstance(url, str) and urlsplit(url).path.rsplit("/", 1)[-1] == file.name:
            matches.append(item)
    if not matches:
        # Some WordPress installations do not index the original filename
        # in REST 'search'. Inspect the Media Library directly as a fallback.
        # Fail closed if the scan would be incomplete.
        for page in range(1, 11):
            page_items, page_headers = wp.request(
                "media", {"context": "edit", "per_page": 100, "page": page,
                          "orderby": "date", "order": "desc"})
            if not isinstance(page_items, list):
                raise RuntimeError("Unexpected WordPress media pagination")
            for item in page_items:
                if isinstance(item, dict):
                    url = item.get("source_url")
                    if (isinstance(url, str) and
                            urlsplit(url).path.rsplit("/", 1)[-1] == file.name):
                        matches.append(item)
            pages = int(page_headers.get("X-WP-TotalPages", "1"))
            if page >= pages:
                break
        else:
            raise RuntimeError("Media Library scan incomplete; refusing duplicate uploads")
    if len(matches) > 1:
        raise RuntimeError("Several demo media files have the same name: " + file.name +
                           ". Resolve duplicates in WordPress Media Library first.")
    if matches:
        # Re-read canonical media record before using its ID.
        media_id = matches[0].get("id")
        if type(media_id) is not int:
            raise RuntimeError("WordPress media search returned invalid ID for " + file.name)
        detail, _ = wp.request("media/" + str(media_id), {"context": "edit"})
        if detail.get("id") != media_id:
            raise RuntimeError("Media ID changed while resuming test")
        return verify_demo_media(wp, detail, file, expected)
    return None


def upload_demo_file(wp, file, expected):
    mime, _ = mimetypes.guess_type(str(file))
    if mime not in DEMO_MIMES[expected]:
        raise RuntimeError("Unexpected demo media MIME: " + str(file))
    if not file.is_file() or file.stat().st_size > 2_000_000:
        raise RuntimeError("Missing or oversized multimedia demo asset: " + file.name)
    content = file.read_bytes()
    url = wp.root + "/media"
    headers = {
        "Authorization": wp.auth,
        "Accept": "application/json",
        "Content-Type": mime,
        "Content-Disposition": 'attachment; filename="' + file.name + '"',
    }
    try:
        with wp.opener.open(Request(url, data=content, headers=headers,
                                    method="POST"), timeout=35) as response:
            result = json.load(response)
    except HTTPError as exc:
        try:
            detail = json.loads(exc.read(2048))
            message = str(detail.get("code", "unknown"))[:80]
        except (ValueError, TypeError):
            message = "unknown"
        raise RuntimeError("WordPress media upload error " + str(exc.code) +
                           ": " + message) from exc
    except URLError as exc:
        raise RuntimeError("Local WordPress media upload connection failed") from exc
    if not isinstance(result, dict) or type(result.get("id")) is not int:
        raise RuntimeError("WordPress did not confirm media upload ID: " + file.name)
    # The POST has already created a file. Read the saved media metadata,
    # do not retry a failed type check by uploading again.
    media_id = result["id"]
    detail, _ = wp.request("media/" + str(media_id), {"context": "edit"})
    if detail.get("id") != media_id:
        raise RuntimeError("Uploaded media ID differs from saved record " + file.name)
    return verify_demo_media(wp, detail, file, expected)


def licensed(media_id, source, **fields):
    return {"status": "cleared", "wp_media_id": media_id,
            "source_page": source,
            "licence": "Opera dimostrativa originale GENZONE, solo uso in test locale",
            "credit": "GENZONE — materiali dimostrativi generati localmente", **fields}


def article_for_demo(wp, ids):
    root = wp.root.partition("/wp-json/")[0]
    candidates, _ = wp.request("posts", {"status": "publish", "per_page": 8,
                                          "orderby": "date", "order": "desc"})
    highlights = []
    if not isinstance(candidates, list):
        raise RuntimeError("Unexpected published-post list")
    for post in candidates:
        slug = post.get("slug")
        if (post.get("status") == "publish" and isinstance(slug, str) and
            slug != DEMO_SLUG and len(slug) < 140 and slug.isascii() and
            slug.replace("-", "").isalnum() and slug not in highlights):
            highlights.append(slug)
        if len(highlights) == 2:
            break
    return {
        "id": DEMO_SLUG,
        "category": "Lifestyle",
        "headline": "TEST PRIVATO GENZONE — Foto, video, Reel, audio e Leggi anche",
        "excerpt": "Una sola bozza dimostrativa, senza pubblicazione.",
        "sources": [{"name": "GENZONE, media originali dimostrativi",
                     "url": root, "role": "original_advice"}],
        "photo": licensed(ids["cover"], root, alt="Grafica pop originale GENZONE di copertina"),
        "media": [
            {"type": "inline_image", **licensed(ids["photo1"], root,
                alt="Prima illustrazione di prova", caption="Immagine 1 nel testo",
                placement="after_paragraph_2")},
            {"type": "video_file", **licensed(ids["landscape"], root,
                title="Video dimostrativo nel corpo dell’articolo",
                placement="after_paragraph_3")},
            {"type": "inline_image", **licensed(ids["photo2"], root,
                alt="Seconda illustrazione di prova", caption="Immagine 2 nel testo",
                placement="after_paragraph_4")},
            {"type": "video_file", **licensed(ids["reel"], root,
                title="Reel dimostrativo verticale",
                presentation="reel", placement="after_paragraph_5")},
            {"type": "audio_clip", **licensed(ids["audio"], root,
                title="Audio dimostrativo originale (non è un'intervista)",
                placement="after_paragraph_6")},
        ],
        "recommendations": {"max_related": 3, "auto_same_category": True,
                            "highlight_slugs": highlights, "related_slugs": []},
        "body": ("# Un articolo GENZONE può contenere diversi media\n\n"
                 "Questa bozza serve soltanto a collaudare la grafica. Non è una notizia reale.\n\n"
                 "## Due immagini oltre la copertina\n\n"
                 "Qui vedrai la prima immagine originale, caricata dalla Libreria Media locale.\n\n"
                 "## Un video inserito tra i paragrafi\n\n"
                 "Subito dopo questo testo comparirà un video originale di pochi secondi.\n\n"
                 "## Una seconda immagine nell'articolo\n\n"
                 "Ecco la seconda immagine, con didascalia e crediti.\n\n"
                 "## Il video verticale come un Reel\n\n"
                 "La clip successiva ha proporzioni verticali 9:16.\n\n"
                 "## Il lettore audio\n\n"
                 "Questo tono di prova verifica il riproduttore, ma non finge un'intervista.\n\n"
                 "## Leggi anche e da non perdere\n\n"
                 "Se nel sito di prova ci sono articoli già pubblicati, "
                 "sotto il testo compariranno collegamenti interni verificati."),
    }


def create_demo(wp, assets, apply=False, ask=input):
    existing = get_existing(wp)
    root = wp.root.partition("/wp-json/")[0]
    if existing:
        print("DEMO ALREADY EXISTS:", existing["id"], existing["status"])
        print("Apri WordPress:", root + "/wp-admin/post.php?post=" +
              str(existing["id"]) + "&action=edit")
        return existing["id"]
    files = [(key, Path(assets) / name, kind) for key, name, kind in DEMO_FILES]
    for key, file, kind in files:
        if not file.is_file():
            raise RuntimeError("Demo file missing: " + file.name +
                               ". Extract the complete ZIP first.")
    wp.prepare_categories(["Lifestyle"], offer_create=False)
    print("Solo test: 3 immagini originali, 2 video (uno verticale), 1 audio.")
    print("Verranno RIUTILIZZATI se gia presenti, o caricati se mancanti, nella Media Library")
    print("a UNA nuova bozza. Nessun articolo esistente verrà modificato.")
    if not apply:
        print("ANTEPRIMA: nessuna modifica. Usa --apply per chiedere conferma.")
        return None
    reply = ask("Creare una sola bozza di prova, con 6 file demo locali? [s/N]: ")
    if reply.strip().lower() not in ("s", "si", "sì"):
        print("Annullato senza modifiche.")
        return None
    ids = {}
    for key, file, kind in files:
        previous = find_demo_media(wp, file, kind)
        if previous is not None:
            ids[key] = previous
            print("REUSED DEMO MEDIA", key, ids[key])
        else:
            ids[key] = upload_demo_file(wp, file, kind)
            print("UPLOADED DEMO MEDIA", key, ids[key])
    article = article_for_demo(wp, ids)
    category_id = wp.category_id("Lifestyle")
    payload = {
        "title": article["headline"], "slug": DEMO_SLUG,
        "excerpt": article["excerpt"],
        "content": build_content(article, wp),
        "status": "draft", "categories": [category_id],
        "featured_media": ids["cover"],
    }
    created, _ = wp.request("posts", payload=payload)
    if created.get("status") != "draft" or type(created.get("id")) is not int:
        raise RuntimeError("WordPress did not confirm draft; verify manually")
    post_id = created["id"]
    print("DEMO CREATED (DRAFT ONLY):", post_id)
    print("Apri WordPress:", root + "/wp-admin/post.php?post=" +
          str(post_id) + "&action=edit")
    print("Clicca Anteprima per controllare foto, video, Reel, audio e link interni.")
    return post_id


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=os.getenv("WP_URL"))
    parser.add_argument("--username", default=os.getenv("WP_USER"))
    parser.add_argument("--password", default=os.getenv("WP_APP_PASSWORD"))
    parser.add_argument("--assets", default=str(ROOT / "demo_assets"))
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not all((args.url, args.username, args.password)):
        raise RuntimeError("WP_URL, WP_USER, WP_APP_PASSWORD missing")
    wp = WordPress(args.url, args.username, args.password)
    wp.confirm_identity()
    create_demo(wp, args.assets, args.apply)


if __name__ == "__main__":
    main()
