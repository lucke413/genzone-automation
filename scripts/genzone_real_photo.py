"""Pertinent licensed repertory cover discovery (publisher boundary).

Luca law 16/12/2026: repertory first, declared illustration last
resort, never anonymous. Wider search (dossier hints, named people in
every category, archive variants); every candidate still needs an
admitted licence+credit, the exact subject phrase in Commons
metadata, metadata_relevant() pertinence and the homonym guard.
Logos/illustrations/posters OF THE SUBJECT are pertinent repertory;
screenshots/renders/AI files stay blocked. No EXIF requirement and
no visual claim: verification method is commons_exact_metadata.
"""
import json,re
from pathlib import Path
from genzone_photo_relevance import has_phrase,tokens,metadata_relevant,archive_queries
from genzone_image_audit import source_key
ROOT=Path(__file__).resolve().parents[1]
BLOCK=re.compile(r"\b(?:screenshot|screen capture|render|rendering|diagram|map|collage|ai.generated|artificial intelligence)\b",re.I)
ROLE_CONFLICT=re.compile(r"\b(?:footballer|football player|soccer|fußball|fussball|calciator[ei]|karlsruher|politician|politico)\b",re.I)
ARTEFACT=re.compile(r"\b(?:hydria|amphora|amphore|anfora|vaso|vase|pottery|ceramic[as]?|ceramica|archeolog\w*|archaeolog\w*|antichit[àa]|antiquities|pittore|painter|sculpture|scultura|ancient|a\.c\.|b\.c\.)\b",re.I)
TV_CONTEXT=re.compile(r"\b(?:televis\w*|tv|television|trasmissione|programma televisivo|tv show|talent show|reality show|dating show|witty\s*tv|mediaset|canale\s*5|maria de filippi|sky uno|xfactor)\b",re.I)
PROGRAM_PEOPLE={"masterchef":("Bruno Barbieri","Giorgio Locatelli","Antonino Cannavacciuolo","Chiara Pavan")}
PROGRAMS={"x factor":"X Factor Italy","amici 26":"Amici di Maria De Filippi","uomini e donne":"Uomini e Donne","grande fratello":"Grande Fratello Italia","gf vip":"Grande Fratello VIP","verissimo":"Verissimo Italia","masterchef":"MasterChef Italia","sanremo":"Festival di Sanremo"}
PRODUCTS=("spotify","puma speedcat","nike air bakin","playstation","nintendo switch","xbox","netflix","nike","adidas","puma","disney")
def context(doc):
    return doc["title"]+" "+" ".join(s.get("text","") for s in doc.get("sections",[]))
NEGATIVE_DOMAINS={
 "vehicle":re.compile(r"\b(?:automobile|automotive|car|auto|vehicle|veicolo|suv|sedan|hatchback|motorcycle|motocicletta|truck|camion|model year|concept car)\b",re.I),
 "animal":re.compile(r"\b(?:dog|cat|horse|bird|animal|cane|gatto|cavallo|uccello)\b",re.I),
 "landscape":re.compile(r"\b(?:landscape|panorama|mountain|beach|sunset|paesaggio|montagna|spiaggia|tramonto)\b",re.I),
 "sport":re.compile(r"\b(?:football|soccer|tennis|basketball|calcio|stadium|stadio)\b",re.I),
}
DOMAIN_CUES={
 "vehicle":re.compile(r"\b(?:automobile|automotive|car|auto|vehicle|veicolo|suv|sedan|motorcycle|motocicletta|truck|camion|motori)\b",re.I),
 "animal":re.compile(r"\b(?:dog|cat|horse|bird|animal|cane|gatto|cavallo|uccello|animali)\b",re.I),
 "landscape":re.compile(r"\b(?:landscape|panorama|mountain|beach|sunset|paesaggio|montagna|spiaggia|tramonto|viaggio|travel)\b",re.I),
 "sport":re.compile(r"\b(?:football|soccer|tennis|basketball|calcio|stadium|stadio|sport|partita|torneo)\b",re.I),
}
def negative_domain(row,doc):
    text=row.get("commons_title","")+" "+row.get("description","")
    doc_text=context(doc)+" "+doc.get("category_slug","")
    return any(pat.search(text) and not DOMAIN_CUES[name].search(doc_text) for name,pat in NEGATIVE_DOMAINS.items())
def curated(doc):
    # A missing/malformed bank must never abort media preflight
    # (before 17/12 it raised out of resolve()).
    try:
        entries=json.loads((ROOT/"config/real-photo-bank.json").read_text())["entries"]
    except (OSError,ValueError,KeyError,TypeError):
        return
    txt=context(doc)
    for entry in entries if isinstance(entries,list) else []:
        if not isinstance(entry,dict) or not has_phrase(doc["title"],entry.get("match","")):continue
        for row in entry.get("files",[]):
            if not isinstance(row,dict) or not row.get("title") or not row.get("alt"):continue
            if row.get("requires_text") and not has_phrase(txt,row["requires_text"]):continue
            yield row
