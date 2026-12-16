"""Fix10 media enrichment gates (Luca, 16/12/2026).

Pure, testable helpers shared by editorial approval and the publisher:
- promote only fully verified social candidates to embeds (never invent
  URLs, accounts or verification flags);
- validate the specific product named by the article for the Amazon
  affiliate box (name/brand/model only: no price, no ASIN, no URL);
- split licensed photo specs into cover + inside photos (repertorio
  first, editorial graphic only as last resort elsewhere in the chain).
"""
import re
from urllib.parse import urlsplit

SOCIAL_PATTERNS = {
    "instagram": ({"instagram.com", "www.instagram.com"},
                  re.compile(r"^/(p|reel|tv)/[A-Za-z0-9_-]{6,30}/?$")),
    "tiktok": ({"tiktok.com", "www.tiktok.com"},
               re.compile(r"^/@[A-Za-z0-9._]{2,45}/video/[0-9]{14,25}/?$")),
    "youtube": ({"youtube.com", "www.youtube.com"},
                re.compile(r"^/watch$")),
}
MAX_SOCIAL_EMBEDS = 2
MAX_INSIDE_PHOTOS = 3
_SENSITIVE = re.compile(
    r"\b(?:lutt[oi]|morte|morto|morta|malatti\w*|suicid\w*|violenz\w*|"
    r"abuso|truff\w*|arrest\w*|incident\w*|diagnos\w*|dipendenz\w*|"
    r"dieta|dimagr\w*|minoren\w*|infortun\w*|ricover\w*)\b", re.I)


def canonical_social(provider, url):
    """Canonical embed URL or '' when provider/host/path do not match."""
    if provider not in SOCIAL_PATTERNS or not isinstance(url, str):
        return ""
    try:
        u = urlsplit(url)
    except ValueError:
        return ""
    hosts, pattern = SOCIAL_PATTERNS[provider]
    if (u.scheme != "https" or u.hostname not in hosts or u.username
            or u.password or u.port not in (None, 443) or u.fragment):
        return ""
    if provider == "youtube":
        from urllib.parse import parse_qs
        v = parse_qs(u.query).get("v", [""])[0]
        if u.path != "/watch":
            # Embed/shorts forms of the SAME video canonicalize to watch;
            # the ID is copied, never invented.
            m = re.fullmatch(r"/(?:embed|shorts)/([A-Za-z0-9_-]{11})/?", u.path)
            v = m[1] if m else ""
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", v):
            return ""
        return "https://www.youtube.com/watch?v=" + v
    # Tracking query strings (igsh, utm_*, _t) do not change the post:
    # strip them and keep only the canonical path.
    if not pattern.fullmatch(u.path):
        return ""
    if provider == "instagram":
        return "https://www.instagram.com" + u.path.rstrip("/") + "/"
    return "https://www.tiktok.com" + u.path.rstrip("/")


def promote_social_candidates(candidates, approved_source_urls, title=""):
    """Return embeds only for candidates already fully verified upstream.

    A candidate is promoted iff it carries all three verification flags,
    an account handle, an evidence URL that is one of the approved
    dossier sources, and a canonical provider URL. Unverified
    candidates stay candidates: the publisher discovery re-verifies
    them from the first-party source pages. Max 2, distinct URLs.
    """
    approved = {u for u in (approved_source_urls or []) if isinstance(u, str)}
    out, seen = [], set()
    for c in candidates or []:
        if len(out) >= MAX_SOCIAL_EMBEDS:
            break
        if not isinstance(c, dict):
            continue
        if not all(c.get(k) is True for k in ("official_account_verified",
                                              "story_match_verified",
                                              "public_post_verified")):
            continue
        url = canonical_social(c.get("provider"), c.get("url", ""))
        account = c.get("account") or ""
        evidence = c.get("evidence_url") or ""
        if not url or url in seen:
            continue
        if evidence not in approved:
            # Fix13: evidence on a first-party/reputable-secondary page
            # also counts; unknown hosts never do.
            try:
                from genzone_auto_approval import SOURCE_CATEGORIES, SECONDARY_SOURCES
                from genzone_gemini_editorial import host as _host
                if _host(evidence) not in set(SOURCE_CATEGORIES) | SECONDARY_SOURCES:
                    continue
            except Exception:
                continue
        if c["provider"] == "tiktok" and not account:
            account = "@" + url.split("/video/")[0].rsplit("/@", 1)[-1]
        if not re.fullmatch(r"@[A-Za-z0-9._]{2,45}", account):
            continue
        if c["provider"] == "tiktok":
            user = url.split("/video/")[0].rsplit("/@", 1)[-1]
            if account.casefold() != "@" + user.casefold():
                continue
        label = (c.get("title") or "").strip()
        if not 10 <= len(label) <= 160:
            label = ((title or "Contenuto ufficiale") +
                     " — post ufficiale " + account)[:150]
        if len(label) < 10:
            continue
        seen.add(url)
        out.append({"provider": c["provider"], "url": url, "title": label,
                    "account": account, "evidence_url": evidence,
                    "official_account_verified": True,
                    "story_match_verified": True,
                    "public_post_verified": True})
    return out


