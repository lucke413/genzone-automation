"""Rome edition catch-up and conservative daily API budget reservations."""
from datetime import datetime
from zoneinfo import ZoneInfo
ROME=ZoneInfo("Europe/Rome")
DAILY_CAP=88
SESSIONS=((8,40),(9,12),(12,12),(15,12),(18,12))
def budget_for(at,prior):
    at=at.astimezone(ROME)
    if not 8<=at.hour<=21:return None,0
    # A delayed first execution still runs the morning session; later runs recover
    # missed sessions in chronological order. A reservation consumes its whole cap.
    seen=set()
    spent=0
    for item in prior:
        session=item["session"];budget=item["budget"]
        if session not in dict(SESSIONS) or type(budget) is not int or not 0<budget<=dict(SESSIONS)[session]:
            raise ValueError("Invalid reservation ledger")
        if session in seen:raise ValueError("Duplicate session reservation")
        seen.add(session);spent+=budget
    if spent>DAILY_CAP:raise ValueError("Daily budget already exceeded")
    for hour,cap in SESSIONS:
        if hour<=at.hour and hour not in seen:
            return hour,min(cap,DAILY_CAP-spent)
    return None,0
