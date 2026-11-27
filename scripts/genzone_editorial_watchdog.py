"""Cancel only stale main-branch Gemini editorial runs, never publisher/social runs."""
import json
import os
import subprocess
from datetime import datetime, timezone, timedelta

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
    print("EDITORIAL WATCHDOG CHECK COMPLETE",flush=True)

if __name__=="__main__":
    main()
