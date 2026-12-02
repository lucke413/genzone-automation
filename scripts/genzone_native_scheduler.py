#!/usr/bin/env python3
"""Schedule approved dossiers directly on WordPress if the installed bridge supports it.
Exit 20 means legacy bridge; no writes attempted. All other failures stop, never fall back after writes.
"""
import json,os,subprocess,sys
from datetime import datetime,timedelta
from genzone_daily_scheduler import ROME,ROOT,QUEUE,load_queue,load_reserve,combined_queue,already_online
from genzone_edition_policy import edition_slots,daily_target
from genzone_bridge import request
from genzone_publish_pilot import commons_file,download_photo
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
    slots=slots[:max(0,target-len(today))]
    print("WORDPRESS TODAY INVENTORY:",len(today),"future slots available",len(slots),flush=True)
    try:daily=load_queue(tolerant=True) if json.loads(QUEUE.read_text()).get("edition_date")==day else []
    except (ValueError,OSError,TypeError,KeyError):
        print("DAILY QUEUE UNAVAILABLE; independent reserve remains eligible",flush=True);daily=[]
    try:reserve=load_reserve(now,tolerant=True)
    except (ValueError,OSError,TypeError,KeyError):
        print("RESERVE QUEUE UNAVAILABLE; daily articles remain eligible",flush=True);reserve=[]
    queue=editorial_order(combined_queue(daily,reserve), today, now.date())
    used={source_key(x) for row in pending for x in row["sources"]}
    # Avoid a full media inventory on empty queues, exhausted slots or already-online reserves.
    archive=None
    scheduled=0
    for item in queue:
        if not slots:break
        if item["slug"] in known or already_online(item["slug"]):continue
        doc=json.loads((ROOT/item["manifest"]).read_text())
        keys={source_key(x["commons_title"]) for x in doc["photo_specs"]}
        if keys&used:
            print("SKIP reserved image:",item["slug"],flush=True);continue
        try:
            from genzone_image_audit import ensure_editorial_relevance
            ensure_editorial_relevance(doc)
            if doc.get('poll') is not None:
                from genzone_publish_pilot import validate_poll_text
                validate_poll_text(doc['poll'])
            if archive is None:archive=archive_inventory()
            photos=[commons_file(x) for x in doc["photo_specs"]]
            ensure_unused(photos,doc["slug"],archive)
            for photo in photos:download_photo(photo["image_url"])
        except (ValueError,RuntimeError,OSError,KeyError) as exc:
            print("SKIP media:",item["slug"],str(exc)[:180],flush=True);continue
        while slots and slots[0] is not None and slots[0]<datetime.now(ROME)+timedelta(minutes=3):
            slots.pop(0)
        if not slots:break
        at=slots[0]
        schedule_args=["--schedule-rome",at.strftime("%Y-%m-%dT%H:%M:%S")] if at else []
        try:
            subprocess.run([sys.executable,"scripts/genzone_publish_pilot.py","--manifest",item["manifest"],"--mode","publish","--confirm-live","PUBBLICA-UN-ARTICOLO",*schedule_args],cwd=ROOT,check=True,timeout=320)
        except subprocess.CalledProcessError as exc:
            if exc.returncode!=21:raise
            # Only the explicitly pre-insert rejection is safe to skip. Never retry an ambiguous write.
            print("::warning title=GENZONE slot::Rejected time; continuing with next approved item",item["slug"],flush=True)
            slots.pop(0)
            continue
        slots.pop(0);used.update(keys);scheduled+=1
    confirmed=request("schedule-inventory",{},secret)
    if confirmed.get("ok") is not True:raise RuntimeError("Final WordPress schedule unconfirmed")
    ordinary=[x for x in confirmed["rows"] if x.get("kind")!="breaking" and x.get("status") in {"publish","future"}]
    shortfall=max(0,target-len(ordinary))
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
    if outputs and not ordinary and now.hour>=12:
        with open(outputs,"a",encoding="utf-8") as fh:
            fh.write("empty_edition=true\n")
    return 0
if __name__=="__main__":sys.exit(run())
