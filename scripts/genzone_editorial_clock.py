"""Rome edition catch-up and conservative daily API budget reservations.

Autonomy hardening (17 Dec 2026, after the 16 Dec ``reserved 76`` log):

* The ledger is daily. Entries carrying another Rome date are ignored
  here as defence in depth (the guard already loads only today's
  ``genzone-budget-<day>`` artifact), so yesterday's reservations can
  never block this morning's session.
* ``reserved`` in old logs was the *gross* ledger sum. A verified
  zero-usage reservation and its retry/recovery both stay in the
  ledger, so gross can read 76 while net spend is the 60 cap.
  ``ledger_summary`` exposes gross/credit/net for honest logging.
* A session that was explicitly pulled forward and then proved
  zero-usage is re-offered automatically on the next run (scheduled
  included): the owner already authorised spending that allowance
  early, and the scheduled hour must not repeat it. New reservations
  carry ``pulled_forward``/``reserved_at`` markers; legacy entries
  without markers keep the old behaviour (recovery at/after 18:00,
  or an explicit manual pull-forward flag).
* Pull-forward only ever anticipates a later session of the *same*
  Rome day. It cannot borrow tomorrow's budget: after the evening
  session there is nothing to pull, and the next morning starts from
  an empty ledger.
"""
from datetime import datetime
from zoneinfo import ZoneInfo
from genzone_edition_policy import editorial_sessions,daily_request_cap
ROME=ZoneInfo("Europe/Rome")
DAILY_CAP=88
SESSIONS=((8,40),(12,24),(18,24))
# Preserve previous reservation IDs/caps for the cutover day, without re-spending.
RECOVERY_SESSION=20
RECOVERY_CAP=24
RESERVATION_LIMITS={**dict(SESSIONS),9:12,15:12,RECOVERY_SESSION:RECOVERY_CAP}
SESSION_STARTS={8:6,12:12,18:18}
OPEN_HOUR=6
CLOSE_HOUR=21

def _today_entries(at,prior):
    """Same-day ledger entries only; other-day entries never carry over.

    Legacy entries without a ``date`` field are treated as today's
    (they predate the field and only ever came from today's artifact).
    """
    day=at.date().isoformat()
    return [item for item in prior if item.get("date",day)==day]

def _was_pulled_forward(item):
    if item.get("pulled_forward") is True:return True
    # Fallback for entries written before the explicit marker: a
    # reservation timestamped before its session's scheduled start.
    raw=item.get("reserved_at");start=SESSION_STARTS.get(item.get("session"))
    if not raw or start is None:return False
    try:reserved=datetime.fromisoformat(str(raw).replace("Z","+00:00"))
    except ValueError:return False
    if reserved.tzinfo is None:return False
    reserved=reserved.astimezone(ROME)
    return reserved.date().isoformat()==item.get("date",reserved.date().isoformat()) and reserved.hour<start