def _norm(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").casefold()).strip()


def validate_product(product, title="", body="", source_texts=()):
    """Specific product named in the article, or None.

    Only name/brand/model/category survive: price, ASIN and URLs are
    dropped by construction. The product name must actually occur in
    the title/body or in a retrieved source text; sensitive topics
    never carry an affiliate box.
    """
    if not isinstance(product, dict):
        return None
    name = " ".join(str(product.get("name") or "").split())
    brand = " ".join(str(product.get("brand") or "").split())
    model = " ".join(str(product.get("model") or "").split())
    category = " ".join(str(product.get("category") or "").split())
    if not 3 <= len(name) <= 80 or re.search(r"https?://|[<>€$£]", name):
        return None
    if len(brand) > 40 or len(model) > 40 or len(category) > 40:
        return None
    if any(re.search(r"https?://|[<>€$£]", x) for x in (brand, model, category)):
        return None
    if _SENSITIVE.search(title or "") or _SENSITIVE.search(name):
        return None
    haystack = _norm(" ".join([title or "", body or ""] +
                              [t or "" for t in source_texts]))
    tokens = [t for t in _norm(name).split() if len(t) > 2]
    words = set(haystack.split())
    # Fix13: product must be named in article/sources; a majority of its
    # distinctive tokens present is enough (no invented product/price).
    if not tokens or sum(t in words for t in tokens) * 2 < len(tokens):
        return None
    out = {"name": name}
    if brand:
        out["brand"] = brand
    if model:
        out["model"] = model
    if category:
        out["category"] = category
    term = name if _norm(name).startswith(_norm(brand)) and brand else \
        " ".join(x for x in (brand, model, name) if x)
    out["search_term"] = " ".join(dict.fromkeys(term.split())).strip()[:130]
    return out


def split_photo_specs(specs):
    """(cover_spec, inside_specs): first licensed photo is the cover,
    the next up to 3 distinct ones go inside the article."""
    seen, clean = set(), []
    for spec in specs or []:
        if not isinstance(spec, dict):
            continue
        key = (spec.get("commons_title") or "").casefold()
        if not key or key in seen:
            continue
        seen.add(key)
        clean.append(spec)
    if not clean:
        return None, []
    return clean[0], clean[1:1 + MAX_INSIDE_PHOTOS]


# --- Automatic Amazon product derivation (17/12) ---------------------------
# Only products EXPLICITLY named in the article text are derived: a
# "Nota shopping" naming, a known brand + model, or a quoted work with
# its type (album/libro/manga/videogioco). The result still passes
# validate_product(); price/ASIN/URL are never produced.
_BRANDS = {
    "Nike": "sneakers", "Adidas": "sneakers", "Puma": "sneakers",
    "New Balance": "sneakers", "Nintendo": "videogiochi",
    "PlayStation": "videogiochi", "Xbox": "videogiochi",
    "Apple": "tech", "Samsung": "tech", "Sony": "tech",
    "LEGO": "giochi", "Pantene": "capelli", "HEAD": "sport",
    "Wilson": "sport", "Babolat": "sport", "Dyson": "casa",
    "Kindle": "libri", "Pokemon": "giochi",
}
_MODEL_STOP = {"per", "con", "che", "del", "della", "dei", "in", "a",
               "e", "il", "la", "lo", "le", "un", "una", "su", "da",
               "torna", "tornano", "arriva", "arrivano", "esce",
               "lancia", "presenta", "annuncia", "vince", "contro"}

def _clean_name(name):
    return " ".join(str(name or "").strip(" .,;:!?()[]").split())

def derive_product(product, title="", body="", source_texts=()):
    """Validated explicit product, or one derived from explicit text."""
    out = validate_product(product, title, body, source_texts)
    # The WordPress engine renders the box only when the product name
    # occurs verbatim in title/body; a source-only name would store
    # meta that never renders, so fall through to text derivation.
    if out and _norm(out["name"]) in _norm(" ".join([title or "", body or ""])):
        return out
    text = " ".join([title or "", body or ""])
    if _SENSITIVE.search(title or ""):
        return None
    # 1) "Nota shopping ... c'e il/la/lo <Nome> ..." explicit naming.
    m = re.search(r"Nota shopping[^.]{0,120}?c['\u2019]\u00e8\s+(?:il|la|lo|le|gli)\s+"
                  r"([A-Z\u00c0-\u00de][^.,;]{2,70}?)(?=\s+(?:per|pensat|in formato|da \d)|[.,;]|$)",
                  text)
    if m:
        name = _clean_name(m[1])
        brand = next((b for b in _BRANDS
                      if name.casefold().startswith(b.casefold())), "")
        out = validate_product({"name": name, "brand": brand,
                                "category": _BRANDS.get(brand, "")},
                               title, body, source_texts)
        if out:
            return out
    # 2) Known brand + model tokens named in title/body.
    for brand, category in _BRANDS.items():
        m = re.search(r"\b" + re.escape(brand) +
                      r"\s+((?:[A-Z\u00c0-\u00de0-9][\w\u00c0-\u00ff'\u2019.-]*\s*){1,4})", text)
        if not m:
            continue
        model_words = []
        for w in m[1].split():
            if w.casefold().strip(".,;:") in _MODEL_STOP:
                break
            model_words.append(w.strip(".,;:!?()"))
        model = _clean_name(" ".join(model_words[:4]))
        if len(model) < 2 or not any(c.isalnum() for c in model):
            continue
        out = validate_product(
            {"name": brand + " " + model, "brand": brand,
             "model": model, "category": category},
            title, body, source_texts)
        if out:
            return out
    # 3) Quoted work with explicit type: album/libro/manga/videogioco.
    m = re.search(r"\b(album|libro|romanzo|manga|fumetto|videogioco|gioco)"
                  r"\b[^\u00ab\"\u201c]{0,40}[\u00ab\"\u201c]([^\u00bb\"\u201d]{3,60})[\u00bb\"\u201d]",
                  text, re.I)
    if m:
        out = validate_product({"name": _clean_name(m[2]),
                                "category": m[1].casefold()},
                               title, body, source_texts)
        if out:
            return out
    return None
