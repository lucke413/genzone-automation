"""Rolling approved evergreen bank; same API budget, no WordPress writes."""
import argparse,hashlib,json,os,re,subprocess,tempfile,time
from datetime import datetime,date
from pathlib import Path
from genzone_editorial_clock import ROME
from genzone_edition_policy import daily_target
from newsroom import canonical_url,make_id
ROOT=Path(__file__).resolve().parents[1]
BANK_NAME="genzone-evergreen-bank-v1"
BANK_FILE=ROOT/"build/reserve-bank/bank.json"
TARGET=30
MINIMUM=15
def topics():
    return json.loads((ROOT/"config/reserve-topics.json").read_text())["topics"]
def allowed_seed(category,url):
    from genzone_gemini_editorial import host
    if not host(url):return False
    return any(t["category"]==category and canonical_url(t["url"])==canonical_url(url) for t in topics())
def source_digest(value):
    return hashlib.sha256(" ".join(value.split()).encode()).hexdigest()
def trusted_run(run,repo):
    return (run.get("head_branch")=="main" and run.get("path")==".github/workflows/genzone-gemini-editorial.yml"
            and run.get("status")=="completed" and (run.get("head_repository") or {}).get("full_name")==repo
            and (run.get("repository") or {}).get("full_name")==repo)
def evergreen_checkpoint(article,primary,review,model):
    from genzone_news_review import digest
    from genzone_media_policy import CORE,exact_evergreen_review
    if not exact_evergreen_review(review) or not isinstance(model,str) or not model:return None
    return {"digest":digest(article,primary),"review":{k:review[k] for k in (*CORE,"evergreen","issues") if k in review},"model":model}

def checked_evergreen_checkpoint(article,primary):
    from genzone_news_review import digest
    from genzone_media_policy import exact_evergreen_review
    cp=article.get("independent_evergreen_review")
    if not isinstance(cp,dict) or cp.get("digest")!=digest(article,primary):return None
    if not exact_evergreen_review(cp.get("review")) or not isinstance(cp.get("model"),str) or not cp["model"]:return None
    return cp

def valid_reserve(doc,day=None):
    from genzone_auto_approval import CATS,exact_review
    from genzone_media_policy import RESERVE_PHOTO,RESERVE_GRAPHIC,approved_graphic
    from genzone_publish_pilot import validate_pilot
    from genzone_image_audit import ensure_editorial_relevance
    day=day or datetime.now(ROME).date()
    try:
        if doc.get("approval_method") not in {RESERVE_PHOTO,RESERVE_GRAPHIC} or doc.get("publication_kind")=="breaking":return False
        start=date.fromisoformat(doc["reserve_valid_from"]);end=date.fromisoformat(doc["reserve_valid_until"])
        if not start<=day<=end or (end-start).days>30 or doc.get("approval_date")!=start.isoformat():return False
        if not re.fullmatch(r"genzone-[a-z0-9-]{8,70}",doc["slug"]):return False
        ev=doc["approval_evidence"];category=next((k for k,v in CATS.items() if v==doc["category_slug"]),None)
        if not allowed_seed(category,ev["primary_url"]) or len(doc["sources"])!=1 or doc["sources"][0]["url"]!=ev["primary_url"]:return False
        if doc["approval_method"]==RESERVE_PHOTO:
            if not exact_review(ev["visual_review"],len(doc.get("photo_specs") or []) or 1):return False
        elif not approved_graphic(doc):return False
        if not re.fullmatch(r"[a-f0-9]{64}",ev.get("primary_text_sha256","")):return False
        validate_pilot(doc);ensure_editorial_relevance(doc)
        return True
    except (ValueError,TypeError,KeyError,OSError,AttributeError):return False
RESERVE_FILE=ROOT/"editorial/approved/reserve.json"
def audit_reserve_queue(obj,root=ROOT,day=None,used_slugs=()):
    """Split reserve.json entries into (kept, removed[(manifest,reason)]).

    Autonomia 17/12/2026: the shipped queue held 12/12 unusable entries
    (11 manifests absent from the repo, 1 dossier without independent
    visual approval), silently skipped every run. Cleaning is explicit
    and logged; nothing is approved or resurrected here.
    """
    from genzone_publish_pilot import validate_pilot
    day=day or datetime.now(ROME).date();used=set(used_slugs)
    kept=[];removed=[];seen=set()
    articles=obj.get("articles") if isinstance(obj,dict) else None
    if not isinstance(articles,list):return [],[("reserve.json","malformed_queue")]
    for item in articles:
        name=item.get("manifest") if isinstance(item,dict) else None
        try:
            if not isinstance(item,dict) or set(item)!={"manifest","priority","valid_from","valid_until","type"} or item["type"]!="evergreen":
                raise ValueError("malformed_entry")
            begin=date.fromisoformat(item["valid_from"]);end=date.fromisoformat(item["valid_until"])
            if end<begin or (end-begin).days>90:raise ValueError("invalid_validity_window")
            if not begin<=day<=end:raise ValueError("outside_validity")
            if not isinstance(name,str) or not name.startswith("editorial/pilot/") or not name.endswith(".json"):
                raise ValueError("invalid_manifest_path")
            path=(root/name).resolve()
            if not path.is_relative_to((root/"editorial"/"pilot").resolve()):raise ValueError("manifest_outside_pilot")
            if not path.is_file():raise ValueError("missing_manifest")
            doc=json.loads(path.read_text(encoding="utf-8"))
            validate_pilot(doc)
            if doc["slug"] in used:raise ValueError("already_used")
            if doc["slug"] in seen:raise ValueError("duplicate_slug")
            if type(item["priority"]) is not int or not 0<=item["priority"]<=100:raise ValueError("invalid_priority")
            seen.add(doc["slug"]);kept.append(item)
        except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
            removed.append((name or repr(item)[:80],str(exc)[:160] or type(exc).__name__))
    return kept,removed
