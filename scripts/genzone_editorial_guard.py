#!/usr/bin/env python3
"""Read previous same-day reservations and drafts; fail closed on API errors."""
import json,os,subprocess,sys
from datetime import datetime
from pathlib import Path
from genzone_editorial_clock import ROME,budget_for,early_repair_budget,advance_evening_budget,manual_recovery_budget,pull_forward_budget,ledger_summary,no_session_reason,SESSION_STARTS,OPEN_HOUR,CLOSE_HOUR,RECOVERY_SESSION
from genzone_edition_policy import daily_target
def verified_zero_report(report,day,budget):
    # Partial checkpoints have no final counters. Require exact final fields.
    return (isinstance(report,dict) and report.get("mode")=="daily" and
            report.get("date")==day and report.get("request_budget")==budget and
            type(report.get("api_requests")) is int and report["api_requests"]==0 and
            report.get("model_requests")=={} and report.get("drafts")==0 and
            report.get("published")==0 and type(report.get("attempted")) is int and
            report["attempted"]>0 and isinstance(report.get("skipped"),list) and
            len(report["skipped"])==report["attempted"])

def verified_single_groq_denial(report,day,budget):
    # Reclaim only a completed, failed one-call session. The failed request
    # itself remains counted, as does the later single-request diagnostic.
    return (isinstance(report,dict) and report.get("mode")=="daily"
            and report.get("date")==day and report.get("request_budget")==budget
            and type(report.get("api_requests")) is int and report["api_requests"]==1
            and report.get("model_requests")=={"groq/openai/gpt-oss-120b":1}
            and report.get("gateway_errors")=={"403":1}
            and report.get("gateway_stopped_status")==403
            and report.get("drafts")==0 and report.get("approved")==0
            and report.get("published")==0 and report.get("attempted")==1
            and isinstance(report.get("skipped"),list) and len(report["skipped"])==1
            and isinstance(report["skipped"][0],dict)
            and report["skipped"][0].get("reason")=="gemini_403")

def verified_unused_report_reason(report,day,budget):
    """(credit, failure_reason) for the unused-credit report check.

    The reason is a fixed code naming the exact field that failed, so
    the guard log can say WHY a proof earned nothing (18 Dec #97 gave
    no reason at all) without printing report contents or secrets.
    """
    if not isinstance(report,dict):return 0,"report_not_dict"
    if report.get("mode")!="daily":return 0,"report_mode_not_daily"
    if report.get("date")!=day:return 0,"report_date_mismatch"
    if report.get("request_budget")!=budget:return 0,"report_request_budget_mismatch"
    if type(report.get("api_requests")) is not int:
        return 0,"report_api_requests_missing_or_not_int"
    if report["api_requests"]==0:return 0,"report_api_requests_zero"
    if not 0<report["api_requests"]<budget:
        return 0,"report_api_requests_not_below_budget"
    if report.get("approved")!=0:return 0,"report_approved_not_zero"
    if report.get("published")!=0:return 0,"report_published_not_zero"
    if report.get("gateway_stopped_status") in (401,403,429):
        return 0,f"gateway_stop_{report['gateway_stopped_status']}"
    return budget-report["api_requests"],None

def verified_unused_report(report,day,budget):
    """Final report proving 0 approved with budget left unused (18 Dec 2026).

    Returns the verified unused credit (budget - api_requests), else 0.
    A terminal gateway stop (401/403/429) earns NO immediate retry: the
    provider quota/auth is the binding constraint and the protected
    12:00/18:00 sessions must not be starved by burning requests now.
    Checkpoint reports without final counters earn nothing: fail closed.
    """
    return verified_unused_report_reason(report,day,budget)[0]

