"""Date-effective Rome edition policy. Existing December 1 schedule is grandfathered."""
import json
from datetime import date,datetime,timedelta
from zoneinfo import ZoneInfo
ROME=ZoneInfo('Europe/Rome')
from pathlib import Path
from functools import lru_cache

@lru_cache(maxsize=1)
def publication_policy():
    root=Path(__file__).resolve().parents[1]
    return json.loads((root/"config/editions.json").read_text(encoding="utf-8"))["publication"]

def effective(day):
    return day >= date.fromisoformat(publication_policy()["ordinary_policy_effective_date"])

def bridge_slots():
    # Installed Secure Bridge 1.5.2/revision 2 permits precisely these slots.
    return tuple(publication_policy()['legacy_daily_slots_rome'])

def edition_slots(day):
    cfg=publication_policy()
    slots=tuple(cfg["daily_slots_rome"] if effective(day) else cfg["legacy_daily_slots_rome"])
    target=cfg["max_articles_per_day"] if effective(day) else 15
    if type(target) is not int or len(slots)!=target or len(set(slots))!=target or slots!=tuple(sorted(slots)):
        raise ValueError("Invalid daily edition slot configuration")
    if not set(slots).issubset(bridge_slots()):
        raise ValueError("Edition contains slots unsupported by installed WordPress bridge")
    return slots

class UnsafeScheduleSlot(ValueError):
    """Explicit local refusal before any WordPress post write."""

def validate_schedule_rome(value, now=None):
    now=(now or datetime.now(ROME)).astimezone(ROME)
    try:
        at=datetime.strptime(value,"%Y-%m-%dT%H:%M:%S").replace(tzinfo=ROME)
    except (ValueError,TypeError) as exc:
        raise UnsafeScheduleSlot("Invalid Rome schedule") from exc
    if (at.strftime("%Y-%m-%dT%H:%M:%S")!=value or at.second!=0 or at.date()!=now.date()
            or at.strftime("%H:%M") not in (bridge_slots() if at.date()>=date(2026,12,3) else edition_slots(at.date())) or at-now<timedelta(minutes=2)):
        raise UnsafeScheduleSlot("Schedule slot unsupported, expired or too close; no post created")
    return at

def daily_target(day):
    return len(edition_slots(day))

def editorial_sessions(day):
    if not effective(day):
        return ((8,40),(12,24),(18,24))
    cfg=publication_policy()["gemini_pilot"]["recovery"]
    return ((8,cfg["morning_request_cap"]),(12,cfg["recovery_request_cap"]),(18,cfg["recovery_request_cap"]))

def daily_request_cap(day):
    caps=editorial_sessions(day)
    total=sum(x[1] for x in caps)
    if effective(day) and total!=publication_policy()["gemini_pilot"]["recovery"]["planned_scheduled_requests_max"]:
        raise ValueError("Inconsistent editorial request budget")
    return total
