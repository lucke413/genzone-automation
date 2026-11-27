#!/usr/bin/env python3
"""Read-only live audit of ALL published GENZONE articles and critical site pages."""
import json
import re
import sys
from html import unescape
from html.parser import HTMLParser
from urllib.robotparser import RobotFileParser
from urllib.parse import urlsplit
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

SITE="https://genzone.altervista.org"
OUTPUT=Path("build/genzone-site-audit.json")
UA="GENZONE-ReadOnlyQualityCheck/2.0"
ADSENSE_PUBLISHER_ID="pub-7248850124367665"  # User-supplied AdSense URL; never an OAuth token.


def get(url, max_bytes=1_500_000):
    req=Request(url,headers={"User-Agent":UA,"Accept":"application/json, text/html;q=0.8"})
    with urlopen(req,timeout=24) as r:
        raw=r.read(max_bytes+1)
        if len(raw)>max_bytes:
            raise RuntimeError("Document too large")
        return r.status,raw.decode("utf-8","replace")


def live_posts():
    all_posts=[]
    for page in range(1,8):
        url=SITE+"/wp-json/wp/v2/posts?"+urlencode({
            "per_page":100,"page":page,
            "_fields":"id,slug,link,status,date,modified,featured_media,title"})
        try:
            _,body=get(url,2_000_000)
        except HTTPError as ex:
            if ex.code==400 and page>1: break
            raise
        posts=json.loads(body)
        if not isinstance(posts,list):
            raise RuntimeError("WordPress API returned a non-list for posts")
        all_posts.extend(posts)
        if len(posts)<100: break
    if len({p.get("id") for p in all_posts})!=len(all_posts):
        raise RuntimeError("Duplicate post ID in WordPress REST listing")
    return all_posts