def chronological_reservations(reservations):
    """Reservations in run order, whatever order artifact discovery gave.

    18 Dec #97: discovery can return the newest reservation first
    (#95 retry, budget 5, verified zero-usage) before #94 (budget 28,
    23 used, 0 approved). Picking the "first" entry of that list made
    the guard check #95, see it already verified zero, and never check
    #94 at all: credit stayed 5 instead of 10 and no retry was offered.
    GitHub run ids increase monotonically: sort by run id, always.
    """
    return sorted(reservations,
                  key=lambda d:(0,d["run"]) if type(d.get("run")) is int
                  else (1,0))

def first_true_reservation(reservations,session,verified_zero_runs=()):
    """Earliest reservation of a session that actually spent AI budget.

    Verified zero-usage reservations (pre-generation death) are not
    "true" reservations: the unused-credit proof belongs to the first
    reservation that really ran, and only to that one (one paid retry,
    fail closed if its proof fails; later reservations never checked).
    """
    verified=set(verified_zero_runs)
    for d in chronological_reservations(reservations):
        if d.get("session")==session and d.get("run") not in verified:
            return d
    return None

def completed_zero_usage(gh,repo,reservation,day,artifact_rows,tmp,report_check=verified_zero_report,conclusions=("failure",),gemini_conclusions=("failure","skipped"),purpose="zero",diag=False,report_fail_reason=None):
    rid=reservation["run"]
    def fail(reason,**fields):
        # Diagnostic only: fixed reason code plus counts/conclusions.
        # Never report contents, never secrets. Fail closed regardless.
        if diag:
            extra=" ".join(f"{k}={v}" for k,v in fields.items())
            print(f"USAGE PROOF FAILED: purpose={purpose} run={rid} "
                  f"reason={reason}"+(f" {extra}" if extra else ""),flush=True)
        return False
    # Reconciliation fails closed on canceled, rerun, incomplete or ambiguous jobs.
    try:
        run=json.loads(gh("api",f"repos/{repo}/actions/runs/{rid}"))
        if (run.get("id")!=rid or run.get("head_branch")!="main" or
            (run.get("head_repository") or {}).get("full_name")!=repo or
            run.get("path")!=".github/workflows/genzone-gemini-editorial.yml"):
            return fail("run_identity_mismatch")
        if run.get("run_attempt")!=1:
            return fail("run_attempt_not_1",attempt=run.get("run_attempt"))
        if run.get("status")!="completed":
            return fail("run_not_completed",status=run.get("status"))
        if run.get("conclusion") not in conclusions:
            return fail("run_conclusion_not_allowed",conclusion=run.get("conclusion"))
        rows=[(aid,r) for aid,r in artifact_rows if r==rid]
        if len(rows)!=1:
            # Zero or multiple drafts artifacts for the same run is
            # ambiguous (which report is final?): no credit, but say so.
            return fail("drafts_artifact_count_not_1",count=len(rows),
                        artifact_ids=[aid for aid,_ in rows])
        # A zero-use check and a partial-use check may inspect the same
        # artifact independently. Use a fresh directory for each extraction.
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(prefix="usage-proof-",dir=tmp) as folder:
            dest=Path(folder)
            gh("run","download",str(rid),"-n","genzone-drafts-"+day,"-D",str(dest))
            files=list(dest.rglob("report.json"))
            if len(files)!=1:
                return fail("report_file_count_not_1",count=len(files))
            report=json.loads(files[0].read_text())
        if not report_check(report,day,reservation["budget"]):
            reason=(report_fail_reason(report) if report_fail_reason
                    else "report_check_failed")
            return fail(reason or "report_check_failed")
        jobs=json.loads(gh("api",f"repos/{repo}/actions/runs/{rid}/jobs?filter=latest&per_page=100"))
        if jobs.get("total_count")!=1:
            return fail("jobs_count_not_1",count=jobs.get("total_count"))
        job=jobs["jobs"][0]
        if job.get("name")!="editorial-pilot" or job.get("status")!="completed":
            return fail("job_identity_or_status",name=job.get("name"),
                        status=job.get("status"))
        steps={s["name"]:s.get("conclusion") for s in job.get("steps",[])}
        gemini=steps.get("Gemini genera bozze e valida separatamente dossier ufficiali")
        # The exact zero-usage report in the artifact plus the identical
        # final log marker below are the proof. The summary step
        # ("Report actual...") is not evidence and its failure must not
        # burn a provably zero-usage session; a Gemini step that
        # succeeded is never reclaimed.
        if gemini not in gemini_conclusions:
            return fail("gemini_step_conclusion_not_allowed",conclusion=gemini)
        log=gh("run","view","--job",str(job["id"]),"--log")
        marker="GENZONE_GEMINI_EDITORIAL_REPORT: "
        final=[]
        for line in log.splitlines():
            if marker in line:
                try:final.append(json.loads(line.split(marker,1)[1]))
                except ValueError:pass
        if len(final)!=1:
            # Missing, duplicated or unparseable final marker: ambiguous.
            return fail("final_marker_count_not_1",count=len(final))
        if final[0]!=report:
            keys=sorted(k for k in set(final[0])|set(report)
                        if final[0].get(k)!=report.get(k))
            return fail("final_marker_report_mismatch",differing_keys=keys)
        return True
    except Exception as exc:
        print("ZERO USAGE PROOF UNAVAILABLE:",rid,"purpose",purpose,
              type(exc).__name__,flush=True)
        return False

