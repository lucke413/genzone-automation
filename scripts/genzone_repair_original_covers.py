#!/usr/bin/env python3
"""Read-only search audit on older Bridge; in-place cover repair on 1.5.11."""
import argparse,base64,json,os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from genzone_bridge import request
from genzone_real_photo import resolve
from genzone_image_audit import archive_inventory,source_key
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--audit",action="store_true")
    args=parser.parse_args()
    secret=os.environ["GENZONE_BRIDGE_SECRET"].strip()
    ping=request("ping",{},secret)
    if ping.get("ok") is not True:raise RuntimeError("Signed bridge not verified")
    compatible=ping.get("real_cover_revision")==1
    inv=request("schedule-inventory",{},secret)
    if inv.get("ok") is not True:raise RuntimeError("Schedule inventory not confirmed")
    docs={}
    for file in (ROOT/"editorial/pilot").rglob("*.json"):
        try:
            d=json.loads(file.read_text())
            if d.get("slug") and d.get("media_mode")=="editorial_graphic":docs[d["slug"]]=d
        except (OSError,ValueError,TypeError):continue
    targets=[]
    if compatible:
        current=request("real-cover-inventory",{},secret)
        if current.get("ok") is not True:raise RuntimeError("Graphic inventory not confirmed")
        for row in current["rows"][:30]:
            doc=docs.get(row["slug"])
            if not doc:doc={"slug":row["slug"],"title":row["title"],"sections":[]}
            targets.append((row,doc))
    else:
        # Legacy plugin has no thumbnail repair route. These are known graphic
        # dossier targets, not a claim that the current thumbnail is editable.
        for row in inv["rows"]:
            doc=docs.get(row["slug"])
            if not doc and row["slug"]=="genzone-2e6f7265de7e31e99faf":
                doc={"slug":row["slug"],"title":"Spotify Wrapped 2026","sections":[]}
            if doc:targets.append((row,doc))
    if not targets:
        print("REAL COVER REPAIR: no known original covers",flush=True);return
    archive=archive_inventory()
    used={source_key(s) for row in inv["pending"] for s in row.get("sources",[])}
    def discover(pair,reserved=None):
        row,doc=pair
        log=[]
        try:result=resolve(doc,archive,used if reserved is None else reserved,log)
        except (OSError,ValueError,RuntimeError,KeyError) as exc:
            print("REAL COVER DISCOVERY ERROR:",doc["slug"],type(exc).__name__,flush=True);result=None
        return result,log
    # Read-only discovery in parallel, serialize allocation and all writes.
    with ThreadPoolExecutor(max_workers=3) as workers:
        discovered=list(workers.map(discover,targets))
    results=[]
    for (row,doc),(result,log) in zip(targets,discovered):
        if result and source_key(result[0]["source_page"]) in used:
            result,log=discover((row,doc),set(used))
        summary={"slug":doc["slug"],"status":row["status"],"candidate":log[0] if log else None,"replaced":False}
        if result:
            photo,blob=result
            used.add(source_key(photo["source_page"]))
            if compatible and not args.audit:
                scope={"post_id":row["post_id"],"old_media_id":row["old_media_id"],"slug":doc["slug"]}
                if request("replace-original-cover",{**scope,"mode":"check"},secret).get("ok") is not True:raise RuntimeError("Cover repair preflight failed")
                payload={k:v for k,v in photo.items() if k!="image_url"}
                uploaded=request("upload-commons-photo",{**payload,"content_base64":base64.b64encode(blob).decode("ascii")},secret)
                media=uploaded.get("media_id")
                if type(media) is not int or media<1:raise RuntimeError("Photo upload not confirmed")
                replaced=request("replace-original-cover",{**scope,"mode":"apply","photo":{**payload,"media_id":media}},secret)
                if replaced.get("ok") is not True or replaced.get("media_id")!=media:raise RuntimeError("Cover replacement not confirmed; no blind retry")
                summary.update(replaced=True,media_id=media)
                print("REAL COVER REPLACED:",doc["slug"],media,flush=True)
        results.append(summary)
    report={"bridge_real_cover_revision":ping.get("real_cover_revision"),"audit_only":args.audit or not compatible,"checked":len(results),"candidates":sum(bool(x["candidate"]) for x in results),"replaced":sum(x["replaced"] for x in results),"rows":results}
    out=ROOT/"build/real-cover-audit.json";out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("REAL COVER REPORT:",json.dumps(report,ensure_ascii=False),flush=True)
    if not compatible:print("::warning::Install Secure Bridge 1.5.11 to apply existing cover repairs; no article was changed.",flush=True)
if __name__=="__main__":main()
