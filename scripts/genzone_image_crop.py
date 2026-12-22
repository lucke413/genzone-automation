"""Crop before upload (Luca 19/12 smartphone proportions, audit 22/12).

Covers 16:9, internal photos 4:3. Never upload a raw vertical original:
phone rendering stretches/zooms it out of proportion. Crop is centred
horizontally and biased to the upper third vertically, where faces sit
in portrait repertory, instead of a blind centre crop that decapitates.
"""
import io

RATIOS = {"cover": (16, 9), "inside": (4, 3), "internal": (4, 3)}


def crop_to_ratio(raw, role="inside"):
    """Return JPEG bytes cropped to the role ratio; raw unchanged on failure."""
    ratio = RATIOS.get(role)
    if not ratio or not raw:
        return raw
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        return raw
    w, h = img.size
    target = ratio[0] / ratio[1]
    if abs(w / h - target) < 0.02:
        return raw
    if w / h > target:  # too wide: trim sides, keep centre
        new_w = int(h * target)
        x = (w - new_w) // 2
        box = (x, 0, x + new_w, h)
    else:  # too tall: trim height, keep upper third (faces)
        new_h = int(w / target)
        y = max(0, min(h - new_h, int((h - new_h) * 0.25)))
        box = (0, y, w, y + new_h)
    out = io.BytesIO()
    img.crop(box).save(out, "JPEG", quality=88)
    return out.getvalue()
