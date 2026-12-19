"""Crop immagini GenZone: copertina 16:9, interne 4:3, soggetto/volto parte alta.
Regola publisher: mai caricare verticali grezze (ratio<1) come cover/interna articolo;
crop prima dell'upload, focal_y 0.22-0.35 per ritratti."""
from PIL import Image

def crop_ratio(im, ratio, focal_y=0.28):
    w,h=im.size
    if w/h>ratio:
        nw=int(h*ratio); x=(w-nw)//2; box=(x,0,x+nw,h)
    else:
        nh=int(w/ratio); y=int(h*focal_y-nh/2); y=max(0,min(h-nh,y)); box=(0,y,w,y+nh)
    return im.crop(box)

def cover(im): return crop_ratio(im,16/9,0.28)
def inside(im): return crop_ratio(im,4/3,0.28)
