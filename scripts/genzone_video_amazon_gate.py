"""Video + Amazon gate for Gen Zone (23/12/2026, mandate Luca).

Video: every category (gossip, serie TV, reality, musica, creator,
moda/beauty, eventi, film), not only trailers. A video is embeddable
only from a verified official channel/account (programme, network,
artist, creator) with story pertinence. No fan/generic videos.

Amazon: box AND one inline hyperlink on the first natural exact-name
occurrence in the body, only for a product/work that is the subject or
cited in the sources. Existing affiliate tag is passed in from site
settings, never hardcoded/invented. No ASIN/price invented: search URL
for the exact cited name. rel sponsored, visible disclosure.
"""
import re
from html import escape, unescape
from urllib.parse import quote_plus, urlsplit, parse_qs

# Official channels by domain/category. Handle must match oEmbed author.
OFFICIAL_CHANNELS = {
    # reti / programmi
    "rai", "raiplay", "mediaset", "mediasetinfinity", "canale5", "italia1",
    "wittytv", "skyitalia", "skytg24", "nowtv", "discoveryitalia", "real time",
    "tv8", "nove", "la7", "paramountplusitalia", "disneyplusitalia",
    "netflixitalia", "netflix", "primevideoitalia", "primevideo",
    "appletv", "hbo", "max", "warnerbrositalia", "warnerbros",
    "universalpicturesitalia", "01distribution", "medusa film",
    "eagle pictures", "luckyred", "lucky red",
    # musica / eventi
    "vevo", "sanremo rai", "festivaldisanremo", "eurovision song contest",
    "rockinroma", "live nation italia",
}
CATEGORY_QUERIES = {
    "film": ["{s} trailer ufficiale", "{s} clip ufficiale"],
    "serie_tv": ["{s} trailer ufficiale", "{s} clip puntata ufficiale"],
    "reality": ["{s} clip ufficiale puntata", "{s} video ufficiale programma"],
    "gossip": ["{s} intervista ufficiale", "{s} video ufficiale"],
    "musica": ["{s} video ufficiale", "{s} esibizione live ufficiale"],
    "creator": ["{s} video ufficiale canale", "{s} reel ufficiale"],
    "moda_beauty": ["{s} video ufficiale brand", "{s} backstage ufficiale"],
    "eventi": ["{s} video ufficiale evento", "{s} diretta ufficiale"],
}
STOP = set("video official ufficiale trailer youtube della delle degli come cosa sulla nella the and for with stagione puntata clip intervista".split())

def words(s):
    return {x for x in re.findall(r"[a-z0-9]{3,}", unescape(s or "").casefold()) if x not in STOP}

def build_queries(subject, category):
    templates = CATEGORY_QUERIES.get(category, CATEGORY_QUERIES["gossip"])
    return [t.format(s=subject.strip()) for t in templates if subject.strip()]

def channel_is_official(author_name, author_url="", registry=None):
    reg = registry if registry is not None else OFFICIAL_CHANNELS
    name = (author_name or "").strip().casefold().lstrip("@")
    handle = urlsplit(author_url or "").path.strip("/").casefold().lstrip("@")
    return name in reg or handle in reg or any(
        r and (r in name or r in handle) for r in reg if len(r) >= 5)

def story_match(video_title, article_title):
    shared = words(video_title) & words(article_title)
    return len(shared) >= 2 or any(len(t) >= 6 for t in shared)

def verify_video(candidate, article_title, registry=None):
    """candidate: {url,title,author_name,author_url,evidence_url?}"""
    if not candidate or not candidate.get("url"):
        return None
    if not channel_is_official(candidate.get("author_name",""),
                               candidate.get("author_url",""), registry):
        return None
    if not story_match(candidate.get("title",""), article_title):
        return None
    return {**candidate, "official_account_verified": True,
            "story_match_verified": True}

# ---------- Amazon inline ----------
DISCLOSURE = ("Questo articolo contiene un link affiliato Amazon: "
              "se acquisti tramite il link, Gen Zone può ricevere una commissione, "
              "senza costi aggiuntivi per te.")

def amazon_search_url(exact_name, tag, creator="", category=""):
    if not exact_name or not tag:
        return ""
    query = " ".join(x.strip() for x in (creator, exact_name, category) if x and x.strip())
    return "https://www.amazon.it/s?k=" + quote_plus(query) + "&tag=" + quote_plus(tag.strip())

GENERIC_PRODUCT_NAMES = {
    "stai ascoltando", "now playing", "play queue", "coda di riproduzione",
    "approfondisci", "tema dell'articolo", "prodotto", "accessori",
}
CATEGORIES = {"cd","vinile","singolo","album","dvd","blu-ray","libro","romanzo",
    "manga","fumetto","videogioco","gioco","film","serie tv","cofanetto",
    "scarpe","scarpe da basket","sneakers","abbigliamento","accessori moda"}

