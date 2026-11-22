#!/usr/bin/env python3
"""Validate a Gen-Zone storyboard offline. No external requests or publishing."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = json.loads((ROOT / "config" / "editorial.json").read_text(encoding="utf-8"))


class InvalidStory(ValueError):
    pass


def validate(story: dict) -> None:
    if not isinstance(story, dict):
        raise InvalidStory("L'episodio deve essere un oggetto JSON.")
    for name in ("id", "title", "synopsis"):
        if not isinstance(story.get(name), str) or not story[name].strip():
            raise InvalidStory(f"Campo obbligatorio mancante: {name}")
    if story.get("status") not in RULES["allowed_statuses"]:
        raise InvalidStory("Stato episodio non valido.")
    artwork = story.get("artwork")
    if not isinstance(artwork, dict) or artwork.get("balloons_embedded_in_image") is not True:
        raise InvalidStory("I balloon devono essere nelle immagini finali.")
    panels = story.get("panels")
    if not isinstance(panels, list) or len(panels) != RULES["panels_per_episode"]:
        raise InvalidStory("Sono richieste esattamente 6 vignette.")
    for index, panel in enumerate(panels, start=1):
        if not isinstance(panel, dict) or not isinstance(panel.get("scene"), str) or not panel["scene"].strip():
            raise InvalidStory(f"Vignetta {index}: manca la descrizione della scena.")
        balloons = panel.get("balloons")
        if not isinstance(balloons, list) or not 1 <= len(balloons) <= RULES["max_balloons_per_panel"]:
            raise InvalidStory(f"Vignetta {index}: numero balloon non valido.")
        for balloon in balloons:
            if not isinstance(balloon, dict) or balloon.get("speaker") not in RULES["characters"]:
                raise InvalidStory(f"Vignetta {index}: personaggio non riconosciuto.")
            dialogue = balloon.get("text")
            if not isinstance(dialogue, str) or not dialogue.strip():
                raise InvalidStory(f"Vignetta {index}: dialogo vuoto.")
            if len(dialogue) > RULES["maximum_balloon_characters"]:
                raise InvalidStory(f"Vignetta {index}: dialogo troppo lungo per il balloon.")
    # Human editorial checks remain mandatory.


def read_story(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    validate(data)
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Controlla formato Gen-Zone Stories")
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    story = read_story(args.file)
    print(f"OK: {story['id']} — {len(story['panels'])} vignette, bozza valida")


if __name__ == "__main__":
    main()
