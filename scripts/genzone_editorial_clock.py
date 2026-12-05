"""Rome edition catch-up and conservative daily API budget reservations."""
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
def budget_for(at,prior,verified_zero_runs=(),verified_unused_credits=None):
    at=at.astimezone(ROME)
    if not OPEN_HOUR<=at.hour<=CLOSE_HOUR:return None,0
    sessions=editorial_sessions(at.date())
    daily_cap=daily_request_cap(at.date())
    recovery_cap=dict(sessions)[18]
    # A delayed first execution still runs the morning session; later runs recover
    # missed sessions in chronological order. A reservation consumes its whole cap.
    seen=set()
    spent=0
    credit=0
    verified=set(verified_zero_runs)
    partial=dict(verified_unused_credits or {})
    for item in prior:
        session=item["session"];budget=item["budget"]
        if session not in RESERVATION_LIMITS or type(budget) is not int or not 0<budget<=RESERVATION_LIMITS[session]:
            raise ValueError("Invalid reservation ledger")
        if session in seen:raise ValueError("Duplicate session reservation")
        seen.add(session);spent+=budget
        # The caller independently verifies the same-run zero-usage final log.
        if session==18 and item.get("run") in verified:credit+=budget
        elif session==18 and item.get("run") in partial:
            amount=partial.pop(item["run"])
            if type(amount) is not int or not 0<amount<budget:raise ValueError("Invalid verified partial credit")
            credit+=amount
    if partial:raise ValueError("Partial credit must belong to the evening reservation")
    if spent-credit>daily_cap or (spent>daily_cap and RECOVERY_SESSION not in seen):
        raise ValueError("Daily budget already exceeded")
    if RECOVERY_SESSION in seen:return None,0
    for hour,cap in sessions:
        if SESSION_STARTS[hour]<=at.hour and hour not in seen:
            return hour,max(0,min(cap,daily_cap-spent))
    if at.hour>=18 and credit and set(dict(sessions))<=seen:
        available=max(0,min(recovery_cap,credit,daily_cap-(spent-credit)))
        if available:return RECOVERY_SESSION,available
    return None,0

def early_repair_budget(at,prior,enabled=False):
    """A one-off slice of today's existing evening reservation, not extra credit."""
    at=at.astimezone(ROME)
    if not enabled or not 6<=at.hour<18:return None,0
    if at.date().isoformat()<"2026-12-03":return None,0
    seen={x["session"] for x in prior}
    if not {8,12}<=seen or 15 in seen or 18 in seen or RECOVERY_SESSION in seen:return None,0
    # The ordinary budget function validates the entire ledger first.
    _,available=budget_for(at.replace(hour=18),prior)
    return (15,min(6,available)) if available>0 else (None,0)

def advance_evening_budget(at,prior,enabled=False):
    """Owner-requested early start of the existing evening session, not a new session."""
    at=at.astimezone(ROME)
    if not enabled or not OPEN_HOUR<=at.hour<18:return None,0
    if at.date().isoformat()<"2026-12-03":return None,0
    seen={x["session"] for x in prior}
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
