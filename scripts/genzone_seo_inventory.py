#!/usr/bin/env python3
"""Read-only public SEO and analytics inventory. No edits or secret access."""
import json
from html.parser import HTMLParser
from genzone_site_audit import get,live_posts,SITE
class Head(HTMLParser):
    def __init__(self):
        super().__init__();self.head=False;self.meta=[];self.links=[];self.schema=0;self.title=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="head":self.head=True
        if not self.head:return
        if tag=="meta":self.meta.append(a)
        if tag=="link":self.links.append(a)
        if tag=="title":self.title+=1
        if tag=="script" and a.get("type")=="application/ld+json":self.schema+=1
    def handle_endtag(self,tag):
        if tag=="head":self.head=False
def inspect(url):
    _,body=get(url,2_000_000)
    p=Head();p.feed(body)
    count=lambda k,v:sum(x.get(k,"").lower()==v and bool(x.get("content","").strip()) for x in p.meta)
    return {"url":url,"title":p.title,"description":count("name","description"),"canonical":sum(x.get("rel")=="canonical" for x in p.links),"og_title":count("property","og:title"),"og_description":count("property","og:description"),"og_image":count("property","og:image"),"schema":p.schema,"yoast":("yoast-seo" in body.lower() or "yoast seo" in body.lower()),"rank_math":("rank-math" in body.lower()),"site_kit":("google-site-kit" in body.lower() or "site kit by google" in body.lower()),"analytics_tag":("googletagmanager.com/gtag/js" in body or "google-analytics.com" in body),"jetpack":("stats.wp.com" in body or "jetpack-stats" in body),"noindex":any(x.get("name")=="robots" and "noindex" in x.get("content","").lower() for x in p.meta)}
def main():
    posts=live_posts()
    rows=[inspect(SITE+"/")]+[inspect(p["link"]) for p in posts[:40]]
    result={"checked_posts":len(rows)-1,"counts":{k:sum(bool(x[k]) for x in rows[1:]) for k in rows[0] if k!="url"},"home":rows[0],"sitemap":{}}
    for path in ("/sitemap_index.xml","/wp-sitemap.xml"):
        try:
            status,body=get(SITE+path)
            result["sitemap"][path]={"http":status,"xml":"<sitemapindex" in body or "<urlset" in body}
        except Exception as ex:result["sitemap"][path]={"error":type(ex).__name__}
    print("GENZONE SEO INVENTORY:",json.dumps(result),flush=True)
    from pathlib import Path
    Path("build").mkdir(exist_ok=True)
    Path("build/seo-inventory.json").write_text(json.dumps({"summary":result,"posts":rows},indent=2))
if __name__=="__main__":main()
