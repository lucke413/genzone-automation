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
    # Subject-inspired icon, drawn from simple shapes in free space.
    # This is original editorial decoration, not a copied brand logo/photo.
    motif = article.get("editorial_art", {}).get("motif", "")
    if not motif:
        category = article["category"].lower()
        motif = ("screen" if "cinema" in category else "music" if "musica" in category
                 else "controller" if "tech" in category else "heart" if "amore" in category
                 else "play" if "viral" in category else "craft")
    cx, cy = w - 203, h - 207
    if y <= cy - 77 and not inside:
        draw.ellipse((cx-78, cy-78, cx+78, cy+78), outline=lime_rgb, width=7)
        draw.ellipse((cx-64, cy-64, cx+64, cy+64), outline=accent, width=3)
        if motif in ("music", "vinyl"):
            draw.ellipse((cx-47, cy-47, cx+47, cy+47), outline=lime_rgb, width=5)
            draw.ellipse((cx-12, cy-12, cx+12, cy+12), fill=lime_rgb)
            draw.arc((cx-35, cy-35, cx+35, cy+35), 30, 260, fill=accent, width=7)
        elif motif in ("shield", "screen"):
            draw.polygon([(cx,cy-45),(cx+40,cy-28),(cx+35,cy+18),
                          (cx,cy+50),(cx-35,cy+18),(cx-40,cy-28)],
                         outline=lime_rgb, width=7)
            draw.line((cx-19,cy, cx-4,cy+13, cx+25,cy-18),
                      fill=lime_rgb, width=7, joint="curve")
        elif motif in ("controller",):
            draw.rounded_rectangle((cx-52,cy-29,cx+52,cy+30),
                                   radius=22, outline=lime_rgb, width=7)
            draw.line((cx-27,cy-10,cx-27,cy+12), fill=lime_rgb, width=6)
            draw.line((cx-40,cy+1,cx-15,cy+1), fill=lime_rgb, width=6)
            draw.ellipse((cx+18,cy-12,cx+30,cy), fill=lime_rgb)
            draw.ellipse((cx+31,cy+4,cx+43,cy+16), fill=lime_rgb)
        elif motif in ("heart",):
            draw.ellipse((cx-47,cy-31,cx+2,cy+17), fill=lime_rgb)
            draw.ellipse((cx-2,cy-31,cx+47,cy+17), fill=lime_rgb)
            draw.polygon([(cx-47,cy-3),(cx+47,cy-3),(cx,cy+52)], fill=lime_rgb)
        elif motif in ("crown",):
            draw.polygon([(cx-47,cy-23),(cx-24,cy+5),(cx,cy-30),(cx+24,cy+5),
                          (cx+47,cy-23),(cx+37,cy+38),(cx-37,cy+38)], fill=lime_rgb)
        elif motif in ("food",):
            draw.arc((cx-45,cy-10,cx+45,cy+45),0,180,fill=lime_rgb,width=9)
            draw.line((cx-40,cy+20,cx+40,cy+20),fill=lime_rgb,width=8)
            for dx in (-20,0,20):
                draw.arc((cx+dx-12,cy-50,cx+dx+12,cy-10),90,250,fill=accent,width=5)
        elif motif in ("craft",):
            draw.polygon([(cx-43,cy-35),(cx+45,cy-35),(cx+45,cy+36),
                          (cx-43,cy+36)],outline=lime_rgb,width=7)
            draw.line((cx-27,cy+15,cx,cy-10,cx+25,cy+10),fill=lime_rgb,width=6)
        else:
            draw.polygon([(cx-30,cy-44),(cx+46,cy),(cx-30,cy+44)], fill=lime_rgb)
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