def clean_reserve_queue(path=RESERVE_FILE,root=ROOT,day=None,used_slugs=(),write=True):
    obj=json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"version":1,"articles":[]}
    kept,removed=audit_reserve_queue(obj,root=root,day=day,used_slugs=used_slugs)
    for name,reason in removed:print("RESERVE REMOVED:",name,reason,flush=True)
    print("RESERVE QUEUE CLEAN:",len(kept),"valid,",len(removed),"removed",flush=True)
    if write and removed:
        obj=dict(obj,articles=kept)
        tmp=path.with_suffix(".tmp");tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2));tmp.replace(path)
    return kept,removed

def gh(*args):
    return subprocess.check_output(["gh",*args],text=True,timeout=60)
def load_bank():
    repo=os.environ.get("GITHUB_REPOSITORY")
    if not repo or not os.environ.get("GH_TOKEN"):raise RuntimeError("Reserve artifact access unavailable")
    raw=gh("api","--paginate",f"repos/{repo}/actions/artifacts?name={BANK_NAME}&per_page=100","--jq",".artifacts[] | select(.expired == false) | [.id,.workflow_run.id] | @tsv")
    rows=[tuple(map(int,x.split("\t"))) for x in raw.splitlines() if x.strip()]
    docs={}
    for aid,rid in sorted(rows,reverse=True)[:6]:
        try:
            if not trusted_run(json.loads(gh("api",f"repos/{repo}/actions/runs/{rid}")),repo):continue
            with tempfile.TemporaryDirectory() as tmp:
                gh("run","download",str(rid),"-n",BANK_NAME,"-D",tmp)
                files=list(Path(tmp).rglob("bank.json"))
                if len(files)!=1:continue
                bank=json.loads(files[0].read_text())
                if not isinstance(bank,list):continue
                for doc in bank:
                    if isinstance(doc,dict) and valid_reserve(doc):docs.setdefault(doc["slug"],doc)
        except (ValueError,OSError,subprocess.SubprocessError):continue
    return list(docs.values())
def prune_bank(bank,titles,urls,used):
    from genzone_gemini_editorial import duplicate
    from genzone_image_audit import source_key
    seen={source_key(x) or x for x in used};source_urls=set(urls);known=list(titles);out=[]
    for d in bank:
        if not valid_reserve(d):continue
        u=canonical_url(d["sources"][0]["url"])
        keys={source_key(x["commons_title"]) for x in d.get("photo_specs") or [] if x.get("commons_title")}
        if u in source_urls or duplicate(d["title"],known) or keys&seen:continue
        out.append(d);source_urls.add(u);known.append(d["title"]);seen.update(keys)
    return out[:TARGET]
def save_bank(bank):
    BANK_FILE.parent.mkdir(parents=True,exist_ok=True)
    tmp=BANK_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(bank,ensure_ascii=False,indent=2))
    tmp.replace(BANK_FILE)
