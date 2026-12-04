from PIL import Image,ImageDraw
from pathlib import Path
import sys
repo=Path(sys.argv[1]);res=Path(sys.argv[2])
brand=repo/"wordpress/themes/popzine/assets/brand"
draw=res/"drawable";draw.mkdir(parents=True,exist_ok=True)
mark=Image.open(brand/"gz-mark.png").convert("RGBA")
word=Image.open(brand/"gen-zone-wordmark.png").convert("RGBA")
mark.thumbnail((450,450));mark.save(draw/"gz_mark.png")
word.thumbnail((1000,300));word.save(draw/"gz_wordmark.png")
# Adaptive icon safe-zone: preserve original GZ, bright neon rim and dark violet.
fg=Image.new("RGBA",(432,432))
m=mark.copy();m.thumbnail((258,258))
fg.alpha_composite(m,((432-m.width)//2,(432-m.height)//2))
fg.save(draw/"icon_foreground.png")
for density,size in (("mdpi",48),("hdpi",72),("xhdpi",96),("xxhdpi",144),("xxxhdpi",192)):
    out=res/("mipmap-"+density);out.mkdir(parents=True,exist_ok=True)
    icon=Image.new("RGBA",(432,432),(0,0,0,0));d=ImageDraw.Draw(icon)
    d.rounded_rectangle((8,8,424,424),radius=88,fill="#1c0c36",outline="#dfff35",width=9)
    m=mark.copy();m.thumbnail((346,346))
    icon.alpha_composite(m,((432-m.width)//2,(432-m.height)//2))
    icon.resize((size,size),Image.Resampling.LANCZOS).save(out/"ic_launcher.png")
