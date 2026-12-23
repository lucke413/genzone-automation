"""Post-publication image audit + repair plan (23/12/2026, Luca mandate).

Reads today's published articles from public WordPress REST, classifies
cover/internal images with genzone_image_gate, prints JSON plan.
Exit 2 when any article is not shareable (generic cover, generic inside
illustration, inside identity mismatch): social sharing must skip it
until repaired via Bridge replace-original-cover / repair-inside-photos
with an identity-verified licensed replacement (see MANIFEST plan).
Read-only: never modifies articles.
"""
import json,sys
from datetime import datetime
from urllib.request import Request,urlopen
from zoneinfo import ZoneInfo
sys.path.insert(0,"scripts")
from genzone_image_gate import audit_article
from genzone_video_amazon_gate import audit_article as audit_video_amazon
ROME=ZoneInfo("Europe/Rome");SITE="https://genzone.altervista.org"
def fetch(url):
    with urlopen(Request(url,headers={"User-Agent":"GENZONE image audit"}),timeout=30) as r:
        return json.loads(r.read(2_000_001))
def main():
    today=datetime.now(ROME).date().isoformat()
    posts=fetch(SITE+"/wp-json/wp/v2/posts?per_page=50&orderby=date&order=desc"
                "&_fields=id,date,link,title,content,featured_media")
    rows=[]
    for post in posts:
        if not str(post.get("date","")).startswith(today):continue
        alt=""
        if post.get("featured_media"):
            try:alt=fetch(SITE+f"/wp-json/wp/v2/media/{post['featured_media']}?_fields=alt_text").get("alt_text","")
            except Exception:pass
        row=audit_article(post,alt)
        html=(post.get("content") or {}).get("rendered","")
        va=audit_video_amazon(html,title=(post.get("title") or {}).get("rendered",""))
        row["video_amazon"]=va
        row["issues"]=list(row.get("issues") or [])+va["problems"]
        rows.append(row)
    print(json.dumps({"date":today,"articles":rows,
          "shareable":[r["id"] for r in rows if r["shareable"]],
          "do_not_share":[r["id"] for r in rows if not r["shareable"]]},
          ensure_ascii=False,indent=2))
    return 2 if any((not r["shareable"]) or r.get("video_amazon",{}).get("problems") for r in rows) else 0
if __name__=="__main__":raise SystemExit(main())
