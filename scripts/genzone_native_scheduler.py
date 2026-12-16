#!/usr/bin/env python3
"""Schedule approved dossiers directly on WordPress if the installed bridge supports it.
Exit 20 means legacy bridge; no writes attempted. All other failures stop, never fall back after writes.
"""
import json,os,subprocess,sys
from datetime import datetime,timedelta
from genzone_daily_scheduler import ROME,ROOT,QUEUE,load_queue,load_reserve,combined_queue,already_online
from genzone_edition_policy import edition_slots,daily_target
from genzone_bridge import request
from genzone_publish_pilot import choose_media
from genzone_image_audit import ensure_unused,source_key,archive_inventory
from genzone_topic_mix import edition_topics


def editorial_order(queue, today, day):
    """Fill the outstanding topic slots using approved material, then allow overflow."""
    from collections import Counter
    categories = {}
    for item in queue:
        if "manifest" in item:
            doc = json.loads((ROOT / item["manifest"]).read_text())
            categories[item["slug"]] = doc.get("category_slug")
    counts = Counter(categories.get(row["slug"]) for row in today)
    known = {row["slug"] for row in today}
    remaining = [item for item in queue if item["slug"] not in known]
    selected = []
    for topic in edition_topics(day):
        if counts[topic]:
            counts[topic] -= 1
            continue
        candidate = next((item for item in remaining if categories.get(item["slug"]) == topic), None)
        if candidate is not None:
            selected.append(candidate)
            remaining.remove(candidate)
    return selected + remaining