# Names require both exact identification in Commons metadata and matching
# professional context. A name alone must never pass (especially homonyms).
PERSON_ROLES=tuple(re.compile(x,re.I) for x in (
    r"\b(?:ballerin[oaie]|dancer|danseur|danseuse|choreograph(?:er|y)|coreograf[oa]|danza)\b",
    r"\b(?:reality|concorrent[ei]|contestant|influencer|personaggio televisivo|television personality|tv personality|grande fratello|big brother)\b",
    r"\b(?:cantant[ei]|singer|musicist[ai]|musician|rapper|vocalist|compositor[ei])\b",
    r"\b(?:attor[ei]|attric[ei]|actor|actress|regista|film director)\b",
    r"\b(?:conduttric[ei]|conduttor[ei]|presenter|television host|tv host|presentator[ei])\b",
    r"\b(?:chef|cuoc[oaie]|giudice|judge|masterchef|cucina|kitchen|cooking)\b",
    r"\b(?:creator|youtuber|streamer|tiktoker|content creator)\b",
))
def person_queries(doc):
    # Every category: sport/lifestyle stories are where repertory exists.
    title=doc["title"]
    names=re.findall(r"\b[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}(?:\s+(?:[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}|de|di|della)){1,3}\b",title)
    excluded=tuple(PROGRAMS)+tuple(PROGRAMS.values())+PRODUCTS
    return list(dict.fromkeys(n for n in names if len(tokens(n))>=2 and not any(has_phrase(n,x) or has_phrase(x,n) for x in excluded)))[:4]
def search_terms(doc):
    title=doc["title"];out=[]
    for value in [doc.get("photo_query")]+list(doc.get("photo_search_hints") or [])+list(doc.get("photo_queries") or []):
        if isinstance(value,str) and 3<=len(value.strip())<=80 and not re.search(r"https?://|[<>]",value):
            out.append(" ".join(value.split()))
    out+=person_queries(doc)
    for phrase in PRODUCTS:
        if has_phrase(title,phrase):out.append(phrase)
    for phrase,q in PROGRAMS.items():
        if has_phrase(title,phrase):out.append(q)
    for phrase,people in PROGRAM_PEOPLE.items():
        if has_phrase(title,phrase):out+=list(people)
    if doc.get("focus_keyword"):out.append(str(doc["focus_keyword"]))
    base=list(dict.fromkeys(out))[:10]
    widened=archive_queries(title,"",base,doc.get("category_slug",""))
    return list(dict.fromkeys(base+widened))[:14]
def metadata_match(row,q,doc):
    title=row.get("commons_title","")
    desc=row.get("description","")
    if not desc or BLOCK.search(title+" "+desc) or negative_domain(row,doc):return False
    if re.search(r"\b(?:logo|logotype)\b",title+" "+desc,re.I) and q not in PROGRAMS.values():return False
    if ROLE_CONFLICT.search(title+" "+desc) and not ROLE_CONFLICT.search(context(doc)):return False
    program=next((x for x,v in PROGRAMS.items() if q==v and has_phrase(doc["title"],x)),None)
    if program:
        return (has_phrase(title+" "+desc,q)
                and bool(TV_CONTEXT.search(desc))
                and not ARTEFACT.search(title+" "+desc))
    if not has_phrase(title+" "+desc,q):return False
    # Exact model/product in title: brand-only metadata is not pertinent.
    for phrase in PRODUCTS:
        if phrase!=q and has_phrase(doc["title"],phrase) and has_phrase(phrase,q):
            if not has_phrase(title+" "+desc,phrase):return False
    # Named people: metadata must carry a professional role matching doc.
    if len(tokens(q))>=2 and q[:1].isupper():
        doc_roles=[r for r in PERSON_ROLES if r.search(context(doc))]
        if doc_roles and not any(r.search(desc) for r in doc_roles):return False
    return metadata_relevant(row,doc["title"],"",q)
def camera_metadata(title):
    # For autonomous search results, require camera EXIF on the original.
    from genzone_publish_pilot import fetch_json
    from urllib.parse import urlencode
    p={"action":"query","format":"json","prop":"imageinfo","iiprop":"metadata","titles":title}
    pages=fetch_json("https://commons.wikimedia.org/w/api.php?"+urlencode(p)).get("query",{}).get("pages",{})
    if len(pages)!=1:return False
    entries=(next(iter(pages.values())).get("imageinfo") or [{}])[0].get("metadata",[])
    names={str(x.get("name","")).casefold() for x in entries if isinstance(x,dict) and x.get("value")}
    return "model" in names and bool(names&{"exposuretime","datetimeoriginal","fnumber"})

