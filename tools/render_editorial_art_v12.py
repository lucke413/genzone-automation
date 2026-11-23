#!/usr/bin/env python3
"""Produce GENZONE's original, subject-labeled 16:9 PNG covers and inside illustrations.

These are ORIGINAL typography graphics, explicitly NOT press photography, cast
photos, social screenshots or official logos. Never use them to impersonate a
real photograph. Assets are pre-rendered in the GitHub Actions ZIP so Windows
does not need Pillow.
"""
import json
import math
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "assets" / "editorial_v12"
FILES = sorted((ROOT / "content/drafts").glob("*.json")) + \
        sorted((ROOT / "content/localwp_showcase_additions").glob("*.json")) + \
        sorted((ROOT / "content/localwp_stable_additions").glob("*.json"))
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

COLORS = [
    ("#270c42", "#f44dbe", "#d9fb5b"),
    ("#160d3b", "#ae55ff", "#ee52bb"),
    ("#1a163c", "#e155bd", "#d6f662"),
    ("#27113a", "#db43a4", "#99f4ff"),
    ("#151a3e", "#8a55eb", "#f3fb67"),
]


def font(n, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, n)


def short_lines(draw, text, f, limit, max_lines=4):
    words = text.split()
    lines = []
    current = ""
    for word in words:
        candidate = (current + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=f)[2] <= limit:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".") + "…"
    return lines


def hexrgb(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i+2], 16) for i in (0, 2, 4))


def poster(article, inside=False):
    id = article["id"]
    seed = sum((idx + 1) * ord(char) for idx, char in enumerate(id))
    back, hot, lime = COLORS[seed % len(COLORS)]
    w, h = (1200, 720) if not inside else (1180, 590)
    canvas = Image.new("RGB", (w, h), hexrgb(back))
    draw = ImageDraw.Draw(canvas)
    accent = hexrgb(hot)
    soft = tuple(int((a+b)/2) for a,b in zip(hexrgb(back), accent))
    lime_rgb = hexrgb(lime)

    # Artistic geometric background is editorial art, not documentary imagery.
    for i in range(22):
        x = (seed * 7 + i * 197) % (w + 400) - 200
        y = (seed * 11 + i * 137) % (h + 300) - 150
        radius = 55 + ((seed + i*37) % 155)
        color = soft if i % 3 else accent
        layer = Image.new("RGBA", (w, h), (0,0,0,0))
        ld = ImageDraw.Draw(layer)
        ld.ellipse((x-radius, y-radius, x+radius, y+radius),
                   fill=(*color, 18 if i % 2 else 30),
                   outline=(*lime_rgb, 34), width=2)
        canvas = Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    # Dark gradient-style editorial plate; keep enough contrast for headlines.
    draw.rounded_rectangle((45, 48, w-45, h-42), radius=32,
                           fill=(*hexrgb(back),), outline=hexrgb(hot), width=3)
    draw.rectangle((61, 72, 74, h-72), fill=lime_rgb)
    draw.text((100, 86), "GENZONE  /  MAGAZINE POP", font=font(23, True), fill=lime_rgb)
    draw.text((100, 135), str(article["category"]).upper(), font=font(19, True), fill=accent)
    if inside:
        headline = article["headline"]
        txt = "IN BREVE: " + headline
        fsize = 54 if len(txt) < 57 else 45 if len(txt) < 85 else 39
    else:
        txt = article["headline"]
        fsize = 64 if len(txt) < 64 else 53 if len(txt) < 100 else 45
    f = font(fsize, True)
    lines = short_lines(draw, txt, f, w - 228, 5 if inside else 6)
    line_h = fsize + 20
    y = 192 if not inside else 198
    for line in lines:
        draw.text((100, y), line, font=f, fill=(255, 255, 255),
                  stroke_width=1, stroke_fill=(30, 8, 53))
        y += line_h
    # Unique visual marker generated from article ID; no fake photographs.
    draw.line((100, h - 117, w - 120, h - 117), fill=accent, width=3)
    draw.text((100, h - 103),
              "GRAFICA REDAZIONALE ORIGINALE · NON È UNA FOTOGRAFIA",
              font=font(18, False), fill=(216, 206, 228))
    return canvas


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    ids = set()
    for file in FILES:
        article = json.loads(file.read_text(encoding="utf-8"))
        slug = article["id"]
        if slug in ids:
            raise RuntimeError("duplicate article id " + slug)
        ids.add(slug)
        for type in ("cover", "inline"):
            target = DEST / ("gz-v12-" + slug + "-" + type + ".png")
            poster(article, inside=(type == "inline")).save(target, optimize=True)
            print(target.name, target.stat().st_size)
    if len(ids) != 20:
        raise RuntimeError("Expected exactly 20 editorial IDs, got " + str(len(ids)))


if __name__ == "__main__":
    main()