def run():
    secret=os.environ.get("GENZONE_BRIDGE_SECRET","").strip()
    ping=request("ping",{},secret)
    if ping.get("schedule_revision")!=2:return 20
    released=request("release-due-future",{},secret)
    if released.get("ok") is not True:raise RuntimeError("Overdue release check failed")
    print("DUE WORDPRESS POSTS RELEASED:",released.get("published_ids",[]),flush=True)
    now=datetime.now(ROME);day=now.date().isoformat()
    target=daily_target(now.date()); planned_slots=edition_slots(now.date())
    # X Factor dossier withdrawn by site owner; never retry this draft.
    inv=request("schedule-inventory",{},secret)
    if inv.get("ok") is not True:raise RuntimeError("Schedule inventory not verified")
    all_today=inv["rows"];today=[x for x in all_today if x.get("kind")!="breaking" and x.get("status") in {"publish","future"}];pending=inv["pending"]
    known={x["slug"] for x in all_today+pending}
    taken={x["rome"][11:16] for x in today if x["status"]=="future"}
    # Existing posts consume today's allowance. Future slots also respect spacing.
    times=[datetime.fromisoformat(x["rome"]).replace(tzinfo=ROME) for x in today]
    slots=[]
    for slot in planned_slots:
        at=datetime.fromisoformat(day+"T"+slot+":00").replace(tzinfo=ROME)
        if slot not in taken and at>=now+timedelta(minutes=3) and all(abs((at-t).total_seconds())>=20*60 for t in times):slots.append(at)
    published=sum(row["status"]=="publish" for row in today)
    elapsed=sum(slot<=now.strftime("%H:%M") for slot in planned_slots)
    # When the remaining regular slots cannot cover the shortfall, allow
    # a catch-up between them after ten minutes of separation.
    spacing = 600 if len(today) + len(slots) < target else 1200
    if now.strftime("%H:%M") <= "22:05" and elapsed>published and all(abs((now-t).total_seconds())>=spacing for t in times):
        # Catch up one missed slot immediately; keep subsequent publications spaced.
        slots=[None]+[at for at in slots if (at-now).total_seconds()>=spacing]
    # If delayed generation left regular slots unusable, fill from the
    # already-supported legacy timetable. Never exceed today's 10-post cap.
    if now.date().isoformat()>="2026-12-03" and len(slots)<max(0,target-len(today)):
        from genzone_edition_policy import bridge_slots
        for slot in bridge_slots():
            at=datetime.fromisoformat(day+"T"+slot+":00").replace(tzinfo=ROME)
            if slot in taken or at<now+timedelta(minutes=3):continue
            occupied=times+[s or now for s in slots]
            if any(abs((at-t).total_seconds())<20*60 for t in occupied):continue
            slots.append(at)
        slots.sort(key=lambda x:x or now)
    slots=slots[:max(0,target-len(today))]
    print("WORDPRESS TODAY INVENTORY:",len(today),"future slots available",len(slots),flush=True)
    try:daily=load_queue(tolerant=True) if json.loads(QUEUE.read_text()).get("edition_date")==day else []
    except (ValueError,OSError,TypeError,KeyError):
        print("DAILY QUEUE UNAVAILABLE; independent reserve remains eligible",flush=True);daily=[]
    try:reserve=load_reserve(now,tolerant=True)
    except (ValueError,OSError,TypeError,KeyError):
        print("RESERVE QUEUE UNAVAILABLE; daily articles remain eligible",flush=True);reserve=[]
    from genzone_news_policy import active as freshness_active, news_queue, reserve_count, reserve_available, reserve_slot_allowed, morning_emergency_reserve
    from genzone_topic_mix import strict_mix,mix_allows,inventory_counts,public_category_lookup,reader_relevant
    mix={}
    daily=news_queue(daily,reserve,now,ROOT)
    fresh_slugs={x["slug"] for x in daily}
    reserve_slugs={x["slug"] for x in reserve}
    used_reserves=reserve_count(today,fresh_slugs,reserve_slugs)
    if freshness_active(now.date()):
        # Category preference cannot move a reserve ahead of current news.
        queue=editorial_order(daily,today,now.date())+editorial_order(reserve,today,now.date())
    else:queue=editorial_order(combined_queue(daily,reserve), today, now.date())
    print("EDITORIAL MIX:",json.dumps({"current_candidates":len(daily),"reserve_candidates":len(reserve),"reserve_already_used":used_reserves,"reserve_allowed_now":reserve_available(now,used_reserves)}),flush=True)
    used={source_key(x) for row in pending for x in row["sources"]}
    # Avoid a full media inventory on empty queues, exhausted slots or already-online reserves.
    archive=None
    scheduled=0
    for item in queue:
        if not slots:break
        if item["slug"] in known or already_online(item["slug"]):continue
        is_reserve=bool(item.get("reserve") or item["slug"] in reserve_slugs)
        emergency=morning_emergency_reserve(datetime.now(ROME),used_reserves,len(today)+scheduled,slots[0] is None)
        if is_reserve and not (reserve_available(datetime.now(ROME),used_reserves) or emergency):continue
        doc=json.loads((ROOT/item["manifest"]).read_text())
        # Fix13: category mix orders, never holds an approved article.
        try:
            from genzone_focus_keyword import prepare_focus_keyword
            from genzone_media_policy import GRAPHIC
            prepare_focus_keyword(doc)
            if doc.get('poll') is not None:
                from genzone_publish_pilot import validate_poll_text
                validate_poll_text(doc['poll'])
            mode,photos,_=choose_media(doc,reserved=used)
            if mode=="commons_cover" and ping.get("real_cover_revision")!=1:
                print("REAL COVER BRIDGE REQUIRED:",item["slug"],flush=True);continue
            keys={source_key(x["source_page"]) for x in photos}
            if mode==GRAPHIC and ping.get("graphic_revision")!=1:
                print("GRAPHIC_BRIDGE_REQUIRED:",item["slug"],"approved article retained; install 1.5.10",flush=True);continue
        except (ValueError,RuntimeError,OSError,KeyError) as exc:
            print("SKIP dossier:",item["slug"],str(exc)[:180],flush=True);continue
        while slots and slots[0] is not None and slots[0]<datetime.now(ROME)+timedelta(minutes=3):
            slots.pop(0)
        if not slots:break
        if is_reserve:
            # First missing morning slot: one independently approved reserve,
            # only after the current-news queue was exhausted. Never repeat it.
            if morning_emergency_reserve(datetime.now(ROME),used_reserves,len(today)+scheduled,slots[0] is None):
                slot_index,at=0,None
                print("EMPTY EDITION RECOVERY: independently approved reserve",item["slug"],flush=True)
            else:
                eligible=[(i,x) for i,x in enumerate(slots) if reserve_slot_allowed(x,datetime.now(ROME))]
                if not eligible:continue
                slot_index,at=eligible[-1] if freshness_active(now.date()) else eligible[0]
        else:
            slot_index,at=0,slots[0]
            from genzone_news_policy import verified_news
            if freshness_active(now.date()) and not verified_news(doc,at or datetime.now(ROME)):
                print("FRESHNESS SKIP: source too old at intended release time",item["slug"],flush=True);continue
        schedule_args=["--schedule-rome",at.strftime("%Y-%m-%dT%H:%M:%S")] if at else []
        # No automatic graphic override.
        try:
            subprocess.run([sys.executable,"scripts/genzone_publish_pilot.py","--manifest",item["manifest"],"--mode","publish","--confirm-live","PUBBLICA-UN-ARTICOLO",*schedule_args],cwd=ROOT,check=True,timeout=320)
        except subprocess.CalledProcessError as exc:
            if exc.returncode in (22,23):
                print('GRAPHIC_BRIDGE_REQUIRED: approved article retained',item['slug'],flush=True);continue
            if exc.returncode in (24,25):
                # graphic_invalid on ONE dossier: slot stays free,
                # edition continues with the remaining articles.
                print('CANDIDATE_SKIP: rejected before creation, continuing edition',item['slug'],flush=True);continue
            if exc.returncode!=21:raise
            # Only the explicitly pre-insert rejection is safe to skip. Never retry an ambiguous write.
            print("::warning title=GENZONE slot::Rejected time; continuing with next approved item",item["slug"],flush=True)
            slots.pop(slot_index)
            continue
        slots.pop(slot_index);used.update(keys);scheduled+=1
        if is_reserve:used_reserves+=1
        mix[doc["category_slug"]]=mix.get(doc["category_slug"],0)+1
        known.add(item["slug"])
    confirmed=request("schedule-inventory",{},secret)
    if confirmed.get("ok") is not True:raise RuntimeError("Final WordPress schedule unconfirmed")
    ordinary=[x for x in confirmed["rows"] if x.get("kind")!="breaking" and x.get("status") in {"publish","future"}]
    shortfall=max(0,target-len(ordinary))
    print("EDITORIAL MIX CONFIRMED:",json.dumps({"current_confirmed":sum(x["slug"] in fresh_slugs and x["slug"] not in reserve_slugs for x in ordinary),"reserve_or_unclassified":reserve_count(ordinary,fresh_slugs,reserve_slugs),"target_current":7,"maximum_reserve":4}),flush=True)
    print("STRICT TOPIC INVENTORY:",json.dumps(dict(mix)),flush=True)
    print("ORDINARY EDITION SHORTFALL:",shortfall,flush=True)
    print("ORDINARY EDITION CONFIRMED:",json.dumps({"published":sum(x["status"]=="publish" for x in ordinary),"scheduled":sum(x["status"]=="future" for x in ordinary),"missing":shortfall,"target":target}),flush=True)
    if shortfall:
        print(f"::warning title=GENZONE quota editoriale::{shortfall} dossier ordinari mancanti; nessuna approvazione forzata",flush=True)
    summary=os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary,"a",encoding="utf-8") as f:
            f.write(f"### Edizione GENZONE {day}\n- Pubblicati ordinari: {sum(x['status']=='publish' for x in ordinary)}\n- Programmati ordinari: {sum(x['status']=='future' for x in ordinary)}\n- Mancanti: {shortfall}\n")
    print("GENZONE NATIVE SCHEDULE:",json.dumps({"new":scheduled,"published":sum(x["status"]=="publish" for x in confirmed["rows"]),"future":sum(x["status"]=="future" for x in confirmed["rows"]),"rows":confirmed["rows"]},ensure_ascii=False),flush=True)
    if any(x["status"]=="future" and not x["cron_registered"] for x in confirmed["rows"]):raise RuntimeError("WordPress future post missing cron event")
    outputs=os.environ.get("GITHUB_OUTPUT")
    if outputs:
        with open(outputs,"a",encoding="utf-8") as fh:
            fh.write(f"ordinary_shortfall={shortfall}\n")
            if not ordinary and now.strftime("%H:%M")>="10:15":fh.write("empty_edition=true\n")
    return 0
if __name__=="__main__":sys.exit(run())
