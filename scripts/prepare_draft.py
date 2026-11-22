#!/usr/bin/env python3
"""Create an offline review dossier. Never publishes."""
from __future__ import annotations

import argparse
from pathlib import Path
from check_story import read_story


def render(story: dict) -> str:
    lines = [
        f"# Gen-Zone Stories — {story['title']}",
        "",
        "**Stato:** BOZZA IN REVISIONE — NON PUBBLICARE",
        "",
        story["synopsis"],
        "",
    ]
    for number, panel in enumerate(story["panels"], 1):
        lines.extend([f"## Vignetta {number}", panel["scene"], ""])
        for balloon in panel["balloons"]:
            lines.append(f"- **{balloon['speaker']}:** {balloon['text']}")
        lines.append("")
    lines.extend([
        "## Checklist prima della pubblicazione", "",
        "- [ ] Balloon nitidi **dentro l'illustrazione**, senza sovrapposizioni CSS",
        "- [ ] Mini-storia con finale, personaggi coerenti e dialoghi corretti",
        "- [ ] Valutazione editoriale, sicurezza dei minori e diritti immagini",
        "- [ ] Test a 320, 390, 768 e 1440 px",
        "- [ ] Approvazione umana prima di qualsiasi pubblicazione", "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepara dossier editoriale locale, senza API")
    parser.add_argument("file", type=Path)
    parser.add_argument("--output", type=Path, default=Path("build"))
    args = parser.parse_args()
    story = read_story(args.file)
    args.output.mkdir(parents=True, exist_ok=True)
    dest = args.output / f"{story['id']}.md"
    dest.write_text(render(story), encoding="utf-8")
    print(f"Creato: {dest} (solo bozza; nessuna pubblicazione)")


if __name__ == "__main__":
    main()
