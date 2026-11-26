#!/usr/bin/env python3
"""Public archive image identity audit; no WordPress writes.
Source identities, WordPress image variants and optional visual audit.
"""
import argparse
import hashlib
import html
import json
import re
import unicodedata
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote,urlsplit,urljoin,urlencode
from urllib.request import Request,urlopen
from urllib.error import HTTPError

SITE="https://genzone.altervista.org"
ROOT=Path(__file__).resolve().parents[1]
def source_key(value):
    if not isinstance(value,str):return ""
    value=html.unescape(unquote(value)).strip()
    if value.startswith("https://commons.wikimedia.org/wiki/"):
        value=value.split("/wiki/",1)[1].split("#",1)[0]
    if not value.lower().startswith("file:"):return ""
    return unicodedata.normalize("NFC",value[5:]).replace("_"," ").strip().casefold()
def image_key(url):
    if not isinstance(url,str):return ""
    p=urlsplit(urljoin(SITE+"/",html.unescape(url)))
    if p.scheme not in ("http","https") or not p.hostname:return ""
    path=unquote(p.path)
    if not re.search(r"\.(?:jpe?g|png|webp|avif)$",path,re.I):return ""
    path=re.sub(r"(?:-\d{2,5}x\d{2,5}|-scaled|-rotated)+(?=\.[^.]+$)","",path,flags=re.I)
    return p.hostname.lower()+unicodedata.normalize("NFC",path)
