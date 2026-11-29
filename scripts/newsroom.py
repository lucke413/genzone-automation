"""Gen-Zone: raccolta RSS di sole segnalazioni editoriali, senza AI né WordPress.

Non salva corpi degli articoli, immagini o descrizioni dei feed. Le notizie
devono essere verificate e riscritte in modo originale prima della pubblicazione.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

MAX_FEED_BYTES = 2_000_000
MAX_AGE_HOURS = 96
MAX_SELECTION = 24
MAX_PER_CATEGORY = 5
MAX_HISTORY = 900

# Le keywords classificano *argomenti*, non verificano fatti.
TOPICS = {
    "Trend & Viral": ["virale", "tiktok", "trend", "creator", "influencer", "meme", "social", "challenge", "viral", "hashtag", "shorts"],
    "People & Gossip": ["gossip", "vip", "fidanzat", "coppia", "separazione", "celebrit", "uomini e donne", "grande fratello", "reality", "tronista", "frecciatine", "flirt", "temptation island"],
    "Musica": ["musica", "concerto", "cantante", "album", "brano", "sanremo", "rapper", "festival musicale", "canzone", "spotify", "singolo musicale", "x factor", "tour", "singolo", "esibizione"],
    "Cinema & TV": ["film", "cinema", "serie tv", "netflix", "attrice", "attore", "televisione", "fiction", "streaming", "regista", "prime video", "episodio", "puntata", "cast"],
    "Moda": ["moda", "sfilata", "streetwear", "sneaker", "fashion", "outfit", "stilista", "collezione moda", "abbigliamento", "fashion week", "jeans", "maternitywear", "look"],
    "Beauty": ["makeup", "make up", "trucco occhi", "trucco viso", "trucco labbra", "beauty", "skincare", "capelli", "cosmetici", "mascara", "manicure", "unghie", "profumo", "profumi"],
    "Lifestyle": ["design", "benessere", "viaggio", "viaggi", "ricetta", "cucina", "lifestyle", "arredamento", "interior designer", "tavolino", "universita", "psicologia", "studio", "casa"],
    "Amore & Vita": ["cyberbullismo", "bullismo", "amicizia", "scuola", "adolescent", "student", "relazione", "relazioni", "amore", "crush", "dating", "ghosting", "red flag", "appuntamento", "partner", "consenso", "oroscopo", "zodiaco"],
    "Game & Tech": ["videogioc", "gaming", "console", "nintendo", "playstation", "intelligenza artificiale", "smartphone", "tecnologia", "videogame", "app", "gioco", "giochi", "giocabile", "steam", "xbox", "gta"],
    "Manga & Libri": ["fumetto", "fumetti", "manga", "anime", "libro", "libri", "romanzo", "graphic novel", "cosplay", "light novel", "otaku"],
    "Quiz & Curiosità": ["quiz", "curiosita", "record insolito", "indovinello", "test di personalita", "lo sapevi", "scoperta scientifica", "rompicapo"],
}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def normalized(text: str) -> str:
    text = unicodedata.normalize("NFKD", html.unescape(text or "").casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def host_allowed(host: str, expected: str) -> bool:
    return host == expected or host == "www." + expected


def safe_http_url(url: str, expected_host: str | None = None) -> bool:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return False
    if expected_host and not host_allowed(parsed.hostname.casefold(), expected_host.casefold()):
        return False
    return True


def canonical_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return ""
    query = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
             if not (k.casefold().startswith("utm_") or k.casefold() in
                     {"fbclid", "gclid", "mc_cid", "mc_eid"})]
    host = parsed.hostname.casefold()
    if host.startswith("www."):
        host = host[4:]
    path = parsed.path.rstrip("/") or "/"
    if host == "newsroom.pinterest.com":
        path = re.sub(r"^/[a-z]{2}(?:-[a-z]{2})?/(?=news/)", "/", path)
    return urlunparse(("https", host, path,
                       "", urlencode(query), ""))


def stamp(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        dt = parsedate_to_datetime(raw)
    except (ValueError, TypeError, IndexError):
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def child_text(node: ET.Element, name: str) -> str:
    elem = node.find(name)
    return (elem.text or "").strip() if elem is not None else ""


def parse_rss(content: bytes, source: dict) -> list[dict]:
    if len(content) > MAX_FEED_BYTES:
        raise ValueError("RSS troppo grande")
    root = ET.fromstring(content)
    result: list[dict] = []
    if root.tag == "rss" or root.tag.endswith("}RDF"):
        entries = root.findall("./channel/item")
        if not entries:
            entries = root.findall(".//{http://purl.org/rss/1.0/}item")
        for item in entries[:source.get("max_items", 30)]:
            title = child_text(item, "title") or child_text(item, "{http://purl.org/rss/1.0/}title")
            link = child_text(item, "link") or child_text(item, "{http://purl.org/rss/1.0/}link")
            published = (child_text(item, "pubDate") or
                         child_text(item, "{http://purl.org/dc/elements/1.1/}date"))
            if title and link:
                result.append({"title": html.unescape(title), "url": link, "date": published})
    elif root.tag in ("{http://www.w3.org/2005/Atom}feed", "feed"):
        ns = "{http://www.w3.org/2005/Atom}" if root.tag.startswith("{") else ""
        for item in root.findall(f"{ns}entry")[:source.get("max_items", 30)]:
            title = child_text(item, f"{ns}title")
            links = item.findall(f"{ns}link")
            link = next((e.attrib.get("href", "") for e in links if e.attrib.get("rel", "alternate") == "alternate"), "")
            published = child_text(item, f"{ns}published") or child_text(item, f"{ns}updated")
            if title and link:
                result.append({"title": html.unescape(title), "url": link, "date": published})
    else:
        raise ValueError("Feed XML non riconosciuto")
    return result


def fetch_feed(source: dict, *, timeout: int = 15) -> bytes:
    url = source["url"]
    if not safe_http_url(url, source["site_host"]):
        raise ValueError("URL feed non autorizzato")
    req = Request(url, headers={"User-Agent": "GenZoneEditorialMonitor/0.1 (internal research; metadata only)",
                                "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"})
    with urlopen(req, timeout=timeout) as response:
        if not safe_http_url(response.geturl(), source["site_host"]):
            raise ValueError("Redirect feed verso dominio non autorizzato")
        data = response.read(MAX_FEED_BYTES + 1)
    if len(data) > MAX_FEED_BYTES:
        raise ValueError("Feed oltre il limite di 2 MB")
    return data


# Soltanto questi prefissi sono intenzionalmente usati come radici di parola.
# Es. "videogioc" corrisponde a "videogiochi", ma "app" NON deve
# corrispondere a "mappamondi" o "aggrappava".
STEM_KEYWORDS = {"fidanzat", "celebrit", "videogioc", "adolescent", "student"}


def matches_keyword(normalized_title: str, keyword: str) -> bool:
    """Match su parole intere/frasi o radici dichiarate, mai sottostringhe casuali."""
    title_words = normalized_title.split()
    phrase = normalized(keyword).split()
    if not title_words or not phrase:
        return False
    if len(phrase) > 1:
        return any(title_words[i:i + len(phrase)] == phrase
                   for i in range(len(title_words) - len(phrase) + 1))
    word = phrase[0]
    if word in STEM_KEYWORDS:
        return any(token.startswith(word) for token in title_words)
    return word in title_words


def is_generic_program_title(title: str) -> bool:
    """Scarta titoli generici di programmi TV privi di notizia specifica."""
    clean = normalized(title)
    return bool(re.fullmatch(
        r"(?:tg1|tg2|tg3) (?:libri|cultura|motori|storie|persone) del \d{1,2} \d{1,2} \d{4}",
        clean,
    ))


def category_for(title: str, default: str | None) -> tuple[str | None, int]:
    words = normalized(title)
    best, count = None, 0
    for category, keywords in TOPICS.items():
        matches = sum(1 for word in keywords if matches_keyword(words, word))
        if matches > count:
            best, count = category, matches
    if count:
        return best, count
    return (default, 1) if default in TOPICS else (None, 0)


def make_id(canonical: str) -> str:
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:20]


def deduplicate(items: list[dict], previous_ids: set[str], prefer_primary: bool=False) -> list[dict]:
    selected: list[dict] = []
    for item in sorted(items, key=lambda row: (not row.get("primary_source_candidate",False) if prefer_primary else False,-row["score"], row["id"])):
        if item["id"] in previous_ids:
            continue
        title = normalized(item["source_title"])
        if any(item["url_key"] == existing["url_key"] or
               (title and SequenceMatcher(None, title, normalized(existing["source_title"])).ratio() >= 0.91)
               for existing in selected):
            continue
        selected.append(item)
    return selected


def compile_queue(sources: list[tuple[dict, list[dict]]], previous: dict | None = None,
                  *, at: datetime | None = None, pool_limit: int = MAX_SELECTION,
                  per_category_limit: int = MAX_PER_CATEGORY,
                  research_mode: bool = False) -> tuple[list[dict], dict, dict]:
    at = at or now_utc()
    previous = previous if isinstance(previous, dict) else {}
    history = previous.get("seen", {})
    if not isinstance(history, dict):
        history = {}
    cutoff = at - timedelta(days=14)
    active: dict[str, str] = {}
    for key, dttext in history.items():
        dt = stamp(dttext) if isinstance(dttext, str) else None
        if dt and dt >= cutoff:
            active[key] = dt.isoformat()
    candidates = []
    dropped = {"old_or_undated": 0, "off_topic": 0, "generic_program": 0,
               "invalid_link": 0, "already_seen": 0}
    for src, entries in sources:
        for entry in entries:
            title = " ".join(html.unescape(entry.get("title", "")).split())[:240]
            link = entry.get("url", "").strip()
            if not safe_http_url(link, src["site_host"]):
                dropped["invalid_link"] += 1
                continue
            date = stamp(entry.get("date"))
            if not date or date > at + timedelta(hours=3) or date < at - timedelta(hours=MAX_AGE_HOURS):
                dropped["old_or_undated"] += 1
                continue
            if is_generic_program_title(title):
                dropped["generic_program"] += 1
                continue
            category, score = category_for(title, src.get("default_category"))
            if not category:
                dropped["off_topic"] += 1
                continue
            canon = canonical_url(link)
            id_ = make_id(canon)
            # In research mode, an investigated lead remains eligible until editorial
            # publication; "seen" does not mean published or rights-cleared.
            if not research_mode and id_ in active:
                dropped["already_seen"] += 1
                continue
            candidates.append({
                "id": id_, "source_title": title, "source_name": src["name"],
                "source_url": link, "url_key": canon, "published_at": date.isoformat(),
                "category": category, "score": score + max(0, int(72 - (at - date).total_seconds() / 3600) // 12),
                "primary_source_candidate":src.get("primary_candidate") is True,
                "source_default_category":src.get("default_category"),
                "editorial_status": "requires_human_review",
                "verification": ["Controllare la notizia sulla fonte originale",
                                 "Cercare conferma indipendente quando pertinente",
                                 "Verificare diritti e licenze di foto e video",
                                 "Scrivere testo originale, senza copiare la fonte",
                                 "Controllare privacy, minori, tono e accuratezza"]
            })
    uniques = deduplicate(candidates, set(), prefer_primary=research_mode)
    # Distribuzione a turni: prima una segnalazione per ogni rubrica disponibile,
    # poi il secondo giro, ecc. Non inventare una notizia per riempire categorie vuote.
    buckets: dict[str, list[dict]] = {category: [] for category in TOPICS}
    for item in uniques:
        buckets[item["category"]].append(item)
    queue: list[dict] = []
    per_category: dict[str, int] = {}
    for _ in range(per_category_limit):
        # Manteniamo la pertinenza: nel singolo giro i migliori score prima.
        available = sorted(
            [(category, items[0]["score"]) for category, items in buckets.items() if items],
            key=lambda pair: (-pair[1], pair[0]),
        )
        for category, _score in available:
            if len(queue) >= pool_limit:
                break
            item = buckets[category].pop(0)
            per_category[category] = per_category.get(category, 0) + 1
            item.pop("url_key")
            queue.append(item)
            if not research_mode:
                active[item["id"]] = at.isoformat()
        if len(queue) >= pool_limit or not available:
            break
    # Tratta ID storici come un insieme persistente, con pruning temporale.
    active = dict(sorted(active.items(), key=lambda pair: pair[1], reverse=True)[:MAX_HISTORY])
    report = {"generated_at": at.isoformat(), "fetched_sources": len(sources),
              "candidates": len(candidates), "selected": len(queue),
              "categories": per_category, "dropped": dropped,
              "research_mode": research_mode,
              "publishing": "DISABLED", "ai_calls": 0,
              "rights": "Solo metadati per ricerca interna; non ripubblicare fonti."}
    return queue, {"seen": active, "updated_at": at.isoformat()}, report


def markdown_report(queue: list[dict], report: dict) -> str:
    lines = ["# Gen-Zone — Segnalazioni da revisionare", "",
             "**Non sono articoli pronti alla pubblicazione.**",
             "Nessuna generazione AI e nessun invio a WordPress.", "",
             f"Raccolte: {report['selected']} segnalazioni.", ""]
    for item in queue:
        lines += [f"## [{item['category']}] {item['source_title']}",
                  f"- Fonte: {item['source_name']}",
                  f"- URL: {item['source_url']}",
                  f"- Data fonte: {item['published_at']}",
                  "- Da fare: verifica della notizia, dei diritti, dell'originalità e della rilevanza.",
                  ""]
    if not queue:
        lines.append("Nessuna segnalazione selezionata: controllare feed, date e criteri.")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Raccoglie RSS in dossier privati, senza pubblicare")
    parser.add_argument("--feeds", type=Path, default=Path("config/feeds.json"))
    parser.add_argument("--previous", type=Path, default=Path("previous/history.json"))
    parser.add_argument("--output", type=Path, default=Path("build/newsroom"))
    parser.add_argument("--pool-limit", type=int, default=MAX_SELECTION,
                        help="Collect more potential stories, without publishing")
    parser.add_argument("--per-category-limit", type=int, default=MAX_PER_CATEGORY)
    parser.add_argument("--research-mode", action="store_true",
        help="Keep all current unpublished research leads eligible on subsequent scans")
    args = parser.parse_args()
    if not 1 <= args.pool_limit <= 300 or not 1 <= args.per_category_limit <= 60:
        parser.error("pool limits out of supported range")
    cfg = json.loads(args.feeds.read_text(encoding="utf-8"))
    if not cfg.get("feeds"):
        raise SystemExit("Configurare almeno un feed.")
    from concurrent.futures import ThreadPoolExecutor
    sources, errors = [], []
    def collect(source):
        try:return source,parse_rss(fetch_feed(source),source),None
        except Exception as exc:return source,None,exc
    # At most four concurrent requests across independent feeds. Keep deterministic order.
    with ThreadPoolExecutor(max_workers=4) as executor:
        for source,parsed,exc in executor.map(collect,cfg["feeds"]):
            if exc is None:
                sources.append((source,parsed))
                print(f"[OK] {source['name']}: {len(parsed)} segnalazioni nel feed")
            else:
                errors.append({"source":source["name"],"error":str(exc)[:220]})
                print(f"[AVVISO] {source['name']}: {type(exc).__name__}: {str(exc)[:100]}",file=sys.stderr)
    previous = {}
    if args.previous.is_file():
        try:
            previous = json.loads(args.previous.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"[AVVISO] Storico precedente non leggibile: {exc}", file=sys.stderr)
    queue, history, report = compile_queue(sources, previous,
        pool_limit=args.pool_limit, per_category_limit=args.per_category_limit,
        research_mode=args.research_mode)
    report["source_errors"] = errors
    report["status"] = "ok" if sources else "no_feeds_available"
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "queue.json").write_text(json.dumps(queue, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.output / "history.json").write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.output / "da_revisionare.md").write_text(markdown_report(queue, report), encoding="utf-8")
    print(f"Selezionate {len(queue)} segnalazioni. Pubblicazione DISATTIVATA. Errori feed: {len(errors)}.")


if __name__ == "__main__":
    main()
