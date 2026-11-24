#!/usr/bin/env python3
"""Publish only specifically reviewed GENZONE dossiers via HMAC signed Bridge.
Idempotent: existing public slugs are verified and skipped, never overwritten.
"""
import json,os,re,subprocess,sys
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request,urlopen
sys.path.insert(0,str(Path(__file__).resolve().parent))
from genzone_publish_pilot import validate_pilot, commons_file
ROOT=Path(__file__).resolve().parents[1]
SITE="https://genzone.altervista.org"
REL=ROOT/"editorial/batch/release-20261124.json"
OUT=ROOT/"build/genzone20-release"
def public(slug):
    url=SITE+"/wp-json/wp/v2/posts?slug="+quote(slug)+"&_fields=id,status,slug,link,featured_media"
    with urlopen(Request(url,headers={"User-Agent":"GENZONE-VettedBatch/1.0","Accept":"application/json"}),timeout=25) as res:
        return json.load(res)
def main():
    batch=json.loads(REL.read_text(encoding="utf8"))
    if batch.get("site")!=SITE or batch.get("release_authorized") is not True:raise ValueError("Release is not authorized for GENZONE")
    manifests=batch.get("approved_manifests")
    if not isinstance(manifests,list) or not 1<=len(manifests)<=20 or len(manifests)!=len(set(manifests)):
        raise ValueError("Approved manifests must be 1-20 unique files")
    if not os.getenv("GENZONE_BRIDGE_SECRET"):raise ValueError("Missing encrypted server Bridge key")
    ledger=[]
    for i,relative in enumerate(manifests,1):
        row={"index":i,"manifest":relative,"status":"pending"}
        ledger.append(row)
        try:
            path=(ROOT/relative).resolve()
            folder=(ROOT/"editorial/pilot/batch20").resolve()
            if not path.is_relative_to(folder) or path.suffix!=".json" or not path.is_file():
                raise ValueError("Unapproved manifest path")
            doc=json.loads(path.read_text(encoding="utf8"))
            validate_pilot(doc)
            if not isinstance(doc.get("poll"),dict):raise ValueError("Every batch story requires a real poll")
            question=doc["poll"].get("question")
            options=doc["poll"].get("options")
            if not isinstance(question,str) or len(question.strip())<12 or not isinstance(options,list) or not 2<=len(options)<=4:
                raise ValueError("Missing full editorial poll")
            if any(not isinstance(x,str) or len(x.strip())<2 for x in options):raise ValueError("Invalid poll options")
            if not isinstance(doc.get("social_embeds"),list):raise ValueError("Social evidence list missing")
            for embed in doc["social_embeds"]:
                if not all(embed.get(f) is True for f in ("official_account_verified","story_match_verified","public_post_verified")):
                    raise ValueError("Unchecked social content")
            row["slug"]=doc["slug"]
            observed=public(doc["slug"])
            if observed:
                if len(observed)==1 and observed[0].get("status")=="publish":
                    row.update(status="already_published",url=observed[0]["link"])
                    print("ALREADY PUBLISHED:",row["url"],flush=True)
                    continue
                raise RuntimeError("Conflicting WordPress slug found")
            # Query Commons right before upload, and verify identity in full file metadata.
            for spec in doc["photo_specs"]:
                media=commons_file(spec)
                if media["rights_verified"] is not True:raise ValueError("Photo rights not verified")
            row["status"]="preflight_passed"
            cmd=[sys.executable,"scripts/genzone_publish_pilot.py","--manifest",relative,"--mode","publish","--confirm-live","PUBBLICA-UN-ARTICOLO"]
            print("APPROVED STORY",i,doc["slug"],flush=True)
            proc=subprocess.run(cmd,cwd=str(ROOT),timeout=260,check=False,text=True)
            if proc.returncode:raise RuntimeError("Signed WordPress publish failed, see preceding status codes")
            observed=public(doc["slug"])
            if len(observed)!=1 or observed[0].get("status")!="publish" or not observed[0].get("featured_media"):
                raise RuntimeError("Public WordPress did not confirm a published article with featured image")
            row.update(status="published",url=observed[0]["link"],post_id=observed[0]["id"])
            print("BATCH PUBLICATION VERIFIED:",row["url"],flush=True)
        except Exception as e:
            row.update(status="failed",error=(type(e).__name__+": "+str(e))[:220])
            print("BATCH STORY FAILED:",i,row["error"],file=sys.stderr,flush=True)
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/"ledger.json").write_text(json.dumps({"site":SITE,"rows":ledger},ensure_ascii=False,indent=2),encoding="utf8")
    passed=sum(row["status"] in ("published","already_published") for row in ledger)
    print("GENZONE BATCH COMPLETED:",passed,"/",len(ledger),"publicly verified")
    return 0 if passed==len(ledger) else 1
if __name__=="__main__":
    try:sys.exit(main())
    except Exception as ex:print("BATCH SETUP FAILED:",str(ex),file=sys.stderr);sys.exit(1)
