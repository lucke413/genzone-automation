#!/usr/bin/env python3
"""Read previous same-day reservations and drafts; fail closed on API errors."""
import json,os,subprocess,sys
from datetime import datetime
from pathlib import Path
from genzone_editorial_clock import ROME,budget_for,OPEN_HOUR,CLOSE_HOUR
def main():
    now=datetime.now(ROME);day=now.date().isoformat()
    output=Path(os.environ["GITHUB_OUTPUT"])
    def setout(**fields):
        with output.open("a") as f:
            for k,v in fields.items():f.write(f"{k}={v}\n")
    if not OPEN_HOUR<=now.hour<=CLOSE_HOUR:
        print("OUTSIDE ROME EDITORIAL WINDOW:",now.isoformat(),flush=True)
        setout(run="false",budget=0);return
    repo=os.environ["GITHUB_REPOSITORY"]
    current=int(os.environ["GITHUB_RUN_ID"])
    def gh(*args):
        return subprocess.check_output(["gh",*args],text=True,timeout=60)
    def artifacts(name):
        raw=gh("api","--paginate",f"repos/{repo}/actions/artifacts?name={name}&per_page=100","--jq",".artifacts[] | select(.expired == false) | [.id,.workflow_run.id] | @tsv")
        return [(int(x.split("\t")[0]),int(x.split("\t")[1])) for x in raw.splitlines() if x.strip()]
    reservations=[]
    tmp=Path("build/editorial-ledger");tmp.mkdir(parents=True,exist_ok=True)
    for aid,rid in artifacts("genzone-budget-"+day):
        if rid==current:
            # A rerun must never upload a second same-name reservation for
            # this run ID, even if a later session has become due.
            print("RUN ALREADY RESERVED: no duplicate calls",rid,flush=True)
            setout(run="false",budget=0);return
        dest=tmp/str(aid);dest.mkdir(exist_ok=True)
        gh("run","download",str(rid),"-n","genzone-budget-"+day,"-D",str(dest))
        d=json.loads((dest/"reservation.json").read_text())
        if d["date"]!=day:raise ValueError("Wrong reservation date")
        reservations.append(d)
    session,budget=budget_for(now,reservations)
    if not budget:
        print("NO NEW SESSION DUE:",day,"reserved",sum(x["budget"] for x in reservations),flush=True)
        setout(run="false",budget=0);return
    # Restore most recent successful checkpoint (even if the previous job failed).
    candidates=artifacts("genzone-drafts-"+day)
    out=Path("build/gemini-editorial");out.mkdir(parents=True,exist_ok=True)
    for aid,rid in sorted(candidates,reverse=True):
        dest=tmp/("draft-"+str(aid));dest.mkdir(exist_ok=True)
        gh("run","download",str(rid),"-n","genzone-drafts-"+day,"-D",str(dest))
        report=next(dest.rglob("report.json"),None)
        if report and (report.parent/"drafts.json").is_file():
            r=json.loads(report.read_text())
            if r.get("date")==day:
                (out/"report.json").write_bytes(report.read_bytes())
                (out/"drafts.json").write_bytes((report.parent/"drafts.json").read_bytes())
                if (report.parent/"approved.json").is_file():
                    (out/"approved.json").write_bytes((report.parent/"approved.json").read_bytes())
                if r.get("approved",0)>=15:
                    print("DAILY APPROVED TARGET REACHED",flush=True)
                    setout(run="false",budget=0);return
                break
    Path("build/reservation.json").write_text(json.dumps({"date":day,"session":session,"budget":budget,"run":current}))
    print("ROME SESSION RECOVERED:",session,"budget",budget,"prior reserved",sum(x["budget"] for x in reservations),flush=True)
    setout(run="true",budget=budget,day=day)
if __name__=="__main__":main()
