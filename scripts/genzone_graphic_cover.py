"""Locally drawn original editorial JPEG. No external images or AI."""
import hashlib,io,re,unicodedata
from pathlib import Path
W,H=1200,675
LABELS={
"people-gossip":("PEOPLE & GOSSIP","#39204d","#9b63b9","#f6d2fb"),
"reality-talent":("REALITY & TALENT","#31204d","#8560be","#ffdcff"),
"cinema-tv":("CINEMA & TV","#253047","#6486bb","#e0e9ff"),
"musica":("MUSICA","#35234e","#a06cc7","#f5d6ff"),
"moda":("MODA","#40314e","#bd86ac","#ffe1eb"),
"beauty":("BEAUTY","#49304a","#bc80ad","#ffe6f4"),
"trend-viral":("TREND & VIRAL","#2d3f52","#6a94ba","#dcf6ff"),
"game-tech":("GAME & TECH","#213f45","#71a7a5","#ddfff0"),
"manga-libri":("MANGA & LIBRI","#403051","#ac80bb","#f4e3ff"),
"lifestyle":("LIFESTYLE","#34394c","#8a9fb2","#f1f8ff"),
"quiz-curiosita":("QUIZ & CURIOSITA","#3c3552","#9f84bb","#f7eeff"),
"amore-vita":("AMORE & VITA","#493047","#bc80a4","#ffe4ee")}
def font(size,bold=True):
    from PIL import ImageFont
    filename="DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(filename,size)
def wrap(draw,title,ft,width):
    lines=[];line=""
    for word in title.split():
        trial=(line+" "+word).strip()
        if draw.textlength(trial,font=ft)<=width:line=trial;continue
        if line:lines.append(line)
        line=""
        for ch in word:
            if line and draw.textlength(line+ch,font=ft)>width:lines.append(line);line=""
            line+=ch
    if line:lines.append(line)
    return lines
def render(doc):
    from PIL import Image,ImageDraw
    slug=doc["slug"];title=" ".join(unicodedata.normalize("NFC",doc["title"]).split());category=doc["category_slug"]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug) or len(slug)>145 or not 20<=len(title.encode("utf-8"))<=145 or category not in LABELS:raise ValueError("Graphic dossier outside scope")
    label,bg,accent,light=LABELS[category]
    seed=hashlib.sha256((slug+"\n"+title).encode()).digest()
    im=Image.new("RGB",(W,H),bg);d=ImageDraw.Draw(im)
    for i in range(10):
        x=765+(seed[i]*2)%520;y=-150+(seed[i+10]*3)%850;r=60+seed[i+20]%180
        d.ellipse((x-r,y-r,x+r,y+r),outline=accent,width=3)
    d.rounded_rectangle((45,45,1155,630),radius=30,fill=bg,outline=accent,width=2)
    d.rounded_rectangle((78,82,1122,594),radius=20,outline=accent,width=1)
    d.text((106,111),"GEN-ZONE",font=font(31),fill=light)
    d.text((1094,115),label,font=font(21),fill=light,anchor="ra")
    d.line((106,164,1094,164),fill=accent,width=3)
    for size in range(63,24,-2):
        ft=font(size);lines=wrap(d,title,ft,960);lh=int(size*1.25)
        if len(lines)*lh<=338:break
    else:raise ValueError("Cover title does not fit")
    y=188+(338-len(lines)*lh)//2
    for line in lines:
        d.text((106,y),line,font=ft,fill="#ffffff");y+=lh
    d.line((106,546,1094,546),fill=accent,width=2)
    d.text((106,562),"GRAFICA EDITORIALE  /  NON FOTO DELL'EVENTO",font=font(19,False),fill=light)
    d.text((1094,562),seed.hex()[:8].upper(),font=font(19,False),fill=light,anchor="ra")
    buf=io.BytesIO();im.save(buf,"JPEG",quality=90,optimize=True,progressive=False)
    data=buf.getvalue()
    if not 10000<=len(data)<=900000:raise ValueError("Unexpected original cover size")
    return data
def upload_payload(doc):
    import base64
    data=render(doc)
    return {"slug":doc["slug"],"title":doc["title"],"category_slug":doc["category_slug"],"media_kind":"editorial_graphic","sha256":hashlib.sha256(data).hexdigest(),"content_base64":base64.b64encode(data).decode("ascii")}