def _ledger(at,prior,verified_zero_runs=(),verified_unused_credits=None):
    """Validate today's ledger; return (entries,seen,spent,credit,pulled_zero).

    Raises ValueError on an invalid/duplicate/over-cap ledger exactly
    as before: callers must fail closed (no spend), never guess.
    """
    daily_cap=daily_request_cap(at.date())
    seen=set();spent=0;credit=0
    verified=set(verified_zero_runs)
    partial=dict(verified_unused_credits or {})
    entries={}
    today=_today_entries(at,prior)
    for item in today:
        session=item["session"];budget=item["budget"]
        if session not in RESERVATION_LIMITS or type(budget) is not int or not 0<budget<=RESERVATION_LIMITS[session]:
            raise ValueError("Invalid reservation ledger")
        # A session may be reserved again only when every earlier reservation
        # of that same session is a verified zero-usage run (pre-generation
        # crash): the retry spends the credited allowance, never new budget.
        if any(prev.get("run") not in verified for prev in entries.get(session,[])):
            raise ValueError("Duplicate session reservation")
        entries.setdefault(session,[]).append(item)
        # Evening zero-usage keeps the existing recovery-session path instead
        # of re-offering session 18 itself.
        if item.get("run") not in verified or session==18:seen.add(session)
        spent+=budget
    pulled_zero=set()
    for item in today:
        session=item["session"];budget=item["budget"]
        # The caller independently verifies the same-run zero-usage final log.
        # Credit is spendable while no later session has been reserved yet, or
        # once the same session was actually retried; an old crashed session
        # cannot be reclaimed after later sessions already spent the day.
        if item.get("run") in verified and (
                len(entries[session])>1 or
                not any(other>session and other!=RECOVERY_SESSION for other in entries)):
            credit+=budget
            if _was_pulled_forward(item):pulled_zero.add(session)
        elif session==18 and item.get("run") in partial:
            amount=partial.pop(item["run"])
            if type(amount) is not int or not 0<amount<budget:raise ValueError("Invalid verified partial credit")
            credit+=amount
    if partial:raise ValueError("Partial credit must belong to the evening reservation")
    if spent-credit>daily_cap:
        raise ValueError("Daily budget already exceeded")
    return entries,seen,spent,credit,pulled_zero

def ledger_summary(at,prior,verified_zero_runs=(),verified_unused_credits=None):
    """Gross/credit/net view of today's ledger for logging and diagnosis.

    Gross may exceed the cap when a verified zero-usage reservation and
    its retry are both recorded (16 Dec 2026: gross 76, credit 16,
    net 60). Net is the only figure that must stay within the cap.
    """
    at=at.astimezone(ROME)
    entries,seen,spent,credit,_=_ledger(at,prior,verified_zero_runs,verified_unused_credits)
    cap=daily_request_cap(at.date())
    return {"date":at.date().isoformat(),"gross_reserved":spent,"verified_credit":credit,
            "net_reserved":spent-credit,"daily_cap":cap,
            "sessions_reserved":sorted(entries),"sessions_consumed":sorted(seen)}

def budget_for(at,prior,verified_zero_runs=(),verified_unused_credits=None):
    at=at.astimezone(ROME)
    if not OPEN_HOUR<=at.hour<=CLOSE_HOUR:return None,0
    sessions=editorial_sessions(at.date())
    daily_cap=daily_request_cap(at.date())
    recovery_cap=dict(sessions)[18]
    # A delayed first execution still runs the morning session; later runs recover
    # missed sessions in chronological order. A reservation consumes its whole cap.
    entries,seen,spent,credit,pulled_zero=_ledger(at,prior,verified_zero_runs,verified_unused_credits)
    if RECOVERY_SESSION in seen:return None,0
    for hour,cap in sessions:
        # Due at its scheduled hour, or immediately when this very
        # session was pulled forward earlier today and proved
        # zero-usage: retrying it is the owner's authorised spend,
        # not a new anticipation, so scheduled runs reclaim it too.
        if (SESSION_STARTS[hour]<=at.hour or hour in pulled_zero) and hour not in seen:
            available=min(cap,daily_cap-(spent-credit))
            if available>0:return hour,available
    if credit and set(dict(sessions))<=seen and (at.hour>=18 or 18 in pulled_zero):
        available=max(0,min(recovery_cap,credit,daily_cap-(spent-credit)))
        if available:return RECOVERY_SESSION,available
    return None,0

def no_session_reason(at,prior,verified_zero_runs=(),verified_unused_credits=None):
    """Why budget_for offers nothing now; for an unambiguous guard log."""
    at=at.astimezone(ROME)
    if not OPEN_HOUR<=at.hour<=CLOSE_HOUR:return "outside_rome_editorial_window"
    summary=ledger_summary(at,prior,verified_zero_runs,verified_unused_credits)
    sessions=editorial_sessions(at.date())
    consumed=set(summary["sessions_consumed"])
    if RECOVERY_SESSION in consumed:return "all_sessions_and_recovery_consumed"
    if summary["net_reserved"]>=summary["daily_cap"]:return "daily_budget_exhausted_net"
    for hour,_cap in sessions:
        if hour not in consumed:
            if SESSION_STARTS[hour]>at.hour:
                return f"waiting_next_session_{SESSION_STARTS[hour]:02d}00_rome"
            return "session_due_but_no_budget"
    if summary["verified_credit"]:return "zero_usage_recovery_at_1800_rome"
    return "all_sessions_consumed"