def completed_unused_credit(gh,repo,reservation,day,artifact_rows,tmp):
    """Verified unused credit of a completed 0-approved session, else 0.

    Same proof strength as zero-usage (attempt 1, exact final report in
    artifact AND identical log marker), but the run may have concluded
    success or failure: a green run with 0 approved must not burn the
    session either. Only the first true (non-zero-usage) reservation
    of a session is checked by the caller, in chronological run order;
    the clock enforces one retry and protects later caps. Every
    failure logs a fixed USAGE PROOF FAILED reason code (no contents).
    """
    captured={}
    def check(report,day,budget):
        captured["credit"],captured["reason"]=verified_unused_report_reason(
            report,day,budget)
        return captured["credit"]>0
    if completed_zero_usage(gh,repo,reservation,day,artifact_rows,tmp,check,
                            conclusions=("failure","success"),
                            gemini_conclusions=("failure","skipped","success"),
                            purpose="unused",diag=True,
                            report_fail_reason=lambda report:captured.get("reason")):
        return captured.get("credit",0)
    return 0

def completed_pre_generation_failure(gh,repo,reservation,day):
    """Prove a reserved run died before the AI step ever ran.

    Run #83 (16 Dec 2026) reserved the pulled-forward evening session,
    then the offline-test step failed on an import error: the Gemini
    step was skipped, so no model request could have been made, but no
    zero-usage report existed for completed_zero_usage to verify.
    Strict shape: completed failure, attempt 1, same workflow/branch,
    a pre-AI step failed and the Gemini step was skipped. A run whose
    Gemini step succeeded or failed after starting is never reclaimed
    by this path.
    """
    rid=reservation["run"]
    try:
        run=json.loads(gh("api",f"repos/{repo}/actions/runs/{rid}"))
        if (run.get("id")!=rid or run.get("head_branch")!="main" or
            (run.get("head_repository") or {}).get("full_name")!=repo or
            run.get("path")!=".github/workflows/genzone-gemini-editorial.yml" or
            run.get("run_attempt")!=1 or run.get("status")!="completed" or
            run.get("conclusion")!="failure"):return False
        jobs=json.loads(gh("api",f"repos/{repo}/actions/runs/{rid}/jobs?filter=latest&per_page=100"))
        if jobs.get("total_count")!=1:return False
        job=jobs["jobs"][0]
        if job.get("name")!="editorial-pilot" or job.get("status")!="completed":return False
        steps={x["name"]:x.get("conclusion") for x in job.get("steps",[])}
        if steps.get("Gemini genera bozze e valida separatamente dossier ufficiali")!="skipped":return False
        return (steps.get("Test offline")=="failure" or
                steps.get("Scouting RSS (solo metadati)")=="failure")
    except Exception as exc:
        print("PRE-GENERATION PROOF UNAVAILABLE:",rid,type(exc).__name__,flush=True)
        return False

