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
def main():
    day=datetime.now(ROME).date().isoformat()
    repo=os.environ["GITHUB_REPOSITORY"]
    name="genzone-drafts-"+day
    raw=subprocess.check_output(["gh","api","--paginate",f"repos/{repo}/actions/artifacts?name={name}&per_page=100","--jq",".artifacts[] | select(.expired == false) | [.id,.workflow_run.id] | @tsv"],text=True)
    rows=[tuple(map(int,x.split("\t"))) for x in raw.splitlines() if x.strip()]
    if not rows:
        print("NO SAME-DAY AUTO APPROVED ARTIFACT");return
    entries={}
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
            for doc in json.loads(file.read_text()):
                try:
                    if doc.get("approval_method") not in NEWS_METHODS or doc.get("approval_date")!=day:continue
                    if doc["category_slug"] not in CATS.values() or not re.fullmatch(r"genzone-[a-z0-9-]{8,70}",doc["slug"]):continue
                    ev=doc["approval_evidence"]
                    category=next((k for k,v in CATS.items() if v==doc["category_slug"]),None)
                    if not review_valid(doc):continue
                    if ev.get("evidence_kind")=="single_secondary_attributed":
                        # Fix13: one reputable secondary, attributed.
                        urls=[x.get("url") for x in doc["sources"]]
                        hosts=[host(u or "") for u in urls]
                        if len(urls)!=1 or urls!=ev.get("source_urls"):continue
                        if hosts[0] not in SECONDARY_SOURCES:continue
                        if hosts!=ev.get("corroboration_hosts"):continue
                    elif ev.get("evidence_kind")=="corroborated_secondary":
                        # Fix6: exactly two independent reputable secondary
                        # hosts, matching the approved source list.
                        urls=[x.get("url") for x in doc["sources"]]
                        hosts=[host(u or "") for u in urls]
                        if urls!=ev.get("source_urls") or len(set(hosts))!=2:continue
                        if any(h not in SECONDARY_SOURCES for h in hosts):continue
                        if hosts!=ev.get("corroboration_hosts"):continue
                    elif not allowed_primary(category,ev["primary_url"]) or len(doc["sources"])!=1 or doc["sources"][0]["url"]!=ev["primary_url"]:continue
                    from genzone_news_policy import verified_news
                    if not verified_news(doc,datetime.now(ROME)):continue
                    validate_pilot(doc)
                    entries.setdefault(doc["slug"],doc)
                except (KeyError,TypeError,ValueError):continue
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
    if entries:queuepath.write_text(json.dumps(q,ensure_ascii=False,indent=2))
    print("AUTO APPROVED DOSSIERS AVAILABLE:",len(entries),flush=True)
if __name__=="__main__":main()
