#!/usr/bin/env python3
"""Create FAN posters from specific Commons photographs after rechecking licenses.

Build-time downloads only; the WordPress website does not scrape Commons.
Original authors and corresponding CC-license URLs are retained on every image.
"""
from __future__ import annotations
import json
import re
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from PIL import Image, ImageDraw, ImageFont, ImageOps

OUT = Path("build/genzone-v13-assets")
SOURCES = (
    dict(key="billie-eilish", person="Billie Eilish",
         file="Billie Eilish during a show in Inglewood (Dec 2024; 3).png",
         author="the CwE", license="CC BY 3.0",
         license_url="https://creativecommons.org/licenses/by/3.0/",
         primary="#ec49cb"),
    dict(key="olivia-rodrigo", person="Olivia Rodrigo",
         file="OlivaRO230724 ATL Ballad of a Homeschooled Girl.jpg",
         author="Csab6482", license="CC0 1.0",
         license_url="https://creativecommons.org/publicdomain/zero/1.0/",
         primary="#cbf451"),
    dict(key="sabrina-carpenter", person="Sabrina Carpenter",
         file="Sabrina Carpenter en Coachella 01.jpg",
         author="Autore indicato su Wikimedia Commons", license="CC BY 3.0",
         license_url="https://creativecommons.org/licenses/by/3.0/",
         primary="#ff6bdc"),
    dict(key="dua-lipa", person="Dua Lipa",
         file="Dua Lipa at Future Nostalgia Tour 2.jpg",
         author="Autore indicato su Wikimedia Commons", license="CC BY 3.0",
         license_url="https://creativecommons.org/licenses/by/3.0/",
         primary="#caff60"),
    dict(key="ariana-grande", person="Ariana Grande",
         file="Ariana Grande Eternal Sunshine Tour on Stage.jpg",
         author="Autore indicato su Wikimedia Commons", license="CC BY 4.0",
         license_url="https://creativecommons.org/licenses/by/4.0/",
         primary="#bd8fff"),
    dict(key="taylor-swift", person="Taylor Swift",
         file="Taylor swift.jpg",
         author="Emazasm", license="CC BY 4.0",
         license_url="https://creativecommons.org/licenses/by/4.0/",
         primary="#e07eff"),
)
USER_AGENT = "GENZONE-Magazine-Poster-Builder/1.0 (Wikimedia Commons open-license verification)"
W, H = 1080, 1920