def replenish(bank,client,titles,urls,used,deadline,budget,max_new=2):
    from genzone_gemini_editorial import host,read_page,duplicate,search_photos,make_draft,licensed_candidates,commons_pages
    from genzone_auto_approval import promote,CATS
    from collections import Counter
    counts=Counter(x["category_slug"] for x in bank)
    start=client.count;added=0
    original_limit=client.max_requests
    client.max_requests=min(original_limit,start+budget)
    try:
        seeds=topics()
        # Change the starting point across sessions so unavailable pages do not starve later topics.
        start_index=(datetime.now(ROME).date().toordinal()*7+datetime.now(ROME).hour)%len(seeds)
        seeds=seeds[start_index:]+seeds[:start_index]
        while seeds:
            index=min(range(len(seeds)),key=lambda i:(not bool(seeds[i].get("commons_titles")),counts[CATS[seeds[i]["category"]]],seeds[i]["category"]=="Game & Tech"))
            t=seeds.pop(index)
            if len(bank)>=TARGET or added>=max_new or time.monotonic()>=deadline or client.max_requests-client.count<2 or not getattr(client,"text_available",True):break
            url=t["url"];key=canonical_url(url)
            if key in urls or duplicate(t["title"],titles):continue
            try:
                page=read_page(url,{host(url)})
                if not allowed_seed(t["category"],page["url"]):continue
                # Check that two actual licensed JPEG candidates exist before paying for text.
                photos=[]
                if t.get("commons_titles"):
                    try:
                        photos=licensed_candidates(commons_pages("titles",t["commons_titles"]),used)
                    except (OSError,ValueError,RuntimeError):
                        pass
                if len(photos)<2:
                    try:photos.extend(search_photos(t["photo_query"],used|{p["commons_title"] for p in photos}))
                    except (OSError,ValueError,RuntimeError):pass
                if not photos:
                    # Fix6: graphic-approved evergreen reserves rebuild the
                    # bank even without licensed photos (fix4 graphic path);
                    # real-photo rights/relevance gates unchanged.
                    print("RESERVE GRAPHIC PATH:",t["category"],t["photo_query"],flush=True)
                lead={"id":make_id(key),"source_title":t["title"],"source_name":"Official guide","category":t["category"],"source_url":page["url"],"reserve_guide":True,"reserve_photo_query":t["photo_query"],"reserve_photo_candidates":photos}
                primary={k:page[k] for k in ("url","title","text")}
                evidence={"secondary":primary,"primary_candidates":[primary],"corroborating_candidates":[],"social_candidates":[]}
                draft,reason=make_draft(client,lead,evidence,used,release_only=True,draft_generator=getattr(client,"generate_draft",None))
                if not draft:
                    print("RESERVE GUIDE REJECTED:",lead["id"],reason,flush=True);continue
                if duplicate(draft["title"],titles):continue
                # Reserve stock has priority over optional visual calls.
                doc=promote(client,draft,lead,evidence,used)
                # valid_reserve already enforces either verified photos or an
                # independently approved original graphic; do not discard a
                # graphic reserve merely because it has no photo_specs.
                if not doc or not valid_reserve(doc):continue
                bank.append(doc);titles.append(doc["title"]);urls.add(key)
                used.update(x["commons_title"] for x in doc.get("photo_specs") or [] if x.get("commons_title"))
                counts[doc["category_slug"]]+=1;added+=1;save_bank(bank)
                print("EVERGREEN APPROVED:",doc["slug"],doc["category_slug"],flush=True)
            except Exception as exc:
                print("RESERVE GUIDE SKIP:",type(exc).__name__,flush=True)
    finally:
        client.max_requests=original_limit
        save_bank(bank)
    print("EVERGREEN BANK:",len(bank),"new approved",added,flush=True)
def restore():
    from genzone_gemini_editorial import archives,host,read_page
    from genzone_daily_scheduler import RESERVE
    titles,urls,used=archives()
    bank=prune_bank(load_bank(),titles,urls,used)
    # Drop invalid/expired/missing/already-unusable entries before adding
    # replenished stock, so reserve.json only ever lists usable reserves.
    kept,_removed=clean_reserve_queue(RESERVE,write=False)
    q=json.loads(RESERVE.read_text()) if RESERVE.is_file() else {"version":1,"articles":[]}
    q=dict(q,articles=kept)
    existing={x.get("manifest") for x in q["articles"]}
    existing_slugs=set()
    for x in kept:
        try:existing_slugs.add(json.loads((ROOT/x["manifest"]).read_text())["slug"])
        except (ValueError,OSError,KeyError):pass
    restored=0
    for doc in bank:
        try:
            # Materially changed documentation must be reviewed again.
            u=doc["sources"][0]["url"];p=read_page(u,{host(u)})
            if source_digest(p["text"])!=doc["approval_evidence"]["primary_text_sha256"]:continue
            rel="editorial/pilot/auto-reserve/"+doc["slug"]+".json"
            path=ROOT/rel
            if path.exists() and json.loads(path.read_text())!=doc:continue
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(doc,ensure_ascii=False,indent=2))
            if doc["slug"] in existing_slugs:continue
            if rel not in existing:
                q["articles"].append({"manifest":rel,"priority":60,"valid_from":doc["reserve_valid_from"],"valid_until":doc["reserve_valid_until"],"type":"evergreen"})
                existing.add(rel)
            restored+=1
        except (ValueError,OSError,RuntimeError,KeyError):continue
    if restored or _removed:RESERVE.write_text(json.dumps(q,ensure_ascii=False,indent=2))
    print("AUTO EVERGREEN RESERVES RESTORED:",restored,flush=True)
    minimum=daily_target(datetime.now(ROME).date())
    if restored<minimum:print(f"::warning title=GENZONE reserve::Automatic reserve below {minimum}; no artificial approval",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--restore",action="store_true");g.add_argument("--audit",action="store_true");g.add_argument("--clean",action="store_true")
    a=p.parse_args()
    if a.restore:restore()
    else:
        kept,removed=clean_reserve_queue(write=a.clean)
        print("RESERVE AUDIT:",json.dumps({"valid":len(kept),"removed":removed},ensure_ascii=False),flush=True)
        if len(kept)<MINIMUM:print(f"::warning title=GENZONE reserve::Valid reserve stock {len(kept)} below {MINIMUM}; replenish in editorial sessions (target {TARGET})",flush=True)