class ArticleMarkers(HTMLParser):
    """Count actual rendered elements, never classes mentioned in JS/CSS."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.article_polls=0
        self.poll_ids=[]
        self.community_polls=0
        self.affiliate_boxes=0
        self.context_links=0
        self.credit_blocks=0
        self.noindex=False
        self.canonicals=[]
        self.amazon_tags=[]
        self.in_head=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        cls=set((a.get("class") or "").split())
        if tag=="head":self.in_head=True
        if tag=="form" and "gzbr-poll-form" in cls:
            self.article_polls+=1
            self.poll_ids.append(a.get("data-poll-id"))
        if tag=="section" and "gz-poll" in cls:self.community_polls+=1
        if tag=="aside" and "gz183-auto-affiliate" in cls:self.affiliate_boxes+=1
        if tag=="a" and "gz183-context-link" in cls:self.context_links+=1
        if tag in ("details","section") and "gzbr-photo-credits" in cls:self.credit_blocks+=1
        if tag=="meta" and self.in_head and (a.get("name") or "").lower() in ("robots","googlebot"):
            if re.search(r"\b(?:noindex|none)\b",a.get("content") or "",re.I):self.noindex=True
        if tag=="link" and self.in_head and "canonical" in (a.get("rel") or "").lower().split():
            self.canonicals.append(a.get("href"))
        if tag=="a":
            from urllib.parse import parse_qs
            try:
                u=urlsplit(a.get("href") or "")
                if u.hostname in ("amazon.it","www.amazon.it"):
                    self.amazon_tags.extend(parse_qs(u.query).get("tag",[]))
            except ValueError:pass
    def handle_endtag(self,tag):
        if tag=="head":self.in_head=False

def google_seller_rows(body):
    rows=[]
    for line in body.splitlines():
        fields=[x.strip() for x in line.split("#",1)[0].split(",")]
        if len(fields) in (3,4) and fields[0].lower()=="google.com" and re.fullmatch(r"pub-\d{16}",fields[1]) and fields[2].upper() in ("DIRECT","RESELLER"):
            rows.append(fields)
    return rows

def inspect_article(post):
    slug=post.get("slug","")
    link=post.get("link","")
    row={"slug":slug,"url":link,"id":post.get("id"),
         "featured_media":post.get("featured_media"),"issues":[],"warnings":[]}
    if not isinstance(link,str) or not link.startswith(SITE+"/"):
        row["issues"].append("invalid permalink");return row
    try:
        status,html=get(link,2_000_000)
        row["status"]=status
        if status!=200: row["issues"].append("not 200")
        main=(re.search(r"<main\b[\s\S]*?</main>",html,re.I) or [html])[0]
        row["h1"]=bool(re.search(r"<h1\b",html,re.I))
        row["images_in_main"]=len(re.findall(r"<img\b",main,re.I))
        markers=ArticleMarkers();markers.feed(html)
        row["poll"]=bool(markers.article_polls)
        row["article_poll_count"]=markers.article_polls
        row["article_poll_ids"]=markers.poll_ids
        row["community_poll_count"]=markers.community_polls
        row["article_affiliate_boxes"]=markers.affiliate_boxes
        row["article_context_links"]=markers.context_links
        row["photo_credit_blocks"]=markers.credit_blocks
        row["noindex"]=markers.noindex
        row["canonical_urls"]=markers.canonicals
        row["amazon_it_wrong_tag"]=sum(tag!="lavocdelweb-21" for tag in markers.amazon_tags)
        row["player"]=bool(re.search(r"(gzbr-social-player|gzmedia-frame|gzpop-video-frame)",html,re.I))
        row["canonical"]=bool(re.search(r'<link[^>]+rel=["\x27]canonical',html,re.I))
        row["og_image"]=bool(re.search(r'<meta[^>]+property=["\x27]og:image',html,re.I))
        row["title"]=bool(re.search(r"<title\b",html,re.I))
        row["v18_plugin_styles"]=("gz18-polish-inline-css" in html)
        row["v18_related_articles"]=("gz18-related" in html)
        row["v18_share_toolbar"]=("gz18-share" in html)
        row["v18_social_widget"]=("gz18-follow-widget" in html)
        # This is a public HTML check, not access to the private Amazon account.
        amazon_hrefs=re.findall(r'''href\s*=\s*["']([^"']+)["']''',html,re.I)
        amazon_hrefs=[unescape(x) for x in amazon_hrefs
                      if re.search(r"https?://(?:[a-z0-9.-]+\.)?(?:amazon\.(?:it|com|de|fr|es|co\.uk)|amzn\.to)/",x,re.I)]
        row["public_amazon_links"]=len(amazon_hrefs)
        row["public_amazon_links_with_tag"]=sum(1 for x in amazon_hrefs
             if re.search(r"[?&]tag=[^&#]+",x,re.I))

        if row["noindex"]:row["issues"].append("article noindex in HTML")
        if markers.canonicals and (len(markers.canonicals)!=1 or (markers.canonicals[0] or "").rstrip("/")!=link.rstrip("/")):
            row["warnings"].append("canonical mismatch or duplicate")
        if not markers.article_polls:row["warnings"].append("editorial article poll absent")
        elif markers.article_polls!=1 or markers.poll_ids!=[str(post.get("id"))]:row["warnings"].append("editorial poll duplicate or wrong ID")
        if markers.affiliate_boxes>1:row["warnings"].append("duplicate article affiliate boxes")
        if row["amazon_it_wrong_tag"]:row["warnings"].append("Amazon Italy links with unexpected tracking tag")
        if not row["h1"]: row["issues"].append("H1 missing")
        if row["images_in_main"]<1: row["issues"].append("no image detected in main")
        if not row["title"]: row["issues"].append("HTML title missing")
        if not row["canonical"]: row["warnings"].append("canonical not detected (WP SEO may manage elsewhere)")
        if not row["og_image"]: row["warnings"].append("og:image not detected")
        if not post.get("featured_media"): row["warnings"].append("no featured media ID")
    except (HTTPError,URLError,RuntimeError,TimeoutError) as ex:
        row["issues"].append("fetch error: "+str(ex)[:130])
    return row


def inspect_homepage():
    """Read-only layout inventory used to guard against duplicate widgets."""
    status,html=get(SITE+"/",2_000_000)
    headings=[]
    pattern=r"<h([1-6])\b[^>]*>(.*?)</h\1>"
    for m in re.finditer(pattern,html,re.I|re.S):
        title=unescape(re.sub(r"<[^>]*>"," ",m.group(2)))
        title=" ".join(title.split())
        if title:
            headings.append({"level":int(m.group(1)),"title":title[:110]})
    seen={}
    for needle in ("SEGUICI","EXTRA POP","CREA LA TUA MODA","ANCORA UN PO","ULTIME NOTIZIE"):
        matches=list(re.finditer(re.escape(needle),html,re.I))
        hits=[]
        for match in matches[:4]:
            snippet=html[max(0,match.start()-650):match.start()]
            tag_matches=list(re.finditer(r"<(?:div|aside|section|nav|header)\b[^>]{0,500}>",snippet,re.I))
            hits.append(tag_matches[-1].group(0)[:210] if tag_matches else "")
        seen[needle]={"count":len(matches),"nearby_tag":hits}
    print("HOME STRUCTURE HEADINGS:",json.dumps(headings[:65],ensure_ascii=False),flush=True)
    v18={"follow_bar":'gz18-follow-bar' in html,
         "style_loaded":'gz18-polish-inline-css' in html,
         "social_links":'gz18-social-links' in html,
         "lookbook_template":'gz18-lookbook-template' in html,
         "social_options":'gz18-social-link' in html}
    # Observing public HTML only. Auto ads turned on in AdSense dashboard
    # do NOT guarantee a loader is installed or the account approved.
    adsense={
        "google_ads_loader_in_html":("pagead2.googlesyndication.com/pagead/js/adsbygoogle.js" in html),
        "user_adsense_client_visible":("ca-"+ADSENSE_PUBLISHER_ID in html),
        "google_ad_slots_in_html":len(re.findall(r'data-ad-client=["\x27]ca-pub-',html,re.I)),
        "legacy_pilot_ads_detected":bool(re.search(r'altervista[^\n]{0,130}(?:banner|pilot)',html,re.I))
    }
    print("PUBLIC ADSENSE LOADER:",json.dumps(adsense,ensure_ascii=False),flush=True)
    print("V18 FRONTEND INDICATORS:",json.dumps(v18,ensure_ascii=False),flush=True)
    print("HOME STRUCTURE MARKERS:",json.dumps(seen,ensure_ascii=False),flush=True)
    return {"status":status,"headings":headings[:90],"markers":seen,"v18":v18,"adsense":adsense}


def check_ads_txt():
    """Probe the public endpoint; the AdSense portal status may lag its last crawl."""
    url=SITE+"/ads.txt"
    try:
        status,body=get(url,500_000)
        lines=[x.strip() for x in body.splitlines()
               if x.strip() and not x.lstrip().startswith("#")]
        google_lines=google_seller_rows(body)
        # A Google account partnered with AlterVista may use platform-specific
        # ads.txt handling: an absent personal pub-ID is not proof of rejection.
        return {"http_status":status,
                "content_looks_like_ads_txt":any("," in x for x in lines),
                "non_comment_lines":len(lines),
                "google_seller_lines":len(google_lines),
                "user_publisher_id_in_ads_txt":any(x[1]==ADSENSE_PUBLISHER_ID for x in google_lines),
                "publisher_relationships":sorted({x[2].upper() for x in google_lines if x[1]==ADSENSE_PUBLISHER_ID})}
    except HTTPError as ex:
        return {"http_status":ex.code,"error":"HTTP "+str(ex.code)}
    except (URLError,OSError,RuntimeError,TimeoutError) as ex:
        return {"error":"Not reachable from GitHub check: "+str(ex)[:140]}


def check_pages():
    result={}
    for slug in ("chi-siamo","contatti","privacy-policy","cookie-policy","note-legali","social"):
        try:
            _,body=get(SITE+"/wp-json/wp/v2/pages?"+urlencode({"slug":slug,"_fields":"id,status,link"}))
            pages=json.loads(body)
            result[slug]={"published":bool(isinstance(pages,list) and pages),
                          "url":pages[0].get("link") if isinstance(pages,list) and pages else None}
        except (HTTPError,URLError,ValueError,RuntimeError) as ex:
            result[slug]={"error":str(ex)[:130]}
    return result


def run():
    posts=live_posts()
    print("PUBLIC GENZONE POSTS:",len(posts),flush=True)
    report={"checked_at":datetime.now(timezone.utc).isoformat(),"site":SITE,
            "total":len(posts),"posts":[],"pages":{},"sitemap":{},
            "issues":[],"warnings":[]}
    for n,p in enumerate(posts,1):
        r=inspect_article(p);report["posts"].append(r)
        mark="PASS" if not r["issues"] else "CHECK"
        print(f"{n:03d}/{len(posts)} {mark} {r['slug']} issues={r['issues']}",flush=True)
    report["ads_txt"]=check_ads_txt()
    report["pages"]=check_pages()
    report["homepage"]=inspect_homepage()
    try:
        status,body=get(SITE+"/robots.txt",250_000)
        robots=RobotFileParser();robots.parse(body.splitlines())
        blocked=[p["link"] for p in posts if not robots.can_fetch("Googlebot",p["link"])]
        report["robots"]={"http_status":status,"googlebot_blocked_articles":blocked,
                          "sitemap_directives":[line.split(":",1)[1].strip() for line in body.splitlines() if line.lower().startswith("sitemap:")]}
        print("ROBOTS STATUS:",json.dumps(report["robots"],ensure_ascii=False),flush=True)
    except (HTTPError,URLError,RuntimeError,TimeoutError) as ex:
        report["robots"]={"error":type(ex).__name__}
    for url in (SITE+"/wp-sitemap.xml",SITE+"/sitemap_index.xml"):
        try:
            status,body=get(url,500_000)
            report["sitemap"][url]={"http_status":status,
                "xml":bool("<urlset" in body or "<sitemapindex" in body)}
        except (HTTPError,URLError,RuntimeError) as ex:
            report["sitemap"][url]={"error":str(ex)[:120]}
    report["issues"]=[{"slug":r["slug"],"items":r["issues"]} for r in report["posts"] if r["issues"]]
    report["warnings"]=[{"slug":r["slug"],"items":r["warnings"]} for r in report["posts"] if r["warnings"]]
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("SUMMARY:",len(report["issues"]),"articles needing inspection;",
          len(report["warnings"]),"article warnings; report:",OUTPUT,flush=True)
    print("V18 ARTICLE MARKERS:",json.dumps({key:sum(int(bool(p.get(key))) for p in report["posts"]) for key in ("v18_plugin_styles","v18_related_articles","v18_share_toolbar","v18_social_widget")},ensure_ascii=False),flush=True)
    print("ADS.TXT STATUS:",json.dumps(report["ads_txt"],ensure_ascii=False),flush=True)
    print("ARTICLE SPECIFIC MARKERS:",json.dumps({
       "checked":len(report["posts"]),
       "editorial_poll":sum(p.get("article_poll_count",0)==1 for p in report["posts"]),
       "missing_editorial_poll":[p["slug"] for p in report["posts"] if not p.get("article_poll_count")],
       "affiliate_box":sum(p.get("article_affiliate_boxes",0)>0 for p in report["posts"]),
       "context_links":sum(p.get("article_context_links",0) for p in report["posts"]),
       "noindex":[p["slug"] for p in report["posts"] if p.get("noindex")],
       "warning_details":report["warnings"]
    },ensure_ascii=False),flush=True)
    print("PUBLIC AMAZON AFFILIATE LINKS:",json.dumps({
        "articles_checked":len(report["posts"]),
        "amazon_links":sum(p.get("public_amazon_links",0) for p in report["posts"]),
        "tagged_links":sum(p.get("public_amazon_links_with_tag",0) for p in report["posts"])
    },ensure_ascii=False),flush=True)
    print("LEGAL PAGES:",json.dumps(report["pages"],ensure_ascii=False),flush=True)
    print("SITEMAPS:",json.dumps(report["sitemap"],ensure_ascii=False),flush=True)
    # If existing visual content differs from the detector, report it; never delete posts.
    return 0 if not report["issues"] else 1


if __name__=="__main__":
    try: sys.exit(run())
    except (HTTPError,URLError,RuntimeError,ValueError,TimeoutError) as ex:
        print("GENZONE audit blocked: "+str(ex),file=sys.stderr)
        sys.exit(2)