class Content(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.images=[];self.sources=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a":
            key=source_key(a.get("href",""))
            if key:self.sources.append(key)
        if tag=="img":
            cls=a.get("class","")
            if any(x in cls.lower() for x in ("emoji","avatar","wp-smiley")):return
            url=a.get("data-src") or a.get("data-lazy-src") or a.get("src","")
            if image_key(url):self.images.append({"url":urljoin(SITE+"/",url),"key":image_key(url),"alt":a.get("alt","")})
def fetch_json(path,params):
    url=SITE+"/wp-json/wp/v2/"+path+"?"+urlencode(params)
    with urlopen(Request(url,headers={"User-Agent":"GENZONE image uniqueness audit/1.0","Accept":"application/json"}),timeout=25) as r:
        data=r.read(5_000_001)
    if len(data)>5_000_000:raise RuntimeError("Archive response too large")
    obj=json.loads(data)
    if not isinstance(obj,list):raise RuntimeError("Archive response not a list")
    return obj
def archive_posts():
    posts=[]
    for page in range(1,501):
        try:part=fetch_json("posts",{"per_page":30,"page":page,"orderby":"id","order":"asc","_fields":"id,slug,link,featured_media,content"})
        except HTTPError as ex:
            if page>1 and ex.code==400:break
            raise
        posts.extend(part)
        if len(part)<30:break
    else:raise RuntimeError("Archive exceeds safety pagination limit")
    if len({p["id"] for p in posts})!=len(posts):raise RuntimeError("Archive changed during pagination")
    return posts
def archive_inventory(posts=None):
    posts=archive_posts() if posts is None else posts
    manifests=defaultdict(set)
    for file in (ROOT/"editorial/pilot").rglob("*.json"):
        try:
            d=json.loads(file.read_text());slug=d.get("slug")
            if slug:
                for photo in d.get("photo_specs",[]):
                    k=source_key(photo.get("commons_title",""))
                    if k:manifests[slug].add(k)
        except (OSError,ValueError,TypeError,AttributeError):continue
    ids=sorted({p["featured_media"] for p in posts if p.get("featured_media")})
    media={}
    for i in range(0,len(ids),40):
        part=fetch_json("media",{"include":",".join(map(str,ids[i:i+40])),"per_page":40,"_fields":"id,source_url"})
        media.update({m["id"]:m["source_url"] for m in part})
    rows=[];used=defaultdict(set);urls=defaultdict(list)
    for post in posts:
        slug=post["slug"];parser=Content();parser.feed(post.get("content",{}).get("rendered",""))
        cover=media.get(post.get("featured_media"))
        images=[]
        if cover and image_key(cover):images.append({"url":cover,"key":image_key(cover),"role":"cover"})
        images.extend({**item,"role":"inside"} for item in parser.images)
        sources=set(parser.sources) if len(set(parser.sources))>=2 else set(parser.sources)|manifests[slug]
        for k in sources:used[k].add(slug)
        for img in images:urls[img["key"]].append({"slug":slug,"role":img["role"],"url":img["url"]})
        rows.append({"slug":slug,"link":post.get("link"),"images":images,"sources":sorted(sources)})
    return {"rows":rows,"used":used,"urls":urls}
def ensure_editorial_relevance(doc):
    """Reject known generic images on named entertainment-event coverage.
    A deterministic rejection rule is not a substitute for visual editorial review.
    """
    if doc.get("category_slug") not in {"people-gossip","reality-talent","cinema-tv","musica"}:return True
    slug=doc.get("slug","")
    if slug=="amici-26-senza-cri-incontro-allievi-25-novembre":
        raise ValueError("Owner-rejected photo dossier; requires new reviewed photos")
    generic=re.compile(r"microphon|microfon|recording studio|studio microphone|bokeh|headphones|cuffie|stock photo",re.I)
    for photo in doc.get("photo_specs",[]):
        if generic.search(photo.get("commons_title","")) and re.search(r"illustrativ|generica|non relativa",photo.get("alt",""),re.I):
            raise ValueError("Generic equipment photo on entertainment news: "+photo["commons_title"])
    return True
def ensure_unused(photos,slug,inventory=None):
    inv=archive_inventory() if inventory is None else inventory
    keys=[source_key(x.get("source_page") or x.get("commons_title","")) for x in photos]
    if not all(keys) or len(keys)!=len(set(keys)):raise ValueError("Two distinct Commons images required")
    for key in keys:
        other=inv["used"].get(key,set())-{slug}
        if other:raise ValueError("Photo already used by another article: "+key+" ("+", ".join(sorted(other))+")")
    return True
def duplicate_groups(inv):
    sources=[{"source":k,"slugs":sorted(v)} for k,v in inv["used"].items() if len(v)>1]
    urls=[{"image":k,"uses":v} for k,v in inv["urls"].items() if len({x["slug"] for x in v})>1]
    return sources,urls
def byte_audit(inv):
    """Exact identical bytes at different WordPress URLs; no fuzzy-match claims."""
    hashes=defaultdict(list);errors=[]
    for key,uses in inv["urls"].items():
        url=uses[0]["url"];p=urlsplit(url)
        if p.scheme!="https" or p.hostname!="genzone.altervista.org":continue
        try:
            with urlopen(Request(url,headers={"User-Agent":"GENZONE image identity audit/1.0"}),timeout=15) as r:
                if urlsplit(r.geturl()).hostname!="genzone.altervista.org":raise ValueError("Unexpected image host")
                data=r.read(5_000_001)
            if len(data)>5_000_000:raise ValueError("Image too large")
            hashes[hashlib.sha256(data).hexdigest()].append({"key":key,"uses":uses})
        except Exception as ex:errors.append({"key":key,"error":type(ex).__name__})
    return [v for v in hashes.values() if len(v)>1 and len({x["slug"] for y in v for x in y["uses"]})>1],errors
def main():
    args=argparse.ArgumentParser();args.add_argument("--bytes",action="store_true");args=args.parse_args()
    inv=archive_inventory();sources,urls=duplicate_groups(inv)
    byte_groups,errors=byte_audit(inv) if args.bytes else ([],[])
    summary={"articles":len(inv["rows"]),"inside_images":sum(sum(i["role"]=="inside" for i in x["images"]) for x in inv["rows"]),"cover_images":sum(sum(i["role"]=="cover" for i in x["images"]) for x in inv["rows"]),"source_duplicates":sources,"url_duplicates":urls,"byte_duplicates":byte_groups,"image_fetch_errors":errors}
    print("GENZONE IMAGE AUDIT:",json.dumps(summary,ensure_ascii=False),flush=True)
    dest=ROOT/"build/image-audit.json";dest.parent.mkdir(exist_ok=True);dest.write_text(json.dumps({"summary":summary,"posts":inv["rows"]},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
