import sys
from PIL import Image, ImageOps, ImageEnhance
NORD=["2e3440","3b4252","434c5e","4c566a","d8dee9","e5e9f0","eceff4","8fbcbb","88c0d0","81a1c1","5e81ac","bf616a","d08770","ebcb8b","a3be8c","b48ead",
      "252a33","353c4a","5a6478","6d7890","a7b1c4"]
def palimg():
    p=Image.new('P',(1,1)); flat=[]
    drop=sys.argv[7].split(',') if len(sys.argv)>7 else []
    cols=[h for h in NORD if h not in drop]
    for h in cols: flat+= [int(h[i:i+2],16) for i in (0,2,4)]
    flat+= flat[:3]*(256-len(cols)); p.putpalette(flat); return p
src,dst=sys.argv[1],sys.argv[2]
scale=int(sys.argv[3]) if len(sys.argv)>3 else 2
dither=Image.Dither.FLOYDSTEINBERG if len(sys.argv)>4 and sys.argv[4]=='d' else Image.Dither.NONE
im=Image.open(src).convert('RGB')
im=ImageOps.fit(im,(2560,1440),Image.LANCZOS)
sat=float(sys.argv[5]) if len(sys.argv)>5 else 0.85
bri=float(sys.argv[6]) if len(sys.argv)>6 else 1.0
im=ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(sat)).enhance(bri)
from PIL import ImageFilter
small=im.resize((2560//scale,1440//scale),Image.LANCZOS).filter(ImageFilter.MedianFilter(3))
q=small.quantize(palette=palimg(),dither=dither).convert('RGB')
q.resize((2560,1440),Image.NEAREST).save(dst,quality=93)
