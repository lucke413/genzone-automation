#!/usr/bin/env python3
"""Schedule approved dossiers directly on WordPress if the installed bridge supports it.
Exit 20 means legacy bridge; no writes attempted.

Autonomia 17/12/2026: only bridge-ACCEPTED slots are offered (ping-advertised
rome_slots, else the installed legacy 15; desired fix13 evening 20-minute
slots are never sent to a bridge that has not advertised them). An explicit
pre-insert slot rejection (exit 21, gzbr_schedule_time) is learned, the SAME
article is retried at the next accepted slot, and if none remains (or the
evening shortfall cannot fit the accepted slots) it is published immediately
(single fallback) inside this run. One rejected time never drops an article
or aborts the edition. Ambiguous writes still stop: no fallback after them.
"""
import json,os,subprocess,sys
from datetime import datetime,timedelta
from genzone_daily_scheduler import ROME,ROOT,QUEUE,load_queue,load_reserve,combined_queue,already_online
from genzone_edition_policy import edition_slots,daily_target,accepted_slots,schedulable_slots,unaccepted_desired_slots
from genzone_bridge import request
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


def single_fallback_allowed(now,slots_left,placements_left,slot_rejected=False):
    """Immediate (single) rescue inside the schedule run, never a daytime burst.

    Accepted future slots are always used first. The immediate fallback
    fires only when none remains: after an explicit slot rejection at any
    hour, or in the evening rescue window (>=17:30, fix13 intent) when the
    shortfall cannot fit the accepted slots. Hard stop after 22:30 Rome.
    """
    if placements_left<=0 or slots_left>0 or now.strftime("%H:%M")>"22:30":return False
    return bool(slot_rejected) or now.strftime("%H:%M")>="17:30"

def plan_future_slots(day,planned,taken,times,now,target,today_count,published):
    """Accepted future slots + at most one immediate catch-up (None)."""
    slots=[]
    for slot in planned:
        at=datetime.fromisoformat(day+"T"+slot+":00").replace(tzinfo=ROME)
        if slot not in taken and at>=now+timedelta(minutes=3) and all(abs((at-x).total_seconds())>=20*60 for x in times):slots.append(at)
    elapsed=sum(slot<=now.strftime("%H:%M") for slot in planned)
    spacing=600 if today_count+len(slots)<target else 1200
    if now.strftime("%H:%M")<="22:05" and elapsed>published and all(abs((now-x).total_seconds())>=spacing for x in times):
        slots=[None]+[at for at in slots if (at-now).total_seconds()>=spacing]
    return slots