def request(url, tries=3):
    err = None
    for attempt in range(tries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json,image/*"})
            with urlopen(req, timeout=35) as response:
                data = response.read(24 * 1024 * 1024 + 1)
            if len(data) > 24 * 1024 * 1024:
                raise RuntimeError("Source exceeds 24 MB")
            return data
        except Exception as exc:
            err = exc
            if attempt < tries-1:
                time.sleep(2 * (attempt+1))
    raise RuntimeError(f"Cannot retrieve verified image source: {err}") from err

def verify(info):
    title = "File:" + info["file"]
    params = urlencode(dict(action="query",format="json",prop="imageinfo",
                             titles=title,iiprop="url|size|extmetadata",iiurlwidth="1800"))
    data = json.loads(request("https://commons.wikimedia.org/w/api.php?" + params))
    pages = list(data["query"]["pages"].values())
    if len(pages) != 1 or "imageinfo" not in pages[0]:
        raise RuntimeError(f"Commons file not found: {title}")
    imageinfo = pages[0]["imageinfo"][0]
    meta = imageinfo.get("extmetadata", {})
    got = re.sub(r"\\s+", " ", meta.get("LicenseShortName", {}).get("value","")).strip()
    expected = info["license"]
    if expected == "CC0 1.0":
        okay = "cc0" in got.lower() or "cc-zero" in got.lower()
    else:
        okay = got.replace("-"," ").casefold() == expected.replace("-"," ").casefold()
    if not okay:
        raise RuntimeError(f"License mismatch for {title}: {got!r}, expected {expected!r}")
    raw = imageinfo.get("thumburl") or imageinfo.get("url")
    if not raw or not raw.startswith("https://upload.wikimedia.org/"):
        raise RuntimeError(f"Invalid Commons thumbnail URL: {title}")
    if int(imageinfo.get("width",0)) < 1080 or int(imageinfo.get("height",0)) < 1500:
        # Large landscape photos are also fine if enough width is available.
        if int(imageinfo.get("width",0)) < 2200:
            raise RuntimeError(f"Insufficient resolution for {title}")
    return raw, imageinfo

def font(size, bold=True):
    candidates = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                  "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    for f in candidates:
        if Path(f).exists():
            return ImageFont.truetype(f,size)
    raise RuntimeError("A supported TrueType font is required")

def make_poster(info, image_data):
    with Image.open(BytesIO(image_data)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        if min(im.size) < 850:
            raise RuntimeError(f"Photo too small: {info['person']} {im.size}")
        # A cinematic photo, with the full artist name prominent in the lower third.
        bg = ImageOps.fit(im, (W,H), Image.Resampling.LANCZOS, centering=(.5,.38))
    overlay = Image.new("RGBA",(W,H),(0,0,0,0))
    d = ImageDraw.Draw(overlay)
    for y in range(760,H):
        alpha = min(242,int((y-760)/(H-760)*244))
        d.line([(0,y),(W,y)],fill=(10,5,30,alpha))
    for k in range(0,6):
        d.rounded_rectangle((40+k*8,42+k*8,W-40-k*8,H-40-k*8),
                            radius=32,outline=info["primary"] if k==0 else "#ffffff1c",
                            width=4 if k==0 else 1)
    d.rounded_rectangle((78,105,538,163),radius=10,fill="#ddff63")
    d.text((96,115),"GENZONE / FAN COLLECTION",font=font(27),fill="#260d40")
    d.text((80,870),"THE POP EDITION",font=font(54),fill="#ddff63",
           stroke_width=1,stroke_fill="#100a1e")
    name_words=info["person"].upper().split(" ")
    lines=[name_words[0]," ".join(name_words[1:])]
    y=1115
    for line in lines:
        fit = 132
        while d.textbbox((0,0),line,font=font(fit))[2] > W-145:
            fit -= 4
        d.text((72,y),line,font=font(fit),fill="#ffffff",
               stroke_width=3,stroke_fill="#2f0b41")
        y += fit+15
    d.rounded_rectangle((80,1618,730,1687),radius=30,fill=info["primary"])
    d.text((107,1634),"STAR POSTER  •  1080 × 1920",font=font(26),fill="#130820")
    d.text((80,1774),f"Foto: {info['author']}  /  {info['license']}  •  Elaborazione GENZONE",
           font=font(19,bold=False),fill="#f3eaff")
    d.text((80,1821),"Fonte e licenza disponibili nella pagina di download",font=font(17,bold=False),
           fill="#e1d5f5")
    poster=Image.alpha_composite(bg.convert("RGBA"),overlay).convert("RGB")
    path=OUT / ("gz15-"+info["key"]+".png")
    poster.save(path,format="PNG",optimize=True,dpi=(300,300))
    return path

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    published=[]
    for info in SOURCES:
        raw, verified=verify(info)
        target=make_poster(info,request(raw))
        published.append(dict(filename=target.name,name=info["person"],
            author=info["author"],license=info["license"],
            license_url=info["license_url"],
            page="https://commons.wikimedia.org/wiki/File:" +
              info["file"].replace(" ","_"), modification="Photographic poster with GENZONE layout",
            width=W,height=H))
        print("VERIFIED AND RENDERED", info["person"], target)
    (OUT/"gz15-fan-credits.json").write_text(json.dumps(published,ensure_ascii=False,indent=2),encoding="utf-8")
    assert len(published)==6

if __name__ == "__main__":
    main()
