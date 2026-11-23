#!/usr/bin/env python3
"""Render original GENZONE wallpapers/poster PNGs from drawing instructions.

Uses Pillow and system fonts on CI. This file contains the source; PNGs ship
in the artifact. No copyrighted photos, logos, celebrity portraits or fonts.
"""
from math import sin, cos, pi
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "genzone-v13-assets"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

FILES = [
    ("gz13-neon-phone.png", 1080, 1920, "STAY\nPOP!", (26,8,59), (252,59,168), (218,253,94), 1),
    ("gz13-cosmic-phone.png", 1080, 1920, "OWN YOUR\nCOSMOS", (18,13,63), (145,76,233), (131,240,252), 2),
    ("gz13-lime-phone.png", 1080, 1920, "MAIN\nCHARACTER", (31,9,56), (215,255,91), (255,70,172), 3),
    ("gz13-neon-desktop.png", 1920, 1080, "DREAM\nIN COLOR", (25,9,59), (231,58,194), (221,255,94), 4),
    ("gz13-poster-a4.png", 2480, 3508, "MAKE\nSOME\nNOISE", (23,7,58), (252,66,169), (220,255,92), 5),
]


def mix(a, b, t):
    return tuple(int(x*(1-t) + y*t) for x,y in zip(a,b))


def font(size, bold=True):
    return ImageFont.truetype(BOLD if bold else REGULAR, size)


