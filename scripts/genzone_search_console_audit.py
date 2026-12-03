#!/usr/bin/env python3
"""Public Search Console exclusion diagnostics for GENZONE, read-only, no AI."""
import json,re,concurrent.futures
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlsplit,unquote
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError,URLError
from xml.etree import ElementTree as ET

SITE="https://genzone.altervista.org"
HOST="genzone.altervista.org"
WILDCARDS=["/wp-content/themes/popzine/*","/wp-admin/*","/wp-content/*","/wp-*.php","/*","/wp-content/plugins/*","/wp-content/uploads/*"]
FEEDS=["/category/"+slug+"/feed/" for slug in ("reality-talent","quiz","amore-vita","poster-wallpaper","manga-libri","musica","cinema-tv","oroscopo","compleanni")]+["/author/genzone/feed/"]
UA="GENZONE-SEO-Diagnostic/1.0"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def allowed(url):
    p=urlsplit(url)
    return p.scheme=="https" and p.hostname==HOST and not p.username and not p.password and p.port in (None,443)
def get(path,limit=2500000):
    url=urljoin(SITE+"/",path)
    history=[]
    for _ in range(5):
        if not allowed(url):return {"url":url,"redirects":history,"error":"external or invalid destination"},""
        try:
            with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":UA,"Accept":"text/html,application/xml,application/json,text/plain,*/*"}),timeout=15) as resp:
                data=resp.read(limit+1)
                row={"url":url,"status":resp.status,"redirects":history,"type":resp.headers.get("Content-Type","").split(";")[0],"x_robots_tag":resp.headers.get("X-Robots-Tag","")}
                if len(data)>limit:return {**row,"error":"oversize"},""
                return row,data.decode("utf-8","replace")
        except HTTPError as e:
            if e.code in (301,302,303,307,308) and e.headers.get("Location"):
                target=urljoin(url,e.headers["Location"]);history.append({"from":url,"status":e.code,"to":target});url=target;continue
            return {"url":url,"status":e.code,"redirects":history,"type":e.headers.get("Content-Type",""),"x_robots_tag":e.headers.get("X-Robots-Tag","")},""
        except (URLError,TimeoutError,OSError,ValueError) as e:
            return {"url":url,"redirects":history,"error":type(e).__name__},""
    return {"url":url,"redirects":history,"error":"redirect loop or too many redirects"},""
class HTML(HTMLParser):
    def __init__(self,url):
        super().__init__(convert_charrefs=True);self.url=url;self.links=[];self.canonicals=[];self.robots=[];self.feeds=[];self.head=False
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=="head":self.head=True
        if t=="link":
            rel=(a.get("rel") or "").lower().split();href=a.get("href") or ""
            if "canonical" in rel:self.canonicals.append(urljoin(self.url,href))
            if "alternate" in rel and "rss" in (a.get("type") or "").lower():self.feeds.append(urljoin(self.url,href))
        if self.head and t=="meta" and (a.get("name") or "").lower() in {"robots","googlebot"}:self.robots.append(a.get("content") or "")
        if t in {"a","link","script","img","iframe","form"}:
            for field in ("href","src","action"):
                v=a.get(field)
                if v and not v.startswith(("#","javascript:","mailto:","tel:","data:")):
                    u=urljoin(self.url,v)
                    if allowed(u):self.links.append(u)
    def handle_endtag(self,t):
        if t=="head":self.head=False
def is_wildcard(url):return "*" in unquote(urlsplit(url).path)
def is_feed(url):return bool(re.search(r"/feed(?:/|$)",urlsplit(url).path,re.I)) or bool(re.search(r"(?:^|&)feed=",urlsplit(url).query))
def inspect(path):
    row,body=get(path)
    if row.get("status")==200 and "html" in row.get("type",""):
        p=HTML(row["url"]);p.feed(body)
        row.update(canonical=p.canonicals,robots=p.robots,wildcard_links=sorted(set(x for x in p.links if is_wildcard(x))),noncanonical_moda_links=sorted(set(x for x in p.links if urlsplit(x).path=="/category/moda")),rss_autodiscovery=p.feeds)
    if row.get("status")==200 and is_feed(row["url"]):
        try:row["feed_xml"]=ET.fromstring(body).tag.rsplit("}",1)[-1] in {"rss","feed","RDF"}
        except ET.ParseError:row["feed_xml"]=False
    return row
def locs(body):
    tree=ET.fromstring(body)
    tag=tree.tag.rsplit("}",1)[-1]
    result=[]
    for item in tree:
        if item.tag.rsplit("}",1)[-1] not in {"url","sitemap"}:continue
        for child in item:
            if child.tag.rsplit("}",1)[-1]=="loc" and child.text:result.append(child.text.strip());break
    return tag,result
def sitemap_inventory():
    todo=[SITE+"/sitemap_index.xml",SITE+"/wp-sitemap.xml"];seen=set();rows=[];urls=set();failed=[]
    while todo and len(seen)<24:
        u=todo.pop(0)
        if u in seen or not allowed(u):continue
        seen.add(u);row,body=get(u)
        if row.get("status")==200:
            try:
                tag,entries=locs(body);row.update(kind=tag,count=len(entries))
                if tag=="sitemapindex":todo.extend(x for x in entries if allowed(x) and x not in seen)
                elif tag=="urlset":urls.update(entries)
                else:failed.append(u)
            except ET.ParseError:row["error"]="not XML";failed.append(u)
        rows.append(row)
    bad=sorted(u for u in urls if is_wildcard(u) or is_feed(u) or urlsplit(u).path.startswith(("/wp-admin/","/wp-content/")))
    return {"sitemaps":rows,"url_count":len(urls),"excluded_type_urls_in_sitemap":bad,"moda_in_sitemap":sorted(u for u in urls if urlsplit(u).path.rstrip("/") == "/category/moda"),"incomplete":bool(todo or failed)},urls
def main():
    probes=WILDCARDS+["/category/moda","/category/moda/"]+FEEDS
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(inspect,probes))
    for p,r in zip(probes,rows):print("GSC_URL:",json.dumps({"requested":p,**r},ensure_ascii=False),flush=True)
    robot,body=get("/robots.txt",250000)
    if robot.get("status")==200:
        robot["body"]=body[:8000]
        robot["literal_url_lines"]=[l.strip() for l in body.splitlines() if l.strip().startswith(("https://","http://")) and "*" in l]
        robot["blocks_resource_paths"]=[l.strip() for l in body.splitlines() if re.search(r"^\s*Disallow:\s*/(?:wp-content(?:/|$)|\*|$)",l,re.I)]
    print("GSC_ROBOTS:",json.dumps(robot,ensure_ascii=False),flush=True)
    sitemap,urls=sitemap_inventory()
    print("GSC_SITEMAPS:",json.dumps(sitemap,ensure_ascii=False),flush=True)
    # Check every public HTML article/category known to the sitemap plus home.
    targets=sorted({SITE+"/",SITE+"/category/moda/",*[SITE+p.removesuffix("feed/") for p in FEEDS if p.startswith("/category/")],*[u for u in urls if allowed(u) and not is_feed(u) and not is_wildcard(u) and not urlsplit(u).path.startswith(("/wp-content/","/wp-admin/"))]})
    capped=len(targets)>180
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        pages=list(pool.map(inspect,targets[:180]))
    flagged=[p for p in pages if p.get("wildcard_links") or p.get("noncanonical_moda_links")]
    errors=[{"url":p["url"],"status":p.get("status"),"error":p.get("error")} for p in pages if p.get("status")!=200 or p.get("error")]
    noindex=[{"url":p["url"],"robots":p.get("robots"),"x_robots_tag":p.get("x_robots_tag")} for p in pages if re.search(r"\b(?:noindex|none)\b"," ".join(p.get("robots",[]))+" "+p.get("x_robots_tag",""),re.I)]
    summary={"pages_checked":len(pages),"capped":capped,"literal_or_moda_links":[{"url":p["url"],"wildcard_links":p.get("wildcard_links"),"noncanonical_moda_links":p.get("noncanonical_moda_links")} for p in flagged],"page_errors":errors,"noindex_pages":noindex,"rss_autodiscovery_pages":sum(bool(p.get("rss_autodiscovery")) for p in pages)}
    summary["feed_noindex_missing"]=[p for p,r in zip(probes,rows) if p in FEEDS and r.get("status")==200 and r.get("feed_xml") and not re.search(r"\b(?:noindex|none)\b",r.get("x_robots_tag",""),re.I)]
    summary["feed_errors"]=[p for p,r in zip(probes,rows) if p in FEEDS and (r.get("status")!=200 or not r.get("feed_xml"))]
    summary["wildcard_unexpected_status"]=[p for p,r in zip(probes,rows) if p in WILDCARDS and r.get("status") not in {404,410}]
    print("GSC_LINK_SUMMARY:",json.dumps(summary,ensure_ascii=False),flush=True)
    Path("build").mkdir(exist_ok=True)
    Path("build/genzone-search-console-audit.json").write_text(json.dumps({"probes":dict(zip(probes,rows)),"robots":robot,"sitemap":sitemap,"pages":pages,"summary":summary},ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