def early_repair_budget(at,prior,enabled=False):
    """A one-off slice of today's existing evening reservation, not extra credit."""
    at=at.astimezone(ROME)
    if not enabled or not 6<=at.hour<18:return None,0
    if at.date().isoformat()<"2026-12-03":return None,0
    seen={x["session"] for x in _today_entries(at,prior)}
    if not {8,12}<=seen or 15 in seen or 18 in seen or RECOVERY_SESSION in seen:return None,0
    # The ordinary budget function validates the entire ledger first.
    _,available=budget_for(at.replace(hour=18),prior)
    return (15,min(6,available)) if available>0 else (None,0)

def advance_evening_budget(at,prior,enabled=False):
    """Owner-requested early start of the existing evening session, not a new session."""
    at=at.astimezone(ROME)
    if not enabled or not OPEN_HOUR<=at.hour<18:return None,0
    if at.date().isoformat()<"2026-12-03":return None,0
    seen={x["session"] for x in _today_entries(at,prior)}
    if not {8,12}<=seen or 18 in seen or RECOVERY_SESSION in seen:return None,0
    session,budget=budget_for(at.replace(hour=18),prior)
    return (session,budget) if session==18 and budget else (None,0)


def manual_recovery_budget(at,prior,verified_zero_runs=()):
    """Use a due session, or advance only the next session by at most one hour."""
    at=at.astimezone(ROME)
    session,budget=budget_for(at,prior,verified_zero_runs)
    if budget:return session,budget
    if at.date().isoformat()<"2026-12-03":return None,0
    if at.hour==11:
        session,budget=budget_for(at.replace(hour=12),prior,verified_zero_runs)
        if session==12 and budget:return session,budget
    if at.hour==17:
        return advance_evening_budget(at,prior,True)
    return None,0

def pull_forward_budget(at,prior,verified_zero_runs=(),enabled=False):
    """Owner-authorized early start of the next not-yet-due session.

    Explicit manual flag only; scheduled behaviour is unchanged. The
    reservation keeps the original session id and today's date, so when
    the scheduled hour arrives the ledger already shows that session as
    consumed and it does not run again. Only sessions of the same Rome
    day can be anticipated: tomorrow's budget is never borrowed.
    Budget is the session's own allowance, capped by the unchanged
    daily cap: no extra quota, no double spend.
    """
    at=at.astimezone(ROME)
    if not enabled or not OPEN_HOUR<=at.hour<=CLOSE_HOUR:return None,0
    # If a session is already due, the normal path owns it: pulling
    # forward must never skip a due session to reach a later one.
    _,due=budget_for(at,prior,verified_zero_runs)
    if due:return None,0
    for hour,_cap in editorial_sessions(at.date()):
        start=SESSION_STARTS[hour]
        if start<=at.hour:continue
        session,budget=budget_for(at.replace(hour=start),prior,verified_zero_runs)
        if session==hour and budget:return session,budget
        # Evening session already reserved but verified zero-usage (crash
        # before any AI call, e.g. offline-test step 16 Dec 2026): its
        # credit is offered by budget_for as the recovery session. An
        # explicit pull-forward may spend that credit now; total daily
        # cap is unchanged and the ledger then blocks the 18:00 repeat.
        if hour==18 and session==RECOVERY_SESSION and budget:return session,budget
        # Already consumed (e.g. itself pulled forward earlier): the
        # next unconsumed session is the one that may be anticipated.
        continue
    return None,0
