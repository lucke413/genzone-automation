"""Separate reviewed extraordinary queue. Never turn an ordinary dossier into breaking."""
import json,os,subprocess,sys
from datetime import datetime,timezone,timedelta
from pathlib import Path
from genzone_daily_scheduler import ROOT,ROME,already_online
from genzone_bridge import request
from genzone_publish_pilot import validate_pilot
def validate_breaking(doc,now=None):
    validate_pilot(doc)
    now=now or datetime.now(timezone.utc)
    if doc.get("publication_kind")!="breaking" or len({x["url"] for x in doc["sources"]})<2:raise ValueError("Breaking requires two distinct reviewed sources")
    stamp=datetime.fromisoformat(doc["breaking_verified_at"])
    if stamp.tzinfo is None or not -timedelta(minutes=1)<=now-stamp<=timedelta(hours=3):raise ValueError("Breaking review expired")
    reason=doc.get("breaking_reason","")
    if not isinstance(reason,str) or not 30<=len(reason.strip())<=300:raise ValueError("Breaking importance justification required")
    return True
def main():
    path=ROOT/"editorial/approved/breaking.json"
    if not path.is_file():return 0
    q=json.loads(path.read_text())
    if q.get("edition_date")!=datetime.now(ROME).date().isoformat():return 0
    key=os.environ["GENZONE_BRIDGE_SECRET"]
    if request("ping",{},key).get("breaking_revision")!=1:
        print("BREAKING QUEUE WAITING FOR BRIDGE 1.5.2");return 0
    inventory=request("schedule-inventory",{},key)
    if inventory.get("ok") is not True:raise RuntimeError("Unconfirmed inventory")
    known={r["slug"] for r in inventory["rows"]+inventory["pending"]}
    remaining=max(0,3-sum(r.get("kind")=="breaking" for r in inventory["rows"]))
    for row in q.get("articles",[]):
        if remaining<=0:break
        file=(ROOT/row["manifest"]).resolve()
        if not file.is_relative_to((ROOT/"editorial/pilot").resolve()) or file.suffix!=".json":raise ValueError("Invalid breaking path")
        d=json.loads(file.read_text())
        try:
            validate_breaking(d)
            from genzone_image_audit import ensure_editorial_relevance
            ensure_editorial_relevance(d)
            if d.get('poll') is not None:
                from genzone_publish_pilot import validate_poll_text
                validate_poll_text(d['poll'])
        except (ValueError,KeyError,TypeError) as ex:print("BREAKING SKIPPED:",str(ex));continue
        if d["slug"] in known or already_online(d["slug"]):continue
        subprocess.run([sys.executable,"scripts/genzone_publish_pilot.py","--manifest",row["manifest"],"--mode","publish","--confirm-live","PUBBLICA-UN-ARTICOLO","--breaking"],cwd=ROOT,check=True,timeout=320)
        if not already_online(d["slug"]):raise RuntimeError("Breaking not verified online")
        known.add(d["slug"]);remaining-=1
        print("BREAKING CONFIRMED:",d["slug"],flush=True)
if __name__=="__main__":main()
