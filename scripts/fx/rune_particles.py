"""Rune particle sprite atlases (4x4) per tier.

Legacy generator recovered from the original interactive session, steps concatenated in order
(later steps override earlier definitions). Writes under ASSET_ROOT (see limbuspv.paths).
Run:  python scripts/fx/rune_particles.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from limbuspv.paths import ASSET_ROOT  # noqa: E402

# ---- step from original notebook cell 00794 ----
import os, numpy as np, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
F=r"C:\Windows\Fonts"; S=512
def hx(h): h=h.lstrip("#"); return tuple(int(h[i:i+2],16) for i in (0,2,4))
def glyph_mask(txt, font, size, fit=300):
    ft=ImageFont.truetype(os.path.join(F,font),size)
    im=Image.new("L",(S*2,S*2),0); d=ImageDraw.Draw(im); d.text((S,S),txt,font=ft,fill=255,anchor="mm")
    bb=im.getbbox(); g=im.crop(bb); w,h=g.size; sc=min(fit/w,fit/h,1.6)
    g=g.resize((max(1,int(w*sc)),max(1,int(h*sc))),Image.LANCZOS)
    m=Image.new("L",(S,S),0); m.paste(g,((S-g.size[0])//2,(S-g.size[1])//2)); return m
def solid(col,a):  # color layer with alpha mask
    l=Image.new("RGBA",(S,S),col+(0,)); l.putalpha(a); return l
def scale_a(m,k): return m.point(lambda v:int(min(255,v*k)))
def render(m, glow, mid, core, ghost=None, ghost_off=(10,-4)):
    out=Image.new("RGBA",(S,S),(0,0,0,0)); clean=Image.new("RGBA",(S,S),(0,0,0,0))
    big=m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(30))
    med=m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(10))
    out=Image.alpha_composite(out,solid(glow,scale_a(big,1.6)))
    out=Image.alpha_composite(out,solid(mid,scale_a(med,1.3)))
    if ghost:
        gm=ImageChops.offset(m,*ghost_off); out=Image.alpha_composite(out,solid(ghost,scale_a(gm,0.55)))
        clean=Image.alpha_composite(clean,solid(ghost,scale_a(gm,0.55)))
    inner=m.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
    hot=m.filter(ImageFilter.MinFilter(11)).filter(ImageFilter.GaussianBlur(3))
    for L in (out,clean):
        pass
    layers=[solid(mid,m),solid(core,inner),solid((255,255,255),scale_a(hot,0.85))]
    for l in layers: out=Image.alpha_composite(out,l); clean=Image.alpha_composite(clean,l)
    return out, clean
def fragment(m, rng):
    # slice glyph along a random line and shift one side -> "fragment"
    a=np.array(m); yy,xx=np.mgrid[0:S,0:S]; ang=rng.uniform(-0.6,0.6)
    c=S/2+rng.uniform(-40,40); side=(yy-c)-np.tan(ang)*(xx-S/2)>0
    top=np.where(side,0,a); bot=np.where(side,a,0)
    dx,dy=rng.randint(14,30)*rng.choice([-1,1]),rng.randint(4,10)
    bot=np.roll(np.roll(bot,dx,1),dy,0); top=np.roll(top,-dx//3,1)
    # chip: erase small band near cut
    return Image.fromarray(np.maximum(top,bot).astype(np.uint8))
rng=random.Random(7)
tiers={
 "sonnet":dict(font="georgiaz.ttf",size=260,glyphs=["C","l","a","u","d","e","A","I","th","ing","er","on","the","tok","en","…"],
     glow=hx("#D97757"),mid=hx("#F29A72"),core=hx("#F5CF96"),alt=None,frag=True,ghost=None),
 "opus":dict(font="consolab.ttf",size=260,glyphs=["{","}","<",">","[","]","=",";","/>","=>","()","</>","&&","::","#","$"],
     glow=hx("#C9A45C"),mid=hx("#F2C66A"),core=hx("#FFE7A8"),alt=(hx("#E07A55"),hx("#F29A72"),hx("#FFE3C8")),frag=False,ghost=None),
 "fable":dict(font="seguihis.ttf",size=300,glyphs=[chr(c) for c in [0x16A0,0x16A2,0x16A6,0x16A8,0x16B1,0x16B2,0x16B7,0x16B9,0x16BA,0x16BE,0x16C1,0x16C7,0x16C9,0x16CF,0x16D2,0x16DF]],
     glow=hx("#B01E2E"),mid=hx("#F24A4A"),core=hx("#FFE3B0"),alt=(hx("#B01E2E"),hx("#E8B04A"),hx("#FFF0C8")),frag=False,ghost=hx("#F24A4A")),
}
base=ASSET_ROOT+r"\vfx\runes"
names={"sonnet":lambda i,g:f"sonnet_{i:02d}_{''.join(ch if ch.isalnum() else 'x' for ch in g)}",
       "opus":lambda i,g:f"opus_{i:02d}", "fable":lambda i,g:f"fable_{i:02d}_u{ord(g):04X}"}
res={}
for t,c in tiers.items():
    for sub in ("glow","clean"): os.makedirs(os.path.join(base,t,sub),exist_ok=True)
    ims=[]
    for i,g in enumerate(c["glyphs"]):
        m=glyph_mask(g,c["font"],c["size"],fit=300 if len(g)<3 else 380)
        if c["frag"] and i%2==1: m=fragment(m,rng)
        cols=(c["glow"],c["mid"],c["core"])
        if c["alt"] and i%4==3: cols=c["alt"]
        o,cl=render(m,*cols,ghost=c["ghost"])
        n=names[t](i,g); o.save(os.path.join(base,t,"glow",n+".png")); cl.save(os.path.join(base,t,"clean",n+".png")); ims.append(o)
    atlas=Image.new("RGBA",(S*4,S*4),(0,0,0,0))
    for i,o in enumerate(ims): atlas.paste(o,((i%4)*S,(i//4)*S))
    atlas.save(os.path.join(base,f"atlas_{t}_4x4.png")); atlas.save(f"atlas_{t}_4x4.png"); res[t]=ims
# preview: 3 rows x 16 on dark bg, thumbnails 160
T=160; prev=Image.new("RGB",(16*T+40,3*T+40+90),(22,20,20)); d=ImageDraw.Draw(prev)
lf=ImageFont.truetype(os.path.join(F,"georgiab.ttf"),26)
for r,t in enumerate(["sonnet","opus","fable"]):
    y=20+r*(T+30); d.text((20,y),t.capitalize(),font=lf,fill=(230,225,215))
    for i,o in enumerate(res[t]): prev.paste(o.resize((T,T),Image.LANCZOS),(20+i*T,y+30),o.resize((T,T),Image.LANCZOS))
prev.save("runes_preview.jpg",quality=92); prev.save(os.path.join(base,"runes_preview.jpg"),quality=92)
print("ok")
