#!/usr/bin/env python3
"""Create an original editorial illustration, not a photograph of the event.
Package only approved poll definitions for exact legacy encoding repair.
"""
from pathlib import Path
from collections import defaultdict
import json,sys
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
im=Image.new("RGB",(1200,675))
d=ImageDraw.Draw(im)
for y in range(675):
    t=y/674
    d.line((0,y,1200,y),fill=(int(24+36*t),int(10+12*t),int(44+48*t)))
# Original geometric editorial motif: soundwave and play symbol, no person likeness.
for i in range(18):
    x=760+i*19;h=[34,60,120,180,105,64,165,245,170,100,210,130,80,145,68,100,44,24][i]
    d.rounded_rectangle((x,337-h//2,x+9,337+h//2),radius=4,fill="#b84fed")
d.ellipse((860,208,1060,408),outline="#d9ff6c",width=5)
d.polygon([(937,265),(937,351),(1005,308)],fill="#d9ff6c")
def font(size,bold=True):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-"+("Bold" if bold else "ExtraLight")+".ttf",size)
d.rounded_rectangle((60,57,435,106),radius=13,fill="#d9ff6c")
d.text((78,65),"GENZONE / REALITY & TALENT",font=font(21),fill="#281339")
d.text((60,165),"AMICI 26",font=font(85),fill="#ffffff")
d.text((64,275),"L’incontro con",font=font(49),fill="#f6d9ff")
d.text((60,337),"SENZA CRI",font=font(72),fill="#ffffff")
d.text((64,472),"25 NOVEMBRE  •  CLIP UFFICIALE",font=font(25),fill="#d9ff6c")
d.text((64,595),"ILLUSTRAZIONE EDITORIALE GENZONE",font=font(18),fill="#d9c6e5")
im.save(out/"genzone-amici-senza-cri-cover.jpg",quality=94,subsampling=0)
polls=defaultdict(list)
for p in (root/"editorial/pilot").rglob("*.json"):
    try:
        data=json.loads(p.read_text())
        if data.get("publication_authorized") is True and isinstance(data.get("poll"),dict) and data.get("slug"):
            if data["poll"] not in polls[data["slug"]]:polls[data["slug"]].append(data["poll"])
    except (OSError,ValueError,TypeError):continue
(out/"approved-polls.json").write_text(json.dumps({s:v[0] for s,v in polls.items() if len(v)==1},ensure_ascii=False,indent=2),encoding="utf-8")
print("Original cover generated, unique approved poll definitions:",sum(len(v)==1 for v in polls.values()))
