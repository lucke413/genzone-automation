"""Safely migrate original local drafts to unobtrusive in-text source links.

Only known exact phrases are changed, with .backup files written first.
The source dossier remains in each JSON; no automatic source appendix.
"""
import argparse
import json
from datetime import datetime
from pathlib import Path

from daily_issue import ROOT

REPLACEMENTS = {
    "samurai-jay-isobel-amici-coppia-maria-2026": [
        ("**Mediaset Infinity ne aveva scritto il 18 ottobre 2026**",
         "**Mediaset Infinity ne aveva scritto il 18 ottobre 2026** ([[source:0|leggi la notizia originale]])"),
        ("Secondo il resoconto pubblicato da Fanpage sulla puntata",
         "Secondo [[source:1|il resoconto pubblicato da Fanpage]] sulla puntata"),
    ],
    "sanremo-giovani-2026-finalisti": [
        ("La comunicazione ufficiale della Rai indica",
         "[[source:0|La comunicazione ufficiale della Rai]] indica"),
    ],
    "the-body-top10-netflix-novembre-2026": [
        ("Nell'aggiornamento di Tudum il debutto",
         "Nell'[[source:0|aggiornamento di Tudum]] il debutto"),
    ],
    "tiktok-per-te-come-funziona": [
        ("TikTok spiega che le raccomandazioni",
         "[[source:0|TikTok spiega]] che le raccomandazioni"),
    ],
}


def update_source_mentions(directory, apply=False):
    directory = Path(directory)
    results = {}
    for stem, replacements in REPLACEMENTS.items():
        path = directory / (stem + ".json")
        if not path.is_file():
            results[stem] = "absent"
            continue
        original = path.read_text(encoding="utf-8")
        article = json.loads(original)
        if article.get("id") != stem or not isinstance(article.get("body"), str):
            raise RuntimeError("Article mismatch; no changes for " + stem)
        body = article["body"]
        edits = 0
        for old, new in replacements:
            if new in body:
                continue
            if body.count(old) != 1:
                print("SKIP source reference: content changed manually:", stem)
                results[stem] = "manual-change"
                break
            body = body.replace(old, new)
            edits += 1
        else:
            if edits == 0:
                results[stem] = "already-updated"
                continue
            article["body"] = body
            if not apply:
                print("PREVIEW source reference update:", stem, edits)
                results[stem] = "preview"
                continue
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            backup = path.with_suffix(".json.backup-sources-" + stamp)
            backup.write_text(original, encoding="utf-8")
            path.write_text(json.dumps(article, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8")
            print("UPDATED source mentions:", stem, "backup:", backup)
            results[stem] = "updated"
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--drafts", default=str(ROOT / "content/drafts"))
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    update_source_mentions(args.drafts, apply=args.apply)


if __name__ == "__main__":
    main()
