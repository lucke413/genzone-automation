"""Repair signed scheduled/published dossiers without creating new posts."""
import json,os
from datetime import datetime
from genzone_bridge import request
from genzone_daily_scheduler import ROOT,ROME,QUEUE,load_queue,load_reserve,combined_queue
from genzone_video_discovery import discover
def main():
    key=os.environ["GENZONE_BRIDGE_SECRET"]
    ping=request("ping",{},key)
    if ping.get("video_revision")!=1:
        print("VIDEO REPAIR SKIPPED: Bridge 1.5.2 required");return 0
    inventory=request("schedule-inventory",{},key)
    if inventory.get("ok") is not True:raise RuntimeError("Inventory not confirmed")
    docs={x["slug"]:x for x in combined_queue(load_queue(tolerant=True),load_reserve(tolerant=True))}
    repaired=0
    for row in inventory["rows"]:
        item=docs.get(row["slug"])
        if not item:continue
        doc=json.loads((ROOT/item["manifest"]).read_text())
        try:embeds=discover(doc)
        except (OSError,ValueError,RuntimeError,KeyError):
            print("OPTIONAL VIDEO DEFERRED:",row["slug"],flush=True);continue
        if not embeds:
            print("VIDEO NOT VERIFIED:",row["slug"]);continue
        result=request("repair-social",{"post_id":row["id"],"slug":row["slug"],"social_embeds":embeds},key)
        if result.get("ok") is not True:raise RuntimeError("Repair not acknowledged")
        repaired+=1
        print("VIDEO REPAIR CONFIRMED:",row["slug"],flush=True)
    print("VIDEO REPAIR TOTAL:",repaired,flush=True)
if __name__=="__main__":main()
