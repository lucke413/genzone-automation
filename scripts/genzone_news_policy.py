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

def manual_edition_current(doc,now):
    """Finale 16/12/2026 (Luca: drastic control reduction, remaining
    articles scheduled tonight). A manually reviewed same-day edition
    dossier is current when: manual_edition_date is today (Rome), the
    truth review passed, it was reviewed today, and its REAL source
    date is at most manual_edition_max_source_age_days old (event or
    trend still live: future festival/series, recent release/trend).
    Dates are never falsified; automatic dossiers keep the 72h gate."""
    ev=doc.get("approval_evidence") if isinstance(doc,dict) else None
    if not isinstance(ev,dict):return False
    today=now.astimezone(ROME).date()
    if ev.get("manual_edition_date")!=today.isoformat():return False
    from genzone_media_policy import truth_review
    if not truth_review(ev.get("editorial_review")):return False
    reviewed=source_stamp(ev.get("reviewed_at"))
    if not reviewed or reviewed.astimezone(ROME).date()!=today:return False
    stamp=source_stamp(doc.get("news_published_at"))
    if not stamp:return False
    max_age=timedelta(days=rules().get("manual_edition_max_source_age_days",30))
    return timedelta(0)<=now-stamp<=max_age

def verified_news(doc,now):
    if not isinstance(doc,dict) or doc.get("publication_kind")=="breaking":return False
    if manual_edition_current(doc,now):
        # Graphic dossiers still need their approved pertinent cover.
        from genzone_media_policy import MANUAL_GRAPHIC,approved_graphic
        if doc.get("approval_method")==MANUAL_GRAPHIC and not approved_graphic(doc):return False
        return True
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
        # Fix13: actual source date freshness is the gate; no separate
        # current-angle judgement discards a fresh truthful article.
        return fresh_source(ev.get("primary_published_at"),now)
    return fresh_source(doc.get("news_published_at"),now)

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
