"""Date-effective freshness and evergreen limits; no network or new AI budget."""
import json
from datetime import datetime, date, timezone, timedelta
from genzone_edition_policy import publication_policy, ROME

def rules():
    return publication_policy()["current_news_policy"]

def active(day):
    return day >= date.fromisoformat(rules()["effective_date"])

def source_stamp(value):
    if not isinstance(value,str) or not value.strip():return None
    try:
        # Exact datetimes or a calendar publication date; assume Rome only
        # for date-only/naive official timestamps, never use crawl time.
        stamp=datetime.fromisoformat(value.replace("Z","+00:00"))
        return stamp.replace(tzinfo=ROME) if stamp.tzinfo is None else stamp
    except (ValueError,TypeError):
        return None

def fresh_source(value,now):
    stamp=source_stamp(value)
    return bool(stamp and timedelta(0)<=now-stamp<=timedelta(hours=rules()["maximum_source_age_hours"]))

def verified_news(doc,now):
    if not isinstance(doc,dict) or doc.get("publication_kind")=="breaking":return False
    from genzone_media_policy import NEWS_PHOTO,NEWS_GRAPHIC,MANUAL_GRAPHIC,approved_graphic
    if doc.get("approval_method")==MANUAL_GRAPHIC:
        ev=doc.get("approval_evidence",{})
        if not approved_graphic(doc):return False
        # Explicitly dated first-party launch, not pretending the product
        # page was published today.
        if ev.get("evidence_kind")=="official_launch_calendar":
            return fresh_source(doc.get("news_event_at"),now)
        return fresh_source(doc.get("news_published_at"),now)
    if doc.get("approval_method") in {NEWS_PHOTO,NEWS_GRAPHIC}:
        ev=doc.get("approval_evidence",{})
        checked=(ev.get("visual_review",{}).get("current_news_angle") is True if doc["approval_method"]==NEWS_PHOTO else approved_graphic(doc))
        return ev.get("current_news_angle") is True and checked and fresh_source(ev.get("primary_published_at"),now)
    # A human-reviewed daily dossier needs explicit actual source date and
    # current angle approval, not merely a newly assigned edition date.
    return doc.get("review",{}).get("current_news_angle") is True and fresh_source(doc.get("news_published_at"),now)

def news_queue(daily,reserve,now,root):
    if not active(now.astimezone(ROME).date()):return daily
    evergreen={x["slug"] for x in reserve}
    result=[]
    for item in daily:
        if item["slug"] in evergreen or item.get("reserve"):
            continue # Only use the explicitly approved reserve queue, not daily slots.
        try:
            doc=json.loads((root/item["manifest"]).read_text(encoding="utf-8"))
            if verified_news(doc,now):result.append(item)
            else:print("FRESHNESS SKIP: missing or stale current-news evidence",item["slug"],flush=True)
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            print("FRESHNESS SKIP: invalid current-news dossier",item.get("slug"),flush=True)
    return result

def reserve_count(rows,fresh_slugs,reserve_slugs):
    # Unknown already-published items are conservatively counted as reserve,
    # including when the day's approved artifact is unavailable.
    return sum(row.get("slug") in reserve_slugs or row.get("slug") not in fresh_slugs for row in rows
               if row.get("kind")!="breaking" and row.get("status","publish") in {"publish","future"})

def reserve_available(now,used):
    if not active(now.astimezone(ROME).date()):return True
    return used<rules()["maximum_evergreen_per_day"] and now.astimezone(ROME).strftime("%H:%M")>=rules()["reserve_earliest_rome"]

def reserve_slot_allowed(at,now):
    if not active(now.astimezone(ROME).date()):return True
    return (at or now).astimezone(ROME).strftime("%H:%M")>=rules()["reserve_schedule_earliest_rome"]

def morning_emergency_reserve(now,used,confirmed,immediate):
    """One already-approved reserve only when the edition is still empty."""
    local=now.astimezone(ROME)
    return (active(local.date()) and used==0 and confirmed==0 and immediate is True
            and "09:45"<=local.strftime("%H:%M")<="22:05"
            and rules()["maximum_evergreen_per_day"]>=1)