def render(file, w, h, message, base, pink, lime, seed):
    canvas = Image.new("RGB", (w,h), base)
    draw = ImageDraw.Draw(canvas)
    # Vertical magenta/ink gradient with a broad diagonal color shift.
    for y in range(h):
        t = y / max(h-1, 1)
        shift = 0.08 + 0.19 * (0.5 + 0.5 * sin(t*2*pi + seed*0.6))
        color = mix(base, pink, shift*(1-t) + 0.045)
        draw.line((0, y, w, y), fill=color)
    # soft lights
    layer = Image.new("RGBA",(w,h),(0,0,0,0))
    ld = ImageDraw.Draw(layer)
    for i in range(7):
        cx = int(w*(0.08 + (i*0.23+seed*0.11)%0.9))
        cy = int(h*(0.06 + (i*0.19+seed*0.07)%0.9))
        r = int(min(w,h)*(0.22+((i+seed)%3)*0.08))
        glow = pink if i%2==0 else lime
        ld.ellipse((cx-r,cy-r,cx+r,cy+r),fill=(*glow,32 if i%2==0 else 25))
    layer = layer.filter(ImageFilter.GaussianBlur(max(34,int(min(w,h)*.055))))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")
    d = ImageDraw.Draw(canvas)
    margin=int(w*.07)
    # Original orbital grid and kinetic neon curves.
    for i in range(9):
        r = int(min(w,h)*(.12+i*.055))
        cx = int(w*(0.66 if seed%2 else 0.72))
        cy = int(h*(0.50 if seed%2 else 0.53))
        col = mix(pink,lime,i/9)
        d.arc((cx-r,cy-r,cx+r,cy+r),start=30+i*17,end=230+i*11,
              fill=col,width=max(3,int(w*.0038)))
    for i in range(70):
        # stable starfield
        x = int(w*((i*0.6180339+seed*.187)%1))
        y = int(h*((i*0.4142135+seed*.163)%1))
        radius = max(1,int(w*.0025)*(1 if i%3 else 2))
        d.ellipse((x-radius,y-radius,x+radius,y+radius),
                  fill=mix(lime,(255,255,255),0.28) if i%2 else mix(pink,(255,255,255),.25))
    # graphic panel, rounded but not a simulated photograph
    top = int(h*.18)
    bottom = int(h*.84)
    d.rounded_rectangle((margin,top,w-margin,bottom),
                        radius=int(min(w,h)*.045),
                        fill=mix(base,(39,12,67),.45),
                        outline=pink,width=max(5,int(w*.006)))
    d.line((margin+35,top+35,w-margin-35,top+35),
           fill=lime,width=max(3,int(w*.004)))
    # Bold original inside-panel artwork, not a plain text-only wallpaper:
    # rings, orbit dots and an eight-point sparkle occupy the spare space.
    # For landscape art keep the central orbit away from the headline.
    icx, icy = (int(w*.83), int(h*.59)) if w>h else (int(w*.67), int(h*.62))
    radius = int(min(w,h)*(.18 if w<h else .11))
    for k in range(3):
        rr = radius + k*int(min(w,h)*.035)
        d.arc((icx-rr,icy-rr,icx+rr,icy+rr),
              start=20+seed*13+k*29,end=310+seed*7+k*12,
              fill=mix(pink,lime,(k+.4)/3.5),width=max(4,int(w*.006)))
    star=[]
    for k in range(16):
        angle=pi*2*k/16-pi/2
        rad=radius*.60 if k%2==0 else radius*.19
        star.append((int(icx+cos(angle)*rad),int(icy+sin(angle)*rad)))
    d.polygon(star,fill=lime)
    d.ellipse((icx-int(radius*.11),icy-int(radius*.11),
               icx+int(radius*.11),icy+int(radius*.11)),fill=base)
    for k in range(10):
        angle=pi*2*(k+.13*seed)/10
        rr=radius*1.35
        px=int(icx+cos(angle)*rr)
        py=int(icy+sin(angle)*rr)
        dot=max(4,int(min(w,h)*.007))
        d.ellipse((px-dot,py-dot,px+dot,py+dot),fill=pink if k%2 else lime)
    d.text((margin+40,top+int(h*.045)), "GENZONE / COLLEZIONE POP",
           font=font(int(w*.024),True),fill=lime)
    lines=message.split("\n")
    max_length=max(len(x) for x in lines)
    initial=int(w*(0.105 if max_length<=8 else 0.074))
    f=font(initial,True)
    while max(d.textbbox((0,0),line,font=f)[2] for line in lines)>w-margin*2-90:
        initial-=3
        f=font(initial,True)
    line_h=int(initial*1.15)
    y0=int(h*.47)-len(lines)*line_h//2
    for idx,line in enumerate(lines):
        x=margin+int(w*.09)
        y=y0+idx*line_h
        stroke=max(3,int(w*.003))
        d.text((x+int(w*.008),y+int(w*.011)),line,font=f,fill=pink,
               stroke_width=stroke,stroke_fill=pink)
        d.text((x,y),line,font=f,fill=(255,255,255),
               stroke_width=2,stroke_fill=base)
    d.text((margin+40,int(h*.78)), "✦  ORIGINAL GENZONE ART  ✦",
           font=font(int(w*.024),True),fill=lime)
    # High contrast bottom signature independent of article photos.
    brand_y=int(h*(.86 if w>h else .895))
    brand_size=int(min(w*.07,h*.08))
    d.text((margin,brand_y), "GEN - ZONE",font=font(brand_size,True),fill=(255,255,255))
    footer_y=brand_y+brand_size+int(h*.012)
    d.text((margin,footer_y), "VIVI LA TUA VIBE  •  2026",
           font=font(int(min(w*.022,h*.027)),False),fill=lime)
    kwargs={"optimize":True}
    if file == "gz13-poster-a4.png":
        kwargs["dpi"]=(300,300)
    canvas.save(OUT/file,format="PNG",**kwargs)
    return OUT/file


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for args in FILES:
        path=render(*args)
        print(path.name,path.stat().st_size)
        if path.stat().st_size < 30000:
            raise RuntimeError("Suspiciously small or incomplete wallpaper: "+path.name)
    if len(list(OUT.glob("gz13-*.png"))) != len(FILES):
        raise RuntimeError("Unexpected output file count")

if __name__ == "__main__":
    main()
