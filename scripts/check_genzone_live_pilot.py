#!/usr/bin/env python3
"""Public-only WordPress article render audit, no credentials or write."""
import json
import re
from html import unescape
from html.parser import HTMLParser
from urllib.parse import quote, urljoin
from urllib.request import Request, build_opener, HTTPRedirectHandler

BASE="https://genzone.altervista.org"
SLUG="samurai-jay-isobel-foto-coppia-battuta-maria-amici-26"
PERMALINK=BASE+"/"+SLUG+"/"

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def get(url):
    response=build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"GENZONE-Live-QualityCheck/1.0","Accept":"text/html,application/json"}),timeout=25)
    with response:
        b=response.read(2000000)
    if len(b)>1900000:raise RuntimeError("Public endpoint oversized")
    return b.decode("utf8",errors="replace")

def main():
    posts=json.loads(get(BASE+"/wp-json/wp/v2/posts?slug="+quote(SLUG)+"&_fields=id,status,link,featured_media,content"))
    if len(posts)!=1 or posts[0].get("status")!="publish":raise RuntimeError("Published slug not found")
    data=posts[0]
    print("WP POST VERIFIED: id=",data["id"],"status=publish")
    if not data.get("featured_media"):raise RuntimeError("Missing featured photo")
    print("WP FEATURED MEDIA ID:",data["featured_media"])
    content=data.get("content",{}).get("rendered","")
    if not isinstance(content,str): raise RuntimeError("WP content is missing")
    if "Samurai" not in content:raise RuntimeError("Article copy unexpectedly absent")
    print("CONTENT LENGTH:",len(content),"SHORTCODE LITERAL:", "[genzone_social" in content,
          "INSTAGRAM URL:", "DgC3NffiKGN" in content, "LICENSED PHOTO:", "genzone-licensed-photo" in content,
          "CREDITS:", "Crediti fotografici" in content)
    if "gzbr-social-player" not in content:
        # Public-only diagnostic, do not print the article or any private data.
        print("SOCIAL MARKERS:",{w:content.lower().find(w.lower()) for w in ("instagram","genzone_social","samurai","Crediti fotografici")})
        # Short, public excerpt around the article's first social reference.
        pos = content.lower().find("instagram")
        if pos >= 0:
            print("CONTEXT AT SOCIAL REFERENCE:",re.sub(r"\\s+"," ",content[max(0,pos-140):pos+220]))
        print("REST FIELD SOCIAL PLAYER: ABSENT; continuing to check actual frontend")
    print("REST SOCIAL CHECK:", "DgC3NffiKGN" in content)
    print("REST SOCIAL CHECK:", "Carica il post Instagram qui" in content)
    if "genzone-licensed-photo" not in content:raise RuntimeError("Licensed inline image missing")
    if "Crediti fotografici" not in content:raise RuntimeError("Attribution section missing")
    print("REST SOCIAL STATUS: check real public frontend below")
    print("LICENSED INLINE PHOTO AND CREDITS: YES")
    print("ARTICLE URL:",data.get("link"))
    try:
        page=get(PERMALINK)
    except Exception as e:
        raise RuntimeError("Public frontend HTML unavailable: "+type(e).__name__) from None
    print("FRONTEND FLAGS:",{w:(w in page) for w in ("gzbr-social-player","gzbr-social-script","www.instagram.com/embed.js","DgC3NffiKGN","genzone_social")})
    pos=page.find("gzbr-social-player")
    if pos>=0:
        print("PUBLIC PLAYER MARKUP:",re.sub(r"\\s+"," ",page[max(0,pos-80):pos+440]))
    print("PLAYER DATA IDs:", re.findall(r'data-gz-id="([A-Za-z0-9_-]{0,40})"',page)[:10])
    image_tags = re.findall(r'<img\\b[^>]{0,1600}>', page, re.I)
    for img in image_tags[:12]:
        if 'samurai' in img.lower() or 'wp-post-image' in img or 'featured' in img.lower():
            print("LIVE FEATURED IMAGE TAG:",re.sub(r"\\s+"," ",img)[:900])
    if 'data-gz-id="DgC3NffiKGN"' not in page:
        raise RuntimeError("Official Samurai Jay Instagram post missing from public HTML; plugin repair required")
    if "gzbr-social-player" not in page:raise RuntimeError("Social embed missing in public HTML")
    if "www.instagram.com/embed.js" not in page:
        raise RuntimeError("Instagram official embed script not present")
    if "Carica il post Instagram qui" in page or "gzbr-social-activate" in page:
        raise RuntimeError("OLD CLICK-TO-LOAD INSTAGRAM UI STILL ON PUBLIC SITE; plugin update or caching incomplete")
    if "document.querySelectorAll(\'.gzbr-social-player\').forEach(renderPost)" not in page:
        raise RuntimeError("Automatic inline Instagram loading logic missing from live HTML")
    if ".gzbr-social-stage iframe{width:min(100%,410px);height:675px" in page:
        raise RuntimeError("Old fixed 675px iframe style still active")
    if "<h2>Crediti fotografici</h2>" in page:
        pos=page.find("<h2>Crediti fotografici</h2>")
        print("LEGACY CREDITS HTML:",re.sub(r"\\s+"," ",page[max(0,pos-300):pos+460]))
        raise RuntimeError("Prominent old photo credits heading still visible on public frontend")
    print("AUTOMATIC SOCIAL ON PAGE LOAD: VERIFIED IN HTML (browser/network rendering not yet verified)")
    if 'aria-label="Autore, origine e licenza delle fotografie"' not in page:
        raise RuntimeError("New discreet accessible photo attribution icon is missing from public article")
    print("PHOTO CREDITS: COMPACT ACCESSIBLE ICON PRESENT; OLD HEADING ABSENT")
    if "genzone-licensed-photo" not in page:raise RuntimeError("Licensed image missing in public HTML")
    if "samurai-jay" not in page.lower():raise RuntimeError("Story missing in frontend")
    print("PUBLIC ARTICLE HTML: PASS, social player + photo rendered")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