# --- Tier 2: category-context repertory (Luca 17/12/2026) -------------
# Only after exact-subject search: a licensed photo of the article's
# concrete context (jeans/denim for a jeans story, runway for moda),
# declared illustrative in alt/caption, never claimed as the subject.
CATEGORY_CONTEXT={
 "moda":("jeans denim","fashion runway","clothing outfit","sneakers shoes"),
 "beauty":("makeup cosmetics","skincare","hair salon"),
 "musica":("live concert stage","singer microphone","music festival"),
 "cinema-tv":("film set cinema","television studio","red carpet premiere","professional kitchen chefs"),
 "reality-talent":("television studio","talent show stage","professional kitchen chefs","cooking competition kitchen"),
 "people-gossip":("red carpet portrait","celebrity interview"),
 "game-tech":("video game controller","smartphone","gaming console"),
 "manga-libri":("manga books","bookstore books","comic books"),
 "trend-viral":("smartphone social media","young people smartphone"),
 "lifestyle":("city life travel","home interior","healthy food"),
 "quiz-curiosita":("archive portrait","curiosity objects"),
 "amore-vita":("couple portrait","romantic couple"),
}
CONTEXT_STOP=set("come cosa ecco perche quando dove chi che del della delle degli nel nella con senza piu nuovo nuova nuovi nuove arriva guida consigli tutto tutti ritorno divide italia italy italiano italiana episodi episodio stagione puntata stasera oggi domani sky now streaming televisione tv show talent reality 2024 2025 2026 2027 2028 data date anno year young people department volo netflix disney gennaio dicembre".split())
SEMANTIC_CONTEXT=(
 (re.compile(r"\b(?:masterchef|cucina|chef|cuoc[oaie]|grembiule|ricetta|piatto|kitchen|cooking)\b",re.I),
  ("professional kitchen chefs","chef cooking kitchen","cooking competition kitchen")),
 (re.compile(r"\b(?:jeans|denim)\b",re.I),("jeans denim","denim clothing")),
 (re.compile(r"\b(?:concerto|musica|cantante|album|tour)\b",re.I),("live concert stage","singer microphone")),
 (re.compile(r"\b(?:film|cinema|serie|attrice|attore)\b",re.I),("film set cinema","red carpet premiere")),
 (re.compile(r"\b(?:smartphone|videogioco|gaming|console)\b",re.I),("video game controller","gaming console")),
)
def context_terms(doc):
    """Only concrete semantic contexts; never title years/countries/format words.

    Regression 17/12: MasterChef Italia 2027 -> term "2027" matched a car
    model-year photo. A context term must describe what the photo shows.
    """
    text=context(doc);out=[]
    for pat,terms in SEMANTIC_CONTEXT:
        if pat.search(text):out+=list(terms)
    out+=list(CATEGORY_CONTEXT.get(doc.get("category_slug",""),()))
    clean=[]
    for term in out:
        words=[w for w in re.findall(r"[a-zà-öø-ÿ]+",term.casefold()) if w not in CONTEXT_STOP]
        if len(words)>=2 and not any(w.isdecimal() for w in words):clean.append(term)
    return list(dict.fromkeys(clean))[:6]
def context_match(row,term,doc):
    title=row.get("commons_title","");desc=row.get("description","")
    if not desc or BLOCK.search(title+" "+desc) or negative_domain(row,doc):return False
    if ROLE_CONFLICT.search(title+" "+desc) and not ROLE_CONFLICT.search(context(doc)):return False
    words=[w for w in re.findall(r"[a-zà-öø-ÿ]+",term.casefold()) if w not in CONTEXT_STOP]
    if len(words)<2:return False
    metadata=(title+" "+desc).casefold()
    # Every concrete word must be evidenced; one shared generic token is
    # not pertinence (the 2027/car failure).
    return all(has_phrase(metadata,w) for w in words)

def photo_recency_key(row):
    """Recent subject/event photos first (Luca 17/12): newest year in
    Commons title/description wins; undated repertory last."""
    years=[int(y) for y in re.findall(r"\b(19\d\d|20\d\d)\b",(row.get("commons_title","")+" "+row.get("description","")))]
    return max(years) if years else 0
def recent_first(rows):
    return sorted(rows,key=photo_recency_key,reverse=True)
