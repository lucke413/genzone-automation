"""Subject-pertinent original illustration cover (fix13, Luca 16/12/2026).

Covers must always be pertinent to the article: licensed repertory
photo first, declared AI illustration last resort, and -- when no AI
image model is configured -- this locally drawn original illustration
built around the article's actual subject. The old anonymous title
card is banned: the subject name and a category scene motif dominate
the cover, with the title and an honest illustration disclosure.
No external images, no fake photo claim.
"""
import base64, hashlib, io, re, unicodedata
W, H = 1200, 675
LABELS = {
"people-gossip": ("PEOPLE & GOSSIP", "#39204d", "#9b63b9", "#f6d2fb"),
"reality-talent": ("REALITY & TALENT", "#31204d", "#8560be", "#ffdcff"),
"cinema-tv": ("CINEMA & TV", "#253047", "#6486bb", "#e0e9ff"),
"musica": ("MUSICA", "#35234e", "#a06cc7", "#f5d6ff"),
"moda": ("MODA", "#40314e", "#bd86ac", "#ffe1eb"),
"beauty": ("BEAUTY", "#49304a", "#bc80ad", "#ffe6f4"),
"trend-viral": ("TREND & VIRAL", "#2d3f52", "#6a94ba", "#dcf6ff"),
"game-tech": ("GAME & TECH", "#213f45", "#71a7a5", "#ddfff0"),
"manga-libri": ("MANGA & LIBRI", "#403051", "#ac80bb", "#f4e3ff"),
"lifestyle": ("LIFESTYLE", "#34394c", "#8a9fb2", "#f1f8ff"),
"quiz-curiosita": ("QUIZ & CURIOSITA", "#3c3552", "#9f84bb", "#f7eeff"),
"amore-vita": ("AMORE & VITA", "#493047", "#bc80a4", "#ffe4ee")}

def font(size, bold=True):
    from PIL import ImageFont
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)

def wrap(draw, title, ft, width):
    lines = []; line = ""
    for word in title.split():
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=ft) <= width:
            line = trial; continue
        if line: lines.append(line)
        line = ""
        for ch in word:
            if line and draw.textlength(line + ch, font=ft) > width:
                lines.append(line); line = ""
            line += ch
    if line: lines.append(line)
    return lines

def subject_of(doc):
    """Actual subject named by the dossier, never a generic label."""
    product = doc.get("product") if isinstance(doc.get("product"), dict) else {}
    for value in [doc.get("photo_query")] + list(doc.get("photo_search_hints") or []) + list(doc.get("photo_queries") or []) + [doc.get("focus_keyword"), product.get("name")]:
        if isinstance(value, str) and 3 <= len(value.strip()) <= 60:
            return " ".join(value.split())
    title = " ".join(str(doc.get("title") or "").split())
    names = re.findall(r"\b[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}(?:\s+(?:[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}|de|di|della|De|Di|Della|Da|Lo|La|Le)){0,3}\b", title)
    if names:
        return max(names, key=len)
    # Never anonymous: content words of THIS title (e.g. "Jeans skinny
    # ritorno"), not a category label or a generic card.
    stop = set("come cosa ecco perche perché quando dove chi che del della delle degli dei nel nella con senza piu più nuovo nuova nuovi nuove arriva arrivano guida consigli tutto tutti".split())
    words = [w.strip(",:;!?()«»\"") for w in title.split()]
    content = [w for w in words if len(w) >= 3 and w.casefold() not in stop]
    return " ".join((content or words)[:4]) or title[:40]

def _motif(d, category, accent, light, seed):
    """Category scene drawn with primitives: stage, screen, note, heart..."""
    cx, cy = 905, 300
    for i in range(5):
        r = 150 - i * 26
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=accent, width=3)
    if category in ("musica", "reality-talent"):
        d.ellipse((cx - 70, cy + 40, cx - 10, cy + 95), fill=light)
        d.ellipse((cx + 30, cy + 25, cx + 90, cy + 80), fill=light)
        d.line((cx - 12, cy + 55, cx - 12, cy - 90), fill=light, width=10)
        d.line((cx + 88, cy + 40, cx + 88, cy - 105), fill=light, width=10)
        d.polygon([(cx - 12, cy - 90), (cx + 88, cy - 105), (cx + 88, cy - 60), (cx - 12, cy - 45)], fill=accent)
    elif category in ("cinema-tv", "trend-viral"):
        d.rounded_rectangle((cx - 110, cy - 80, cx + 110, cy + 70), radius=18, outline=light, width=10)
        d.polygon([(cx - 28, cy - 42), (cx - 28, cy + 32), (cx + 42, cy - 5)], fill=accent)
        d.line((cx - 60, cy + 105, cx + 60, cy + 105), fill=light, width=10)
    elif category in ("people-gossip", "amore-vita"):
        d.ellipse((cx - 85, cy - 80, cx - 5, cy), fill=accent)
        d.ellipse((cx + 5, cy - 80, cx + 85, cy), fill=accent)
        d.polygon([(cx - 78, cy - 25), (cx + 78, cy - 25), (cx, cy + 105)], fill=accent)
    elif category in ("moda", "beauty", "lifestyle"):
        d.polygon([(cx, cy - 110), (cx + 38, cy - 30), (cx + 115, cy - 25), (cx + 55, cy + 25),
                   (cx + 72, cy + 105), (cx, cy + 58), (cx - 72, cy + 105), (cx - 55, cy + 25),
                   (cx - 115, cy - 25), (cx - 38, cy - 30)], fill=accent, outline=light)
    elif category == "game-tech":
        d.rounded_rectangle((cx - 120, cy - 55, cx + 120, cy + 65), radius=55, outline=light, width=10)
        d.line((cx - 75, cy - 25, cx - 75, cy + 35), fill=light, width=12)
        d.line((cx - 105, cy + 5, cx - 45, cy + 5), fill=light, width=12)
        for dx, dy in ((55, -25), (88, 5), (55, 35), (22, 5)):
            d.ellipse((cx + dx - 13, cy + dy - 13, cx + dx + 13, cy + dy + 13), fill=accent)
    elif category == "manga-libri":
        d.polygon([(cx, cy - 90), (cx - 105, cy - 60), (cx - 105, cy + 85), (cx, cy + 55)], outline=light, width=8)
        d.polygon([(cx, cy - 90), (cx + 105, cy - 60), (cx + 105, cy + 85), (cx, cy + 55)], outline=light, width=8)
        d.line((cx, cy - 90, cx, cy + 55), fill=accent, width=8)
    else:
        d.text((cx, cy), "?", font=font(170), fill=accent, anchor="mm")
    for i in range(14):
        x = 80 + (seed[i] * 37) % 1040; y = 90 + (seed[i + 14] * 29) % 470
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=accent)

