#!/usr/bin/env python3
"""GENZONE schedule/one-click publisher: only PRE-APPROVED dossiers.

No unreviewed stories, no WordPress edits to existing posts.
Editorial agent may prepare dossiers only after actual source and media verification.
The public WP REST API is used read-only to prevent duplicate publications.
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, date, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
from genzone_edition_policy import edition_slots, daily_target, schedulable_slots, bridge_slots

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://genzone.altervista.org"
QUEUE = ROOT / "editorial" / "approved" / "queue.json"
RESERVE = ROOT / "editorial" / "approved" / "reserve.json"
ROME = ZoneInfo("Europe/Rome")
SLOTS = bridge_slots()  # accepted slots, single source config/policy
MAX_DAILY = 15
SLOT_GRACE_MINUTES = 35
MAX_PREFLIGHT_ATTEMPTS = 5


def due_slot(at=None):
    """GitHub schedule is UTC and may arrive late. Handle CET/CEST, never double-trigger."""
    at = (at or datetime.now(ROME)).astimezone(ROME)
    minutes = at.hour * 60 + at.minute
    # Latest slot within grace: evening slots are 20 minutes apart,
    # closer than the 35-minute grace window.
    due = None
    for s in schedulable_slots(at.date()):
        h, m = map(int, s.split(":"))
        offset = minutes - (h * 60 + m)
        if 0 <= offset <= SLOT_GRACE_MINUTES:
            due = s
    return due


def elapsed_slots(at):
    at=at.astimezone(ROME)
    minute=at.hour*60+at.minute
    if minute>22*60+5:return 0
    # Timetable may exceed the cap (evening catch-up slots); pace is
    # measured against the 15/day target, never against slot count.
    return min(daily_target(at.date()),
               sum(minute>=int(x[:2])*60+int(x[3:]) for x in schedulable_slots(at.date())))


def load_queue(tolerant=False):
    if not QUEUE.is_file():
        raise ValueError("Missing approved queue: " + str(QUEUE))
    obj = json.loads(QUEUE.read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or not isinstance(obj.get("articles"), list):
        raise ValueError("Invalid approved queue JSON")
    if obj["articles"]:
        edition_date = obj.get("edition_date")
        if not isinstance(edition_date, str):
            raise ValueError("Nonempty queue requires edition_date in Rome")
        try:
            if date.fromisoformat(edition_date).isoformat()!=edition_date:
                raise ValueError("Noncanonical edition date")
        except ValueError:
            raise ValueError("Invalid edition_date YYYY-MM-DD")
    out, seen = [], set()
    # Review must be present in the actual article, not merely in the queue.
    from genzone_publish_pilot import validate_pilot
    for item in obj["articles"]:
        try:
            if not isinstance(item, dict) or set(item) - {"manifest", "priority"}:
                raise ValueError("Unexpected fields in approved queue")
            name = item.get("manifest")
            if not isinstance(name, str) or not name.startswith("editorial/pilot/") or not name.endswith(".json"):
                raise ValueError("Queue must use editorial/pilot/*.json manifests")
            path = (ROOT / name).resolve()
            if not path.is_relative_to((ROOT / "editorial" / "pilot").resolve()) or not path.is_file():
                raise ValueError("Manifest missing or outside approved pilot scope")
            doc = json.loads(path.read_text(encoding="utf-8"))
            validate_pilot(doc)
            slug = doc["slug"]
            if slug in seen:
                raise ValueError("Repeated slug in queue: " + slug)
            seen.add(slug)
            priority = item.get("priority", 50)
            if type(priority) is not int or not 0 <= priority <= 100:
                raise ValueError("Priority must be an integer 0..100")
            out.append({"manifest": name, "slug": slug, "priority": priority})
        except (ValueError,TypeError,KeyError,OSError) as exc:
            if not tolerant:raise
            print("SKIP invalid queue entry:",type(exc).__name__,flush=True)
    return sorted(out, key=lambda item: (item["priority"], item["manifest"]))


def load_reserve(at=None,tolerant=False):
    """Only pre-approved evergreen manifests, within explicit validity window.
    No AI needed at release time. An empty bank is safe, never fake readiness."""
    at=(at or datetime.now(ROME)).astimezone(ROME).date()
    if not RESERVE.is_file():
        return []
    obj=json.loads(RESERVE.read_text(encoding="utf-8"))
    if not isinstance(obj,dict) or not isinstance(obj.get("articles"),list):
        raise ValueError("Invalid reserve bank")
    from genzone_publish_pilot import validate_pilot
    out=[];seen=set()
    for item in obj["articles"]:
        try:
            if not isinstance(item,dict) or set(item)!={"manifest","priority","valid_from","valid_until","type"} or item["type"]!="evergreen":
                raise ValueError("Reserve requires explicit evergreen approval and dates")
            begin=date.fromisoformat(item["valid_from"]);end=date.fromisoformat(item["valid_until"])
            if end<begin or (end-begin).days>90:
                raise ValueError("Reserve validity must be 0..90 days")
            if not begin<=at<=end:
                if tolerant:print("SKIP reserve outside validity:",item.get("manifest"),begin,end,flush=True)
                continue
            name=item["manifest"]
            if not isinstance(name,str) or not name.startswith("editorial/pilot/") or not name.endswith(".json"):
                raise ValueError("Invalid reserve manifest path")
            path=(ROOT/name).resolve()
            if not path.is_relative_to((ROOT/"editorial"/"pilot").resolve()) or not path.is_file():
                raise ValueError("Missing reserve manifest")
            doc=json.loads(path.read_text(encoding="utf-8"))
            validate_pilot(doc)
            if doc["slug"] in seen:raise ValueError("Repeated reserve slug")
            seen.add(doc["slug"])
            priority=item["priority"]
            if type(priority) is not int or not 0<=priority<=100:raise ValueError("Invalid reserve priority")
            out.append({"manifest":name,"slug":doc["slug"],"priority":priority,"reserve":True})
        except (ValueError,TypeError,KeyError,OSError) as exc:
            if not tolerant:raise
            print("SKIP invalid reserve entry:",item.get("manifest") if isinstance(item,dict) else item,type(exc).__name__,str(exc)[:160],flush=True)
    return sorted(out,key=lambda x:(x["priority"],x["manifest"]))

def combined_queue(daily,reserve):
    seen={x["slug"] for x in daily}
    return daily+[x for x in reserve if x["slug"] not in seen]


def public_posts(params):
    query = urlencode(params)
    url = SITE + "/wp-json/wp/v2/posts?" + query
    req = Request(url, headers={"User-Agent": "GENZONE-SafeScheduler/1.0",
                                "Accept": "application/json"})
    with urlopen(req, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError("WordPress read-only API unavailable")
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise RuntimeError("WordPress response unexpectedly large")
    obj = json.loads(raw)
    if not isinstance(obj, list):
        raise RuntimeError("WordPress did not return public posts list")
    return obj


def already_online(slug):
    matches = public_posts({"slug": slug, "per_page": 10, "_fields": "id,slug,status"})
    if any(post.get("slug") == slug for post in matches):
        print("SKIP already published: " + slug, flush=True)
        return True
    return False


def published_rome(post):
    """Use WP UTC timestamp rather than assuming site setting matches Rome."""
    value = post.get("date_gmt")
    if not isinstance(value, str):
        raise RuntimeError("Missing UTC publication date; quota unknown")
    try:
        stamp = datetime.fromisoformat(value)
        stamp = stamp.replace(tzinfo=timezone.utc) if stamp.tzinfo is None else stamp
        return stamp.astimezone(ROME)
    except ValueError as exc:
        raise RuntimeError("Invalid UTC publication date") from exc


def today_times(at):
    day = at.astimezone(ROME).date()
    posts = public_posts({"per_page": 100, "orderby": "date", "order": "desc",
                          "_fields": "id,date_gmt,status"})
    times = [published_rome(post) for post in posts]
    if len(times) == 100 and min(times).date() >= day:
        raise RuntimeError("100+ daily results; quota unknown, fail closed")
    return [stamp for stamp in times if stamp.date() == day]


def today_count(at):
    return len(today_times(at))


def slot_occupied(times, at, slot):
    """Avoid two scheduled releases if adjacent UTC triggers hit one Rome slot."""
    at = at.astimezone(ROME)
    slots = schedulable_slots(at.date())
    if slot not in slots:
        return False
    h, m = map(int, slot.split(":"))
    start = at.replace(hour=h, minute=m, second=0, microsecond=0)
    index = slots.index(slot)
    if index+1 < len(slots):
        h, m = map(int, slots[index+1].split(":"))
        end = at.replace(hour=h, minute=m, second=0, microsecond=0)
    else:
        end = at.replace(hour=23, minute=59, second=59, microsecond=999999)
    return any(start <= stamp.astimezone(ROME) < end for stamp in times)


def run(mode, max_items=1, manifest=None):
    now = datetime.now(ROME)
    slot = due_slot(now)
    target = daily_target(now.date())
    print("GENZONE scheduler:", mode, "Rome:", now.isoformat(),
          "slot:", slot, "target:", target, "daily articles", flush=True)
    try:
        queue = load_queue(tolerant=True)
        edition = json.loads(QUEUE.read_text(encoding="utf-8")).get("edition_date")
    except (ValueError,OSError,TypeError,KeyError) as exc:
        print("Daily queue unavailable; valid reserve may still be used:",type(exc).__name__,flush=True)
        queue=[];edition=None
    print("Edition date:", edition, "approved candidate manifests:", len(queue), flush=True)
    if edition != now.date().isoformat():
        print("Stale or absent daily edition; only valid evergreen reserves may be considered.")
        queue=[]
    try:reserve=load_reserve(now,tolerant=True)
    except (ValueError,OSError,TypeError,KeyError) as exc:
        print("Reserve unavailable; valid daily queue may still be used:",type(exc).__name__,flush=True)
        reserve=[]
    print("Valid approved reserve manifests:",len(reserve),flush=True)
    from genzone_news_policy import active as freshness_active,news_queue,reserve_count,reserve_available,reserve_slot_allowed,verified_news
    queue=news_queue(queue,reserve,now,ROOT)
    fresh_slugs={x["slug"] for x in queue}
    reserve_slugs={x["slug"] for x in reserve}
    queue=combined_queue(queue,reserve)
    if mode == "check":
        for item in queue:
            print("READY FOR READ-ONLY CHECK:", item["slug"])
        return 0
    if mode == "due" and not elapsed_slots(now):
        print("No elapsed publication slot in Rome; outside release window.")
        return 0
    if not queue:
        print("No reviewed, new content in queue; never invent an article.")
        return 0
    if mode == "single":
        if not manifest:
            raise ValueError("Single mode requires exact queue manifest")
        queue = [item for item in queue if item["manifest"] == manifest]
        if not queue:
            raise ValueError("Manifest not present in the approved queue")
    if not os.environ.get("GENZONE_BRIDGE_SECRET", "").strip():
        raise ValueError("GENZONE_BRIDGE_SECRET missing: live publication blocked")
    times = today_times(now)
    count = len(times)
    if mode == "due" and (count>=elapsed_slots(now) or any(0<=(now-t).total_seconds()<20*60 for t in times)):
        print("Publication pace up to date or last article less than 20 minutes ago.",flush=True)
        return 0
    remaining = max(0, target - count)
    print("Public WP posts dated today:", count, "remaining:", remaining)
    if remaining <= 0:
        print("Daily limit reached. No new publications.")
        return 0
    limit = 1 if mode in ("single", "due", "one") else min(max_items, remaining)
    used_reserves=0;mix={}
    from genzone_topic_mix import strict_mix,mix_allows,inventory_counts,public_category_lookup,reader_relevant
    if freshness_active(now.date()):
        from genzone_bridge import request
        inv=request("schedule-inventory",{},os.environ["GENZONE_BRIDGE_SECRET"].strip())
        if inv.get("ok") is not True:raise RuntimeError("Reserve quota cannot be confirmed")
        used_reserves=reserve_count(inv["rows"],fresh_slugs,reserve_slugs)
        count=max(count,sum(x.get("kind")!="breaking" and x.get("status") in {"publish","future"} for x in inv["rows"]))
        limit=min(limit,max(0,target-count))
    published = 0
    preflight_failures=0
    # Dedupe definitivo prima della pubblicazione/programmazione:
    # slug/titolo normalizzato/tema contro pubblicati+programmati
    # oggi e ultimi 7 giorni. Duplicato = salta solo quel candidato.
    from genzone_dedupe import load_dedupe_rows,dedupe_skip
    _secret=os.environ.get("GENZONE_BRIDGE_SECRET","").strip()
    _ping=_inv=None
    try:
        from genzone_bridge import request as _bridge_request
        _ping=_bridge_request("ping",{},_secret)
        _inv=_bridge_request("schedule-inventory",{},_secret)
    except Exception as exc:
        print("DEDUPE_DEGRADED inventory unavailable:",str(exc)[:160],flush=True)
        from genzone_bridge import request as _bridge_request
    dedupe_rows,dedupe_source=load_dedupe_rows(_secret,_ping,_inv,_bridge_request)
    print("DEDUPE INDEX:",len(dedupe_rows),"rows source="+dedupe_source,flush=True)
    from genzone_media_budget import Deadline,EDITION_BUDGET_S,article_slice
    edition_deadline=Deadline(EDITION_BUDGET_S(),"edition")
    reserved_sources=set()
    for item in queue:
        if published >= limit:
            break
        if edition_deadline.expired(60):
            print("EDITION BUDGET EXHAUSTED: stopping gracefully",flush=True);break
        if already_online(item["slug"]):
            continue
        is_reserve=bool(item.get("reserve") or item["slug"] in reserve_slugs)
        if is_reserve and (not reserve_available(datetime.now(ROME),used_reserves) or not reserve_slot_allowed(None,datetime.now(ROME))):continue
        # A read-only preflight failure is local to this candidate; try another.
        # Never retry ambiguous WordPress writes or relax the editorial gate.
        if preflight_failures>=MAX_PREFLIGHT_ATTEMPTS:
            print("Read-only preflight failure budget reached; stop safely.")
            break
        try:
            # Cheap validation only: photo search runs once inside the
            # pilot under its article deadline (no double unbounded
            # search in scheduler preflight, publisher #238/#239).
            from genzone_publish_pilot import validate_pilot
            doc=json.loads((ROOT/item["manifest"]).read_text(encoding="utf-8"))
            validate_pilot(doc,require_visual_approval=False)
            # Fix13: category mix orders, never holds an approved article.
            from genzone_focus_keyword import prepare_focus_keyword
            prepare_focus_keyword(doc)
            if freshness_active(now.date()) and not is_reserve and not verified_news(doc,datetime.now(ROME)):raise ValueError("Current-news source stale")
            if doc.get('poll') is not None:
                from genzone_publish_pilot import validate_poll_text
                validate_poll_text(doc['poll'])
            if dedupe_skip(doc,dedupe_rows):continue
        except (ValueError,TypeError,KeyError,OSError,RuntimeError) as exc:
            preflight_failures+=1
            print("SKIP candidate: read-only media preflight failed",item["slug"],str(exc)[:240],flush=True)
            continue
        # Re-check quota and time just before writing: manual or queued runs
        # may have moved since the beginning of this execution.
        current = datetime.now(ROME)
        if current.date() != now.date():
            print("Rome day changed; stop safely.")
            break
        fresh_times = today_times(current)
        if len(fresh_times) >= target or (mode == "due" and (len(fresh_times)>=elapsed_slots(current) or any(0<=(current-t).total_seconds()<20*60 for t in fresh_times))):
            print("Daily limit or slot already occupied; stop safely.")
            break
        # Validate again within the publisher and verify real Commons licenses before writing.
        cmd = [sys.executable, "scripts/genzone_publish_pilot.py",
               "--manifest", item["manifest"], "--mode", "publish",
               "--confirm-live", "PUBBLICA-UN-ARTICOLO"]
        print("Publishing approved and checked:", item["slug"], "reserve:",item.get("reserve",False), flush=True)
        budget=article_slice(edition_deadline,max(1,limit-published))
        result_file=str(ROOT/".genzone-pilot-result.json")
        try:os.unlink(result_file)
        except OSError:pass
        env=dict(os.environ,GENZONE_ARTICLE_BUDGET_S=str(int(budget)),
                 GENZONE_RESERVED_SOURCES=",".join(sorted(reserved_sources)),
                 GENZONE_PILOT_RESULT=result_file)
        print("ARTICLE BUDGET S:",item["slug"],int(budget),flush=True)
        try:subprocess.run(cmd, cwd=str(ROOT), check=True, timeout=budget+45,env=env)
        except subprocess.TimeoutExpired:
            # Isolation: verify landing, never retry blindly, edition goes on.
            print("ARTICLE_TIMEOUT_SKIP:",item["slug"],"continuing edition",flush=True)
            if already_online(item["slug"]):
                published+=1
                print("ARTICLE_TIMEOUT_LANDED:",item["slug"],flush=True)
            continue
        except subprocess.CalledProcessError as exc:
            if exc.returncode in (22,23):
                print("GRAPHIC_BRIDGE_REQUIRED: approved article retained",item["slug"],flush=True);continue
            if exc.returncode in (21,24,25,26):
                print({21:"SLOT_REJECTED_SKIP",24:"GRAPHIC_INVALID_SKIP",25:"SEO_KEYWORD_SKIP",26:"BRIDGE_CANDIDATE_SKIP"}[exc.returncode],item["slug"],"rejected before creation, continuing edition",flush=True);continue
            raise
        if not already_online(item["slug"]):
            raise RuntimeError("Publication was not confirmed by WordPress")
        try:
            reserved_sources.update(json.loads(open(result_file).read()).get("source_keys") or [])
        except (OSError,ValueError,TypeError):
            pass
        dedupe_rows.append({"slug":item["slug"],"title":doc.get("title"),"focus_keyword":doc.get("focus_keyword"),"status":"publish"})
        published += 1
        if is_reserve:used_reserves+=1
        mix[doc["category_slug"]]=mix.get(doc["category_slug"],0)+1
    print("NEW ARTICLES CONFIRMED:", published, flush=True)
    print("READ-ONLY PREFLIGHT FAILURES:",preflight_failures,flush=True)
    if mode in ("due","one","single","ready") and published==0 and preflight_failures:
        return 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("check", "due", "one", "ready", "single"), default="check")
    parser.add_argument("--max-items", type=int, default=15)
    parser.add_argument("--manifest", default="")
    args = parser.parse_args()
    try:
        sys.exit(run(args.mode, max(1, min(args.max_items, MAX_DAILY)), args.manifest))
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError,
            json.JSONDecodeError) as exc:
        print("GENZONE scheduler STOPPED safely:", exc, file=sys.stderr)
        sys.exit(1)
