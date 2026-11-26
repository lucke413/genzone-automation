#!/usr/bin/env python3
"""Preflight or apply exactly six planned repairs, never re-publish a post."""
import argparse,base64,json,os,sys
from pathlib import Path
from urllib.parse import quote
from genzone_bridge import request
from genzone_publish_pilot import commons_file,download_photo
from genzone_image_audit import archive_inventory,source_key,duplicate_groups
from genzone_daily_scheduler import public_posts
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--apply",action="store_true");args=parser.parse_args()
    plan=json.loads((ROOT/"config/duplicate-photo-repair.json").read_text())
    inv=archive_inventory();ready=[]
    for row in plan:
        spec=row["photo"];key=source_key(spec["commons_title"])
        if inv["used"].get(key,set())-{row["slug"]}:raise RuntimeError("Replacement already used: "+key)
        posts=public_posts({"slug":row["slug"],"per_page":10,"_fields":"id,slug,status"})
        if len(posts)!=1 or posts[0]["status"]!="publish":raise RuntimeError("Missing target "+row["slug"])
        photo=commons_file(spec);data=download_photo(photo.pop("image_url"))
        old_source="https://commons.wikimedia.org/wiki/"+quote(row["old_commons"].replace(" ","_"),safe=":()'")
        payload={"slug":row["slug"],"post_id":posts[0]["id"],"role":row["role"],"old_file":row["old_file"],"old_source":old_source,"mode":"check"}
        ready.append((payload,photo,data))
        print("PHOTO PREFLIGHT OK:",row["slug"],row["role"],spec["commons_title"],len(data),flush=True)
    if not args.apply:
        print("VERIFIED REPLACEMENT FILES:",len(ready),"NO WORDPRESS WRITES",flush=True)
        return
    secret=os.environ.get("GENZONE_BRIDGE_SECRET","").strip()
    if not secret:raise RuntimeError("Missing bridge key")
    # Verify all target posts/credits before any media upload or content change.
    for payload,photo,data in ready:
        print("SIGNED TARGET CHECK:",payload["slug"],payload["role"],flush=True)
        if request("repair-duplicate-photo",payload,secret).get("ok") is not True:raise RuntimeError("Target preflight failed")
    for payload,photo,data in ready:
        result=request("upload-commons-photo",{**photo,"content_base64":base64.b64encode(data).decode("ascii")},secret)
        media=result.get("media_id")
        if type(media) is not int or media<=0:raise RuntimeError("No verified media ID")
        out=request("repair-duplicate-photo",{**payload,"mode":"apply","photo":{**photo,"media_id":media}},secret)
        if out.get("ok") is not True:raise RuntimeError("Repair not acknowledged")
        print("REPAIR CONFIRMED:",payload["slug"],payload["role"],out["new_url"],flush=True)
    print("SIX TARGETED REPAIRS ACKNOWLEDGED; rerun archive audit",flush=True)
if __name__=="__main__":main()
