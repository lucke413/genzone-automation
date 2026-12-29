"""Recover missing main-branch pipeline triggers; cancel only stale editorial jobs."""
import json
import os
import subprocess
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

WORKFLOW="genzone-gemini-editorial.yml"
PATH=".github/workflows/"+WORKFLOW
STALE=timedelta(minutes=45)
def stale(run,now,repo):
    if (run.get("status")!="in_progress" or run.get("head_branch")!="main"
        or run.get("path","").split("@",1)[0]!=PATH
        or run.get("head_repository",{}).get("full_name")!=repo):
        return False
    try:
        started=datetime.fromisoformat(run["run_started_at"].replace("Z","+00:00"))
        return now-started>=STALE
    except (ValueError,TypeError,KeyError,AttributeError):
        return False

def gh(*args):
    return subprocess.check_output(["gh","api",*args],text=True,timeout=45)


ROME=ZoneInfo("Europe/Rome")
PUBLISHER="genzone-publish-now.yml"
SOCIAL="genzone-social-batch.yml"
ACTIVE={"queued","in_progress","pending","waiting","requested"}
def parse_time(value):
    try:
        at=datetime.fromisoformat(value.replace("Z","+00:00"))
        return at if at.tzinfo else None
    except (ValueError,TypeError,AttributeError):return None
def relevant(rows,workflow,repo):
    return [x for x in rows if x.get("head_branch")=="main"
            and x.get("path","").split("@",1)[0]==".github/workflows/"+workflow
            and (x.get("head_repository") or {}).get("full_name")==repo
            and parse_time(x.get("created_at"))]
def latest_success(rows,now):
    good=[parse_time(x.get("updated_at")) for x in rows
          if x.get("status")=="completed" and x.get("conclusion")=="success"]
    return max((x for x in good if x and x<=now and x.astimezone(ROME).date()==now.astimezone(ROME).date()),default=None)
def recovery_plan(now,repo,all_runs,edition_count=None):
    local=now.astimezone(ROME)
    if local.hour<6:return []  # recovery until 23:59 Rome
    ed=relevant(all_runs.get(WORKFLOW,[]),WORKFLOW,repo)
    pub=relevant(all_runs.get(PUBLISHER,[]),PUBLISHER,repo)
    social=relevant(all_runs.get(SOCIAL,[]),SOCIAL,repo)
    def active(rows):return any(x.get("status") in ACTIVE for x in rows)
    if edition_count is not None and edition_count>=8:return []
    if active(ed):return []
    plan=[]
    # The editorial guard owns budget/reservations and is the authority:
    # dispatching when nothing is due is a zero-spend NO NEW SESSION DUE.
    # 18 Dec 2026: schedule 06:00 never arrived and bridge dispatch #94
    # failed with 0 approved; the old plan never replayed a failed
    # session, so the morning stayed dead until 12:00. Now: missing
    # session dispatch as before, plus ONE watchdog retry-check when the
    # latest attempt of the due slot completed >=30 minutes ago (guard
    # grants the same-session unused-credit retry, or no-ops). Watchdog
    # itself is dispatched externally at 07:07/13:07/19:07 Rome, so this
    # no longer depends on the GitHub scheduler that lost the session.
    slot=max(h for h in (6,12,18) if h<=local.hour)
    start=local.replace(hour=slot,minute=0,second=0,microsecond=0)
    attempts=[x for x in ed if parse_time(x["created_at"])>=start
              and parse_time(x["created_at"]).astimezone(ROME).date()==local.date()]
    if local-start>=timedelta(minutes=50) and not attempts:
        plan.append((WORKFLOW,"scheduled editorial session missing"))
    elif attempts:
        latest=max(attempts,key=lambda x:parse_time(x["created_at"]))
        done=parse_time(latest.get("updated_at") or latest["created_at"])
        if (latest.get("status")=="completed" and done
                and now-done>=timedelta(minutes=30)
                and local.hour<slot+6):
            plan.append((WORKFLOW,"due session completed; guard retry-check"))
    # Publisher immediately, in parallel with any editorial retry: if the
    # latest completed editorial run (success OR failure: approved
    # checkpoint/reserves may exist) produced no publisher attempt within
    # 5 minutes, dispatch it now. An existing publisher attempt is never
    # replayed (ambiguous writes stay with the publisher ledger).
    completed=[x for x in ed if x.get("status")=="completed"
               and parse_time(x.get("updated_at") or x["created_at"])
               and parse_time(x.get("updated_at") or x["created_at"]).astimezone(ROME).date()==local.date()]
    if completed:
        ready=max(parse_time(x.get("updated_at") or x["created_at"]) for x in completed)
        if now-ready>=timedelta(minutes=5) and not active(pub) and not any(parse_time(x["created_at"])>=ready for x in pub):
            plan.append((PUBLISHER,"editorial completion did not trigger publisher"))
    if plan:return plan
    published=latest_success(pub,now)
    if published and now-published>=timedelta(minutes=5) and not active(social) and not any(parse_time(x["created_at"])>=published for x in social):
        return [(SOCIAL,"publisher completion did not trigger distribution")]
    return []
def read_pipeline(repo):
    result={}
    for workflow in (WORKFLOW,PUBLISHER,SOCIAL):
        data=json.loads(gh(f"repos/{repo}/actions/workflows/{workflow}/runs?branch=main&per_page=40"))
        rows=data.get("workflow_runs")
        if not isinstance(rows,list):raise ValueError("Pipeline inventory unavailable")
        result[workflow]=rows
    return result
