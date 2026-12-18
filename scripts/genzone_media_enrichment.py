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
import unicodedata
from urllib.parse import urlsplit

SOCIAL_PATTERNS = {
    "instagram": ({"instagram.com", "www.instagram.com"},
                  re.compile(r"^/(p|reels?|tv)/[A-Za-z0-9_-]{6,30}/?$")),
    "tiktok": ({"tiktok.com", "www.tiktok.com"},
               re.compile(r"^/@[A-Za-z0-9._]{2,45}/video/[0-9]{14,25}/?$")),
    "youtube": ({"youtube.com", "www.youtube.com", "m.youtube.com",
                 "music.youtube.com", "youtu.be",
                 "youtube-nocookie.com", "www.youtube-nocookie.com"},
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
        if u.hostname == "youtu.be":
            v = u.path.strip("/")
        elif u.path != "/watch":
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
        return "https://www.instagram.com" + \
            u.path.rstrip("/").replace("/reels/", "/reel/") + "/"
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
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", text.casefold()).strip()


# Categories that are works: the search term MUST carry creator/author
# (brand) + work name + category, never the bare work title. A bare
# one-word title is a mangled query (live case 17/12: album "Amateur"
# by Cesare Cremonini rendered as Amazon search k=Amateur).
_WORK_CATEGORIES = {"album", "libro", "romanzo", "manga", "fumetto",
                    "videogioco", "gioco", "film", "serie"}
_GENERIC_TOKENS = {"amateur", "live", "tour", "album", "libro", "romanzo",
                   "manga", "fumetto", "gioco", "videogioco", "film",
                   "bestseller", "nuovo", "nuova", "edizione", "speciale",
                   "forever", "official", "ufficiale", "collection"}


def _specific_search_term(name, brand, model, category):
    """Specific Amazon search term, or '' when it would be mangled.

    Rules (definitive, 18/12):
    - at least two tokens, never the bare product name alone when the
      name is a single token;
    - a work (album/libro/...) always carries its category, and a
      one-token work title also requires its creator/author (brand):
      "Cesare Cremonini Amateur album" yes, "Amateur"/"Amateur album" no;
    - tokens are copied verbatim from name/brand/model/category as
      cited in the article, deduplicated case-insensitively, and the
      130-char cap never cuts a token in half.
    """
    parts = []
    name_tokens = _norm(name).split()
    if not name_tokens:
        return ""
    cat = _norm(category)
    is_work = cat in _WORK_CATEGORIES
    if is_work and len(name_tokens) == 1 and not brand:
        return ""
    if len(name_tokens) == 1 and name_tokens[0] in _GENERIC_TOKENS \
            and not brand:
        return ""
    for chunk in (brand, model, name):
        for tok in str(chunk or "").split():
            if _norm(tok) and _norm(tok) not in [_norm(x) for x in parts]:
                parts.append(tok.strip(" .,;:!?()[]"))
    if is_work and cat not in [_norm(x) for x in parts]:
        parts.append(cat)
    elif category and not is_work and len(parts) < 2:
        parts.append(category.split()[0])
    if len(parts) < 2:
        return ""
    term = ""
    for tok in parts:
        cand = (term + " " + tok).strip()
        if len(cand) > 130:
            break
        term = cand
    # The full cited name must survive the cap, in order.
    if _norm(name) not in _norm(term):
        return ""
    return term


def validate_product(product, title="", body="", source_texts=()):
    """Specific product named in the article, or None.

    Only name/brand/model/category survive: price, ASIN and URLs are
    dropped by construction. Definitive rule (Luca, 18/12, Napoli case):
    the product name must occur EXACTLY and contiguously in the article
    BODY -- a majority of tokens, a title-only mention or a source-only
    mention is not a citation and produces NO box. Sensitive topics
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
    # Exact contiguous citation in the body, accent-insensitive.
    # "E molto semplice" scattered across sentences, or named only in
    # the title/a source, is not cited in the article: no box.
    if not _norm(name) or _norm(name) not in _norm(body or ""):
        return None
    out = {"name": name}
    if brand:
        out["brand"] = brand
    if model:
        out["model"] = model
    if category:
        out["category"] = category
    # If the cited name already starts with the brand, do not repeat it;
    # the category qualifier for works is added either way.
    if brand and _norm(name).startswith(_norm(brand)):
        # Brand/model already inside the cited name: name alone (plus
        # the work category) is the specific term, in cited order.
        term = _specific_search_term(name, brand, "", category) \
            if _norm(category) in _WORK_CATEGORIES else \
            _specific_search_term(name, "", "", category)
    else:
        term = _specific_search_term(name, brand, model, category)
    if not term:
        # No specific box is better than a mangled/generic query.
        return None
    out["search_term"] = term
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

_NAME_TOKEN = r"[A-Z\u00c0-\u00de][a-z\u00e0-\u00ff]+(?:['\u2019-][A-Z\u00c0-\u00de]?[a-z\u00e0-\u00ff]+)?"
_CREATOR_STOP = {"il", "la", "lo", "le", "gli", "un", "una", "the", "di",
                 "del", "della", "album", "libro", "romanzo", "manga",
                 "nuovo", "nuova", "tour", "live"}


def _creator_for_work(title, body, quote_span):
    """Creator/author explicitly tied to a quoted work, or ''.

    Only verbatim proper names from the article are used, in order:
    1. "album/libro ... di <Nome Cognome>" right after the quote;
    2. "<Nome Cognome>" subject of the sentence containing the quote;
    3. title subject "<Nome Cognome> <verbo> ..." when that name also
       occurs in the body (live case: title "Cesare Cremonini svela
       le date del tour...", body quotes the album "Amateur").
    Never a name invented from the work title itself.
    """
    start, end = quote_span
    after = body[end:end + 90]
    m = re.match(r"[^.]{0,40}?\bdi\s+(" + _NAME_TOKEN +
                 r"(?:\s+" + _NAME_TOKEN + r"){0,2})", after)
    if m and m[1].split()[0].casefold() not in _CREATOR_STOP:
        return _clean_name(m[1])
    sent_start = max(body.rfind(".", 0, start), body.rfind("!", 0, start),
                     body.rfind("?", 0, start)) + 1
    sentence = body[sent_start:start]
    names = re.findall(_NAME_TOKEN + r"(?:\s+" + _NAME_TOKEN + r"){1,2}",
                       sentence)
    names = [n for n in names
             if n.split()[0].casefold() not in _CREATOR_STOP]
    if names:
        return _clean_name(names[0])
    m = re.match(r"\s*(" + _NAME_TOKEN + r"(?:\s+" + _NAME_TOKEN +
                 r"){1,2})\s+[a-z\u00e0-\u00ff]", title or "")
    if m:
        cand = _clean_name(m[1])
        if cand.split()[0].casefold() not in _CREATOR_STOP and \
                _norm(cand.split()[-1]) in _norm(body).split():
            return cand
    return ""


def derive_product(product, title="", body="", source_texts=()):
    """Validated explicit product, or one derived from explicit text."""
    out = validate_product(product, title, body, source_texts)
    # Relevance gate (Napoli 18/12): an explicit product inserted only
    # in a final "approfondimento" paragraph added to create a box is
    # NOT inherent to the news (Napoli in ritiro -> book by the coach).
    # Accept an explicit product only with relevance evidence:
    #   - name in the title, or
    #   - name in a retrieved source text, or
    #   - product.relevance in {"subject_work", "cited_in_source"}
    #     asserted by the dossier preparer (the work/product IS the
    #     subject of the article, e.g. the album performed at the
    #     concert, the cookbook of the series in the headline story).
    # No evidence -> no product, and do NOT fall through to derivation
    # from the same tangential paragraph.
    if isinstance(product, dict) and product.get("name"):
        if not out:
            return None
        relevance = str(product.get("relevance") or "").strip()
        in_title = _norm(out["name"]) in _norm(title or "")
        in_sources = any(_norm(out["name"]) in _norm(t or "")
                         for t in source_texts)
        if in_title or in_sources or relevance in (
                "subject_work", "cited_in_source"):
            if relevance:
                out["relevance"] = relevance
            return out
        return None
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
    # 2) Known brand + model tokens named in title/body. Brand match is
    # case-insensitive; a model token must carry an uppercase letter or
    # a digit (iPhone, AirPods, S25, 17) so following prose verbs and
    # lowercase words never become a fake model.
    for brand, category in _BRANDS.items():
        m = re.search(r"\b" + re.escape(brand) +
                      r"\s+((?:[A-Za-z\u00c0-\u00ff0-9][\w\u00c0-\u00ff'\u2019.-]*\s*){1,4})",
                      text, re.I)
        if not m:
            continue
        model_words = []
        for w in m[1].split():
            w = w.strip(".,;:!?()")
            if w.casefold() in _MODEL_STOP:
                break
            if not any(c.isupper() or c.isdigit() for c in w):
                break
            model_words.append(w)
        model = _clean_name(" ".join(model_words[:4]))
        if len(model) < 2 or not any(c.isalnum() for c in model):
            continue
        out = validate_product(
            {"name": brand + " " + model, "brand": brand,
             "model": model, "category": category},
            title, body, source_texts)
        if out:
            return out
    # 3) Quoted work with explicit type, quoted in the BODY only
    # (never a title quote: the tour "Amatour" is not a product).
    # Both orders: album "Amateur" / "Una Storia Importante", il nuovo
    # album. The creator/author is attached as brand so the search
    # term is specific; a one-token work without creator is rejected
    # by validate_product instead of becoming a mangled query.
    body_text = body or ""
    patterns = [
        r"\b(album|libro|romanzo|manga|fumetto|videogioco|gioco)"
        r"\b[^\u00ab\"\u201c]{0,40}[\u00ab\"\u201c]([^\u00bb\"\u201d]{3,60})[\u00bb\"\u201d]",
        r"[\u00ab\"\u201c]([^\u00bb\"\u201d]{3,60})[\u00bb\"\u201d]"
        r"[^.]{0,40}?\b(album|libro|romanzo|manga|fumetto|videogioco)\b",
    ]
    for idx, pat in enumerate(patterns):
        for m in re.finditer(pat, body_text, re.I):
            category = (m[1] if idx == 0 else m[2]).casefold()
            name = _clean_name(m[2] if idx == 0 else m[1])
            creator = _creator_for_work(title, body_text, m.span())
            out = validate_product({"name": name, "brand": creator,
                                    "category": category},
                                   title, body, source_texts)
            if out:
                return out
    return None
