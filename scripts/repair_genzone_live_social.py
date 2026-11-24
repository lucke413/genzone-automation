#!/usr/bin/env python3
"""Apply verified official social metadata to exactly one already-published
GENZONE pilot article. Requires signed Bridge v1.3; no article rewrite.
"""
import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from genzone_bridge import request as signed_request

ROOT=Path(__file__).resolve().parents[1]
SLUG="samurai-jay-isobel-foto-coppia-battuta-maria-amici-26"
POST_ID=61
SITE="https://genzone.altervista.org"

def main():
    doc=json.loads((ROOT/"editorial/pilot/samurai-jay-isobel-amici-26.json").read_text(encoding="utf-8"))
    if doc["slug"] != SLUG or doc["site"] != SITE:
        raise ValueError("Wrong article for fixed signed repair")
    socials=doc.get("social_embeds",[])
    if len(socials)!=1 or socials[0].get("account")!="@samuraijay" or \
       socials[0].get("url")!="https://www.instagram.com/p/DgC3NffiKGN/":
        raise ValueError("Invalid original artist Instagram post")
    public=SITE+"/wp-json/wp/v2/posts?slug="+SLUG+"&_fields=id,status,slug"
    with urlopen(Request(public,headers={"User-Agent":"GENZONE-Social-Pilot-Repair/1.0"}),timeout=25) as res:
        posts=json.load(res)
    if len(posts)!=1 or posts[0].get("id")!=POST_ID or posts[0].get("status")!="publish":
        raise ValueError("Existing published article not matched; refusing repair")
    secret=os.environ.get("GENZONE_BRIDGE_SECRET","").strip()
    if not secret:raise ValueError("Missing signed Bridge secret")
    out=signed_request("repair-social",{
      "post_id":POST_ID,"slug":SLUG,"social_embeds":socials,
    },secret)
    if not isinstance(out,dict) or out.get("ok") is not True or out.get("post_id")!=POST_ID or out.get("social_count")!=1:
        raise RuntimeError("WordPress did not acknowledge verified social repair")
    print("GENZONE SIGNED SOCIAL REPAIR: OK for existing article",POST_ID)
    print("Official original Instagram ID: DgC3NffiKGN")
    print("No new post, no publication date change, no text rewrite")
    return 0

if __name__=="__main__":
    try:sys.exit(main())
    except Exception as ex:
        print("SOCIAL REPAIR FAILED:",str(ex),file=sys.stderr)
        sys.exit(1)
