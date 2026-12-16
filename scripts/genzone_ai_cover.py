"""Declared AI cover, last resort only (Luca 16/12/2026).

Order of covers: licensed pertinent repertory/current photo first; only
when none exists, a pertinent AI-generated illustration, explicitly
declared as AI in the article credits. Anonymous fallback graphics are
banned.

No image model is invented or hard-coded: generation runs only when the
operator configures GENZONE_AI_IMAGE_MODEL with a free model on the
existing FreeLLMAPI gateway (same base URL/key env as text). Each
generation counts as ONE request against the session budget (60/day
unchanged) and stops on terminal provider statuses. Without that
configuration the publisher renders a subject-pertinent original
illustration instead -- never an anonymous card, never a fake AI claim.
"""
import base64
import io
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

DISCLOSURE = "Immagine generata con intelligenza artificiale (illustrazione, non fotografia dell'evento)"

def configured_model():
    return os.environ.get("GENZONE_AI_IMAGE_MODEL", "").strip()

def cover_prompt(doc):
    """Pertinent prompt from verified dossier fields only.

    No real-person likeness, no logos, no text: an illustration of the
    subject/setting named by the article, never a fake event photo.
    """
    subject = (doc.get("photo_query") or "").strip()
    if not subject:
        hints = [q for q in doc.get("photo_search_hints") or [] if isinstance(q, str) and q.strip()]
        subject = hints[0].strip() if hints else ""
    title = " ".join(str(doc.get("title") or "").split())
    topic = subject or title
    category = str(doc.get("category_slug") or "").replace("-", " ")
    return (
        "Editorial illustration, vibrant pop magazine style, clearly an "
        "illustration and not a photograph. Subject: " + topic[:160] +
        ". Context: " + (category or "pop culture") +
        ". No real people, no faces of real persons, no logos, no brand "
        "marks, no text, no words, no watermark. Wide 16:9 composition."
    )

class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def _normalize_jpeg(raw):
    """1200x675 JPEG within Bridge limits, or None."""
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        return None
    if im.width < 600 or im.height < 300:
        return None
    im = im.resize((1200, 675))
    for quality in (88, 80, 72, 64):
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=quality, optimize=True)
        data = buf.getvalue()
        if 10000 <= len(data) <= 900000:
            return data
    return None

def generate_ai_cover(client, doc):
    """One budgeted generation; returns dossier fields or None.

    Counts against client.max_requests exactly like a text request and
    never retries terminal statuses (401/402/403/429 stop the session
    through client.blocked_status when available).
    """
    model = configured_model()
    base = os.environ.get("FREELLMAPI_BASE_URL", "").rstrip("/")
    key = os.environ.get("FREELLMAPI_API_KEY", "").strip()
    url = urlsplit(base)
    loopback = url.hostname in {"localhost", "127.0.0.1", "::1"}
    if not model or not key or not (url.scheme == "https" or (loopback and url.scheme == "http")) \
            or not url.hostname or url.username is not None or url.path != "/v1":
        return None
    if client is not None:
        if getattr(client, "blocked_status", None) is not None:
            return None
        if client.count >= client.max_requests:
            return None
        client.count += 1
        client.model_counts[model] = client.model_counts.get(model, 0) + 1
    prompt = cover_prompt(doc)
    payload = {"model": model, "prompt": prompt, "n": 1,
               "size": "1200x675", "response_format": "b64_json"}
    req = Request(base + "/images/generations",
                  data=json.dumps(payload).encode(),
                  headers={"Authorization": "Bearer " + key,
                           "Content-Type": "application/json"})
    try:
        with build_opener(_NoRedirect()).open(req, timeout=90) as r:
            raw = r.read(4_000_001)
        if len(raw) > 4_000_000:
            return None
        result = json.loads(raw)
        item = (result.get("data") or [{}])[0]
        encoded = item.get("b64_json") or ""
        if not re.fullmatch(r"[A-Za-z0-9+/=]+", encoded or ""):
            return None
        data = _normalize_jpeg(base64.b64decode(encoded))
    except HTTPError as exc:
        if exc.code in (401, 402, 403, 429) and client is not None:
            client.blocked_status = exc.code
        print("AI COVER STOPPED:", exc.code, flush=True)
        return None
    except (URLError, OSError, ValueError, TypeError, KeyError) as exc:
        print("AI COVER UNAVAILABLE:", type(exc).__name__, flush=True)
        return None
    if not data:
        return None
    print("AI COVER GENERATED:", doc.get("slug"), model, flush=True)
    return {"cover_kind": "ai_illustration", "cover_ai_model": model,
            "cover_prompt": prompt,
            "cover_image_base64": base64.b64encode(data).decode("ascii")}
