#!/usr/bin/env python3
"""GENZONE: wide media reconnaissance, NEVER license or official-account approval.

Fetch the public SOURCE ARTICLE for each prospect (not third-party search result
images) and detect its declared image metadata and explicit linked media. A
candidate is not a media asset: it must be reviewed for rights, subject, and
playback before a story may be released. No image or social content is copied.
"""
import argparse
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

MAX_HTML = 800_000
MAX_SCANNED = 180
SOCIAL_HOSTS = {"www.instagram.com", "instagram.com", "www.tiktok.com", "tiktok.com",
                "www.youtube.com", "youtube.com", "youtu.be", "vimeo.com", "www.vimeo.com"}
MEDIA_PATH = {
    "instagram.com": re.compile(r"^/(?:p|reel)/[a-zA-Z0-9_-]+/?$"),
    "tiktok.com": re.compile(r"^/@[a-zA-Z0-9_.]+/video/[0-9]+/?$"),
    "youtube.com": re.compile(r"^/(?:watch|shorts/[a-zA-Z0-9_-]+|live/[a-zA-Z0-9_-]+)/?$"),
    "youtu.be": re.compile(r"^/[a-zA-Z0-9_-]{11}/?$"),
    "vimeo.com": re.compile(r"^/[0-9]+/?$")
}

def media_kind(url):
    p=urlsplit(url)
    if p.scheme!="https" or not p.hostname or p.username or p.password or p.port:
        return ""
    host=p.hostname.lower().removeprefix("www.")
    if host not in MEDIA_PATH or not MEDIA_PATH[host].fullmatch(p.path):
        return ""
    if host=="youtube.com" and p.path.rstrip("/") == "/watch":
        from urllib.parse import parse_qs
        vid=parse_qs(p.query).get("v",[])
        if len(vid)!=1 or not re.fullmatch(r"[a-zA-Z0-9_-]{11}",vid[0]):
            return ""
    return "video_or_social_candidate"

def trusted_story_url(url):
    p=urlsplit(url)
    return p.scheme=="https" and p.hostname and p.hostname.lower() not in {
        "localhost","127.0.0.1","0.0.0.0","::1"
    } and not p.username and not p.password and not p.port and not p.fragment

class MediaHTML(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base=base
        self.images=[]
        self.social=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="meta" and a.get("property") in {"og:image","og:image:secure_url"}:
            raw=html.unescape(a.get("content","")).strip()
            u=urljoin(self.base,raw)
            if trusted_story_url(u) and u not in self.images:
                self.images.append(u)
        if tag in {"a","iframe","blockquote"}:
            u=html.unescape(a.get("href") or a.get("src") or a.get("cite") or "").strip()
            if u:
                u=urljoin(self.base,u)
                if media_kind(u) and u not in self.social:
                    self.social.append(u)

def fetch_candidates(url, expected_host):
    if not trusted_story_url(url):
        return {"error":"invalid_source_url","photos":[],"embeds":[]}
    if urlsplit(url).hostname.lower().removeprefix("www.") != expected_host.lower().removeprefix("www."):
        return {"error":"host_not_matching_source","photos":[],"embeds":[]}
    try:
        # Avoid following HTML redirects to arbitrary hosts and untrusted endpoints.
        from urllib.request import build_opener, HTTPRedirectHandler
        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self,req,fp,code,msg,headers,newurl):
                raise ValueError("redirect_not_followed")
        opener=build_opener(NoRedirect)
        with opener.open(Request(url,headers={
            "User-Agent":"GENZONE-EditorialResearch/1.0 (metadata-only)",
            "Accept":"text/html,application/xhtml+xml"
        }),timeout=8) as resp:
            ct=resp.headers.get("Content-Type","").lower()
            if "html" not in ct: return {"error":"non_html_source","photos":[],"embeds":[]}
            data=resp.read(MAX_HTML+1)
        if len(data)>MAX_HTML:return {"error":"too_large","photos":[],"embeds":[]}
        page=MediaHTML(url)
        page.feed(data.decode("utf-8","replace"))
        return {"error":None,"photos":page.images[:6],"embeds":page.social[:12]}
    except (OSError,ValueError,HTTPError,URLError) as exc:
        return {"error":type(exc).__name__,"photos":[],"embeds":[]}

def inspect(queue,feed_hosts,max_fetch=70):
    enriched=[]
    for i,item in enumerate(queue):
        row=dict(item)
        source=urlsplit(row.get("source_url","")).hostname or ""
        host=source.removeprefix("www.")
        if host not in feed_hosts or i>=max_fetch:
            scan={"error":"outside_scanning_budget","photos":[],"embeds":[]}
        else:
            scan=fetch_candidates(row["source_url"],host)
        row["media_discovery"]={
            "photo_candidates":scan["photos"],
            "official_social_link_candidates":scan["embeds"],
            "source_page_error":scan["error"],
            "image_rights_verified":False,
            "exact_subject_verified":False,
            "social_account_verified":False,
            "player_embeddability_tested":False,
            "release_ready":False,
            "note":"og:image is NOT a reuse license; an external post link is NOT proof of an official account or a working embed."
        }
        enriched.append(row)
    return enriched

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--queue",type=Path,required=True)
    parser.add_argument("--feeds",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--max-fetch",type=int,default=70)
    args=parser.parse_args()
    if not 0<=args.max_fetch<=MAX_SCANNED:
        parser.error("max-fetch is out of range")
    feeddata=json.loads(args.feeds.read_text(encoding="utf-8"))["feeds"]
    hosts={row["site_host"].lower().removeprefix("www.") for row in feeddata}
    queue=json.loads(args.queue.read_text(encoding="utf-8"))
    if not isinstance(queue,list) or len(queue)>MAX_SCANNED:
        parser.error("queue must be a list of at most 180 items")
    items=inspect(queue,hosts,args.max_fetch)
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/"media-candidates.json").write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding="utf-8")
    found=sum(bool(item["media_discovery"]["photo_candidates"]) for item in items)
    embeds=sum(bool(item["media_discovery"]["official_social_link_candidates"]) for item in items)
    summary={"prospects":len(items),"found_photo_metadata":found,
             "found_social_link_metadata":embeds,"verified_for_publication":0,
             "note":"No image license, image identity, account ownership or actual playback automatically certified."}
    (args.output/"media-coverage.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False))

if __name__=="__main__":main()