def resolve_many(doc,want=1,inventory=None,reserved=(),audit=None,deadline=None,role="cover"):
    """Up to `want` distinct licensed photos within ONE hard deadline.

    Tier 1 exact subject (curated bank + <=6 queries, one Commons lookup
    each, Openverse only when Commons returns nothing), tier 2 category
    context (<=4 queries, declared illustrative). Candidate attempts are
    capped; deadline expiry returns what was verified so far (possibly
    empty) so the caller degrades to a pertinent illustration instead
    of blocking the article/edition. No quoted-duplicate lookups.
    """
    from genzone_gemini_editorial import commons_pages,licensed_candidates,search_photos,openverse_commons_pages
    from genzone_publish_pilot import commons_file,download_photo
    from genzone_image_audit import archive_inventory,ensure_unused
    from genzone_media_budget import Deadline,COVER_SEARCH_S
    deadline=deadline or Deadline(COVER_SEARCH_S(),"photo:"+doc.get("slug",""))
    inv=archive_inventory() if inventory is None else inventory
    used={k for k,slugs in inv["used"].items() if set(slugs)-{doc["slug"]}}|set(reserved)
    tried=set();found=[];attempts=[0]
    def attempt(row,alt,method):
        key=source_key(row.get("commons_title",""))
        if not key or key in tried or key in used or len(found)>=want:return None
        if attempts[0]>=12 or deadline.expired(3):return None
        tried.add(key);attempts[0]+=1
        try:
            spec={k:row[k] for k in ("commons_title","credit","license","license_url")}
            spec.update(alt=alt[:300],filename=doc["slug"][:100]+f"-{role}-{len(found)+1}.jpg")
            photo=commons_file(spec,deadline=deadline);ensure_unused([photo],doc["slug"],inv)
            raw=download_photo(photo["image_url"],deadline=deadline)
            photo=dict(photo,caption=alt[:300],tier=method)
            if audit is not None:audit.append({"file":row["commons_title"],"license":row["license"],"source":photo["source_page"],"method":method,"alt":alt})
            print("REAL PHOTO VERIFIED:",doc["slug"],role,row["commons_title"],row["license"],method,flush=True)
            found.append((photo,raw));used.add(key)
            return photo,raw
        except (ValueError,OSError,RuntimeError,KeyError,TypeError) as exc:
            print("REAL PHOTO REJECTED:",doc["slug"],type(exc).__name__,flush=True)
            return None
    def scan(rows,matcher,alt_fn,method):
        for row in recent_first(rows)[:6]:
            if len(found)>=want or deadline.expired(3):return
            if matcher(row):attempt(row,alt_fn(),method)
    for entry in curated(doc):
        if len(found)>=want or deadline.expired(3):break
        try:rows=licensed_candidates(commons_pages("titles",[entry["title"]],deadline=deadline),set())
        except (ValueError,OSError,RuntimeError,KeyError):continue
        for row in rows:
            if source_key(row["commons_title"])==source_key(entry["title"]):
                attempt(row,entry["alt"],"curated_source_description")
    terms=search_terms(doc)
    for q in terms[:6]:
        if len(found)>=want or deadline.expired(3):break
        try:rows=search_photos(q,used|tried,deadline=deadline,openverse=False)
        except (ValueError,OSError,RuntimeError,KeyError):rows=[]
        scan(rows,lambda r,q=q:metadata_match(r,q,doc),
             lambda q=q:"Foto di repertorio: "+q+" (non necessariamente dell'evento)",
             "commons_exact_metadata")
        if len(found)<want and not rows and not deadline.expired(6):
            try:rows=licensed_candidates(openverse_commons_pages(q,deadline=deadline),used|tried)
            except (ValueError,OSError,RuntimeError,KeyError):rows=[]
            scan(rows,lambda r,q=q:metadata_match(r,q,doc),
                 lambda q=q:"Foto di repertorio: "+q+" (non necessariamente dell'evento)",
                 "commons_exact_metadata_openverse")
    if len(found)<want and not deadline.expired(3):
        for term in context_terms(doc)[:4]:
            if len(found)>=want or deadline.expired(3):break
            try:rows=search_photos(term,used|tried,deadline=deadline,openverse=False)
            except (ValueError,OSError,RuntimeError,KeyError):continue
            scan(rows,lambda r,t=term:context_match(r,t,doc),
                 lambda t=term:"Foto di repertorio illustrativa di contesto: "+t+" (non raffigura necessariamente il soggetto dell'articolo)",
                 "commons_category_context")
    if deadline.expired():
        print("PHOTO DEADLINE:",doc["slug"],role,"verified",len(found),"of",want,
              "checked",len(tried),flush=True)
    elif len(found)<want:
        print("NO REAL PHOTO:",doc["slug"],role,"verified",len(found),"of",want,
              "checked",len(tried),flush=True)
    return found

def resolve(doc,inventory=None,reserved=(),audit=None,deadline=None):
    found=resolve_many(doc,1,inventory,reserved,audit,deadline,role="cover")
    return found[0] if found else None
