"""Pertinent licensed repertory cover discovery (publisher boundary).

Copertine-liberta 19/12/2026: wider freedom to FIND a pertinent photo
(subject / judges / cast named in the body / programme queries, more
queries scanned, recent-first, concrete semantic context with light
synonyms, event/festival context counts as professional context for a
named person), paired with hard out-of-domain blocks so freedom never
becomes absurdity: animals (incl. lizard/reptiles) and military
(incl. U.S. Army cooking competitions) are rejected in EVERY tier
unless the article itself is about that domain. No pertinent photo ->
empty result -> caller uses a declared pertinent illustration, never
an anonymous/generic cover.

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
 # 19/12: lizard inside a MasterChef article. The old list (dog/cat/
 # horse/bird) let every reptile/insect/fish through.
 "animal":re.compile(r"\b(?:dog|cat|horse|bird|animal|animals|wildlife|fauna|zoo|species|species|mammal|reptile|reptiles|lizard|lizards|gecko|chameleon|iguana|snake|serpent|frog|toad|turtle|tortoise|insect|spider|butterfly|bee|wasp|fish|shark|whale|dolphin|elephant|lion|tiger|bear|wolf|fox|monkey|ape|panda|koala|kangaroo|deer|rabbit|mouse|rat|pig|cow|sheep|goat|chicken|duck|owl|eagle|penguin|seal|otter|squirrel|hedgehog|cane|gatto|cavallo|uccello|animali|rettile|rettili|lucertola|lucertole|serpente|rana|tartaruga|insetto|ragno|farfalla|pesce|squalo|balena|delfino|elefante|leone|tigre|orso|lupo|volpe|scimmia|cervo|coniglio|topo|maiale|mucca|pecora|capra|gallina|anatra|gufo|aquila|pinguino)\b",re.I),
 "landscape":re.compile(r"\b(?:landscape|panorama|mountain|beach|sunset|paesaggio|montagna|spiaggia|tramonto)\b",re.I),
 "sport":re.compile(r"\b(?:football|soccer|tennis|basketball|calcio|stadium|stadio)\b",re.I),
 # 19/12: U.S. Army cooking competition covered MasterChef because
 # "cooking competition kitchen" matched every context word and no
 # military domain existed. Credit ("U.S. Army") is checked too.
 "military":re.compile(r"\b(?:u\.?s\.? army|us army|army|navy|air force|marine corps|marines|military|militar[ei]|soldier|soldiers|soldat[oi]|troops|truppe|esercito|marina militare|aeronautica militare|carabinieri|guardia di finanza|battalion|brigade|regiment|artillery|missile|warship|fighter jet|battle tank|military tank|military uniform|camouflage|combat|warfare|armed forces|forze armate|defense department|department of defense|pentagon|nato summit|nato alliance)\b",re.I),
}
# A domain is "in" only when the article is ABOUT it: cue in title /
# category / focus keyword, or a strong cue in the body. A passing body
# mention (pollo as an ingredient, "battaglia" as a metaphor) must not
# unblock animal/military photos for a cooking-show article.
DOMAIN_CUES={
 "vehicle":re.compile(r"\b(?:automobile|automotive|car|auto|vehicle|veicolo|suv|sedan|motorcycle|motocicletta|truck|camion|motori)\b",re.I),
 "animal":re.compile(r"\b(?:dog|cat|horse|bird|animal|animals|wildlife|fauna|zoo|species|reptile|lizard|snake|cane|gatto|cavallo|uccello|animali|rettile|lucertola|serpente|veterinari\w*)\b",re.I),
 "landscape":re.compile(r"\b(?:landscape|panorama|mountain|beach|sunset|paesaggio|montagna|spiaggia|tramonto|viaggio|travel)\b",re.I),
 "sport":re.compile(r"\b(?:football|soccer|tennis|basketball|calcio|stadium|stadio|sport|partita|torneo)\b",re.I),
 "military":re.compile(r"\b(?:army|navy|air force|military|soldier|soldiers|troops|esercito|militar[ei]|soldat[oi]|truppe|carabinieri|forze armate|armed forces|guerra|war|combat|mma|boxe|boxing)\b",re.I),
}
STRONG_BODY_CUES={
 "animal":re.compile(r"\b(?:animali|fauna|zoo|veterinari\w*|wildlife|specie animali)\b",re.I),
 "military":re.compile(r"\b(?:esercito|forze armate|armed forces|u\.?s\.? army|militari|soldati|truppe)\b",re.I),
}
def _domain_in_doc(name,doc):
    head=doc.get("title","")+" "+doc.get("category_slug","")+" "+str(doc.get("focus_keyword") or "")
    if DOMAIN_CUES[name].search(head):return True
    strong=STRONG_BODY_CUES.get(name)
    if strong and strong.search(context(doc)):return True
    # Legacy behaviour for vehicle/landscape/sport: body cue counts.
    return name not in STRONG_BODY_CUES and bool(DOMAIN_CUES[name].search(context(doc)))
PLACE_HOMONYM=re.compile(r"\b(?:village|town|hamlet|street|road|avenue|bridge|river|county|residential|suburb|municipality|comune|frazione|via|strada|ponte|fiume|paese|borgo)\b",re.I)
def negative_domain(row,doc):
    # Title + description + credit + categories: "U.S. Army" often lives
    # only in the credit, the species only in categories.
    text=" ".join(str(row.get(k) or "") for k in ("commons_title","description","credit","categories","alt"))
    if any(pat.search(text) and not _domain_in_doc(name,doc) for name,pat in NEGATIVE_DOMAINS.items()):return True
    # Audit 22/12: homonym places passed as the person (Garrison village
    # in Ireland for Garrison of Amici, a French street for Mastroianni).
    # When the subject is a named person, a place photo is never the
    # subject unless the metadata also confirms a professional role.
    if person_queries(doc) and PLACE_HOMONYM.search(text):
        desc=str(row.get("description") or "")
        if not any(role.search(desc) for role in PERSON_ROLES):return True
    return False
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
    r"\b(?:cantant[ei]|singer|musicist[ai]|musician|rapper|vocalist|compositor[ei]|comedian|comic[oaie])\b",
    r"\b(?:attor[ei]|attric[ei]|actor|actress|regista|film director)\b",
    r"\b(?:conduttric[ei]|conduttor[ei]|presenter|television host|tv host|presentator[ei])\b",
    r"\b(?:chef|cuoc[oaie]|giudice|judge|masterchef|cucina|kitchen|cooking)\b",
    r"\b(?:creator|youtuber|streamer|tiktoker|content creator)\b",
))
EVENT_CONTEXT=re.compile(r"\b(?:tiff|film festival|festival|premiere|red carpet|photocall|photo call|press conference|conferenza stampa|anteprima|photocall|backstage|on stage|live concert|concerto|award|awards|premio|premi)\b",re.I)
def person_queries(doc):
    # Every category: sport/lifestyle stories are where repertory exists.
    # 19/12 freedom: cast/judges named only in the BODY are queries too
    # (title names first), so a programme article can be covered by its
    # judges/cast even when the headline names only the show.
    excluded=tuple(PROGRAMS)+tuple(PROGRAMS.values())+PRODUCTS
    def names_in(text):
        found=re.findall(r"\b[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}(?:\s+(?:[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}|de|di|della|De|Di|Della|Da|Lo|La|Le)){1,3}\b",text or "")
        return [n for n in found if len(tokens(n))>=2 and not any(has_phrase(n,x) or has_phrase(x,n) for x in excluded)]
    title_names=names_in(doc["title"])
    # 30/12: single stage names (Zucchero, Irama) are subjects too;
    # without this the context tier covered Zucchero with Gabbani.
    if not title_names:
        for w in re.findall(r"\b[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{3,}\b",doc["title"]):
            if w.casefold() not in CONTEXT_STOP and not has_phrase(w,"Gen Zone"):
                title_names=[w];break
    body_names=[n for n in names_in(context(doc)) if n not in title_names]
    # Repeated body names are likelier cast than one-off mentions.
    body_text=context(doc)
    body_names.sort(key=lambda n:-body_text.count(n))
    return list(dict.fromkeys(title_names+body_names))[:6]
def search_terms(doc):
    title=doc["title"];hints=[]
    for value in [doc.get("photo_query")]+list(doc.get("photo_search_hints") or [])+list(doc.get("photo_queries") or []):
        if isinstance(value,str) and 3<=len(value.strip())<=80 and not re.search(r"https?://|[<>]",value):
            hints.append(" ".join(value.split()))
    # Subject first: people (title+cast), programme judges, programme,
    # then dossier hints, products, focus keyword.
    out=person_queries(doc)
    for phrase,people in PROGRAM_PEOPLE.items():
        if has_phrase(title,phrase) or has_phrase(context(doc),phrase):out+=list(people)
    for phrase,q in PROGRAMS.items():
        if has_phrase(title,phrase):out.append(q)
    out+=hints
    for phrase in PRODUCTS:
        if has_phrase(title,phrase):out.append(phrase)
    if doc.get("focus_keyword"):out.append(str(doc["focus_keyword"]))
    base=list(dict.fromkeys(out))[:12]
    widened=archive_queries(title,"",base,doc.get("category_slug",""))
    return list(dict.fromkeys(base+widened))[:18]
def metadata_match(row,q,doc):
    title=row.get("commons_title","")
    desc=row.get("description","")
    if BLOCK.search(title+" "+desc) or negative_domain(row,doc):return False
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
    # Named people: identity evidence, not mere mention (23/12: Massaro
    # captioned Amendola from a cast-list mention; exact De Sica file
    # rejected for lacking a role word). Title/categories/depicts is
    # identity and needs no role; mention-only never passes.
    if len(tokens(q))>=1 and q[:1].isupper() and q not in PROGRAMS.values():
        from genzone_image_gate import identity_evidence
        if not identity_evidence(row,q):return False
        # Homonym guard: stated profession conflicting with article roles.
        doc_roles=[r for r in PERSON_ROLES if r.search(context(doc))]
        stated=[r for r in PERSON_ROLES if r.search(desc)]
        if doc_roles and stated and not any(r in doc_roles for r in stated) and not EVENT_CONTEXT.search(desc):return False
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
 (re.compile(r"\b(?:teatro|palcoscenico|spettacolo|musical)\b",re.I),("theatre stage performance","actors theatre stage")),
 (re.compile(r"\b(?:festival|premiere|anteprima|red carpet|tappeto rosso)\b",re.I),("red carpet premiere","film festival photocall")),
 (re.compile(r"\b(?:studio televisivo|programma|conduttore|conduttrice|talk show)\b",re.I),("television studio presenter","tv studio audience")),
 (re.compile(r"\b(?:moda|sfilata|stilista|collezione)\b",re.I),("fashion runway model","fashion show runway")),
 (re.compile(r"\b(?:libro|romanzo|fumetto|manga|autore|autrice)\b",re.I),("bookstore books shelves","author book signing")),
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
    # Every concrete concept must be evidenced; one shared generic token
    # is not pertinence (the 2027/car failure). Light freedom: plural/
    # synonym variants of the SAME concept count (chef~chefs~cook,
    # kitchen~culinary), never a different domain.
    return all(any(has_phrase(metadata,v) for v in _word_variants(w)) for w in words)
_WORD_SYNONYMS={"chef":("chef","chefs","cook","cooks"),"chefs":("chef","chefs","cook","cooks"),
 "kitchen":("kitchen","kitchens","culinary"),"cooking":("cooking","cook","culinary"),
 "studio":("studio","studios"),"stage":("stage","stages"),"portrait":("portrait","portraits"),
 "concert":("concert","concerts"),"singer":("singer","singers","vocalist"),
 "model":("model","models"),"books":("book","books"),"book":("book","books"),
 "shoes":("shoe","shoes","sneakers"),"sneakers":("sneaker","sneakers","shoes")}
def _word_variants(word):
    variants=set(_WORD_SYNONYMS.get(word,(word,)))
    if word.endswith("s") and len(word)>3:variants.add(word[:-1])
    else:variants.add(word+"s")
    return variants

def photo_recency_key(row):
    """Recent subject/event photos first (Luca 17/12): newest year in
    Commons title/description wins; undated repertory last."""
    years=[int(y) for y in re.findall(r"\b(19\d\d|20\d\d)\b",(row.get("commons_title","")+" "+row.get("description","")))]
    return max(years) if years else 0
def recent_first(rows):
    return sorted(rows,key=photo_recency_key,reverse=True)
def resolve_many(doc,want=1,inventory=None,reserved=(),audit=None,deadline=None,role="cover"):
    """Up to `want` distinct licensed photos within ONE hard deadline.

    Tier 1 exact subject (curated bank + <=10 queries, one Commons lookup
    each, Openverse only when Commons returns nothing), tier 2 category
    context (<=6 queries, declared illustrative). Candidate attempts are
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
        if attempts[0]>=16 or deadline.expired(3):return None
        # Hard gate in EVERY tier incl. curated bank: out-of-domain
        # animal/military/vehicle/landscape/sport never reaches upload.
        if negative_domain(row,doc):
            print("REAL PHOTO DOMAIN BLOCK:",doc["slug"],role,row.get("commons_title",""),flush=True)
            return None
        tried.add(key);attempts[0]+=1
        try:
            spec={k:row[k] for k in ("commons_title","credit","license","license_url")}
            spec.update(alt=alt[:300],filename=doc["slug"][:100]+f"-{role}-{len(found)+1}.jpg")
            photo=commons_file(spec,deadline=deadline);ensure_unused([photo],doc["slug"],inv)
            raw=download_photo(photo["image_url"],deadline=deadline)
            from genzone_image_crop import crop_to_ratio
            raw=crop_to_ratio(raw,role)  # 16:9 cover, 4:3 internal, pre-upload
            photo=dict(photo,caption=alt[:300],tier=method)
            if audit is not None:audit.append({"file":row["commons_title"],"license":row["license"],"source":photo["source_page"],"method":method,"alt":alt})
            print("REAL PHOTO VERIFIED:",doc["slug"],role,row["commons_title"],row["license"],method,flush=True)
            found.append((photo,raw));used.add(key)
            return photo,raw
        except (ValueError,OSError,RuntimeError,KeyError,TypeError) as exc:
            print("REAL PHOTO REJECTED:",doc["slug"],type(exc).__name__,flush=True)
            return None
    def scan(rows,matcher,alt_fn,method):
        for row in recent_first(rows)[:8]:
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
    for q in terms[:10]:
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
    # Audit 22/12: generic category context (stage/red carpet/TV studio
    # with other people) must not fill internal slots when the subject
    # is a named person or programme: widen exact search to cast/people/
    # programme (tier 1) or publish fewer internal photos instead.
    subject_is_person_or_program=bool(person_queries(doc)) or any(has_phrase(doc["title"],k) for k in PROGRAMS)
    if role!="cover" and len(found)<want and not deadline.expired(3) and not subject_is_person_or_program:
        for term in context_terms(doc)[:6]:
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
