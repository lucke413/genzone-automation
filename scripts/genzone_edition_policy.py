"""Date-effective Rome edition policy. Existing December 1 schedule is grandfathered.

Autonomia 17/12/2026 -- desired vs accepted slots:
``daily_slots_rome`` (26, evening every 20 minutes, fix13) is the DESIRED
timetable. The bridge actually installed on Altervista is not the repo PHP
(evidence 16/12: schedule attempts on the new evening times rejected with
``gzbr_schedule_time`` HTTP 400 before post creation, immediate ``single``
succeeded; other installed-bridge codes also differ from the repo). Its
allowlist is the legacy 15 (evening hourly). ``schedule_revision==2`` in the
ping therefore does NOT prove the new slots are accepted.

Schedulers must only offer ACCEPTED slots: the ping-advertised ``rome_slots``
when the (updated) bridge provides them, otherwise the conservative
``bridge_installed_slots_rome``. Desired-but-unaccepted slots are never sent;
the native scheduler rescues the shortfall with an internal immediate
(single) fallback instead of aborting or dropping the article.
"""
import json,os,re
from datetime import date,datetime,timedelta
from zoneinfo import ZoneInfo
ROME=ZoneInfo('Europe/Rome')
from pathlib import Path
from functools import lru_cache

_SLOT_RE=r"(?:[01]\d|2[0-3]):[0-5]\d"

@lru_cache(maxsize=1)
def publication_policy():
    root=Path(__file__).resolve().parents[1]
    return json.loads((root/"config/editions.json").read_text(encoding="utf-8"))["publication"]

def effective(day):
    return day >= date.fromisoformat(publication_policy()["ordinary_policy_effective_date"])

def _valid_slots(values):
    return (isinstance(values,(list,tuple)) and bool(values)
            and all(isinstance(x,str) and re.fullmatch(_SLOT_RE,x) for x in values)
            and len(set(values))==len(values) and tuple(values)==tuple(sorted(values)))

def installed_bridge_slots():
    """Allowlist assumed for the bridge installed on Altervista (15)."""
    cfg=publication_policy()
    slots=tuple(cfg.get("bridge_installed_slots_rome") or cfg["legacy_daily_slots_rome"])
    if not _valid_slots(slots):
        raise ValueError("Invalid bridge_installed_slots_rome configuration")
    return slots

def bridge_slots():
    # Back-compat name: slots the INSTALLED bridge is assumed to accept.
    # (The repo PHP gzbr_rome_slots() is the desired 26 and only becomes
    # authoritative once installed and advertised via ping rome_slots.)
    return installed_bridge_slots()

def desired_slots(day):
    cfg=publication_policy()
    return tuple(cfg["daily_slots_rome"] if effective(day) else cfg["legacy_daily_slots_rome"])

def edition_slots(day):
    cfg=publication_policy()
    slots=desired_slots(day)
    target=cfg["max_articles_per_day"] if effective(day) else 15
    # The desired timetable may offer more placements than the daily cap
    # (evening catch-up every 20 minutes); the cap itself never grows.
    # It may also exceed what the installed bridge accepts: that is a
    # scheduling constraint (schedulable_slots), not a config error.
    if type(target) is not int or len(slots)<target or not _valid_slots(slots):
        raise ValueError("Invalid daily edition slot configuration")
    return slots

def accepted_slots(advertised=None):
    """Slots the bridge will accept: ping-advertised if sane, else installed.

    ``advertised`` may be the ping ``rome_slots`` list or a comma-separated
    string (GENZONE_BRIDGE_SLOTS env passed to the publisher subprocess).
    Anything malformed falls back to the conservative installed allowlist:
    never guess a wider allowlist than the evidence supports.
    """
    if advertised is None:
        advertised=os.environ.get("GENZONE_BRIDGE_SLOTS") or None
    if isinstance(advertised,str):
        advertised=[x.strip() for x in advertised.split(",") if x.strip()]
    if _valid_slots(advertised):
        return tuple(advertised)
    return installed_bridge_slots()

def schedulable_slots(day,advertised=None):
    """Desired slots the bridge actually accepts, in timetable order."""
    accepted=set(accepted_slots(advertised))
    return tuple(s for s in edition_slots(day) if s in accepted)

def unaccepted_desired_slots(day,advertised=None):
    accepted=set(accepted_slots(advertised))
    return tuple(s for s in edition_slots(day) if s not in accepted)

class UnsafeScheduleSlot(ValueError):
    """Explicit local refusal before any WordPress post write."""

def validate_schedule_rome(value, now=None, advertised=None):
    now=(now or datetime.now(ROME)).astimezone(ROME)
    try:
        at=datetime.strptime(value,"%Y-%m-%dT%H:%M:%S").replace(tzinfo=ROME)
    except (ValueError,TypeError) as exc:
        raise UnsafeScheduleSlot("Invalid Rome schedule") from exc
    allowed=(schedulable_slots(at.date(),advertised)
             if at.date()>=date(2026,12,3) else edition_slots(at.date()))
    if (at.strftime("%Y-%m-%dT%H:%M:%S")!=value or at.second!=0 or at.date()!=now.date()
            or at.strftime("%H:%M") not in allowed or at-now<timedelta(minutes=2)):
        raise UnsafeScheduleSlot("Schedule slot unsupported, expired or too close; no post created")
    return at

def daily_target(day):
    # Cap is max_articles_per_day (15), not the number of timetable slots.
    edition_slots(day)  # validate configuration
    return publication_policy()["max_articles_per_day"] if effective(day) else 15

def editorial_sessions(day):
    if not effective(day):
        return ((8,40),(12,24),(18,24))
    cfg=publication_policy()["gemini_pilot"]["recovery"]
    return ((8,cfg["morning_request_cap"]),(12,cfg["recovery_request_cap"]),(18,cfg.get("evening_request_cap",cfg["recovery_request_cap"])))

def daily_request_cap(day):
    caps=editorial_sessions(day)
    total=sum(x[1] for x in caps)
    if effective(day) and total!=publication_policy()["gemini_pilot"]["recovery"]["planned_scheduled_requests_max"]:
        raise ValueError("Inconsistent editorial request budget")
    return total
