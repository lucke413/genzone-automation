#!/usr/bin/env python3
"""Read-only inventory of published articles. Signals are triage, never AdSense approval."""
import hashlib, json, re, sys, unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from genzone_site_audit import SITE, get, check_pages, inspect_homepage, check_ads_txt
from genzone_editorial_source_index import collect, fingerprint, plain
from genzone_publish_pilot import validate_pilot
from difflib import unified_diff
from newsroom import canonical_url

OUT=Path("build/genzone-adsense")
VOID={"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
SKIP_TAGS={"script","style","iframe","figure","aside","nav","footer","form","button","details","noscript","svg"}
SKIP_CLASSES=("gzbr-photo-credits","gzbr-editorial-sources","gzbr-social","gzbr-poll","gz18-","gz183-","gzmedia-","gzpop-","gz-poll","wp-block-embed","wp-block-image","genzone-licensed-photo","sharedaddy","related-post")
BLOCKS={"p","h2","h3","h4","li","blockquote"}

def clean(text):
    return " ".join(text.split())

def tokens(text):
    return re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",text).casefold())

class Body(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[];self.blocks=[];self.links=[];self.refs=[];self.current=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);classes=(a.get("class") or "").split()
        parent_skip=any(x[1] for x in self.stack)
        ref=any(x[2] for x in self.stack) or "gzbr-editorial-sources" in classes
        skip=parent_skip or tag in SKIP_TAGS or any(c.startswith(p) for c in classes for p in SKIP_CLASSES)
        if tag=="a" and (not skip or ref):
            u=a.get("href") or ""
            try:
                host=urlsplit(u).hostname
                if host and urlsplit(u).scheme in ("http","https") and host!=urlsplit(SITE).hostname:
                    (self.refs if ref else self.links).append(u)
            except ValueError:pass
        if tag in VOID:return
        self.stack.append((tag,skip,ref))
        if not skip and tag in BLOCKS and self.current is None:self.current=[len(self.stack),tag,[]]
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in VOID:self.handle_endtag(tag)
    def handle_data(self,data):
        if self.current and not any(x[1] for x in self.stack):self.current[2].append(data)
    def handle_endtag(self,tag):
        idx=next((i for i in range(len(self.stack)-1,-1,-1) if self.stack[i][0]==tag),None)
        if idx is None:return
        if self.current and idx<self.current[0]:
            _,kind,data=self.current
            body=clean("".join(data))
            if body:self.blocks.append((kind,body))
            self.current=None
        del self.stack[idx:]

def pages():
    seen=set()
    for page in range(1,21):
        _,data=get(SITE+"/wp-json/wp/v2/posts?"+urlencode({"per_page":50,"page":page,"status":"publish","_fields":"id,slug,link,title,content,date,modified,featured_media,author,categories"}),5_000_000)
        rows=json.loads(data)
        if not isinstance(rows,list):raise RuntimeError("Invalid WP response")
        for p in rows:
            if p["id"] in seen:raise RuntimeError("Duplicated inventory ID")
            seen.add(p["id"]);yield p
        if len(rows)<50:return
    raise RuntimeError("Inventory safety limit reached; audit incomplete")

def analyse(posts,archive):
    rows=[];paragraph_index=defaultdict(set);grams={}
    for p in posts:
        body=Body();body.feed(p.get("content",{}).get("rendered",""))
        words=tokens(" ".join(s for _,s in body.blocks))
        textblocks=[s for k,s in body.blocks if k in ("p","li","blockquote")]
        slug=p["slug"]; flags=[];actions=[]
        count=sum(len(tokens(s)) for s in textblocks)
        if count<260:
            flags.append("short_body_internal_threshold")
            actions.append("Valutare completezza: aggiungere solo approfondimento originale documentato, non testo riempitivo.")
        if len(textblocks)<3:
            flags.append("few_content_blocks")
            actions.append("Verificare che la pagina non sia costituita principalmente da widget o contenuti incorporati.")
        if not p.get("featured_media"):
            flags.append("missing_featured_media")
            actions.append("Verificare copertina pertinente e diritti, senza sostituire automaticamente.")
        # Visible editorial placeholders and raw styling markers are maintenance
        # signals, not proof that AdSense rejected a specific URL.
        visible=" ".join(s for _,s in body.blocks)
        if re.search(r"\b(?:lorem ipsum|contenuto in arrivo|pagina in costruzione|la community genzone sta arrivando|inserire qui)\b",visible,re.I):
            flags.append("visible_editorial_placeholder")
            actions.append("Rimuovere il segnaposto dopo avere verificato cosa manca realmente; non aggiungere testo fittizio.")
        if "**" in visible or "==" in visible:
            flags.append("visible_raw_formatting")
            actions.append("Controllare la resa HTML del testo e correggere i marcatori visibili, senza alterare i fatti.")
        entry=archive.get(slug)
        signature=hashlib.sha256("\n".join(k+":"+s for k,s in body.blocks).encode()).hexdigest()
        match=bool(entry and entry["fingerprint"]==signature)
        # A match is deliberately strict; rendered filters may cause false negatives.
        known_sources=[s["url"] for s in entry["sources"]] if entry else []
        if not body.refs and not any(u in body.links for u in known_sources):
            flags.append("editorial_references_not_detected")
            actions.append("Confrontare dossier e articolo; inserire riferimenti pertinenti verificati. Non inventare fonti.")
        if entry and not match:
            flags.append("archive_rendered_text_differs_or_has_widgets")
            actions.append("Confrontare testo originale WordPress e dossier; nessun ripristino automatico.")
        if not entry:
            flags.append("no_unambiguous_repository_dossier")
            actions.append("Recuperare dossier o verificare manualmente ogni fatto, fonte e licenza.")
        for paragraph in textblocks:
            w=tokens(paragraph)
            if len(w)>=35:paragraph_index[" ".join(w)].add(slug)
        grams[slug]={tuple(words[i:i+5]) for i in range(len(words)-4)}
        rows.append({"id":p["id"],"slug":slug,"url":p["link"],"title":clean(re.sub(r"<[^>]*>","",p.get("title",{}).get("rendered",""))),"words":count,"blocks":len(textblocks),"published":p.get("date"),"modified":p.get("modified"),"author_id":p.get("author"),"category_ids":p.get("categories",[]),"lead_reference":canonical_url(body.refs[0]) if body.refs else None,"editorial_reference_urls":sorted(set(body.refs)),"known_dossier":bool(entry),"exact_rendered_match":match,"dossier_sources":entry["sources"] if match else [],"flags":flags,"actions":actions,"editorial_value":"requires_human_review"})
    byslug={r["slug"]:r for r in rows}
    duplicates=set()
    for slugs in paragraph_index.values():
        if len(slugs)>1:duplicates.update(slugs)
    for slug in duplicates:
        byslug[slug]["flags"].append("repeated_substantial_paragraph")
        byslug[slug]["actions"].append("Confrontare paragrafi ripetuti e distinguere il contributo originale di ciascun articolo.")
    keys=list(grams)
    for i,slug in enumerate(keys):
        left=grams[slug]
        if len(left)<80:continue
        for other in keys[i+1:]:
            right=grams[other]
            if len(right)<80:continue
            if len(left & right)/max(len(left|right),1)>=.65:
                for s,t in ((slug,other),(other,slug)):
                    byslug[s]["flags"].append("near_duplicate:"+t)
                    byslug[s]["actions"].append("Valutare consolidamento o riscrittura specifica, mantenendo URL e redirect appropriati; nessuna cancellazione automatica.")
    # Flag a shared lead announcement even when the two texts have different wording.
    announcements=defaultdict(list)
    for row in rows:
        if row["lead_reference"]:
            announcements[row["lead_reference"]].append(row)
    for group in announcements.values():
        if len(group)<2:continue
        for row in group:
            peers=", ".join(str(other["id"]) for other in group if other is not row)
            row["flags"].append("same_lead_reference:"+peers)
            row["actions"].append("Confrontare il bisogno del lettore con gli articoli "+peers+" e distinguere guida e notizia.")
    return rows

def review_snapshots(posts, archive):
    """Export actual reader-visible blocks for editorial inspection, without WordPress writes."""
    candidates={}
    paths=list(Path("editorial/pilot").rglob("*.json"))+list(Path("editorial/archive-approved").rglob("*.json"))
    for path in sorted(paths):
        try:
            d=json.loads(path.read_text(encoding="utf-8"))
            validate_pilot(d)
            if d["slug"] not in archive or fingerprint(d["sections"])!=archive[d["slug"]]["fingerprint"]:continue
            candidates[d["slug"]]=d
        except (ValueError,TypeError,KeyError,AttributeError,OSError):continue
    result=[]
    for p in posts:
        body=Body();body.feed(p.get("content",{}).get("rendered",""))
        d=candidates.get(p["slug"])
        actual=[k+":"+s for k,s in body.blocks]
        expected=[("p" if s["type"]=="paragraph" else s["type"])+":"+plain(s["text"]) for s in d["sections"]] if d else []
        result.append({"id":p["id"],"slug":p["slug"],"url":p["link"],"title":p.get("title",{}).get("rendered",""),
                       "modified":p.get("modified"),"reader_blocks":body.blocks,"visible_editorial_references":body.refs,
                       "candidate_dossier_sources":d["sources"] if d else [],
                       "candidate_dossier_blocks":expected,
                       "diff":list(unified_diff(expected,actual,fromfile="approved-dossier",tofile="public-rendered",lineterm="")) if d else [],
                       "note":"Dossier sources remain candidates until the visible article is checked; no automatic authorization or rewrite."})
    return result

def run():
    OUT.mkdir(parents=True,exist_ok=True)
    # Fetch all public articles before claiming complete coverage.
    try:
        posts=list(pages())
        if not posts:raise RuntimeError("No public posts returned; verify REST inventory")
        archive=collect()
        recovered=collect(Path("editorial/archive-approved"))
        for slug,entry in recovered.items():
            if slug in archive and archive[slug]!=entry:
                del archive[slug]  # conflicting evidence fails closed
            else:
                archive[slug]=entry
        rows=analyse(posts,archive)
        snapshots=review_snapshots(posts,archive)
        (OUT/"reader-text-and-dossier-diffs.json").write_text(json.dumps(snapshots,ensure_ascii=False,indent=2),encoding="utf-8")
    except Exception as exc:
        print("ARCHIVE AUDIT BLOCKED:",type(exc).__name__,flush=True)
        return 2
    site={}
    for name,fn in (("legal_pages",check_pages),("homepage",inspect_homepage),("ads_txt",check_ads_txt)):
        try:site[name]=fn()
        except Exception as exc:site[name]={"error":type(exc).__name__}
    counts=Counter(f.split(":")[0] for r in rows for f in r["flags"])
    triage={"articles_with_automatic_flags":sum(bool(r["flags"]) for r in rows),
            "without_automatic_flags":sum(not r["flags"] for r in rows),
            "requires_editorial_review":len(rows),
            "same_primary_source":sum(any(f.startswith("same_lead_reference:") for f in r["flags"]) for r in rows),
            "substantial_text_similarity":sum(any(f=="repeated_substantial_paragraph" or f.startswith("near_duplicate:") for f in r["flags"]) for r in rows),
            "visible_maintenance_issues":sum(any(f in {"visible_editorial_placeholder","visible_raw_formatting","missing_featured_media"} for f in r["flags"]) for r in rows)}
    print("ADSENSE CURRENT TRIAGE:",json.dumps(triage,ensure_ascii=False),flush=True)
    print("ADSENSE PUBLIC PAGES:",json.dumps(site.get("legal_pages",{}),ensure_ascii=False),flush=True)
    report={"triage":triage,"checked_at":datetime.now(timezone.utc).isoformat(),"site":SITE,"complete_public_inventory":True,"total":len(rows),"flag_counts":dict(counts),"site_checks":site,"posts":rows,"limitations":"Heuristics, not AdSense approval. No private traffic data, copyright adjudication, live UX/mobile test or human editorial review. No writes."}
    (OUT/"archive.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# GENZONE – revisione di tutti gli articoli pubblicati",f"Articoli censiti: {len(rows)}","Segnali automatici: non equivalgono a violazioni Google. Tutti gli articoli richiedono verifica qualitativa umana. Nessuna modifica effettuata."]
    for r in sorted(rows,key=lambda x:(-len(x["flags"]),x["slug"])):
        md.extend(["",f"## {r['id']} – {r['title']}",r["url"],f"Parole del testo rilevato: {r['words']}; segnali: "+(", ".join(r["flags"]) or "nessun segnale automatico"),"- Verificare valore aggiunto specifico, attualità, titolo, diritti e accuratezza."])
        md.extend("- "+a for a in dict.fromkeys(r["actions"]))
        if r["dossier_sources"]:md.extend("- Dossier corrispondente: "+s["url"] for s in r["dossier_sources"])
    (OUT/"revision-plan.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print("ADSENSE ARCHIVE INVENTORY:",json.dumps({"total":len(rows),"flags":dict(counts)},ensure_ascii=False),flush=True)
    for r in rows:print("ARCHIVE REVIEW",r["id"],r["slug"],"words",r["words"],"flags",",".join(r["flags"]) or "human-review-only",flush=True)
    return 0
if __name__=="__main__":sys.exit(run())