def successful_groq_probe(gh,repo,rid,day):
    """Verify the actual completed one-call diagnostic, not offline mock logs."""
    if type(rid) is not int:return False
    try:
        run=json.loads(gh("api",f"repos/{repo}/actions/runs/{rid}"))
        if (run.get("id")!=rid or run.get("head_branch")!="main"
            or (run.get("head_repository") or {}).get("full_name")!=repo
            or run.get("path")!=".github/workflows/genzone-groq-access.yml"
            or run.get("run_attempt")!=1 or run.get("status")!="completed"
            or run.get("conclusion")!="success"
            or datetime.fromisoformat(run["created_at"].replace("Z","+00:00")).astimezone(ROME).date().isoformat()!=day):
            return False
        j=json.loads(gh("api",f"repos/{repo}/actions/runs/{rid}/jobs?filter=latest&per_page=100"))
        if j.get("total_count")!=1:return False
        job=j["jobs"][0]
        if job.get("name")!="verify" or job.get("conclusion")!="success":return False
        marker="GROQ COMPLETION PROBE: "
        reports=[]
        for line in gh("run","view","--job",str(job["id"]),"--log").splitlines():
            if marker in line:
                try:reports.append(json.loads(line.split(marker,1)[1]))
                except ValueError:pass
        return len(reports)==1 and reports[0].get("http")==200 and reports[0].get("generation_tested") is True and reports[0].get("completed") is True and reports[0].get("expected_json") is True
    except Exception as exc:
        print("GROQ PROBE PROOF UNAVAILABLE:",type(exc).__name__,flush=True)
        return False

