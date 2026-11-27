"""Rome edition catch-up and conservative daily API budget reservations."""
from datetime import datetime
from zoneinfo import ZoneInfo
ROME=ZoneInfo("Europe/Rome")
DAILY_CAP=88
SESSIONS=((8,40),(12,24),(18,24))
# Preserve previous reservation IDs/caps for the cutover day, without re-spending.
RESERVATION_LIMITS={**dict(SESSIONS),9:12,15:12}
SESSION_STARTS={8:6,12:12,18:18}
OPEN_HOUR=6
CLOSE_HOUR=21
def budget_for(at,prior):
    at=at.astimezone(ROME)
    if not OPEN_HOUR<=at.hour<=CLOSE_HOUR:return None,0
    # A delayed first execution still runs the morning session; later runs recover
    # missed sessions in chronological order. A reservation consumes its whole cap.
    seen=set()
    spent=0
    for item in prior:
        session=item["session"];budget=item["budget"]
        if session not in RESERVATION_LIMITS or type(budget) is not int or not 0<budget<=RESERVATION_LIMITS[session]:
            raise ValueError("Invalid reservation ledger")
        if session in seen:raise ValueError("Duplicate session reservation")
        seen.add(session);spent+=budget
    if spent>DAILY_CAP:raise ValueError("Daily budget already exceeded")
    for hour,cap in SESSIONS:
        if SESSION_STARTS[hour]<=at.hour and hour not in seen:
            return hour,min(cap,DAILY_CAP-spent)
    return None,0
