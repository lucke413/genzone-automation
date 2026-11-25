#!/usr/bin/env python3
"""Read-only, public verification for reality section, social embeds and AdSense ads.txt.

No WordPress writes and no account credentials. Only known public host.
"""
import json
import re
from collections import Counter
from html import unescape
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

SITE = "https://genzone.altervista.org"
# Previously supplied in GENZONE audit; verify it matches the current AdSense account.
ADS_PUB_ID = "pub-7248850124367665"
UA = "GENZONE-ReadonlyRealitySocialAdsAudit/1.0"
OUT = Path("build/reality-social-adsense-audit.json")
REALITY = re.compile(
    r"(?:reality|talent|grande.fratello|amici|uomini.e.donne|temptation|"
    r"ballando|isola.dei.famosi|x.factor|pechino.express|gf.vip|sanremo.giovani)", re.I)


def fetch(url, limit=2_000_000):
    if urlsplit(url).hostname != "genzone.altervista.org":
        raise ValueError("External network host not permitted")
    req=Request(url, headers={"User-Agent":UA,"Accept":"application/json,text/html;q=0.8,text/plain;q=0.5"})
    with urlopen(req,timeout=24) as res:
        raw=res.read(limit+1)
        if len(raw)>limit: raise RuntimeError("Oversized response")
        return {"status":res.status,"body":raw.decode("utf-8","replace")}

def wp_items(path,fields):
    rows=[]
    for page in range(1,8):
        url=SITE+"/wp-json/wp/v2/"+path+"?"+urlencode({"page":page,"per_page":100,"_fields":fields})
        try: resp=fetch(url)
        except HTTPError as e:
            if page>1 and e.code==400: break
            raise
        arr=json.loads(resp["body"])
        if not isinstance(arr,list): raise ValueError("Unexpected REST response type")
        rows.extend(arr)
        if len(arr)<100: break
    return rows

def diagnostic():
    report={"site":SITE,"read_only":True,"errors":[]}
    try:
        cats=wp_items("categories","id,slug,name,count,parent")
        posts=wp_items("posts","id,slug,link,title,categories,date")
        id_to_cat={c["id"]:c.get("slug","") for c in cats}
        reality_ids={c["id"] for c in cats if c.get("slug")=="reality-talent"}
        categorized=[{"slug":p.get("slug"),"url":p.get("link")} for p in posts if reality_ids.intersection(p.get("categories",[]))]
        candidates=[]
        for p in posts:
            title=unescape(re.sub("<[^>]+>","",p.get("title",{}).get("rendered","")))
            if REALITY.search(p.get("slug","")+" "+title):
                candidates.append({"slug":p.get("slug"),"url":p.get("link"),"category_slugs":[id_to_cat.get(c,c) for c in p.get("categories",[])]})
        report["taxonomy"]={"total_public_posts":len(posts),"reality_talent_category":next((c for c in cats if c.get("slug")=="reality-talent"),None),
           "reality_talent_assigned_posts":categorized,"reality_candidates_by_title":candidates,
           "all_categories":[{"slug":c.get("slug"),"count":c.get("count")} for c in cats]}
        print("REALITY REST CATEGORY SUMMARY:",json.dumps({k:v for k,v in report["taxonomy"].items() if k!="all_categories"},ensure_ascii=False),flush=True)
        try:
            html=fetch(SITE+"/reality-talent/")["body"]
            report["reality_page"]={"status":200,"card_count":html.count('class="gzav-story"'),
                "empty_message":("Nessuna notizia verificata" in html or "Questa rubrica è pronta" in html),
                "shortcode_unexpanded":("[gzav_topic " in html)}
        except (URLError,HTTPError,RuntimeError) as e:
            report["reality_page"]={"error":str(e)[:180]}
        print("REALITY LIVE PAGE:",json.dumps(report["reality_page"],ensure_ascii=False),flush=True)

        social_markers=Counter()
        with_player=[]
        for post in posts:
            url=post.get("link","")
            if not isinstance(url,str) or not url.startswith(SITE+"/"): continue
            try: body=fetch(url)["body"]
            except (URLError,HTTPError,RuntimeError) as e:
                report["errors"].append("Article fetch "+post.get("slug","?")+": "+str(e)[:90])
                continue
            social={
                "click_to_play_media":len(re.findall(r'<div\b[^>]*\sdata-gzmedia-embed=',body,re.I)),
                "instagram_official_urls":len(re.findall(r'https?://(?:www\.)?instagram\.com/(?:p|reel)/',body,re.I)),
                "tiktok_official_urls":len(re.findall(r'https?://(?:www\.)?tiktok\.com/@[\w.]+/video/',body,re.I)),
                "tiktok_native_embeds":len(re.findall(r'<iframe\b[^>]*\ssrc=["\']https://(?:www\.)?tiktok\.com/(?:embed(?:/v2)?|player/v1)/',body,re.I)),
                "instagram_native_embeds":len(re.findall(r'<iframe\b[^>]*\ssrc=["\']https://(?:www\.)?instagram\.com/(?:p|reel|tv)/[^/"\s]+/embed/',body,re.I)),
                "gzbr_social_players":len(re.findall(r'<section\b[^>]*\bdata-gz-provider=["\'](?:instagram|tiktok)["\']',body,re.I)),
                "instagram_player_placeholders":len(re.findall(r'<section\b[^>]*\bdata-gz-provider=["\']instagram["\']',body,re.I)),
                "tiktok_player_placeholders":len(re.findall(r'<section\b[^>]*\bdata-gz-provider=["\']tiktok["\']',body,re.I)),
                "gzpop_video_frames":len(re.findall(r'<div\b[^>]*\sclass=["\'][^"\']*\bgzpop-video-frame\b',body,re.I)),
                "media_js":int("article-media.js" in body)
            }
            social_markers.update(social)
            if any(social[key] for key in ("click_to_play_media","tiktok_native_embeds","instagram_native_embeds","gzbr_social_players","gzpop_video_frames")):
                with_player.append({"slug":post.get("slug"),"url":url,"social":social})
        report["social"]={"aggregate_markers":dict(social_markers),"articles_with_player_markers":with_player}
        print("SOCIAL PLAYER COUNTS:",json.dumps(report["social"],ensure_ascii=False),flush=True)
    except (URLError,HTTPError,RuntimeError,ValueError) as e:
        report["errors"].append("REST audit: "+str(e)[:230])
        print("REALITY REST ERROR:",str(e),flush=True)

    try:
        ads=fetch(SITE+"/ads.txt",500_000)
        raw_lines=ads["body"].splitlines()
        lines=[x.strip() for x in raw_lines if x.strip() and not x.lstrip().startswith("#")]
        google_lines=[x for x in lines if x.lower().startswith("google.com,")]
        report["ads_txt"]={"status":ads["status"],"total_seller_lines":len(lines),"google_lines":len(google_lines),
            "known_pub_id_from_repo":ADS_PUB_ID,"personal_pub_id_present":any(
             re.match(r"^\s*google\.com\s*,\s*"+re.escape(ADS_PUB_ID)+r"\s*,",line,re.I) for line in google_lines)}
    except (URLError,HTTPError,RuntimeError) as e:
        report["ads_txt"]={"error":str(e)[:230]}
    print("ADS.TXT:",json.dumps(report["ads_txt"],ensure_ascii=False),flush=True)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    return report

if __name__=="__main__":
    diagnostic()