def run():
    secret=os.environ.get("GENZONE_BRIDGE_SECRET","").strip()
    ping=request("ping",{},secret)
    if ping.get("schedule_revision")!=2:return 20
    released=request("release-due-future",{},secret)
    if released.get("ok") is not True:raise RuntimeError("Overdue release check failed")
    print("DUE WORDPRESS POSTS RELEASED:",released.get("published_ids",[]),flush=True)
    now=datetime.now(ROME);day=now.date().isoformat()
    target=daily_target(now.date())
    advertised=ping.get("rome_slots")
    accepted=accepted_slots(advertised)
    planned_slots=schedulable_slots(now.date(),advertised)
    print("BRIDGE SLOTS ACCEPTED:",",".join(accepted),
          "advertised" if advertised else "assumed installed allowlist (ping has no rome_slots)",flush=True)
    unaccepted=unaccepted_desired_slots(now.date(),advertised)
    if unaccepted:print("DESIRED SLOTS NOT ACCEPTED BY BRIDGE (never sent):",",".join(unaccepted),flush=True)
    # X Factor dossier withdrawn by site owner; never retry this draft.
    inv=request("schedule-inventory",{},secret)
    if inv.get("ok") is not True:raise RuntimeError("Schedule inventory not verified")
    all_today=inv["rows"];today=[x for x in all_today if x.get("kind")!="breaking" and x.get("status") in {"publish","future"}];pending=inv["pending"]
    known={x["slug"] for x in all_today+pending}
    taken={x["rome"][11:16] for x in today if x["status"]=="future"}
    # Existing posts consume today's allowance. Future slots also respect spacing.
    times=[datetime.fromisoformat(x["rome"]).replace(tzinfo=ROME) for x in today]
    published=sum(row["status"]=="publish" for row in today)
    slots=plan_future_slots(day,planned_slots,taken,times,now,target,len(today),published)
    placements_left=max(0,target-len(today))
    print("WORDPRESS TODAY INVENTORY:",len(today),"accepted placements available",len(slots),"placements needed",placements_left,flush=True)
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
    # Dedupe definitivo prima della programmazione: slug/titolo
    # normalizzato/tema contro pubblicati+programmati oggi e ultimi
    # 7 giorni (bridge dedupe_revision=1; fallback inventory+REST
    # pubblico col bridge attuale). Un duplicato salta solo quel
    # candidato, l'edizione continua.
    from genzone_dedupe import load_dedupe_rows,dedupe_skip
    dedupe_rows,dedupe_source=load_dedupe_rows(secret,ping,inv,request)
    print("DEDUPE INDEX:",len(dedupe_rows),"rows source="+dedupe_source,flush=True)
    used={source_key(x) for row in pending for x in row["sources"]}
    # Avoid a full media inventory on empty queues, exhausted slots or already-online reserves.
    archive=None
    scheduled=0
    rejected_slots=set()
    from genzone_media_budget import Deadline,EDITION_BUDGET_S,article_slice
    edition_deadline=Deadline(EDITION_BUDGET_S(),"edition")
    print("EDITION TIME BUDGET S:",round(edition_deadline.remaining()),flush=True)
    for item in queue:
        if placements_left<=0:break
        if edition_deadline.expired(60):
            print("EDITION BUDGET EXHAUSTED: stopping gracefully, shortfall reported below",flush=True);break
        if item["slug"] in known or already_online(item["slug"]):continue
        is_reserve=bool(item.get("reserve") or item["slug"] in reserve_slugs)
        emergency=morning_emergency_reserve(datetime.now(ROME),used_reserves,len(today)+scheduled,bool(slots) and slots[0] is None)
        if is_reserve and not (reserve_available(datetime.now(ROME),used_reserves) or emergency):continue
        doc=json.loads((ROOT/item["manifest"]).read_text())
        # Fix13: category mix orders, never holds an approved article.
        # Cheap validation ONLY here. Photo search runs ONCE, inside the
        # pilot subprocess under its article deadline; the old scheduler
        # preflight repeated the whole unbounded search (publisher
        # #238/#239: 4 published, 11 missing). Reserved sources and the
        # per-article budget travel via env; used keys return via the
        # pilot result file.
        keys=set()
        try:
            from genzone_focus_keyword import prepare_focus_keyword
            from genzone_publish_pilot import validate_pilot,validate_poll_text
            prepare_focus_keyword(doc)
            validate_pilot(doc,require_visual_approval=False)
            if doc.get('poll') is not None:
                validate_poll_text(doc['poll'])
            if ping.get("graphic_revision")!=1 and ping.get("real_cover_revision")!=1:
                print("MEDIA BRIDGE REQUIRED:",item["slug"],flush=True);continue
        except (ValueError,RuntimeError,OSError,KeyError) as exc:
            print("SKIP dossier:",item["slug"],str(exc)[:180],flush=True);continue
        if dedupe_skip(doc,dedupe_rows):continue
        # Attempt loop for THIS article: accepted slot -> on explicit
        # pre-insert rejection learn the time, retry same article at the
        # next accepted slot -> immediate single fallback. Never drop it
        # for a rejected time, never abort the edition for one dossier.
        placed=False;slot_rejected=False
        for _attempt in range(6):
            while slots and slots[0] is not None and slots[0]<datetime.now(ROME)+timedelta(minutes=3):
                slots.pop(0)
            if is_reserve and morning_emergency_reserve(datetime.now(ROME),used_reserves,len(today)+scheduled,bool(slots) and slots[0] is None):
                slot_index,at=0,None
                print("EMPTY EDITION RECOVERY: independently approved reserve",item["slug"],flush=True)
            elif slots:
                if is_reserve:
                    eligible=[(i,x) for i,x in enumerate(slots[:max(placements_left,1)]) if reserve_slot_allowed(x,datetime.now(ROME))]
                    if not eligible:
                        if single_fallback_allowed(datetime.now(ROME),0,placements_left,slot_rejected) and reserve_slot_allowed(None,datetime.now(ROME)):
                            slot_index,at=None,None
                        else:break
                    else:slot_index,at=eligible[-1] if freshness_active(now.date()) else eligible[0]
                else:
                    slot_index,at=0,slots[0]
            elif single_fallback_allowed(datetime.now(ROME),0,placements_left,slot_rejected) and (not is_reserve or reserve_slot_allowed(None,datetime.now(ROME))):
                slot_index,at=None,None
                print("SINGLE FALLBACK: no accepted slot left, publishing immediately",item["slug"],flush=True)
            else:break
            if not is_reserve and freshness_active(now.date()):
                from genzone_news_policy import verified_news
                if not verified_news(doc,at or datetime.now(ROME)):
                    print("FRESHNESS SKIP: source too old at intended release time",item["slug"],flush=True);break
            schedule_args=["--schedule-rome",at.strftime("%Y-%m-%dT%H:%M:%S")] if at else []
            budget=article_slice(edition_deadline,placements_left)
            result_file=str(ROOT/".genzone-pilot-result.json")
            try:os.unlink(result_file)
            except OSError:pass
            env=dict(os.environ,GENZONE_BRIDGE_SLOTS=",".join(accepted),
                     GENZONE_ARTICLE_BUDGET_S=str(int(budget)),
                     GENZONE_RESERVED_SOURCES=",".join(sorted(used)),
                     GENZONE_PILOT_RESULT=result_file)
            print("ARTICLE BUDGET S:",item["slug"],int(budget),
                  "edition_left_s",round(edition_deadline.remaining()),flush=True)
            try:
                subprocess.run([sys.executable,"scripts/genzone_publish_pilot.py","--manifest",item["manifest"],"--mode","publish","--confirm-live","PUBBLICA-UN-ARTICOLO",*schedule_args],cwd=ROOT,check=True,timeout=budget+45,env=env)
            except subprocess.TimeoutExpired:
                # Isolation: one hung article never aborts the edition.
                # The write may or may not have landed: verify, never
                # retry this slug blindly in the same run.
                print("ARTICLE_TIMEOUT_SKIP:",item["slug"],
                      "continuing edition; verifying landing",flush=True)
                landed=False
                try:
                    chk=request("schedule-inventory",{},secret,timeout=20)
                    landed=any(x.get("slug")==item["slug"] for x in chk.get("rows",[])+chk.get("pending",[]))
                except Exception:
                    landed=already_online(item["slug"])
                if landed:
                    if slot_index is not None and slot_index<len(slots):slots.pop(slot_index)
                    placed=True
                    print("ARTICLE_TIMEOUT_LANDED:",item["slug"],flush=True)
                break
            except subprocess.CalledProcessError as exc:
                if exc.returncode in (22,23):
                    print('GRAPHIC_BRIDGE_REQUIRED: approved article retained',item['slug'],flush=True);break
                if exc.returncode in (24,25,26):
                    print({24:'GRAPHIC_INVALID_SKIP',25:'SEO_KEYWORD_SKIP',26:'BRIDGE_CANDIDATE_SKIP'}[exc.returncode],item['slug'],'rejected before creation, continuing edition',flush=True);break
                if exc.returncode!=21:raise
                # Explicit pre-insert rejection only: safe to retry the
                # same article. Learn the refused time for this run.
                slot_rejected=True
                if at is not None:
                    rejected_slots.add(at.strftime("%H:%M"))
                    print("SLOT REJECTED BY BRIDGE (learned, same article retried):",at.strftime("%H:%M"),item["slug"],flush=True)
                    if slot_index is not None and slot_index<len(slots):slots.pop(slot_index)
                    slots=[s for s in slots if s is None or s.strftime("%H:%M") not in rejected_slots]
                    continue
                print("SINGLE FALLBACK REJECTED: continuing edition",item["slug"],flush=True);break
            if slot_index is not None and slot_index<len(slots):slots.pop(slot_index)
            placed=True
            try:
                keys=set(json.loads(open(result_file).read()).get("source_keys") or [])
            except (OSError,ValueError,TypeError):
                keys=set()
            break
        if not placed:continue
        dedupe_rows.append({"slug":item["slug"],"title":doc.get("title"),"focus_keyword":doc.get("focus_keyword"),"status":"future"})
        used.update(keys);scheduled+=1;placements_left-=1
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
