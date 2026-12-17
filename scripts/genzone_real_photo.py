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
PROGRAMS={"x factor":"X Factor Italy","amici 26":"Amici di Maria De Filippi","uomini e donne":"Uomini e Donne","grande fratello":"Grande Fratello Italia","gf vip":"Grande Fratello VIP","verissimo":"Verissimo Italia","masterchef":"MasterChef Italia","sanremo":"Festival di Sanremo"}
PRODUCTS=("spotify","puma speedcat","nike air bakin","playstation","nintendo switch","xbox","netflix","nike","adidas","puma","disney")
def context(doc):
    return doc["title"]+" "+" ".join(s.get("text","") for s in doc.get("sections",[]))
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
    if doc.get("focus_keyword"):out.append(str(doc["focus_keyword"]))
    base=list(dict.fromkeys(out))[:6]
    widened=archive_queries(title,"",base,doc.get("category_slug",""))
    return list(dict.fromkeys(base+widened))[:14]
def metadata_match(row,q,doc):
    title=row.get("commons_title","")
    desc=row.get("description","")
    if not desc or BLOCK.search(title+" "+desc):return False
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
def resolve(doc,inventory=None,reserved=(),audit=None):
    from genzone_gemini_editorial import commons_pages,licensed_candidates,search_photos,openverse_commons_pages
    from genzone_publish_pilot import commons_file,download_photo
    from genzone_image_audit import archive_inventory,ensure_unused
    inv=archive_inventory() if inventory is None else inventory
    used={k for k,slugs in inv["used"].items() if set(slugs)-{doc["slug"]}}|set(reserved)
    tried=set()
    def attempt(row,alt,method):
        key=source_key(row.get("commons_title",""))
        if not key or key in tried or key in used:return None
        tried.add(key)
        try:
            spec={k:row[k] for k in ("commons_title","credit","license","license_url")}
            spec.update(alt=alt,filename=doc["slug"][:110]+"-real-cover.jpg")
            photo=commons_file(spec);ensure_unused([photo],doc["slug"],inv)
            raw=download_photo(photo["image_url"])
            if audit is not None:audit.append({"file":row["commons_title"],"license":row["license"],"source":photo["source_page"],"method":method,"alt":alt})
            print("REAL COVER VERIFIED:",doc["slug"],row["commons_title"],row["license"],method,flush=True)
            return photo,raw
        except (ValueError,OSError,RuntimeError,KeyError,TypeError) as exc:
            print("REAL PHOTO REJECTED:",doc["slug"],type(exc).__name__,flush=True)
            return None
    for entry in curated(doc):
        try:rows=licensed_candidates(commons_pages("titles",[entry["title"]]),set())
        except (ValueError,OSError,RuntimeError,KeyError):continue
        for row in rows:
            if source_key(row["commons_title"])!=source_key(entry["title"]):continue
            result=attempt(row,entry["alt"],"curated_source_description")
            if result:return result
    for q in search_terms(doc):
        # Exclude already allocated photos before candidate truncation, then
        # try exact-phrase search and the independent Openverse index as needed.
        for lookup in (q,'"'+q+'"'):
            try:rows=search_photos(lookup,used|tried)
            except (ValueError,OSError,RuntimeError,KeyError):continue
            for row in rows:
                if not metadata_match(row,q,doc):continue
                result=attempt(row,"Foto di repertorio: "+q,"commons_exact_metadata")
                if result:return result
        try:rows=licensed_candidates(openverse_commons_pages(q),used|tried)
        except (ValueError,OSError,RuntimeError,KeyError):continue
        for row in rows:
            if not metadata_match(row,q,doc):continue
            result=attempt(row,"Foto di repertorio: "+q,"commons_exact_metadata")
            if result:return result
    print("NO REAL COVER:",doc["slug"],"checked",len(tried),"qualified file identities",flush=True)
    return None
