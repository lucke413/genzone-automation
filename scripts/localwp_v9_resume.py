#!/usr/bin/env python3
"""Resume GENZONE v9 ONLY on genzone-test.local after a WordPress HTTP timeout.

Preserves published IDs, never retries a timed-out create blindly,
saves checkpoints, and finishes missing related links.
"""
import argparse
import hashlib
import html
import json
import os
import time
from datetime import datetime
from pathlib import Path

from daily_issue import ROOT, check, load
from localwp_publish import WordPress, build_content, slugify, refuse_media_regression
from localwp_v9_apply import (
    MANIFEST, CATEGORY_TREE, BACKUPS,
    articles_to_show, assert_local, post_matches,
    prepare_categories, find_local_media, prepare_article_media,
    create_pages, local_ui, backup,
)

STATE_PATH = BACKUPS / "resume-v9-checkpoints.json"
PHASE2_MARKER = "<!-- genzone-v9-related-synced -->"


def raw_content(post):
    value = post.get("content", {})
    if not isinstance(value, dict):
        return ""
    return str(value.get("raw") or value.get("rendered") or "")


def digest(post):
    return hashlib.sha256(raw_content(post).encode("utf-8")).hexdigest()


def is_v9_post(post):
    content = raw_content(post)
    return any(part in content for part in (
        "genzone-local-v9", "genzone-local-interactions",
        "[genzone_social]", "gz-social",
    ))


def is_phase2(post):
    return PHASE2_MARKER in raw_content(post)


def is_timeout(exc):
    return (isinstance(exc, TimeoutError) or
            ("timed out" in str(exc).lower()) or
            ("timeout" in str(exc).lower() and
             isinstance(exc, (ConnectionError, OSError))))


def read_state(path=STATE_PATH):
    if not Path(path).is_file():
        return {}
    parsed = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(parsed, dict) or parsed.get("version") != 1:
        raise RuntimeError("Unrecognized local v9 resume state; refusing overwrite")
    return parsed.get("posts", {})


