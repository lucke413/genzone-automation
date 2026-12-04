#!/usr/bin/env python3
"""Authenticated manual recovery entry point. Never writes to WordPress directly."""
import json
import os
import subprocess
from datetime import datetime,timedelta
from pathlib import Path
from genzone_editorial_watchdog import WORKFLOW, PUBLISHER, SOCIAL, ACTIVE, read_pipeline, relevant, parse_time
from genzone_editorial_clock import ROME, OPEN_HOUR, CLOSE_HOUR
from genzone_edition_policy import daily_target,edition_slots
from genzone_bridge import request

def counts_from_inventory(inv):
    if inv.get("ok") is not True or not isinstance(inv.get("rows"),list):
        raise RuntimeError("Signed WordPress inventory unavailable")
    ordinary=[r for r in inv["rows"] if r.get("kind")!="breaking" and r.get("status") in {"publish","future"}]
    return sum(r["status"]=="publish" for r in ordinary),sum(r["status"]=="future" for r in ordinary)

def choose_recovery(now, published, scheduled, target, rows, repo):
    def active(workflow):
        return next((r for r in relevant(rows[workflow],workflow,repo) if r.get("status") in ACTIVE),None)
    current=active(WORKFLOW)
    if current:return None,current
    # The existing editorial guard owns all reservations and quota stops.
    if published+scheduled<target and OPEN_HOUR<=now.astimezone(ROME).hour<=CLOSE_HOUR:
        return WORKFLOW,None
    current=active(PUBLISHER)
    if current:return None,current
    return PUBLISHER,None

def choose_automatic_recovery(now,published,scheduled,target,rows,repo):
    """Bounded morning and pre-session checks; no repeated blind dispatch."""
    local=now.astimezone(ROME)
    if not OPEN_HOUR<=local.hour<=CLOSE_HOUR:return None,None
    ed=relevant(rows[WORKFLOW],WORKFLOW,repo)
    pub=relevant(rows[PUBLISHER],PUBLISHER,repo)
    for row in ed+pub:
        if row.get("status") in ACTIVE:return None,row
    def recent(items,since):
        return any(since<=parse_time(r["created_at"])<=now for r in items)
    midnight=local.replace(hour=0,minute=0,second=0,microsecond=0)
    if published+scheduled<target:
        if not recent(ed,midnight):return WORKFLOW,None
        if local.hour in (11,12,17,18) and not recent(ed,local.replace(minute=0,second=0,microsecond=0)):
            return WORKFLOW,None
    due=sum(local.strftime("%H:%M")>=s for s in edition_slots(local.date()))
    if published<due and not recent(pub,now-timedelta(minutes=30)):
        return PUBLISHER,None
    return None,None

def dispatch(repo,workflow):
    payload={"ref":"main"}
    if workflow==WORKFLOW:
        payload["inputs"]={"limit":"10","mode":"daily","private_research":False,"recover_now":True}
    elif workflow==PUBLISHER:
        payload["inputs"]={"mode":"schedule"}
    else:raise ValueError("Unexpected workflow")
    # No retry on ambiguous dispatch: existing workflow concurrency and ledgers remain authoritative.
    subprocess.run(["gh","api","--method","POST",
                    f"repos/{repo}/actions/workflows/{workflow}/dispatches","--input","-"],
                   input=json.dumps(payload),text=True,check=True,timeout=45)

def main():
    repo=os.environ["GITHUB_REPOSITORY"]
    if os.environ.get("GITHUB_REF")!="refs/heads/main":
        raise RuntimeError("Manual recovery is only permitted on main")
    secret=os.environ.get("GENZONE_BRIDGE_SECRET","").strip()
    if not secret:raise RuntimeError("Missing signed WordPress inventory secret")
    now=datetime.now(ROME)
    published,scheduled=counts_from_inventory(request("schedule-inventory",{},secret))
    target=daily_target(now.date())
    print("MANUAL RECOVERY INVENTORY:",json.dumps({"published":published,"scheduled":scheduled,"target":target,"missing":max(0,target-published-scheduled)}),flush=True)
    automatic=os.environ.get("GENZONE_AUTOMATIC_RECOVERY")=="1"
    chooser=choose_automatic_recovery if automatic else choose_recovery
    workflow,existing=chooser(now,published,scheduled,target,read_pipeline(repo),repo)
    if workflow:
        # Re-read before dispatch to avoid competing with scheduled runs.
        workflow,existing=chooser(datetime.now(ROME),published,scheduled,target,read_pipeline(repo),repo)
    if workflow:
        dispatch(repo,workflow)
        outcome="Richiesta di recupero inviata; non equivale a pubblicazione confermata."
        print("MANUAL RECOVERY DISPATCHED:",workflow,flush=True)
    elif existing:
        outcome="Recupero gia in esecuzione: nessun duplicato avviato."
        print("MANUAL RECOVERY EXISTING RUN:",existing.get("id"),flush=True)
    else:
        outcome="Nessun nuovo recupero utile in questa finestra; nessuna richiesta aggiuntiva."
        print("AUTOMATIC RECOVERY: no dispatch",flush=True)
    summary=os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with Path(summary).open("a",encoding="utf-8") as out:
            out.write(f"### GENZONE - recupero manuale {now:%d/%m/%Y %H:%M}\n\n")
            out.write(f"Pubblicati: **{published}** | Programmati: **{scheduled}** | Mancanti: **{max(0,target-published-scheduled)}** (obiettivo {target})\n\n")
            out.write(outcome+"\n\n")
            if existing and type(existing.get("id")) is int:
                out.write(f"[Esecuzione gia attiva](https://github.com/{repo}/actions/runs/{existing['id']})\n\n")
            for item,label in ((WORKFLOW,"Redazione"),(PUBLISHER,"Pubblicazione e copertine"),(SOCIAL,"Distribuzione social")):
                out.write(f"- [{label}](https://github.com/{repo}/actions/workflows/{item})\n")
            out.write("\nRestano obbligatori: quota giornaliera, fonti verificate, foto reali con licenza, nessun duplicato.\n")

if __name__=="__main__":
    main()