def report_and_recover(repo):
    now=datetime.now(timezone.utc)
    rows=read_pipeline(repo)
    from genzone_bridge import request as _req
    _secret=os.environ.get("GENZONE_BRIDGE_SECRET","").strip()
    edition_count=None
    if _secret:
        try:
            _inv=_req("schedule-inventory",{},_secret)
            if _inv.get("ok") is True:
                edition_count=sum(1 for x in _inv["rows"] if x.get("kind")!="breaking" and x.get("status") in {"publish","future"})
        except Exception as e:
            print("WATCHDOG INVENTORY UNAVAILABLE:",e,flush=True)
    plan=recovery_plan(now,repo,rows,edition_count)
    summary=[]
    for workflow in (WORKFLOW,PUBLISHER,SOCIAL):
        known=relevant(rows[workflow],workflow,repo)
        newest=max(known,key=lambda x:parse_time(x["created_at"]),default={})
        summary.append({"workflow":workflow,"run":newest.get("id"),"status":newest.get("status"),"conclusion":newest.get("conclusion")})
    print("PIPELINE WATCHDOG:",json.dumps({"workflows":summary,"recovery":plan}),flush=True)
    for workflow,reason in plan:
        # Re-read to avoid creating a duplicate if a scheduled run appeared.
        if (workflow,reason) not in recovery_plan(datetime.now(timezone.utc),repo,read_pipeline(repo),edition_count):continue
        inputs={WORKFLOW:{"limit":"8","mode":"daily","recover_now":True,"private_research":False},PUBLISHER:{"mode": "schedule"}}.get(workflow)
        payload={"ref":"main"}
        if inputs:payload["inputs"]=inputs
        subprocess.run(["gh","api","--method","POST",f"repos/{repo}/actions/workflows/{workflow}/dispatches","--input","-"],input=json.dumps(payload),text=True,check=True,timeout=45)
        print("AUTOMATIC RECOVERY DISPATCHED:",workflow,reason,flush=True)
    # A green workflow alone is not evidence that the site has a full edition.
    from genzone_bridge import request
    from genzone_edition_policy import daily_target
    secret=os.environ.get("GENZONE_BRIDGE_SECRET","").strip()
    if not secret:raise RuntimeError("Signed publication inventory secret missing")
    inv=request("schedule-inventory",{},secret)
    if inv.get("ok") is not True:raise RuntimeError("Publication inventory not confirmed")
    local=now.astimezone(ROME)
    ordinary=[x for x in inv["rows"] if x.get("kind")!="breaking" and x.get("status") in {"publish","future"}]
    published_count=sum(x["status"]=="publish" for x in ordinary)
    target=daily_target(local.date())
    print("WATCHDOG WORDPRESS INVENTORY:",json.dumps({"published":published_count,"scheduled":len(ordinary)-published_count,"target":target,"missing":max(0,target-len(ordinary))}),flush=True)
    if local.hour>=12 and not ordinary:
        print("::error::Edizione vuota dopo mezzogiorno, nonostante lo stato dei workflow",flush=True)
    elif len(ordinary)<target:
        print(f"::warning::Edizione incompleta: {target-len(ordinary)} articoli non confermati",flush=True)
    path=os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with Path(path).open("a",encoding="utf-8") as out:
            out.write("### GENZONE — controllo autonomo\n")
            for row in summary:
                out.write("- "+row["workflow"]+": "+str(row["status"])+"/"+str(row["conclusion"])+"\n")
            out.write("- Recupero richiesto: "+str(len(plan))+"\n")
            out.write(f"- WordPress: {published_count} pubblicati, {len(ordinary)-published_count} programmati, obiettivo {target}\n")
    if local.hour>=12 and not ordinary and not plan:raise RuntimeError("Empty edition confirmed by signed WordPress inventory")

def main():
    repo=os.environ["GITHUB_REPOSITORY"]
    # Workflow-specific endpoint is read with the runner's own scoped token.
    raw=gh("--paginate",f"repos/{repo}/actions/workflows/{WORKFLOW}/runs?status=in_progress&branch=main&per_page=100","--jq",".workflow_runs[] | @json")
    now=datetime.now(timezone.utc)
    for line in raw.splitlines():
        if not line.strip():continue
        row=json.loads(line)
        if not stale(row,now,repo):continue
        rid=row.get("id")
        if type(rid) is not int or rid<=0:continue
        endpoint=f"repos/{repo}/actions/runs/{rid}"
        current=json.loads(gh(endpoint))
        # Never cancel a new attempt or a run which has just finished.
        if current.get("run_attempt")!=row.get("run_attempt") or not stale(current,datetime.now(timezone.utc),repo):continue
        print(f"STALE EDITORIAL RUN: {rid}; requesting normal cancellation",flush=True)
        try:
            gh("--method","POST",endpoint+"/cancel")
            print(f"CANCELLATION REQUESTED: {rid}; daily reservation retained",flush=True)
        except subprocess.CalledProcessError:
            latest=json.loads(gh(endpoint))
            if latest.get("status") not in ("completed","cancelled"):
                raise
            print(f"RUN ALREADY FINISHED: {rid}",flush=True)
    report_and_recover(repo)
    print("EDITORIAL WATCHDOG CHECK COMPLETE",flush=True)

if __name__=="__main__":
    main()