def decide_session(now,reservations,verified_zero_runs=(),partial=None,event_name="schedule",
                   manual_recovery=False,pull_forward=False,push_flags=None):
    """Pure session decision, shared by main() and tests.

    Scheduled runs need no manual flag: a due session, a verified
    zero-usage retry and the 18:00 recovery all start automatically.
    Manual recovery / pull-forward only apply to workflow_dispatch;
    push advances only with the date-scoped recovery config flags.
    Returns (session,budget,pulled_forward). Raises ValueError on an
    invalid/over-cap ledger: the caller fails closed, spends nothing.
    """
    partial=partial or {};push_flags=push_flags or {}
    session,budget=budget_for(now,reservations,verified_zero_runs,partial)
    if not budget and event_name=="workflow_dispatch" and manual_recovery and not partial:
        session,budget=manual_recovery_budget(now,reservations,verified_zero_runs)
        if budget:print("MANUAL RECOVERY: existing session",session,"allowance",budget,flush=True)
    pulled_forward=False
    if not budget and not partial and event_name=="workflow_dispatch" and pull_forward:
        # Owner-authorized anticipation of the next session (e.g. evening
        # 18:00 pulled to early afternoon). Same session id and today's
        # date in the ledger, so the scheduled run later sees it
        # consumed, does not repeat it, and tomorrow is untouched.
        session,budget=pull_forward_budget(now,reservations,verified_zero_runs,True)
        if budget:
            pulled_forward=True
            print("SESSION PULLED FORWARD:",session,"allowance",budget,"scheduled",f"{SESSION_STARTS.get(session,18):02d}:00","Rome; no additional quota",flush=True)
    if not budget and event_name=="push" and now.hour<12 and push_flags.get("advance_midday") is True:
        # Consume the normal noon reservation early; the scheduled job sees the same ledger.
        session,budget=budget_for(now.replace(hour=12),reservations,verified_zero_runs)
    if not budget and not partial and event_name=="push" and push_flags.get("advance_repair") is True:
        session,budget=early_repair_budget(now,reservations,True)
        if budget:print("EARLY REPAIR SLICE:",budget,"from remaining evening allowance",flush=True)
    if not budget and not partial and event_name=="push" and push_flags.get("advance_evening") is True:
        session,budget=advance_evening_budget(now,reservations,True)
        if budget:print("OWNER ADVANCED EXISTING EVENING SESSION:",budget,"no additional quota",flush=True)
    return session,budget,pulled_forward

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
        if d.get("date")!=day:
            # Daily reset: another day's reservation never counts
            # against today, whatever artifact it arrived in.
            print("LEDGER ENTRY IGNORED other-day:",rid,d.get("date"),"today",day,flush=True);continue
        if d.get("run")!=rid:raise ValueError("Wrong reservation identity")
        reservations.append(d)
    # Artifact discovery order is not chronological (newest first is
    # possible, 18 Dec #97). Sort by run id once, here, so every
    # "first reservation" decision below and in the clock is stable.
    reservations=chronological_reservations(reservations)
    print("LEDGER RESERVATIONS CHRONOLOGICAL:",
          [(d["run"],d["session"],d["budget"]) for d in reservations],flush=True)
    # A completed job with matching full artifact AND final log earns a
    # credit, whatever the session: a pre-generation crash (e.g. WordPress
    # archive timeout, 16 Dec 2026 noon run) must not burn the reservation.
    # completed_zero_usage stays strict: completed failure, attempt 1, exact
    # zero-usage report in artifact and identical final log marker.
    # budget_for decides whether the credit is still spendable (no reclaim
    # once a later session has already been reserved without a retry).
    candidates=artifacts("genzone-drafts-"+day)
    verified_zero_runs=set()
    for d in reservations:
        if completed_zero_usage(gh,repo,d,day,candidates,tmp) or completed_pre_generation_failure(gh,repo,d,day):
            verified_zero_runs.add(d["run"])
            print("ZERO AI USAGE RECONCILED:",d["run"],"session",d["session"],"credit",d["budget"],flush=True)
    # Owner-requested, date-scoped recovery following a confirmed successful
    # access diagnostic. Verify both jobs and the exact final artifact/log.
    # 18 Dec 2026 (#94): morning/noon session completed with 0 approved
    # and verified unused budget -> ONE same-session retry capped at the
    # unused credit, before the next session; 12:00/18:00 caps protected
    # by the clock. No proof (crash without final report, terminal
    # gateway stop, approved>0) -> no credit, session stays consumed.
    partial={}
    for session in (8,12):
        # First TRUE reservation in chronological run order. The old
        # setdefault over discovery order could pick a later verified
        # zero-usage retry (#95) and skip the real session (#94)
        # entirely, with no log line explaining the missing credit.
        d=first_true_reservation(reservations,session,verified_zero_runs)
        if d:
            print("UNUSED-CREDIT CHECK: session",session,
                  "first_true_run",d["run"],"budget",d["budget"],
                  "verified_zero_runs",sorted(verified_zero_runs),flush=True)
            credit=completed_unused_credit(gh,repo,d,day,candidates,tmp)
            if credit:
                partial[d["run"]]=credit
                print("ZERO-APPROVED UNUSED CREDIT:",d["run"],"session",session,
                      "credit",credit,"retry same session before next session",
                      flush=True)
            else:
                print("ZERO-APPROVED UNUSED CREDIT NOT VERIFIED:",d["run"],
                      "session",session,
                      "reason in USAGE PROOF FAILED line above;",
                      "session stays consumed, fail closed",flush=True)
    recovery_config=json.loads(Path("config/editorial-recovery.json").read_text())
    if now.hour>=18 and recovery_config.get("edition_date")==day:
        rid=recovery_config.get("recover_single_groq_denial_run")
        for d in reservations:
            if (d["session"]==18 and d.get("run")==rid and rid not in verified_zero_runs
                and d["budget"]>2
                and successful_groq_probe(gh,repo,recovery_config.get("confirmed_groq_probe_run"),day)
                and completed_zero_usage(gh,repo,d,day,candidates,tmp,verified_single_groq_denial)):
                partial[rid]=d["budget"]-2
                print("GROQ UNUSED RESERVATION RECONCILED:",rid,"credit",partial[rid],"includes failed call and diagnostic cost",flush=True)
    push_flags=recovery_config if recovery_config.get("edition_date")==day else {}
    try:
        session,budget,pulled_forward=decide_session(
            now,reservations,verified_zero_runs,partial,
            event_name=os.environ.get("GITHUB_EVENT_NAME","schedule"),
            manual_recovery=os.environ.get("GENZONE_MANUAL_RECOVERY")=="1",
            pull_forward=os.environ.get("GENZONE_PULL_FORWARD_SESSION")=="1",
            push_flags=push_flags)
        summary=ledger_summary(now,reservations,verified_zero_runs,partial)
    except ValueError as exc:
        # Invalid/duplicate/over-cap ledger (e.g. gross over the cap
        # without a verified zero-usage credit): spend nothing, but
        # exit as a clean no-op with an unambiguous log instead of a
        # traceback that repeats identically every hour all day.
        print("::error title=GENZONE budget ledger::",exc,"; no session started, no quota spent",flush=True)
        print("NO NEW SESSION DUE:",day,"reason invalid_ledger",exc,flush=True)
        setout(run="false",budget=0);return
    if not budget:
        # Gross can exceed the cap when a verified zero-usage
        # reservation and its retry are both in the ledger
        # (16 Dec 2026: gross 76, credit 16, net 60). Log all three
        # figures plus the reason, never gross alone as "reserved".
        print("NO NEW SESSION DUE:",day,
              "reason",no_session_reason(now,reservations,verified_zero_runs,partial),
              "gross_reserved",summary["gross_reserved"],
              "verified_credit",summary["verified_credit"],
              "net_reserved",summary["net_reserved"],
              "daily_cap",summary["daily_cap"],
              "sessions_consumed",summary["sessions_consumed"],flush=True)
        setout(run="false",budget=0);return
    if summary["verified_credit"] and (session==RECOVERY_SESSION or
            any(d["session"]==session and d["run"] in verified_zero_runs for d in reservations)):
        print("AUTO ZERO-USAGE RECLAIM: session",session,"budget",budget,
              "verified_credit",summary["verified_credit"],flush=True)
    if any(d["session"]==session and d["run"] in partial for d in reservations):
        print("AUTO UNUSED-CREDIT RETRY: session",session,"budget",budget,
              "verified_credit",summary["verified_credit"],
              "later sessions protected",flush=True)
    # Restore most recent successful checkpoint (even if the previous job failed).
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
                if r.get("approved",0)>=daily_target(now.date()):
                    print("DAILY APPROVED TARGET REACHED; remaining session can replenish reserve",flush=True)
                break
    Path("build/reservation.json").write_text(json.dumps(
        {"date":day,"session":session,"budget":budget,"run":current,
         "reserved_at":now.isoformat(),"pulled_forward":bool(pulled_forward),
         "scheduled_start_rome":SESSION_STARTS.get(session)}))
    print("ROME SESSION RECOVERED:",session,"budget",budget,
          "prior gross_reserved",summary["gross_reserved"],
          "verified_credit",summary["verified_credit"],
          "prior net_reserved",summary["net_reserved"],
          "daily_cap",summary["daily_cap"],flush=True)
    prefer_groq=recovery_config.get("edition_date")==day and recovery_config.get("prefer_groq_text") is True
    # Reconciled unused Groq quota is ordinary editorial capacity; it must
    # retain official-index discovery instead of direct-RSS-only recovery.
    setout(run="true",budget=budget,day=day,pulled_forward="true" if pulled_forward else "false",recovery="true" if session==RECOVERY_SESSION and not partial and not pulled_forward else "false",prefer_groq="1" if prefer_groq else "0")
if __name__=="__main__":main()