def save_state(state, path=STATE_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps({"version": 1, "posts": state},
                               ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def verified_stage1(post, values):
    return (
        isinstance(post, dict) and type(post.get("id")) is int
        and post.get("status") == "publish"
        and post.get("slug") == values["slug"]
        and sorted(post.get("categories", [])) == sorted(values["categories"])
        and post.get("featured_media", 0) == values["featured_media"]
        and is_v9_post(post)
    )


def ensure_title(post, headline, slug):
    if not post:
        return
    title = post.get("title", {})
    raw = title.get("raw", title.get("rendered", "")) if isinstance(title, dict) else ""
    if html.unescape(html.unescape(str(raw))).strip() != headline:
        raise RuntimeError("Titolo modificato a mano, non sovrascrivo: " + slug)


def fetch_post(wp, slug):
    return post_matches(wp, slug)


def submit_and_confirm(wp, slug, endpoint, payload, confirm):
    """After timeout, READ WordPress. Never blind retry a possibly-committed POST."""
    try:
        response, _ = wp.request(endpoint, payload=payload)
        if (not isinstance(response, dict) or
                response.get("status") != "publish" or
                type(response.get("id")) is not int):
            raise RuntimeError("WordPress did not confirm published status: " + slug)
    except Exception as exc:
        if not is_timeout(exc):
            raise
        print("TIMEOUT:", slug, "| WordPress potrebbe aver completato la richiesta.")
        print("Controllo il contenuto salvato senza inviare un secondo POST.")
        time.sleep(2)
        try:
            current = fetch_post(wp, slug)
        except Exception as check_exc:
            raise RuntimeError(
                "Non riesco a verificare il salvataggio di " + slug +
                ". Riavvia LocalWP se necessario, quindi esegui di nuovo "
                "RIPRENDI-GENZONE-V9.cmd; non reinstallare e non creare post a mano."
            ) from check_exc
        if current and confirm(current):
            print("RECOVERED AFTER TIMEOUT", slug, "ID", current["id"])
            return current
        raise RuntimeError(
            "Risposta WordPress incerta per " + slug +
            ". Nessun tentativo di creazione duplicato. "
            "Riesegui RIPRENDI-GENZONE-V9.cmd dopo aver controllato LocalWP."
        ) from exc
    try:
        current = fetch_post(wp, slug)
    except Exception as check_exc:
        raise RuntimeError(
            "WordPress ha confermato il salvataggio, ma la rilettura è fallita: " +
            slug + ". Riesegui soltanto RIPRENDI-GENZONE-V9.cmd."
        ) from check_exc
    if not current or not confirm(current):
        raise RuntimeError(
            "La verifica del post appena salvato non corrisponde: " + slug +
            ". Non eseguo modifiche ulteriori."
        )
    return current


def resume(wp, docs, *, apply=False, ask=input, state_path=STATE_PATH):
    assert_local(wp)
    manifest = load(MANIFEST)
    state = read_state(state_path)
    if set(docs) != set(CATEGORY_TREE):
        raise RuntimeError("Ten curated article IDs expected.")
    rows = []
    for ident, article in docs.items():
        slug = slugify(ident)
        current = fetch_post(wp, slug)
        ensure_title(current, article["headline"], slug)
        cp = state.get(ident, {})
        if cp and current:
            if cp.get("wp_id") != current.get("id"):
                raise RuntimeError("Saved ID mismatch, no overwrite: " + slug)
            if cp.get("checksum") and cp["checksum"] != digest(current):
                # A previous request can time out after WordPress committed.
                # The only exception is a pending write whose marker appears.
                expected = cp.get("pending")
                if not (expected == "phase1" and is_v9_post(current) or
                        expected == "phase2" and is_phase2(current)):
                    raise RuntimeError(
                        "Il post " + slug + " è stato modificato dopo il precedente "
                        "checkpoint: non sovrascrivo le modifiche manuali.")
        rows.append((ident, article, current))
        status = current["status"] if current else "assente"
        print("CHECK", slug, "ID", current.get("id") if current else "-", status)
    if not apply:
        print("CONTROLLO SOLTANTO: nessun nuovo post o pagina modificato.")
        return 0
    if ask("Scrivi RIPRENDI SOLO LOCALWP per completare le pubblicazioni mancanti: ").strip() != "RIPRENDI SOLO LOCALWP":
        print("Annullato; nessuna modifica WordPress.")
        return 0
    backup([row[2] for row in rows if row[2]], "genzone-v9-resume-before")
    assignments = prepare_categories(wp)
    library = find_local_media(wp)
    staged = []
    for ident, original, current in rows:
        article = prepare_article_media(original, manifest, library, wp)
        article["category"] = CATEGORY_TREE[ident][0]
        issues = check(article, load(ROOT / "config/content_policy.json"))
        if issues:
            raise RuntimeError("Article validation failed " + ident + ": " + "; ".join(issues))
        staged.append((ident, article, current))
    create_pages(wp)

    # Phase 1: skip all four already-updated articles if the WordPress
    # categories, cover, v9 marker and published status are confirmed.
    final_posts = {}
    for ident, article, previous in staged:
        slug = slugify(ident)
        data = {
            "title": article["headline"],
            "slug": slug,
            "excerpt": article["excerpt"],
            "content": build_content({**article, "recommendations": None}, wp)
                       + local_ui(article),
            "status": "publish",
            "categories": assignments[ident],
            "featured_media": article["photo"].get("wp_media_id", 0),
        }
        # Refresh before writing: first run may have timed out AFTER commit.
        current = fetch_post(wp, slug)
        ensure_title(current, article["headline"], slug)
        if current and verified_stage1(current, data):
            print("SKIP ALREADY PUBLISHED V9", ident, "ID", current["id"])
        else:
            refuse_media_regression(current, data["content"], data["featured_media"])
            if current and current.get("status") == "publish" and not is_v9_post(current):
                # Older published v8 posts may be updated by v9, but never
                # overwrite a newly-added unrelated published post.
                if ident not in manifest["photos"]:
                    raise RuntimeError("Published non-v9 post is not ours: " + ident)
            if current and state.get(ident, {}).get("phase") == "phase2":
                raise RuntimeError("Unexpected regression on synced article " + ident)
            checkpoint = state.get(ident, {})
            checkpoint["pending"] = "phase1"
            checkpoint["wp_id"] = current.get("id") if current else None
            state[ident] = checkpoint
            save_state(state, state_path)
            route = "posts/" + str(current["id"]) if current else "posts"
            current = submit_and_confirm(
                wp, slug, route, data, lambda post: verified_stage1(post, data))
            print("LOCAL PUBLISHED / UPDATED", ident, "ID", current["id"])
        final_posts[ident] = current
        state[ident] = {"wp_id": current["id"],
                        "phase": "phase1" if not is_phase2(current) else "phase2",
                        "checksum": digest(current)}
        save_state(state, state_path)

    # Phase 2: now all 10 are public in the local preview and
    # the internal "Leggi anche" cards can resolve every target.
    for ident, article, _ in staged:
        slug = slugify(ident)
        current = fetch_post(wp, slug)
        if not current or current.get("id") != final_posts[ident]["id"]:
            raise RuntimeError("Unexpected missing post in related-links phase " + ident)
        cp = state.get(ident, {})
        if cp.get("phase") == "phase2" and is_phase2(current):
            if cp.get("checksum") != digest(current):
                raise RuntimeError("Related-links post changed manually: " + ident)
            print("SKIP RELATED LINKS ALREADY SYNCED", ident)
            continue
        html_content = build_content(article, wp) + local_ui(article) + "\n" + PHASE2_MARKER
        refuse_media_regression(current, html_content, article["photo"].get("wp_media_id", 0))
        cp["pending"] = "phase2"
        cp["checksum"] = digest(current)
        state[ident] = cp
        save_state(state, state_path)
        result = submit_and_confirm(
            wp, slug, "posts/" + str(current["id"]),
            {"content": html_content, "status": "publish"},
            lambda post: post.get("id") == current["id"] and
                         post.get("status") == "publish" and is_phase2(post))
        state[ident] = {"wp_id": result["id"], "phase": "phase2",
                        "checksum": digest(result)}
        save_state(state, state_path)
        print("UPDATED RELATED LINKS", ident)

    print("SUCCESS: 10 articoli verificati e collegati sul SOLO LocalWP.")
    print("Homepage: ", wp.root.partition("/wp-json/")[0] + "/")
    print("Categorie:", wp.root.partition("/wp-json/")[0] + "/genzone-categorie/")
    print("Social:   ", wp.root.partition("/wp-json/")[0] + "/genzone-social/")
    print("Sondaggi: ", wp.root.partition("/wp-json/")[0] + "/genzone-sondaggi/")
    return 10


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--url", default=os.getenv("WP_URL"))
    parser.add_argument("--username", default=os.getenv("WP_USER"))
    parser.add_argument("--password", default=os.getenv("WP_APP_PASSWORD"))
    args = parser.parse_args()
    if not all((args.url, args.username, args.password)):
        raise RuntimeError("WordPress local URL, user or app password missing")
    wp = WordPress(args.url, args.username, args.password)
    wp.request_timeout = 75
    wp.confirm_identity()
    resume(wp, articles_to_show(), apply=args.apply)


if __name__ == "__main__":
    main()
