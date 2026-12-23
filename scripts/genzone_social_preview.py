"""Read-only public-post distribution preview; no network publishing or credentials."""
import argparse
import json
import re
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://genzone.altervista.org"
ROME = ZoneInfo("Europe/Rome")

class Plain(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)

def plain(value):
    parser = Plain()
    parser.feed(value if isinstance(value, str) else "")
    return re.sub(r"\s+", " ", unescape(" ".join(parser.parts))).strip()

def same_site_article(url):
    try:
        p = urlsplit(url)
        return p.scheme == "https" and p.netloc == "genzone.altervista.org" and bool(re.fullmatch(r"/[a-z0-9]+(?:-[a-z0-9]+)*/", p.path)) and not p.query and not p.fragment
    except (ValueError, TypeError):
        return False

def build_preview(posts, today, now):
    out = []
    seen = set()
    for post in posts:
        if post.get("status") != "publish" or not same_site_article(post.get("link", "")):
            continue
        try:
            published = datetime.fromisoformat(post["date_gmt"]).replace(tzinfo=timezone.utc).astimezone(ROME)
            pid = int(post["id"])
        except (KeyError, TypeError, ValueError):
            continue
        if published.date() != today or published > now or pid <= 0 or pid in seen:
            continue
        title = plain(post.get("title", {}).get("rendered", ""))
        if not title:
            continue
        # 23/12 image gate before any social sharing: generic cover or
        # generic inside illustration / identity mismatch = do not share.
        import sys as _sys; _sys.path.insert(0,"scripts")
        from genzone_image_gate import audit_article
        if not audit_article(post)["shareable"]:
            continue
        seen.add(pid)
        excerpt = plain(post.get("excerpt", {}).get("rendered", ""))
        if len(excerpt) > 280:
            excerpt = excerpt[:277].rsplit(" ", 1)[0] + "…"
        url = post["link"]
        item = {"article_id":pid,"published_rome":published.isoformat(),"title":title,"url":url,"mode":"preview_only","facebook":{"key":f"facebook:{pid}","text":title + ("\n\n"+excerpt if excerpt else ""),"link":url},"telegram":{"key":f"telegram:{pid}","text":title + ("\n\n"+excerpt if excerpt else "")+"\n\nLeggi su GENZONE: "+url},"instagram":{"key":f"instagram:{pid}","status":"awaiting_editorial_selection_and_original_media","timing":"after_confirmed_wordpress_publication","caption_seed":title + ("\n\n"+excerpt if excerpt else "")+"\n\nLeggi su GENZONE, link in bio."},"tiktok":{"status":"deferred_by_owner"},"whatsapp":{"key":f"whatsapp:{pid}","status":"awaiting_supported_channel_delivery","text":title + ("\n\n"+excerpt if excerpt else "")+"\n\nLeggi su GENZONE: "+url}}
        out.append(item)
    return sorted(out,key=lambda row: row["published_rome"])

def fetch_posts():
    query = urlencode({"status":"publish","per_page":50,"orderby":"date","order":"desc","_fields":"id,status,link,date_gmt,title,excerpt,content,featured_media"})
    with urlopen(Request(SITE+"/wp-json/wp/v2/posts?"+query,headers={"User-Agent":"GENZONE distribution preview","Accept":"application/json"}),timeout=30) as response:
        if urlsplit(response.geturl()).netloc != "genzone.altervista.org":
            raise RuntimeError("Unexpected REST host")
        raw = response.read(2_000_001)
    if len(raw)>2_000_000:
        raise RuntimeError("Oversized REST response")
    data=json.loads(raw)
    if not isinstance(data,list):
        raise RuntimeError("Invalid public inventory")
    return data

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",default="build/social-preview.json")
    args=parser.parse_args()
    now=datetime.now(ROME)
    config=json.loads((ROOT/"config/social_distribution.json").read_text())
    if config.get("mode")!="preview_only" or any(c.get("enabled") for c in config["channels"].values()):
        raise RuntimeError("This preview does not support live publishing")
    rows=build_preview(fetch_posts(),now.date(),now)
    dest=Path(args.output)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps({"date_rome":str(now.date()),"mode":"preview_only","article_count":len(rows),"items":rows},ensure_ascii=False,indent=2),encoding="utf-8")
    print("SOCIAL PREVIEW: "+str(len(rows))+" published articles; 0 social writes")
if __name__=="__main__":
    main()
