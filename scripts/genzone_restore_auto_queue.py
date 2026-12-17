#!/usr/bin/env python3
"""Download same-day auto-approved official dossiers into this isolated runner.
Never write repository or WordPress; reserve/manual queue remain independent.
"""
import json,os,re,subprocess,tempfile
from datetime import datetime
from pathlib import Path
from genzone_editorial_clock import ROME
from genzone_edition_policy import daily_target
from genzone_publish_pilot import validate_pilot
from genzone_auto_approval import ALLOWED,CATS,exact_review,allowed_primary,SECONDARY_SOURCES
from genzone_gemini_editorial import host
from genzone_media_policy import NEWS_METHODS,review_valid
ROOT=Path(__file__).resolve().parents[1]
def reject_reason(doc,day):
    """None if the approved dossier may enter today's queue, else reason.

    17/12/2026: editorial #88 approved 1 dossier, publisher #229/#230
    saw 0 with no log line explaining the drop. Every rejection must
    now be named; silent continue is banned in this path.
    """
    try:
        if doc.get("approval_method") not in NEWS_METHODS:return "approval_method"
        if doc.get("approval_date")!=day:return "approval_date"
        if doc["category_slug"] not in CATS.values():return "category"
        if not re.fullmatch(r"genzone-[a-z0-9-]{8,70}",doc["slug"]):return "slug"
        ev=doc["approval_evidence"]
        category=next((k for k,v in CATS.items() if v==doc["category_slug"]),None)
        if not review_valid(doc):return "review_valid"
        if ev.get("evidence_kind")=="single_secondary_attributed":
            urls=[x.get("url") for x in doc["sources"]]
            hosts=[host(u or "") for u in urls]
            if len(urls)!=1 or urls!=ev.get("source_urls"):return "single_secondary_urls"
            if hosts[0] not in SECONDARY_SOURCES:return "single_secondary_host"
            if hosts!=ev.get("corroboration_hosts"):return "single_secondary_hosts"
        elif ev.get("evidence_kind")=="corroborated_secondary":
            urls=[x.get("url") for x in doc["sources"]]
            hosts=[host(u or "") for u in urls]
            if urls!=ev.get("source_urls") or len(set(hosts))!=2:return "corroborated_urls"
            if any(h not in SECONDARY_SOURCES for h in hosts):return "corroborated_host"
            if hosts!=ev.get("corroboration_hosts"):return "corroborated_hosts"
        elif not allowed_primary(category,ev["primary_url"]) or len(doc["sources"])!=1 or doc["sources"][0]["url"]!=ev["primary_url"]:
            return "primary_evidence"
        from genzone_news_policy import verified_news
        if not verified_news(doc,datetime.now(ROME)):return "verified_news_freshness"
        validate_pilot(doc)
    except (KeyError,TypeError,ValueError) as exc:
        return "invalid:"+type(exc).__name__+":"+str(exc)[:120]
    return None
def main():
    day=datetime.now(ROME).date().isoformat()
    repo=os.environ["GITHUB_REPOSITORY"]
    name="genzone-drafts-"+day
    raw=subprocess.check_output(["gh","api","--paginate",f"repos/{repo}/actions/artifacts?name={name}&per_page=100","--jq",".artifacts[] | select(.expired == false) | [.id,.workflow_run.id] | @tsv"],text=True)
    rows=[tuple(map(int,x.split("\t"))) for x in raw.splitlines() if x.strip()]
    if not rows:
        print("NO SAME-DAY AUTO APPROVED ARTIFACT");return
    entries={};approved_total=0
    from genzone_reserve_bank import trusted_run
    for _,rid in sorted(rows,reverse=True):
        with tempfile.TemporaryDirectory() as tmp:
            try:
                run=json.loads(subprocess.check_output(["gh","api",f"repos/{repo}/actions/runs/{rid}"],text=True,timeout=60))
                if not trusted_run(run,repo):continue
                subprocess.check_call(["gh","run","download",str(rid),"-n",name,"-D",tmp],timeout=60)
            except (subprocess.SubprocessError,OSError,ValueError):
                print("AUTO ARTIFACT UNAVAILABLE:",rid,flush=True);continue
            file=next(Path(tmp).rglob("approved.json"),None)
            if not file:continue
            docs=json.loads(file.read_text())
            approved_total+=len(docs)
            print("AUTO APPROVED ARTIFACT:",rid,"dossiers",len(docs),flush=True)
            for doc in docs:
                reason=reject_reason(doc,day)
                if reason:
                    print("AUTO APPROVED REJECTED:",doc.get("slug"),reason,flush=True);continue
                entries.setdefault(doc["slug"],doc)
    queuepath=ROOT/"editorial/approved/queue.json"
    q=json.loads(queuepath.read_text())
    if q.get("edition_date")!=day:q["articles"]=[]
    q["edition_date"]=day
    from genzone_topic_mix import strict_mix,reader_relevant,mix_allows,CORE_CAPS
    today=datetime.now(ROME).date()
    mix={}
    for slug,doc in sorted(entries.items(),key=lambda x:(x[1]["category_slug"] not in CORE_CAPS))[:100]:
        cat=doc["category_slug"]
        if strict_mix(today) and (not reader_relevant(doc["title"]) or not mix_allows(cat,mix,today)):continue
        mix[cat]=mix.get(cat,0)+1
        if sum(mix.values())>daily_target(today):break
        rel="editorial/pilot/auto/"+day+"/"+slug+".json"
        path=ROOT/rel;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(doc,ensure_ascii=False,indent=2))
        if not any(x.get("manifest")==rel for x in q["articles"]):q["articles"].append({"manifest":rel,"priority":25})
    # Always persist today's edition_date: a stale queue from yesterday
    # must never be read as today's (native scheduler drops it, but the
    # log then says missing 15 with no cause).
    queuepath.write_text(json.dumps(q,ensure_ascii=False,indent=2))
    print("AUTO APPROVED DOSSIERS AVAILABLE:",len(entries),"of",approved_total,"queue",len(q["articles"]),flush=True)
    if approved_total and not entries:
        raise SystemExit("AUTO APPROVED ALL REJECTED: see AUTO APPROVED REJECTED lines above")
if __name__=="__main__":main()
