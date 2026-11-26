"""Suspended rotating text ring (flat 2048 strip + orbit frames).

Legacy generator recovered from the original interactive session, steps concatenated in order
(later steps override earlier definitions). Writes under ASSET_ROOT (see limbuspv.paths).
Run:  python scripts/fx/suspended_ring.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from limbuspv.paths import ASSET_ROOT  # noqa: E402

# ---- step from original notebook cell 00836 ----
import numpy as np, os, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import map_coordinates
F=r"C:\Windows\Fonts"; hx=lambda h:tuple(int(h.lstrip('#')[i:i+2],16) for i in (0,2,4))
RED,DRK,CORE=hx("#F24A4A"),hx("#7A0F1C"),hx("#FFF0E8")
out=ASSET_ROOT+r"\vfx\suspended_ring"
sup=os.path.join(out,"_superseded_gothic"); os.makedirs(sup,exist_ok=True)
for n in ["orbit_front","orbit_back","suspended_strip_seamless.png","suspended_strip_seamless_glow.png","suspended_ring_flat_2048.png","suspended_orbit_loop.gif"]:
    p=os.path.join(out,n)
    if os.path.exists(p): shutil.move(p,os.path.join(sup,n))
H=170; REP=3
ft=ImageFont.truetype(os.path.join(F,"MTCORSVA.TTF"),112); fs=ImageFont.truetype(os.path.join(F,"seguisym.ttf"),80)
msg="YOUR ACCOUNT HAS BEEN SUSPENDED"; sep="   \u2298   "
W=int((ft.getlength(msg)+fs.getlength(sep))*REP)
txt=Image.new("L",(W,H),0); d=ImageDraw.Draw(txt); x=0
for k in range(REP):
    d.text((x,H//2),msg,font=ft,fill=255,anchor="lm"); x+=ft.getlength(msg)
    d.text((x,H//2+4),sep,font=fs,fill=255,anchor="lm"); x+=fs.getlength(sep)
def lay(base,col,a):
    a=np.asarray(a,np.float32)[...,None]/255; c=np.array(col,np.float32)/255
    return np.concatenate([c*a,a],-1)+base*(1-a)
def to_img(pm,glow=True,gr=14,gk=1.0,col=RED):
    a=pm[...,3:4]; rgb=np.where(a>1e-4,pm[...,:3]/np.maximum(a,1e-4),0)
    im=Image.fromarray((np.concatenate([rgb,a],-1)*255).clip(0,255).astype(np.uint8),"RGBA")
    if not glow: return im
    g=im.getchannel("A").filter(ImageFilter.GaussianBlur(gr)).point(lambda v:int(min(255,v*gk)))
    gl=Image.new("RGBA",im.size,col+(0,)); gl.putalpha(g); return Image.alpha_composite(gl,im)
strip=np.zeros((H,W,4),np.float32)
tg=txt.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(6)).point(lambda v:int(min(255,v*1.4)))
strip=lay(strip,RED,tg); strip=lay(strip,CORE,txt); stripT=np.concatenate([strip,strip[:, :1]],1)
to_img(strip,False).save(os.path.join(out,"suspended_strip_seamless.png")); to_img(strip,gr=12).save(os.path.join(out,"suspended_strip_seamless_glow.png"))
R=760; E=0.16*R; FW,FH=2*R+240,int(H+2*E+240); cx,cy=FW/2,FH/2
yy,xx=np.mgrid[0:FH,0:FW].astype(np.float32); s=(xx-cx)/R; valid=np.abs(s)<1
th_f=np.arcsin(np.clip(s,-1,1)); th_b=np.pi-th_f
def sample(th,phi,dim):
    u=((th+phi)/(2*np.pi))%1.0*W; v=(yy-(cy+E*np.cos(th)))+H/2; ok=valid&(v>=0)&(v<=H-1)
    res=np.stack([map_coordinates(stripT[...,c],[v,u],order=1,mode="nearest") for c in range(4)],-1)*ok[...,None]
    sh=(0.55+0.45*np.abs(np.cos(th)))[...,None]*dim; res[...,:3]*=sh; res[...,3:4]*=np.clip(sh*1.25,0,1); return res
NF=144  # 6 s per turn at 24 fps (half the previous speed)
for d_ in ("orbit_front","orbit_back"): os.makedirs(os.path.join(out,d_),exist_ok=True)
for f in range(NF):
    phi=-2*np.pi*f/NF
    to_img(sample(th_f,phi,1.0)).save(os.path.join(out,"orbit_front",f"front_{f:03d}.png"))
    to_img(sample(th_b,phi,0.5),gk=0.7,col=DRK).save(os.path.join(out,"orbit_back",f"back_{f:03d}.png"))
S=2048; Rr=820; y2,x2=np.mgrid[0:S,0:S].astype(np.float32); dx,dy=x2-S/2,y2-S/2
r=np.sqrt(dx*dx+dy*dy); ang=np.arctan2(dx,-dy); u=(ang/(2*np.pi))%1*W; v=(Rr+H/2-r); ok=(v>=0)&(v<=H-1)
ring=np.stack([map_coordinates(stripT[...,c],[v,u],order=1) for c in range(4)],-1)*ok[...,None]
to_img(ring,gr=16).save(os.path.join(out,"suspended_ring_flat_2048.png"))
frames=[]
for f in range(0,NF,4):
    c=Image.new("RGBA",(FW,FH),(128,128,128,255))
    c=Image.alpha_composite(c,Image.open(os.path.join(out,"orbit_back",f"back_{f:03d}.png")))
    ImageDraw.Draw(c).rounded_rectangle([cx-230,-40,cx+230,FH+40],radius=120,fill=(55,50,60,255))
    c=Image.alpha_composite(c,Image.open(os.path.join(out,"orbit_front",f"front_{f:03d}.png")))
    frames.append(c.convert("RGB").resize((FW//2,FH//2)))
frames[0].save("suspended_orbit_loop.gif",save_all=True,append_images=frames[1:],duration=167,loop=0)
shutil.copy("suspended_orbit_loop.gif",out)
fl=Image.open(os.path.join(out,"suspended_ring_flat_2048.png")); Image.alpha_composite(Image.new("RGBA",fl.size,(30,26,26,255)),fl).convert("RGB").resize((800,800)).save("suspended_ring_flat_preview.jpg",quality=90)
print(W, len(os.listdir(os.path.join(out,"orbit_front"))))
