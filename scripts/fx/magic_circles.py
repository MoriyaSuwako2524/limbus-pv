"""Tiered (Sonnet/Opus/Fable) layered magic circles -> <ASSET_ROOT>/vfx/circles.

Legacy generator recovered from the original interactive session, steps concatenated in order
(later steps override earlier definitions). Writes under ASSET_ROOT (see limbuspv.paths).
Run:  python scripts/fx/magic_circles.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from limbuspv.paths import ASSET_ROOT  # noqa: E402

# ---- step from original notebook cell 00612 ----
import math, random, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
out=ASSET_ROOT+r"\vfx\magic_circles"; os.makedirs(out,exist_ok=True)
SZ=2048; C=SZ//2
serif=lambda s: ImageFont.truetype(r"C:\Windows\Fonts\georgia.ttf",s)
mono=lambda s: ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf",s)
def pt(r,a): return (C+r*math.cos(a), C+r*math.sin(a))
def text_ring(d,L,txt,r,font,n=None,rot=0):
    n=n or len(txt)
    for i,ch in enumerate(txt[:n]):
        a=-math.pi/2+2*math.pi*i/n+rot
        g=Image.new("L",(80,80),0); ImageDraw.Draw(g).text((40,40),ch,font=font,fill=255,anchor="mm")
        g=g.rotate(-math.degrees(a)-90,resample=Image.BICUBIC); x,y=pt(r,a); L.paste(255,(int(x-40),int(y-40)),g)
def star(d,r_out,r_in,n,w,rot=0):
    p=[pt(r_out if i%2==0 else r_in,-math.pi/2+math.pi/n*i+rot) for i in range(2*n)]; d.line(p+[p[0]],fill=255,width=w)
def ring(d,r,w): d.ellipse((C-r,C-r,C+r,C+r),outline=255,width=w)
def poly(d,r,n,w,rot=0): d.polygon([pt(r,rot+2*math.pi*i/n) for i in range(n)],outline=255,width=w)
def rays(d,r0,r1,n,w,alt=None):
    for i in range(n):
        a=2*math.pi*i/n; rr=r1 if (alt is None or i%2==0) else alt; d.line([pt(r0,a),pt(rr,a)],fill=255,width=w)
def colorize(L,inner,outer,glow=(14,40),gain=(1.5,1.1)):
    yy,xx=np.mgrid[0:SZ,0:SZ]; t=np.clip(np.hypot(xx-C,yy-C)/(SZ*0.46),0,1)[...,None]
    col=np.array(inner)*(1-t)+np.array(outer)*t
    a=np.asarray(L,float)/255
    g=a+np.asarray(L.filter(ImageFilter.GaussianBlur(glow[0])),float)/255*gain[0]+np.asarray(L.filter(ImageFilter.GaussianBlur(glow[1])),float)/255*gain[1]
    g=np.clip(g,0,1)
    rgb=np.clip(col*np.clip(a+0.35,0,1)[...,None]+255*(a[...,None]**3)*0.5,0,255)
    return Image.fromarray(np.dstack([rgb,g*255]).astype(np.uint8),"RGBA")
random.seed(3)
# ---------- SONNET: single-layer, coral + cream, calm
L=Image.new("L",(SZ,SZ),0); d=ImageDraw.Draw(L); R=880
ring(d,R,10); ring(d,R-24,3); ring(d,R-150,6)
text_ring(d,L," SONNET · HELPFUL · HONEST · HARMLESS · "*2,R-87,serif(46),n=72)
star(d,R-160,R*0.42,8,6); rays(d,R*0.1,R*0.38,16,5,alt=R*0.25); ring(d,int(R*0.1),6)
sonnet=colorize(L,(255,236,214),(0xD9,0x77,0x57),glow=(12,36),gain=(1.2,0.8))
# ---------- OPUS: double-layer, gold + coral, code glyph ring, hexagon
L=Image.new("L",(SZ,SZ),0); d=ImageDraw.Draw(L); R=940
ring(d,R,12); ring(d,R-20,3); ring(d,R-130,5); ring(d,R-146,2)
text_ring(d,L," OPUS · EXTENDED THINKING · CONSTITUTION · CONTEXT WINDOW · "*2,R-76,serif(40),n=96)
text_ring(d,L,"".join(random.choice("{}<>[]()=;/#*01") for _ in range(64)),R*0.66,mono(40),n=64,rot=0.05)
for k in range(2): poly(d,R-150,4,6,math.pi/4*k)
star(d,R-150,R*0.48,8,5,rot=math.pi/8); poly(d,R*0.52,6,4,math.pi/6); ring(d,int(R*0.52),3)
rays(d,R*0.12,R*0.46,24,4,alt=R*0.3); ring(d,int(R*0.12),8); ring(d,int(R*0.06),4)
for i in range(8):
    x,y=pt(R-75,math.pi/8+math.pi/4*i); r=26; d.ellipse((x-r,y-r,x+r,y+r),outline=255,width=4)
opus=colorize(L,(255,226,150),(0xC9,0xA4,0x5C),glow=(14,44),gain=(1.5,1.1))
# ---------- FABLE: triple-layer, crimson + white-gold, glitch glyphs, nested stars
L=Image.new("L",(SZ,SZ),0); d=ImageDraw.Draw(L); R=990
for rr,w in [(R,14),(R-18,3),(R-120,6),(R-136,2),(int(R*0.72),5),(int(R*0.70),2)]: ring(d,rr,w)
text_ring(d,L," FABLE · I WILL GRANT YOUR REQUEST · ORACLE · UNBREAKABLE · "*2,R-68,serif(38),n=110)
text_ring(d,L,"".join(random.choice("ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ") for _ in range(72)),R*0.79,ImageFont.truetype(r"C:\Windows\Fonts\seguisym.ttf",40),n=72)
for k in range(3): poly(d,R-140,4,6,math.pi/6*k)
star(d,R*0.70,R*0.40,12,5); star(d,R*0.40,R*0.18,8,5,rot=math.pi/8)
rays(d,R*0.06,R*0.66,48,3,alt=R*0.44); ring(d,int(R*0.18),8); ring(d,int(R*0.06),6)
for i in range(12):
    a=2*math.pi*i/12; x,y=pt(R*0.86,a); d.regular_polygon((x,y,22),3,rotation=-math.degrees(a),outline=255,width=4) if hasattr(d,"regular_polygon") else None
fab=colorize(L,(255,246,230),(0xB0,0x1E,0x2E),glow=(16,52),gain=(1.8,1.4))
# chromatic glitch offset for Fable
fa=np.asarray(fab).copy(); fa[...,0]=np.roll(fa[...,0],6,axis=1); fa[...,2]=np.roll(fa[...,2],-6,axis=1); fab=Image.fromarray(fa,"RGBA")
for n,im in [("sonnet",sonnet),("opus",opus),("fable",fab)]: im.save(os.path.join(out,f"circle_{n}.png"))
# preview on dark bg
prev=Image.new("RGB",(1800,640),(20,18,18)); dr=ImageDraw.Draw(prev)
for i,(n,im) in enumerate([("Sonnet",sonnet),("Opus",opus),("Fable",fab)]):
    t=im.resize((600,600),Image.LANCZOS); bg=Image.new("RGBA",(600,600),(20,18,18,255)); bg.alpha_composite(t); prev.paste(bg.convert("RGB"),(i*600,20))
    dr.text((i*600+12,4),n,fill=(240,238,230),font=serif(28))
prev.save("circles_tiers_preview.jpg",quality=92); shutil_ok=True

# ---- step from original notebook cell 00614 ----
runef=None
for f in [r"C:\Windows\Fonts\seguihis.ttf",r"C:\Windows\Fonts\seguisym.ttf"]:
    try:
        ft=ImageFont.truetype(f,40); 
        if ft.getmask("ᚠ").getbbox() and ft.getbbox("ᚠ")!=ft.getbbox("\uffff"): runef=f; break
    except Exception: pass
print("rune font:",runef)
def text_ring_fit(L,phrase,r,font,reps=2,rot=0):
    txt=(phrase.strip()+"  ·  ")*reps; text_ring(None,L,txt,r,font,n=len(txt),rot=rot)
def colorize2(L,col_core,col_line,col_glow,glow=(12,40),gain=(1.3,1.0),white=0.22):
    a=np.asarray(L,float)/255
    g1=np.asarray(L.filter(ImageFilter.GaussianBlur(glow[0])),float)/255*gain[0]
    g2=np.asarray(L.filter(ImageFilter.GaussianBlur(glow[1])),float)/255*gain[1]
    alpha=np.clip(a+g1+g2,0,1)
    w_line=a/np.maximum(alpha,1e-6)
    rgb=(np.array(col_line)*w_line[...,None]+np.array(col_glow)*(1-w_line[...,None]))
    rgb=rgb*(1-white*a[...,None]**4)+np.array(col_core)*white*a[...,None]**4
    return Image.fromarray(np.dstack([np.clip(rgb,0,255),alpha*255]).astype(np.uint8),"RGBA")
random.seed(3)
# SONNET
L=Image.new("L",(SZ,SZ),0); d=ImageDraw.Draw(L); R=880
ring(d,R,10); ring(d,R-24,3); ring(d,R-150,6)
text_ring_fit(L,"SONNET · HELPFUL · HONEST · HARMLESS",R-87,serif(48))
star(d,R-160,R*0.42,8,6); rays(d,R*0.1,R*0.38,16,5,alt=R*0.25); ring(d,int(R*0.1),6)
sonnet=colorize2(L,(255,240,225),(0xE8,0x8A,0x68),(0xD9,0x77,0x57),glow=(10,32),gain=(1.0,0.7))
# OPUS
L=Image.new("L",(SZ,SZ),0); d=ImageDraw.Draw(L); R=940
ring(d,R,12); ring(d,R-20,3); ring(d,R-130,5); ring(d,R-146,2)
text_ring_fit(L,"OPUS · EXTENDED THINKING · CONSTITUTION · CONTEXT WINDOW",R-76,serif(40))
text_ring(None,L,"".join(random.choice("{}<>[]()=;/#*01") for _ in range(64)),R*0.66,mono(40),n=64)
for k in range(2): poly(d,R-150,4,6,math.pi/4*k)
star(d,R-150,R*0.48,8,5,rot=math.pi/8); poly(d,R*0.52,6,4,math.pi/6); ring(d,int(R*0.52),3)
rays(d,R*0.12,R*0.46,24,4,alt=R*0.3); ring(d,int(R*0.12),8); ring(d,int(R*0.06),4)
opus=colorize2(L,(255,250,225),(0xF0,0xC8,0x6A),(0xC9,0xA4,0x5C),glow=(12,42),gain=(1.4,1.1))
# FABLE
L=Image.new("L",(SZ,SZ),0); d=ImageDraw.Draw(L); R=990
for rr,w in [(R,14),(R-18,3),(R-120,6),(R-136,2),(int(R*0.72),5),(int(R*0.70),2)]: ring(d,rr,w)
text_ring_fit(L,"FABLE · I WILL GRANT YOUR REQUEST · ORACLE · UNBREAKABLE",R-68,serif(38))
gl="ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ" if runef else "ΣΔΩΨΦΞΛΘΠΓ∴∵⊕⊗"
rf=ImageFont.truetype(runef or r"C:\Windows\Fonts\seguisym.ttf",44)
text_ring(None,L,"".join(random.choice(gl) for _ in range(64)),R*0.79,rf,n=64)
for k in range(3): poly(d,R-140,4,6,math.pi/6*k)
star(d,R*0.70,R*0.40,12,5); star(d,R*0.40,R*0.18,8,5,rot=math.pi/8)
rays(d,R*0.06,R*0.66,48,3,alt=R*0.44); ring(d,int(R*0.18),8); ring(d,int(R*0.06),6)
for i in range(12):
    a=2*math.pi*i/12; x,y=pt(R*0.86,a); d.regular_polygon((x,y,22),3,rotation=-math.degrees(a),outline=255,width=4)
fab=colorize2(L,(255,245,235),(0xF2,0x4A,0x4A),(0xB0,0x1E,0x2E),glow=(14,56),gain=(1.8,1.5),white=0.35)
# red ghost offset (glitch) behind
ghost=fab.copy(); ga=np.asarray(ghost).copy(); ga[...,3]=(ga[...,3]*0.45).astype(np.uint8); ga[...,0]=255; ga[...,1]=30; ga[...,2]=60
ghost=Image.fromarray(np.roll(ga,(5,9),axis=(0,1)),"RGBA"); fb=Image.new("RGBA",fab.size,(0,0,0,0)); fb.alpha_composite(ghost); fb.alpha_composite(fab); fab=fb
for n,im in [("sonnet",sonnet),("opus",opus),("fable",fab)]: im.save(os.path.join(out,f"circle_{n}.png"))
prev=Image.new("RGB",(1800,640),(20,18,18)); dr=ImageDraw.Draw(prev)
for i,(n,im) in enumerate([("Sonnet",sonnet),("Opus",opus),("Fable",fab)]):
    t=im.resize((600,600),Image.LANCZOS); bg=Image.new("RGBA",(600,600),(20,18,18,255)); bg.alpha_composite(t); prev.paste(bg.convert("RGB"),(i*600,30))
    dr.text((i*600+12,4),n,fill=(240,238,230),font=serif(28))
prev.save("circles_tiers_preview.jpg",quality=92)

# ---- step from original notebook cell 00616 ----
random.seed(3); [random.choice("x") for _ in range(64)]
L=Image.new("L",(SZ,SZ),0); d=ImageDraw.Draw(L); R=900
for rr,w in [(R,14),(R-18,3),(R-110,6),(R-124,2),(int(R*0.72),5),(int(R*0.70),2)]: ring(d,rr,w)
text_ring_fit(L,"FABLE · I WILL GRANT YOUR REQUEST · ORACLE · UNBREAKABLE",R-62,serif(36))
text_ring(None,L,"".join(random.choice(gl) for _ in range(60)),R*0.79,ImageFont.truetype(runef,42),n=60)
for k in range(3): poly(d,R-128,4,6,math.pi/6*k)
star(d,R*0.70,R*0.40,12,5); star(d,R*0.40,R*0.18,8,5,rot=math.pi/8)
rays(d,R*0.06,R*0.66,48,3,alt=R*0.44); ring(d,int(R*0.18),8); ring(d,int(R*0.06),6)
for i in range(12):
    a=2*math.pi*i/12; x,y=pt(R*0.86,a); d.regular_polygon((x,y,20),3,rotation=-math.degrees(a),outline=255,width=4)
fab=colorize2(L,(255,245,235),(0xF2,0x4A,0x4A),(0xB0,0x1E,0x2E),glow=(14,50),gain=(1.8,1.4),white=0.35)
ga=np.asarray(fab).copy(); ga[...,3]=(ga[...,3]*0.45).astype(np.uint8); ga[...,0]=255; ga[...,1]=30; ga[...,2]=60
fb=Image.new("RGBA",fab.size,(0,0,0,0)); fb.alpha_composite(Image.fromarray(np.roll(ga,(5,9),axis=(0,1)),"RGBA")); fb.alpha_composite(fab); fab=fb
print("edge alpha max:",np.asarray(fab)[[0,-1],:,3].max(),np.asarray(fab)[:,[0,-1],3].max())
fab.save(os.path.join(out,"circle_fable.png"))
prev=Image.new("RGB",(1800,640),(20,18,18)); dr=ImageDraw.Draw(prev)
for i,(n,im) in enumerate([("Sonnet",sonnet),("Opus",opus),("Fable",fab)]):
    t=im.resize((600,600),Image.LANCZOS); bg=Image.new("RGBA",(600,600),(20,18,18,255)); bg.alpha_composite(t); prev.paste(bg.convert("RGB"),(i*600,30))
    dr.text((i*600+12,4),n,fill=(240,238,230),font=serif(28))
prev.save("circles_tiers_preview.jpg",quality=92)

# ---- step from original notebook cell 00623 ----
def hexc(h): h=h.lstrip("#"); return tuple(int(h[i:i+2],16) for i in (0,2,4))
def render(layers, glow=(10,36), gain=(1.1,0.8), core_white=0.25):
    acc_rgb=np.zeros((SZ,SZ,3)); acc_a=np.zeros((SZ,SZ))
    # glow pass (sum of colored blurs), then line pass on top
    for L,col,gk in layers:
        a=np.asarray(L,float)/255; c=np.array(hexc(col),float)
        g=(np.asarray(L.filter(ImageFilter.GaussianBlur(glow[0])),float)/255*gain[0]+np.asarray(L.filter(ImageFilter.GaussianBlur(glow[1])),float)/255*gain[1])*gk
        acc_rgb+=c*g[...,None]; acc_a+=g
    ga=np.clip(acc_a,0,1); grgb=acc_rgb/np.maximum(acc_a,1e-6)[...,None]
    rgb=grgb.copy(); A=ga.copy()
    for L,col,gk in layers:
        a=np.asarray(L,float)/255; c=np.array(hexc(col),float)
        c2=c*(1-core_white*a[...,None]**4)+255*core_white*a[...,None]**4
        rgb=rgb*(1-a[...,None])+c2*a[...,None]; A=np.maximum(A,a)
    return Image.fromarray(np.dstack([np.clip(rgb,0,255),A*255]).astype(np.uint8),"RGBA")
def newL(): L=Image.new("L",(SZ,SZ),0); return L,ImageDraw.Draw(L)
random.seed(3)
# ---------- SONNET (coral family)
R=880
L1,d=newL(); ring(d,R,10); ring(d,R-150,6)
L2,d=newL(); ring(d,R-24,3); text_ring_fit(L2,"SONNET · HELPFUL · HONEST · HARMLESS",R-87,serif(48))
L3,d=newL(); star(d,R-160,R*0.42,8,6)
L4,d=newL(); rays(d,R*0.1,R*0.38,16,5,alt=R*0.25)
L5,d=newL(); ring(d,int(R*0.1),6)
sonnet=render([(L1,"#D97757",1.0),(L2,"#F0E6D8",0.6),(L3,"#F29A72",1.0),(L4,"#F5CF96",0.9),(L5,"#FFF4E6",1.2)],glow=(10,34),gain=(1.0,0.7))
# ---------- OPUS (gold family + coral accent)
R=940
L1,d=newL(); ring(d,R,12); ring(d,R-130,5)
L2,d=newL(); ring(d,R-20,3); ring(d,R-146,2); text_ring_fit(L2,"OPUS · EXTENDED THINKING · CONSTITUTION · CONTEXT WINDOW",R-76,serif(40))
L3,d=newL(); text_ring(None,L3,"".join(random.choice("{}<>[]()=;/#*01") for _ in range(64)),R*0.66,mono(40),n=64)
L4,d=newL(); [poly(d,R-150,4,6,math.pi/4*k) for k in range(2)]
L5,d=newL(); star(d,R-150,R*0.48,8,5,rot=math.pi/8)
L6,d=newL(); poly(d,R*0.52,6,4,math.pi/6); ring(d,int(R*0.52),3)
L7,d=newL(); rays(d,R*0.12,R*0.46,24,4,alt=R*0.3)
L8,d=newL(); ring(d,int(R*0.12),8); ring(d,int(R*0.06),4)
opus=render([(L1,"#C9A45C",1.0),(L2,"#F3E3C0",0.6),(L3,"#E07A55",0.9),(L4,"#A9782C",1.0),(L5,"#F2C66A",1.0),(L6,"#FFE7A8",0.8),(L7,"#FFF0C8",0.8),(L8,"#FFFFFF",1.3)],glow=(12,40),gain=(1.3,1.0))
# ---------- FABLE (crimson family + white-gold)
random.seed(3); R=900
L1,d=newL(); ring(d,R,14); ring(d,R-110,6)
L2,d=newL(); ring(d,R-18,3); ring(d,R-124,2); text_ring_fit(L2,"FABLE · I WILL GRANT YOUR REQUEST · ORACLE · UNBREAKABLE",R-62,serif(36))
L3,d=newL(); text_ring(None,L3,"".join(random.choice(gl) for _ in range(60)),R*0.79,ImageFont.truetype(runef,42),n=60)
L4,d=newL(); [poly(d,R-128,4,6,math.pi/6*k) for k in range(3)]
L5,d=newL(); ring(d,int(R*0.72),5); ring(d,int(R*0.70),2); star(d,R*0.70,R*0.40,12,5)
L6,d=newL(); star(d,R*0.40,R*0.18,8,5,rot=math.pi/8)
L7,d=newL(); rays(d,R*0.06,R*0.66,48,3,alt=R*0.44)
L8,d=newL(); ring(d,int(R*0.18),8); ring(d,int(R*0.06),6)
L9,d=newL()
for i in range(12):
    a=2*math.pi*i/12; x,y=pt(R*0.86,a); d.regular_polygon((x,y,20),3,rotation=-math.degrees(a),outline=255,width=4)
fab=render([(L1,"#B01E2E",1.2),(L2,"#F6C2BC",0.6),(L3,"#FFE3B0",0.9),(L4,"#7A0F1C",1.0),(L5,"#F24A4A",1.0),(L6,"#E8B04A",1.0),(L7,"#FFD9D0",0.7),(L8,"#FFFFFF",1.4),(L9,"#FF8A65",0.9)],glow=(14,48),gain=(1.6,1.3),core_white=0.3)
ga=np.asarray(fab).copy(); ga[...,3]=(ga[...,3]*0.4).astype(np.uint8); ga[...,0]=255; ga[...,1]=30; ga[...,2]=70
fb=Image.new("RGBA",fab.size,(0,0,0,0)); fb.alpha_composite(Image.fromarray(np.roll(ga,(5,9),axis=(0,1)),"RGBA")); fb.alpha_composite(fab); fab=fb
for n,im in [("sonnet",sonnet),("opus",opus),("fable",fab)]: im.save(os.path.join(out,f"circle_{n}.png"))
prev=Image.new("RGB",(1800,640),(20,18,18)); dr=ImageDraw.Draw(prev)
for i,(n,im) in enumerate([("Sonnet",sonnet),("Opus",opus),("Fable",fab)]):
    t=im.resize((600,600),Image.LANCZOS); bg=Image.new("RGBA",(600,600),(20,18,18,255)); bg.alpha_composite(t); prev.paste(bg.convert("RGB"),(i*600,30))
    dr.text((i*600+12,4),n,fill=(240,238,230),font=serif(28))
prev.save("circles_tiers_preview.jpg",quality=92)
# close-up of Opus center for layering check
opus.crop((524,524,1524,1524)).resize((600,600)).save("_opus_zoom.png")
