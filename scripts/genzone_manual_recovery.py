#!/usr/bin/env python3
"""Authenticated manual recovery entry point. Never writes to WordPress directly."""
import json
import os
import subprocess
import tempfile
from datetime import datetime,timedelta
from pathlib import Path
from genzone_editorial_watchdog import WORKFLOW, PUBLISHER, SOCIAL, ACTIVE, read_pipeline, relevant, parse_time
from genzone_editorial_clock import ROME, OPEN_HOUR, CLOSE_HOUR, manual_recovery_budget
from genzone_edition_policy import daily_target,edition_slots
from genzone_bridge import request

def counts_from_inventory(inv):
    if inv.get("ok") is not True or not isinstance(inv.get("rows"),list):
        raise RuntimeError("Signed WordPress inventory unavailable")
    ordinary=[r for r in inv["rows"] if r.get("kind")!="breaking" and r.get("status") in {"publish","future"}]
    return sum(r["status"]=="publish" for r in ordinary),sum(r["status"]=="future" for r in ordinary)

def choose_recovery(now, published, scheduled, target, rows, repo, editorial_budget_available=True):
    def active(workflow):
        return next((r for r in relevant(rows[workflow],workflow,repo) if r.get("status") in ACTIVE),None)
    current=active(WORKFLOW)
    if current:return None,current
    current=active(PUBLISHER)
    if current:return None,current
    # Read the same-day reservation ledger before dispatch. The editorial
    # guard still reserves the real allowance and remains authoritative.
    if editorial_budget_available and published+scheduled<target and OPEN_HOUR<=now.astimezone(ROME).hour<=CLOSE_HOUR:
        return WORKFLOW,None
    return PUBLISHER,None

def choose_automatic_recovery(now,published,scheduled,target,rows,repo,editorial_budget_available=True):
    """Bounded morning and pre-session checks; no repeated blind dispatch."""
    local=now.astimezone(ROME)
    if not OPEN_HOUR<=local.hour<=CLOSE_HOUR:return None,None
    ed=relevant(rows[WORKFLOW],WORKFLOW,repo)
    pub=relevant(rows[PUBLISHER],PUBLISHER,repo)
    for row in ed+pub:
        if row.get("status") in ACTIVE:return None,row
    def recent(items,since):
        return any(since<=parse_time(r["created_at"])<=now for r in items)
    if editorial_budget_available and published+scheduled<target:
        # The reservation ledger, not the mere existence of a green run,
        # establishes whether a session is still due. A skipped overnight run
        # must not suppress the morning. Cool down dispatches without a reservation.
        if not recent(ed,now-timedelta(minutes=30)):
            return WORKFLOW,None
    due=sum(local.strftime("%H:%M")>=s for s in edition_slots(local.date()))
    if published<due and not recent(pub,now-timedelta(minutes=30)):
        return PUBLISHER,None
    return None,None

def available_editorial_session(now,repo):
    """Check existing allowance, not upstream provider availability."""
    day=now.astimezone(ROME).date().isoformat()
    def gh(*args):
        return subprocess.check_output(["gh",*args],text=True,timeout=45)
    try:
        raw=gh("api","--paginate",f"repos/{repo}/actions/artifacts?name=genzone-budget-{day}&per_page=100",
               "--jq",".artifacts[] | select(.expired == false) | [.id,.workflow_run.id] | @tsv")
        reservations=[]
        with tempfile.TemporaryDirectory() as tmp:
            for line in raw.splitlines():
                if not line.strip():continue
                aid,rid=map(int,line.split("\t"))
                dest=Path(tmp)/str(aid);dest.mkdir()
                gh("run","download",str(rid),"-n","genzone-budget-"+day,"-D",str(dest))
                entries=list(dest.rglob("reservation.json"))
                if len(entries)!=1:raise ValueError("Ambiguous reservation")
                d=json.loads(entries[0].read_text())
                if d.get("date")!=day:continue  # daily reset: other days never count
                if d.get("run")!=rid:raise ValueError("Reservation identity mismatch")
                reservations.append(d)
        try:
            session,budget=manual_recovery_budget(now,reservations)
        except ValueError as exc:
            # Gross ledger over the cap here usually means a verified
            # zero-usage reservation plus its retry (16 Dec 2026:
            # gross 76, credit 16, net 60). This pre-check cannot
            # verify zero-usage; the editorial guard can and remains
            # authoritative and fail-closed, so dispatch and let it
            # reconcile or answer NO NEW SESSION DUE. No quota can be
            # spent by this pre-check itself.
            print("RECOVERY LEDGER NEEDS GUARD RECONCILIATION:",exc,flush=True)
            return True
        print("RECOVERY EXISTING ALLOWANCE:",json.dumps({"session":session,"budget":budget,"gross_reserved":sum(d["budget"] for d in reservations)}),flush=True)
        return budget>0
    except Exception as exc:
        print("RECOVERY ALLOWANCE UNCONFIRMED:",type(exc).__name__,"; only publisher allowed",flush=True)
        return False

def dispatch(repo,workflow):
    payload={"ref":"main"}
    if workflow==WORKFLOW:
        payload["inputs"]={"limit":"15","mode":"daily","private_research":False,"recover_now":True}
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
    available=published+scheduled<target and OPEN_HOUR<=now.hour<=CLOSE_HOUR and available_editorial_session(now,repo)
    workflow,existing=chooser(now,published,scheduled,target,read_pipeline(repo),repo,available)
    if workflow:
        # Re-read before dispatch to avoid competing with scheduled runs.
        workflow,existing=chooser(datetime.now(ROME),published,scheduled,target,read_pipeline(repo),repo,available)
    if workflow:
        dispatch(repo,workflow)
        outcome="Richiesta di recupero inviata; non equivale a pubblicazione confermata."
        if workflow==PUBLISHER and published+scheduled<target and not available:
            outcome+=" Nessuna nuova sessione AI autorizzata ora: recupero dei soli dossier e riserve gia approvati."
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