def render(doc, variant=0, focus=""):
    from PIL import Image, ImageDraw
    slug = doc["slug"]; title = " ".join(unicodedata.normalize("NFC", doc["title"]).split())
    category = doc["category_slug"]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or len(slug) > 145 \
            or not 12 <= len(title.encode("utf-8")) <= 200 or category not in LABELS:
        raise ValueError("Illustration dossier outside scope")
    label, bg, accent, light = LABELS[category]
    subject = (focus.strip()[:60] if isinstance(focus,str) and len(focus.strip())>=3 else subject_of(doc))
    seed = hashlib.sha256((slug + "\n" + title + "\n" + str(variant) + "\n" + focus).encode()).digest()
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    _motif(d, category, accent if variant % 2 == 0 else light, light if variant % 2 == 0 else accent, seed)
    d.rounded_rectangle((45, 45, 1155, 630), radius=30, outline=accent, width=2)
    d.text((106, 96), "GEN-ZONE", font=font(31), fill=light)
    d.text((1094, 100), label, font=font(21), fill=light, anchor="ra")
    # Subject first: the cover is about this story, not a generic card.
    for size in range(84, 30, -4):
        ft = font(size); lines = wrap(d, subject.upper(), ft, 640)
        if len(lines) <= 3 and len(lines) * int(size * 1.18) <= 250:
            break
    y = 170
    for line in lines:
        d.text((106, y), line, font=ft, fill="#ffffff"); y += int(size * 1.18)
    d.line((106, y + 14, 700, y + 14), fill=accent, width=4)
    for size in range(40, 22, -2):
        ft = font(size, bold=False); tlines = wrap(d, title, ft, 640)
        if len(tlines) * int(size * 1.3) <= 150:
            break
    y += 36
    for line in tlines[:4]:
        d.text((106, y), line, font=ft, fill=light); y += int(size * 1.3)
    d.line((106, 546, 1094, 546), fill=accent, width=2)
    d.text((106, 562), "ILLUSTRAZIONE EDITORIALE ORIGINALE  /  NON FOTO DELL'EVENTO",
           font=font(19, False), fill=light)
    d.text((1094, 562), seed.hex()[:8].upper(), font=font(19, False), fill=light, anchor="ra")
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=90, optimize=True, progressive=False)
    data = buf.getvalue()
    if not 10000 <= len(data) <= 900000:
        raise ValueError("Unexpected illustration cover size")
    return data

def upload_payload(doc):
    """AI bytes when declared/generated, else pertinent original illustration."""
    kind = doc.get("cover_kind") or "original_illustration"
    if kind == "ai_illustration" and doc.get("cover_image_base64"):
        data = base64.b64decode(doc["cover_image_base64"])
        if not 10000 <= len(data) <= 900000 or not data.startswith(b"\xff\xd8\xff"):
            raise ValueError("Declared AI cover bytes invalid")
    else:
        kind = "original_illustration"
        data = render(doc)
    return {"slug": doc["slug"], "title": doc["title"],
            "category_slug": doc["category_slug"], "media_kind": kind,
            "sha256": hashlib.sha256(data).hexdigest(),
            "content_base64": base64.b64encode(data).decode("ascii")}


def inside_illustration(doc, index, focus=""):
    """Declared pertinent inside illustration (fallback tier 3).

    Distinct bytes/identity per slot, subject + article title on the
    image, honest disclosure; alt/caption/credit travel with it.
    """
    subject = subject_of(doc)
    title = " ".join(str(doc.get("title") or "").split())
    label = (focus.strip() if isinstance(focus, str) and len(focus.strip()) >= 3 else subject)
    data = render(doc, variant=index, focus=label)
    alt = (f"Illustrazione editoriale originale GENZONE su {label} "
           f"per l'articolo «{title}» (non fotografia dell'evento)")
    return {
        "kind": "original_illustration",
        "slug": (doc["slug"][:130] + f"-inside-{index}"),
        "title": title,
        "category_slug": doc["category_slug"],
        "media_kind": "original_illustration",
        "alt": alt[:300],
        "caption": alt[:300],
        "credit": "Illustrazione editoriale originale GENZONE (non fotografia dell'evento)",
        "subject": subject,
        "sha256": hashlib.sha256(data).hexdigest(),
        "content_base64": base64.b64encode(data).decode("ascii"),
    }