def _norm(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", unescape(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s.casefold()).strip()

def product_query(product):
    return " ".join(str(product.get(k) or "").strip()
                    for k in ("creator", "name", "category")).strip()

def exact_match(product):
    if product.get("exact_available") is False or product.get("search_match") is False:
        return False
    titles = product.get("search_titles") or []
    if titles:
        creator, name = _norm(product.get("creator")), _norm(product.get("name"))
        return any(creator in _norm(t) and name in _norm(t) for t in titles)
    return True

def generic_query(product):
    brand = str(product.get("brand") or product.get("creator") or "").strip()
    category = str(product.get("generic_category") or "").strip()
    if not category and _norm(product.get("category")) in {"scarpe", "scarpe da basket", "sneakers"}:
        category = "scarpe"
    return " ".join(x for x in (category, brand) if x).strip()

def effective_query(product):
    return product_query(product) if exact_match(product) else generic_query(product)

def display_label(product):
    return str(product.get("name") or "").strip() if exact_match(product) else generic_query(product)

def product_description(product):
    desc = str(product.get("description") or "").strip()
    if len(desc) >= 40:
        return desc
    if not exact_match(product):
        return f"Scopri una selezione di {generic_query(product)} su Amazon e confronta modelli e disponibilità."
    return (f"{product.get('creator','')} — {product.get('name','')} "
            f"({product.get('category','')}): verifica edizione, formato e disponibilità su Amazon prima dell'acquisto.")

def product_eligible(product, title, body, source_texts=()):
    """Strict 30/12: creator+exact title+category, cited in sources/body,
    never a tangential phrase or a name only in the final paragraph."""
    if not isinstance(product, dict):
        return False
    name = str(product.get("name") or "").strip()
    creator = str(product.get("creator") or "").strip()
    category = str(product.get("category") or "").strip()
    if len(name) < 3 or len(creator) < 2 or _norm(category) not in {_norm(c) for c in CATEGORIES}:
        return False
    if _norm(name) in GENERIC_PRODUCT_NAMES:
        return False
    body_n, name_n = _norm(body), _norm(name)
    if name_n not in body_n:
        return False
    # Tangential: name appears only in last 15% / final paragraph.
    paras = [ _norm(x) for x in re.split(r"\n\s*\n|<p\b[^>]*>", body or "") if _norm(x) ]
    if len(paras)>1 and name_n in paras[-1] and all(name_n not in x for x in paras[:-1]):
        if _norm(name) not in _norm(title):
            return False
    relevance = str(product.get("relevance") or "").strip()
    in_title = name_n in _norm(title)
    in_sources = any(name_n in _norm(t) and _norm(creator) in _norm(t) for t in source_texts)
    evidence = str(product.get("source_evidence") or "").strip()
    return bool(in_title or in_sources or
                (relevance in ("subject_work", "cited_in_source") and len(evidence) >= 20))

def inject_inline_link(body_html, product, tag, title="", source_texts=()):
    """First natural exact occurrence in a paragraph -> one inline link.

    Returns (html, injected_bool). Never links headings, existing links,
    generic words; never duplicates if an Amazon link already exists.
    """
    if not product_eligible(product, title, re.sub(r"<[^>]+>", " ", body_html or ""), source_texts):
        return body_html, False
    if "amazon." in (body_html or ""):
        return body_html, False
    url = amazon_search_url(effective_query(product), tag)
    if not url:
        return body_html, False
    name = product["name"].strip() if exact_match(product) else str(product.get("brand") or product.get("creator") or "").strip()
    pattern = re.compile(r"(?<![\w>])(" + re.escape(name) + r")(?![\w<])", re.I)
    parts = re.split(r"(<p\b[^>]*>.*?</p>)", body_html or "", flags=re.I | re.S)
    for i, part in enumerate(parts):
        if not part.lower().startswith("<p"):
            continue
        inner = re.sub(r"^<p\b[^>]*>|</p>$", "", part, flags=re.I)
        if "<a " in inner.lower() or "<h" in inner.lower():
            continue
        m = pattern.search(inner)
        if not m:
            continue
        link = ('<a class="gz-amazon-inline" href="' + escape(url, quote=True) +
                '" rel="sponsored nofollow noopener" target="_blank">' +
                escape(m.group(1)) + "</a>")
        parts[i] = part[:part.lower().find(inner[:10].lower()) if inner else 0] if False else \
            re.sub(r"(<p\b[^>]*>)", r"\1", part, count=1)
        # rebuild paragraph safely
        open_tag = re.match(r"<p\b[^>]*>", part, re.I).group(0)
        parts[i] = open_tag + inner[:m.start()] + link + inner[m.end():] + "</p>"
        html = "".join(parts)
        if "link affiliato Amazon" not in html:
            html += '<p class="gz-amazon-disclosure"><small>' + escape(DISCLOSURE) + "</small></p>"
        return html, True
    return body_html, False

def inject_mid_article_box(body_html, product, tag, title="", source_texts=()):
    """Box after the paragraph citing the product (mid-article), described.
    Returns (html, injected). No forced final reference paragraph."""
    if not product_eligible(product, title, re.sub(r"<[^>]+>", " ", body_html or ""), source_texts):
        return body_html, False
    if "gz-amazon-box" in (body_html or ""):
        return body_html, False
    url = amazon_search_url(effective_query(product), tag)
    if not url:
        return body_html, False
    box = (
      '<aside class="gz-amazon-box" data-gz-amazon="specific" '
      'aria-label="Pubblicità">'
      '<span class="gz-amazon-kicker">Pubblicità</span>'
      f'<h2>{escape(display_label(product))}</h2>'
      f'<p>{escape(product_description(product))}</p>'
      f'<p><a class="gz-amazon-box-link" href="{escape(url, quote=True)}" '
      'rel="nofollow sponsored noopener noreferrer" target="_blank">'
      f'Cerca {escape(display_label(product))} su Amazon \u2197</a> '
      '<small>(link affiliato)</small></p>'
      f'<p class="gz-amazon-disclosure"><small>{escape(DISCLOSURE)}</small></p></aside>')
    parts = re.split(r"(<p\b[^>]*>.*?</p>)", body_html or "", flags=re.I | re.S)
    paras = [i for i, x in enumerate(parts) if x.lower().startswith("<p")]
    if not paras:
        return body_html, False
    name_n = _norm(product["name"])
    target = None
    for idx, i in enumerate(paras):
        if name_n in _norm(re.sub(r"<[^>]+>", " ", parts[i])) and idx < len(paras) - 1:
            target = i; break
    if target is None:
        target = paras[max(0, len(paras)//2 - 1)]
    parts.insert(target + 1, box)
    return "".join(parts), True

# ---------- Post-publish audit ----------
def audit_article(html, product=None, title="", source_texts=()):
    h = html or ""
    videos = len(re.findall(r"youtube-nocookie\.com/embed|youtube\.com/watch\?v=|tiktok\.com/@[^\"']+/video/|instagram\.com/(?:p|reel)/", h))
    amazon = re.findall(r'href="([^"]*amazon\.[^"]*)"', h)
    inline = [a for a in amazon if "gz-amazon-inline" in h[max(0, h.find(a)-120):h.find(a)+len(a)+10]]
    box = bool(re.search(r"gz183-auto-affiliate|gz_amazon_pick|gz-amazon-box", h))
    disclosure = "link affiliato" in h.casefold() or "affiliate" in h.casefold()
    rel_ok = all("sponsored" in h[max(0, h.find(a)-200):h.find(a)+len(a)+200] for a in amazon) if amazon else True
    eligible = product_eligible(product, title, re.sub(r"<[^>]+>", " ", h), source_texts) if product else False
    problems = []
    if eligible and not amazon:
        problems.append("amazon_missing_for_cited_product")
    if eligible and amazon and not inline:
        problems.append("amazon_inline_missing")
    if amazon and not disclosure:
        problems.append("amazon_disclosure_missing")
    if amazon and not rel_ok:
        problems.append("amazon_rel_sponsored_missing")
    if len(amazon) > 2:
        problems.append("amazon_too_many_links")
    if box:
        pos = re.search(r"gz-amazon-box|gz183-auto-affiliate", h)
        if pos and len(h) and not (0.15 <= pos.start()/len(h) <= 0.85):
            problems.append("amazon_box_not_mid_article")
        if "Pubblicità" not in h:
            problems.append("amazon_box_missing_advertising_heading")
        if re.search(r"box a metà articolo|IL PRODOTTO CITATO|prodotto citato", h, re.I):
            problems.append("amazon_box_internal_text_visible")
    if re.search(r"Crea la tua Moda|gz183-lookbook|lookbook-shopping", h, re.I):
        problems.append("amazon_generic_sidebar_present")
    if amazon and eligible:
        q = effective_query(product)
        if not any(quote_plus(q).casefold() in a.casefold() or
                   all(_norm(t) in _norm(a) for t in q.split()) for a in amazon):
            problems.append("amazon_query_not_precise")
    return {"videos": videos, "amazon_links": len(amazon), "amazon_box": box,
            "amazon_inline": len(inline), "disclosure": disclosure,
            "product_eligible": eligible, "problems": problems,
            "shareable": not problems, "ok": not problems}

CATEGORY_MAP = {
    "cinema-tv": "serie_tv", "reality-talent": "reality",
    "people-gossip": "gossip", "musica": "musica",
    "trend-viral": "creator", "moda": "moda_beauty",
    "beauty": "moda_beauty", "game-tech": "eventi",
    "lifestyle": "gossip", "manga-libri": "film",
    "amore-vita": "gossip", "quiz-curiosita": "eventi",
}
def category_for(category_slug, title=""):
    if category_slug in ("reality-talent",):
        return "reality"
    t = (title or "").casefold()
    if any(k in t for k in ("film", "trailer", "cinema")):
        return "film"
    if any(k in t for k in ("serie", "stagione", "episodio", "puntata")):
        return "serie_tv" if "reality" not in t else "reality"
    return CATEGORY_MAP.get(category_slug or "", "gossip")

def subject_for(doc):
    product = doc.get("product") or {}
    if isinstance(product, dict) and product.get("name"):
        return product["name"]
    for key in ("subject", "photo_query"):
        if doc.get(key):
            return str(doc[key])[:80]
    title = re.split(r"[:|–—-]", doc.get("title", ""))[0].strip()
    return title[:80]
