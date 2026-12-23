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

def amazon_search_url(exact_name, tag):
    if not exact_name or not tag:
        return ""
    return "https://www.amazon.it/s?k=" + quote_plus(exact_name.strip()) + "&tag=" + quote_plus(tag.strip())

def product_eligible(product, title, body, source_texts=()):
    """Subject/cited-in-sources only; tangential final paragraph rejected."""
    if not isinstance(product, dict) or not product.get("name"):
        return False
    name = product["name"].strip()
    if len(name) < 3 or name.casefold() not in (body or "").casefold():
        return False
    relevance = str(product.get("relevance") or "").strip()
    in_title = name.casefold() in (title or "").casefold()
    in_sources = any(name.casefold() in (t or "").casefold() for t in source_texts)
    return bool(in_title or in_sources or relevance in ("subject_work", "cited_in_source"))

def inject_inline_link(body_html, product, tag, title="", source_texts=()):
    """First natural exact occurrence in a paragraph -> one inline link.

    Returns (html, injected_bool). Never links headings, existing links,
    generic words; never duplicates if an Amazon link already exists.
    """
    if not product_eligible(product, title, re.sub(r"<[^>]+>", " ", body_html or ""), source_texts):
        return body_html, False
    if "amazon." in (body_html or ""):
        return body_html, False
    url = amazon_search_url(product["name"], tag)
    if not url:
        return body_html, False
    name = product["name"].strip()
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
    return {"videos": videos, "amazon_links": len(amazon), "amazon_box": box,
            "amazon_inline": len(inline), "disclosure": disclosure,
            "product_eligible": eligible, "problems": problems,
            "ok": not problems}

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
