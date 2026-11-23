#!/usr/bin/env python3
"""LocalWP-only ingestion of editor-approved, license-verified Commons images.

This is an opt-in transport for verified media, not an indiscriminate image scraper.
A curated JSON manifest explicitly maps an article slug to its exact subject,
Wikimedia Commons file and compatible license. Nothing is written in check mode.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlencode, quote, urlsplit
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler

API = "https://commons.wikimedia.org/w/api.php"
ACCEPTED = {"CC BY 2.0", "CC BY 3.0", "CC BY 4.0", "CC BY-SA 2.0",
            "CC BY-SA 3.0", "CC BY-SA 4.0", "CC0 1.0", "Public domain"}
UA = "GENZONE-EditorialLocalWP/1.0 (license-audited Commons importer)"
MAX_BYTES = 16 * 1024 * 1024

class RefuseAuthenticatedRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if req.headers.get("Authorization") or req.get_header("Authorization"):
            raise RuntimeError("WordPress redirected authenticated request; use canonical LocalWP URL")
        return super().redirect_request(req,fp,code,msg,headers,newurl)

OPENER=build_opener(RefuseAuthenticatedRedirect)

def request(url, headers=None, method="GET", body=None):
    h={"User-Agent":UA,"Accept":"application/json"}
    h.update(headers or {})
    with OPENER.open(Request(url,headers=h,data=body,method=method),timeout=45) as response:
        data=response.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES: raise ValueError("Remote image or response exceeds size limit")
        return data

def local_site(url):
    p=urlsplit(url)
    if (p.scheme not in ("http","https") or p.hostname != "genzone-test.local" or
        p.path not in ("","/") or p.username or p.password or p.query or p.fragment):
        raise ValueError("Only the exact local site genzone-test.local is allowed")
    return url.rstrip("/")

def commons_photo(meta,subject):
    title=meta["commons_title"]
    if not isinstance(title,str) or not title.startswith("File:") or len(title)>250:
        raise ValueError("Provide an exact Commons File: title")
    if not isinstance(subject,str) or len(subject)<3 or len(subject)>120:
        raise ValueError("Missing exact article subject")
    params=urlencode({"action":"query","format":"json","titles":title,
           "prop":"imageinfo","iiprop":"url|size|extmetadata"})
    data=json.loads(request(API+"?"+params))
    pages=list(data["query"]["pages"].values())
    if len(pages)!=1 or "imageinfo" not in pages[0]:
        raise ValueError("Commons photo not found: "+title)
    info=pages[0]["imageinfo"][0]
    license_name=re.sub(r"\s+"," ",info.get("extmetadata",{}).get("LicenseShortName",{}).get("value","")).strip()
    expected=meta.get("license")
    normalize=lambda value: re.sub(r"[^a-z0-9]","",str(value).casefold())
    equal=(normalize(license_name)==normalize(expected) or
           (expected=="CC0 1.0" and normalize(license_name) in ("cc0","cczero","cc01")))
    if expected not in ACCEPTED or not equal:
        raise ValueError("Commons license mismatch: "+title+" ("+license_name+")")
    photo_url=info.get("url","")
    if (urlsplit(photo_url).scheme!="https" or
        urlsplit(photo_url).hostname!="upload.wikimedia.org"):
        raise ValueError("Unexpected Commons download host")
    if info.get("width",0)<950 or info.get("height",0)<850:
        raise ValueError("Photo resolution too small for GENZONE")
    if subject.casefold() not in title.casefold() and subject.casefold() not in str(
        info.get("extmetadata",{}).get("ImageDescription",{}).get("value","")).casefold():
        raise ValueError("Commons title/description does not identify exact subject")
    if not str(meta.get("credit","")).strip() or not str(meta.get("license_url","")).startswith("https://creativecommons.org/"):
        raise ValueError("Attribution or official license URL missing")
    return photo_url,info

def auth_headers(user,password):
    token=base64.b64encode((user+":"+password).encode()).decode()
    return {"Authorization":"Basic "+token}

def wordpress_json(site,auth,path,payload=None):
    headers=auth.copy()
    headers["Accept"]="application/json"
    if payload is not None: headers["Content-Type"]="application/json"
    data=request(site+"/wp-json/"+path,headers,"POST" if payload is not None else "GET",
                 json.dumps(payload).encode("utf-8") if payload is not None else None)
    return json.loads(data)

def upload_image(site,auth,slug,photo,record):
    image=request(photo,{"Accept":"image/*"})
    # Lightweight standard-library signature verification; WordPress validates MIME further.
    ext, mime = (".jpg","image/jpeg") if image.startswith(bytes.fromhex("ffd8ff")) else (
        (".png","image/png") if image.startswith(bytes.fromhex("89504e470d0a1a0a")) else ("",""))
    if not ext: raise ValueError("Image is not JPEG/PNG")
    stem="gzmedia-"+re.sub("[^a-z0-9-]","",slug.lower())[:70]+"-"+hashlib.sha256(image).hexdigest()[:12]
    existing=wordpress_json(site,auth,"wp/v2/media?search="+quote(stem)+"&per_page=100")
    for item in existing:
        if item.get("slug","").startswith(stem) and item.get("mime_type")==mime:
            return item["id"]
    headers=auth.copy()
    headers.update({"Content-Type":mime,"Content-Disposition":'attachment; filename="'+stem+ext+'"',
                    "Accept":"application/json"})
    data=json.loads(request(site+"/wp-json/wp/v2/media",headers,"POST",image))
    if data.get("mime_type")!=mime or not isinstance(data.get("id"),int):
        raise RuntimeError("WordPress did not accept the licensed image")
    media_id=data["id"]
    source="https://commons.wikimedia.org/wiki/"+quote(record["commons_title"].replace(" ","_"))
    wordpress_json(site,auth,"wp/v2/media/"+str(media_id),{
       "alt_text":record["subject"],"caption":record["credit"]+" · "+record["license"]+" · "+source,
       "description":"Verified source: "+source+" | "+record["license_url"]})
    return media_id

def process(site,auth,entry,apply):
    if entry.get("approved") is not True: raise ValueError("Media dossier not approved")
    slug=entry.get("post_slug","")
    if not re.fullmatch(r"[a-z0-9-]{5,150}",slug): raise ValueError("Invalid post slug")
    subject=entry.get("subject","")
    p=entry.get("cover")
    if not isinstance(p,dict): raise ValueError("Missing cover Commons dossier")
    p=dict(p,subject=subject)
    url,info=commons_photo(p,subject)
    if entry.get("inline"):
        entry_inline=dict(entry["inline"],subject=subject)
        commons_photo(entry_inline,subject)
    if not apply: return {"post_slug":slug,"subject":subject,"license":p["license"],"ready":True}
    posts=wordpress_json(site,auth,"wp/v2/posts?slug="+quote(slug)+"&context=edit&status=publish,draft,pending")
    if len(posts)!=1 or posts[0].get("slug")!=slug: raise ValueError("Post slug not found or ambiguous")
    post=posts[0]
    title=re.sub(r"<[^>]*>","",post.get("title",{}).get("rendered",""))
    if subject.casefold() not in title.casefold():
        raise ValueError("Exact subject not found in article title")
    cover_id=upload_image(site,auth,slug,url,p)
    inline_record=entry.get("inline")
    inline_id=0
    if inline_record:
        if not isinstance(inline_record,dict):
            raise ValueError("Invalid inline image descriptor")
        inline_record=dict(inline_record,subject=subject)
        inline_url,_=commons_photo(inline_record,subject)
        inline_id=upload_image(site,auth,slug+"-inline",inline_url,inline_record)
    social=entry.get("official_post") or {}
    if social and (not social.get("url") or not social.get("source")):
        raise ValueError("Incomplete official post attribution")
    # Local plugin validates that media IDs exist and all URL paths are official.
    payload={"approved":True,"cover":cover_id,"inline":inline_id,"alt":subject,
        "source":p["credit"]+" · "+p["commons_title"],"license":p["license"],
        "inline_source":(inline_record or {}).get("credit","") + " · " +
             (inline_record or {}).get("commons_title","") if inline_record else "",
        "inline_license":(inline_record or {}).get("license",""),
        "inline_alt":subject if inline_record else "",
        "social":social.get("url",""),"social_source":social.get("source","")}
    result=wordpress_json(site,auth,"genzone/v1/article-media/"+str(post["id"]),payload)
    if result.get("featured_media")!=cover_id:
        raise RuntimeError("WordPress failed to confirm verified photo assignment")
    return {"post_slug":slug,"post_id":post["id"],"cover_id":cover_id,"inline_id":inline_id,"ready":True}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--manifest",required=True,type=Path)
    parser.add_argument("--site",default="http://genzone-test.local")
    parser.add_argument("--mode",choices=("check","apply"),default="check")
    parser.add_argument("--confirm-local",action="store_true")
    args=parser.parse_args()
    site=local_site(args.site)
    entries=json.loads(args.manifest.read_text(encoding="utf-8"))
    if not isinstance(entries,list):raise ValueError("Manifest must be a JSON list")
    if args.mode=="apply" and not args.confirm_local:
        raise ValueError("Apply requires --confirm-local")
    if args.mode=="apply":
        user=os.environ.get("WP_USER","")
        password=os.environ.get("WP_APP_PASSWORD","")
        if not user or not password:raise ValueError("Set WP_USER and WP_APP_PASSWORD")
        auth=auth_headers(user,password)
        info=wordpress_json(site,auth,"wp/v2/users/me?context=edit")
        if not isinstance(info.get("id"),int):raise ValueError("WordPress authentication failed")
    else:auth=None
    for entry in entries:
        print(json.dumps(process(site,auth,entry,args.mode=="apply"),ensure_ascii=False))
    print("VERIFIED",len(entries),"approved image dossiers; mode",args.mode)

if __name__=="__main__":
    try:main()
    except Exception as exc:
        print("STOP:",exc,file=sys.stderr)
        sys.exit(1)
