#!/usr/bin/env python3
"""Read-only live audit of ALL published GENZONE articles and critical site pages."""
import json
import re
import sys
from html import unescape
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
        row["poll"]=bool(re.search(r"(gz-poll|gzbr-poll)",html,re.I))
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
        google_lines=[x for x in lines if x.lower().startswith("google.com,")]
        # A Google account partnered with AlterVista may use platform-specific
        # ads.txt handling: an absent personal pub-ID is not proof of rejection.
        return {"http_status":status,
                "content_looks_like_ads_txt":any("," in x for x in lines),
                "non_comment_lines":len(lines),
                "google_seller_lines":len(google_lines),
                "user_publisher_id_in_ads_txt":any(ADSENSE_PUBLISHER_ID in x
                                                    for x in google_lines)}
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
