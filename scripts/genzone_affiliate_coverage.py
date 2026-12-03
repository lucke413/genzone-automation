#!/usr/bin/env python3
"""Measure affiliate links in public article HTML only; never count site sidebar lookbook."""
import json,re,concurrent.futures
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from genzone_site_audit import get,live_posts

class Affiliate(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links=[];self.notes=0;self.boxes=0;self.disclosures=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);cls=set((a.get("class") or "").split())
        if "gz183-auto-affiliate" in cls and tag=="aside":self.boxes+=1
        if "gz183-affiliate-note" in cls:self.notes+=1
        if "gz183-disclosure" in cls:self.disclosures+=1
        if tag!="a" or not cls.intersection({"gz183-context-link","gz183-buy-link"}):return
        href=a.get("href") or "";u=urlsplit(href)
        if u.scheme!="https" or u.hostname not in {"www.amazon.it","amazon.it"}:return
        q=parse_qs(u.query)
        self.links.append({"kind":"text" if "gz183-context-link" in cls else "card","href":href,"tag":q.get("tag",[""])[0],"sponsored":"sponsored" in (a.get("rel") or "").split()})
def inspect(post):
    result={"id":post["id"],"slug":post["slug"]}
    try:
        status,body=get(post["link"],2_000_000)
        p=Affiliate();p.feed(body)
        result.update(status=status,text=sum(x["kind"]=="text" for x in p.links),cards=sum(x["kind"]=="card" for x in p.links),unique=len({x["href"] for x in p.links}),boxes=p.boxes,notes=p.notes,wrong_tag=sum(x["tag"]!="lavocdelweb-21" for x in p.links),missing_sponsored=sum(not x["sponsored"] for x in p.links))
    except Exception as e:result["error"]=type(e).__name__
    return result
def main():
    posts=live_posts()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(inspect,posts[:180]))
    ok=[r for r in rows if r.get("status")==200]
    summary={"total_public_posts":len(posts),"checked":len(ok),"errors":len(rows)-len(ok),"capped":len(posts)>180,"articles_with_affiliate":sum(r["unique"]>0 for r in ok),"articles_with_text_links":sum(r["text"]>0 for r in ok),"text_links":sum(r["text"] for r in ok),"product_card_links":sum(r["cards"] for r in ok),"unique_destinations_per_article_sum":sum(r["unique"] for r in ok),"articles_with_visible_nearby_note":sum(r["notes"]>0 for r in ok),"wrong_tracking_links":sum(r["wrong_tag"] for r in ok),"missing_sponsored_links":sum(r["missing_sponsored"] for r in ok)}
    print("AFFILIATE_COVERAGE:",json.dumps(summary),flush=True)
    Path("build").mkdir(exist_ok=True)
    Path("build/genzone-affiliate-coverage.json").write_text(json.dumps({"summary":summary,"posts":rows},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
