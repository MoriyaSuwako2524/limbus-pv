"""Heptagon tier coins + Sonnet->Opus->Fable model-switch transition sequences.

Legacy generator recovered from the original interactive session, steps concatenated in order
(later steps override earlier definitions). Writes under ASSET_ROOT (see limbuspv.paths).
Run:  python scripts/fx/coins_and_switch_transitions.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from limbuspv.paths import ASSET_ROOT  # noqa: E402

# ---- step from original notebook cell 00854 ----
import numpy as np, math, os
from PIL import Image, ImageFilter, ImageDraw, ImageChops
from scipy.ndimage import gaussian_filter
hx=lambda h:np.array([int(h.lstrip('#')[i:i+2],16) for i in (0,2,4)],np.float32)/255
S=512; c=S/2; Rp=S*0.40
yy,xx=np.mgrid[0:S,0:S].astype(np.float32); X=(xx-c)/Rp; Y=(yy-c)/Rp
N=7; rho=np.full((S,S),-1e9,np.float32)
for i in range(N):
    a=-math.pi/2+2*math.pi*(i+0.5)/N; rho=np.maximum(rho,(X*math.cos(a)+Y*math.sin(a))/math.cos(math.pi/N))
rho=rho*math.cos(math.pi/N)  # apothem-normalized -> polygon "radius" (1=edge at vertex radius scale)
r=np.sqrt(X*X+Y*Y); th=np.arctan2(Y,X)
def ramp(x,a,b): return np.clip((x-a)/(b-a),0,1)
# emblem: Claude-style starburst mask
def star_mask(scale=0.36, seed=3):
    rng=np.random.RandomState(seed); m=np.zeros((S,S),np.float32)
    im=Image.new("L",(S*2,S*2),0); d=ImageDraw.Draw(im); C=S; R0=scale*Rp*2
    n=12
    for k in range(n):
        a=2*math.pi*k/n+rng.uniform(-0.06,0.06); L=R0*rng.uniform(0.78,1.0); w=R0*0.085
        p0=(C+math.cos(a)*R0*0.12, C+math.sin(a)*R0*0.12); p1=(C+math.cos(a)*L, C+math.sin(a)*L)
        d.line([p0,p1],fill=255,width=int(w*2)); d.ellipse([p1[0]-w,p1[1]-w,p1[0]+w,p1[1]+w],fill=255)
    d.ellipse([C-R0*0.2,C-R0*0.2,C+R0*0.2,C+R0*0.2],fill=255)
    return np.asarray(im.resize((S,S),Image.LANCZOS),np.float32)/255
em=star_mask()
# height map: rim bevel, flats, grooves, recessed field, raised emblem
h=np.zeros((S,S),np.float32)
h+= 1.0*(1-ramp(rho,0.93,1.0))          # outer bevel falls off at edge
h-= 0.25*ramp(rho,0.80,0.82)*(1-ramp(rho,0.86,0.88))  # groove
h-= 0.35*(1-ramp(rho,0.70,0.72))         # step down to inner plate
h-= 0.20*ramp(rho,0.58,0.60)*(1-ramp(rho,0.62,0.64))  # inner groove
h-= 0.15*(1-ramp(rho,0.54,0.56))         # recessed field
h+= 0.45*gaussian_filter(em,1.2)          # raised emblem
rng=np.random.RandomState(1); brush=gaussian_filter(rng.randn(S,S).astype(np.float32),(0.6,6))*0.015
h=gaussian_filter(h,1.0)+brush
inside=np.clip((1.0-rho)*Rp*1.5+0.5,0,1)   # AA polygon alpha
gy,gx=np.gradient(h*40); nz=1/np.sqrt(gx*gx+gy*gy+1); nx,ny=-gx*nz,-gy*nz
L=np.array([-0.55,-0.65,0.52]); L/=np.linalg.norm(L)
diff=np.clip(nx*L[0]+ny*L[1]+nz*L[2],0,1)
Hv=L+np.array([0,0,1]); Hv/=np.linalg.norm(Hv); spec=np.clip(nx*Hv[0]+ny*Hv[1]+nz*Hv[2],0,1)**40
def shade(dark,mid,light,amb=0.25,spec_k=0.6,em_col=None,em_glow=0):
    I=np.clip(amb+0.95*diff,0,1.2)
    t=np.clip(I,0,1)[...,None]
    col=np.where(t<0.55, dark+(mid-dark)*(t/0.55), mid+(light-mid)*((t-0.55)/0.45))
    if em_col is not None:
        e=gaussian_filter(em,0.8)[...,None]; col=col*(1-e*0.85)+em_col*e*0.85*(0.75+0.35*t)
    col=col+spec[...,None]*spec_k
    return np.clip(col,0,1)
def to_rgba(col,alpha): return Image.fromarray((np.dstack([col,alpha])*255).clip(0,255).astype(np.uint8),"RGBA")
def glow(im,color,radius=18,k=1.6,rim_only=False):
    a=im.getchannel("A")
    if rim_only: a=ImageChops.subtract(a,a.filter(ImageFilter.MinFilter(9)))
    g=a.filter(ImageFilter.GaussianBlur(radius)).point(lambda v:int(min(255,v*k)))
    l=Image.new("RGBA",im.size,tuple(int(x*255) for x in color)+(0,)); l.putalpha(g); return Image.alpha_composite(l,im)
def rim_light(im,color,width=0.035,strength=0.9):
    band=(ramp(rho,1-width*2,1-width)*(1-ramp(rho,0.995,1.0)))*inside
    a=np.asarray(im,np.float32)/255; a[...,:3]=a[...,:3]*(1-band[...,None]*strength)+color*band[...,None]*strength
    return Image.fromarray((a*255).clip(0,255).astype(np.uint8),"RGBA")
def tails(col): g=col.mean(-1,keepdims=True); return np.clip((col*0.35+g*0.65)*0.45,0,1)
P={"sonnet":(hx("#5E2A18"),hx("#D97757"),hx("#F8D7B0"),hx("#FFF3E6")),
   "opus":(hx("#5A3D10"),hx("#C9A45C"),hx("#FFE7A8"),hx("#FFF8E0")),
   "fable":(hx("#3A0509"),hx("#B01E2E"),hx("#F25A5A"),hx("#FFE3B0"))}
out=ASSET_ROOT+r"\vfx\coins"; os.makedirs(out,exist_ok=True)
files={}
for t,(dk,md,lt,emc) in P.items():
    col=shade(dk,md,lt,em_col=emc if t!="sonnet" else None)
    base=to_rgba(col,inside); tl=to_rgba(tails(col),inside)
    v={}
    if t=="sonnet":
        v["coin_sonnet"]=base; v["coin_sonnet_active"]=glow(base,hx("#F5CF96"),16,1.5); v["coin_sonnet_tails"]=tl
    if t=="opus":
        v["coin_opus"]=base; v["coin_opus_active"]=glow(base,hx("#F2C66A"),16,1.5); v["coin_opus_tails"]=tl
        ub=rim_light(base,hx("#FFF4C8"),0.04,0.95); v["coin_opus_unbreakable"]=glow(glow(ub,hx("#FFD76A"),10,2.2,True),hx("#E8B04A"),26,1.3)
    if t=="fable":
        ub=rim_light(base,hx("#FF6A6A"),0.04,0.9)
        g=glow(glow(ub,hx("#F24A4A"),10,2.4,True),hx("#B01E2E"),28,1.5)
        # chromatic ghost
        a=np.asarray(ub,np.float32); gh=np.zeros_like(a); gh[...,0]=255; gh[...,3]=a[...,3]*0.45
        ghost=ImageChops.offset(Image.fromarray(gh.astype(np.uint8),"RGBA"),9,-3)
        fu=Image.alpha_composite(Image.alpha_composite(Image.new("RGBA",(S,S),(0,0,0,0)),ghost),g)
        v["coin_fable_unbreakable"]=fu; v["coin_fable_tails"]=glow(rim_light(tl,hx("#B01E2E"),0.04,0.7),hx("#7A0F1C"),20,1.2)
    for n,im in v.items(): im.save(os.path.join(out,n+".png")); files[n]=im
# preview
order=["coin_sonnet","coin_sonnet_active","coin_sonnet_tails","coin_opus","coin_opus_active","coin_opus_unbreakable","coin_opus_tails","coin_fable_unbreakable","coin_fable_tails"]
T=230; pv=Image.new("RGB",(T*len(order)+20,T+60),(70,68,68)); d=ImageDraw.Draw(pv)
for i,n in enumerate(order):
    im=files[n].resize((T,T),Image.LANCZOS); pv.paste(im,(10+i*T,10),im); d.text((14+i*T,T+20),n.replace("coin_",""),fill=(240,235,225))
pv.save("coins_preview.jpg",quality=92); pv.save(os.path.join(out,"coins_preview.jpg"),quality=92)

# ---- step from original notebook cell 00856 ----
import glob, random
V=ASSET_ROOT+r"\vfx"
C={t:Image.open(os.path.join(V,"magic_circles",f"circle_{t}.png")).convert("RGBA") for t in ["sonnet","opus","fable"]}
RU={t:[Image.open(p).convert("RGBA").resize((96,96),Image.LANCZOS) for p in sorted(glob.glob(os.path.join(V,"runes",t,"glow","*.png")))] for t in C}
FS=1536; NFR=36
COL={"sonnet":(245,207,150),"opus":(255,231,168),"fable":(242,74,74)}
def ease_out_back(x,k=1.6): x=np.clip(x,0,1); return 1+(k+1)*(x-1)**3+k*(x-1)**2
def eo(x): x=np.clip(x,0,1); return 1-(1-x)**3
def ei(x): x=np.clip(x,0,1); return x**3
def place(canvas,im,scale,rot,alpha,offset=(0,0)):
    if alpha<=0.003 or scale<=0.01: return canvas
    sz=int(FS*0.9*scale); t=im.resize((sz,sz),Image.BILINEAR).rotate(rot,resample=Image.BILINEAR)
    if alpha<1: t.putalpha(t.getchannel("A").point(lambda v:int(v*alpha)))
    layer=Image.new("RGBA",(FS,FS),(0,0,0,0)); layer.paste(t,((FS-sz)//2+offset[0],(FS-sz)//2+offset[1])); return Image.alpha_composite(canvas,layer)
def brighten(im,k):
    a=np.asarray(im,np.float32); a[...,:3]=np.clip(a[...,:3]*(1-k)+255*k,0,255); return Image.fromarray(a.astype(np.uint8),"RGBA")
def shock(canvas,rad,alpha,col,width=26):
    if alpha<=0: return canvas
    l=Image.new("RGBA",(FS,FS),(0,0,0,0)); d=ImageDraw.Draw(l); r=rad
    d.ellipse([FS/2-r,FS/2-r,FS/2+r,FS/2+r],outline=col+(int(255*alpha),),width=width)
    l=Image.alpha_composite(l.filter(ImageFilter.GaussianBlur(14)),l.filter(ImageFilter.GaussianBlur(2)))
    return Image.alpha_composite(canvas,l)
def flash(canvas,alpha,col):
    if alpha<=0: return canvas
    yy2,xx2=np.mgrid[0:FS:4,0:FS:4]; rr=np.sqrt((xx2-FS/2)**2+(yy2-FS/2)**2)/(FS*0.45)
    a=(np.clip(1-rr,0,1)**1.5*alpha*255).astype(np.uint8)
    l=Image.new("RGBA",(FS//4,FS//4),col+(0,)); l.putalpha(Image.fromarray(a)); return Image.alpha_composite(canvas,l.resize((FS,FS),Image.BILINEAR))
def particles(seed,n,tier,mode):
    rng=random.Random(seed); ps=[]
    for i in range(n):
        a=rng.uniform(0,2*math.pi); r0=rng.uniform(0.15,0.42)*FS; sp=rng.uniform(0.25,0.55)*FS; sc=rng.uniform(0.5,1.1); spin=rng.uniform(-200,200)
        ps.append((a,r0,sp,sc,spin,rng.choice(RU[tier])))
    return ps
def draw_ps(canvas,ps,prog,alpha,mode):
    if alpha<=0: return canvas
    for a,r0,sp,sc,spin,g in ps:
        if mode=="burst": r=r0+sp*eo(prog); ang=a+0.3*prog
        else: r=r0+sp*(1-eo(prog)); ang=a-0.8*eo(prog)   # converge (spiral in)
        x=FS/2+math.cos(ang)*r; y=FS/2+math.sin(ang)*r
        s=int(96*sc*(1-0.4*prog if mode=="burst" else 0.6+0.4*prog)); 
        if s<4: continue
        t=g.resize((s,s),Image.BILINEAR).rotate(spin*prog,resample=Image.BILINEAR)
        t.putalpha(t.getchannel("A").point(lambda v:int(v*alpha)))
        canvas.alpha_composite(t,(int(x-s/2),int(y-s/2)))
    return canvas
def glitch(im,amt,seed):
    if amt<=0: return im
    rng=np.random.RandomState(seed); a=np.asarray(im).copy()
    for _ in range(int(6+18*amt)):
        y0=rng.randint(0,FS-40); hgt=rng.randint(6,60); dx=int(rng.randint(-60,60)*amt)
        a[y0:y0+hgt]=np.roll(a[y0:y0+hgt],dx,1)
    r=np.roll(a[...,0],int(14*amt),1); b=np.roll(a[...,2],-int(14*amt),1)
    al=np.maximum(a[...,3],np.maximum(np.roll(a[...,3],int(14*amt),1),np.roll(a[...,3],-int(14*amt),1)))
    a=np.dstack([r,a[...,1],b,al]); return Image.fromarray(a,"RGBA")
def upgrade(A,B,name):
    psA=particles(11,36,A,"burst"); psB=particles(23,36,B,"conv"); frames=[]
    for f in range(NFR):
        t=f/(NFR-1); cv=Image.new("RGBA",(FS,FS),(0,0,0,0))
        # A: spin up + brighten, then vanish
        aA=1-ramp(np.float32(t),0.28,0.40); rotA=-(30*t+420*ei(min(t/0.4,1)))
        cv=place(cv,brighten(C[A],0.5*min(t/0.35,1)),1+0.08*eo(t/0.35),rotA,float(aA))
        cv=draw_ps(cv,psA,float(ramp(np.float32(t),0.30,0.75)),float(1-ramp(np.float32(t),0.55,0.80)) if t>=0.30 else 0,"burst")
        # B: pop in
        pb=float(ramp(np.float32(t),0.33,0.80)); 
        if t>=0.33: cv=place(cv,brighten(C[B],0.6*(1-pb)),0.55+0.45*float(ease_out_back(pb)),220*(1-eo(pb)),float(min(1,pb*2.5)))
        cv=draw_ps(cv,psB,float(ramp(np.float32(t),0.33,0.85)),float(min(1,ramp(np.float32(t),0.33,0.45)))*float(1-ramp(np.float32(t),0.80,0.92)),"conv")
        cv=shock(cv,FS*0.12+FS*0.42*float(eo(ramp(np.float32(t),0.30,0.62))),float(1-ramp(np.float32(t),0.30,0.62)) if t>=0.30 else 0,COL[B])
        cv=flash(cv,float(max(0,1-abs(t-0.36)/0.08)),(255,250,240))
        frames.append(cv)
    return frames
def downgrade(A,B,name,special=False):
    psA=particles(31,48 if special else 30,A,"burst"); frames=[]
    for f in range(NFR):
        t=f/(NFR-1); cv=Image.new("RGBA",(FS,FS),(0,0,0,0))
        g=float(ramp(np.float32(t),0.0,0.35))*(1.0 if special else 0.6)
        col=float(ramp(np.float32(t),0.30,0.55))
        A_im=glitch(C[A],g*(1-col),f)
        cv=place(cv,A_im,1-0.65*float(ei(col)),-20*t,1-float(ramp(np.float32(t),0.42,0.58)))
        cv=draw_ps(cv,psA,float(ramp(np.float32(t),0.35,0.9)),float(1-ramp(np.float32(t),0.6,0.95)) if t>=0.35 else 0,"burst")
        pb=float(ramp(np.float32(t),0.52,0.95))
        if t>=0.52: cv=place(cv,C[B],0.85+0.15*float(eo(pb)),40*(1-eo(pb)),pb)
        cv=flash(cv,float(max(0,1-abs(t-0.55)/0.07))*(0.9 if special else 0.6),COL[A] if special else (255,245,230))
        frames.append(cv)
    return frames
TR=os.path.join(V,"transitions"); os.makedirs(TR,exist_ok=True)
jobs={"sonnet_to_opus":lambda:upgrade("sonnet","opus","s2o"),"opus_to_fable":lambda:upgrade("opus","fable","o2f"),
      "sonnet_to_fable":lambda:upgrade("sonnet","fable","s2f"),"opus_to_sonnet":lambda:downgrade("opus","sonnet","o2s"),
      "fable_to_opus":lambda:downgrade("fable","opus","f2o"),"fable_to_sonnet_deathsave":lambda:downgrade("fable","sonnet","f2s",True)}
keyf={}
for n,fn in jobs.items():
    fr=fn(); d_=os.path.join(TR,n); os.makedirs(d_,exist_ok=True)
    for i,im in enumerate(fr): im.save(os.path.join(d_,f"{n}_{i:03d}.png"),compress_level=3)
    keyf[n]=fr
print("done")

# ---- step from original notebook cell 00858 ----
T=200; idx=[0,8,12,14,18,24,30,35]
sheet=Image.new("RGB",(T*len(idx)+260,T*len(keyf)),(28,26,26)); d=ImageDraw.Draw(sheet)
for r_,(n,fr) in enumerate(keyf.items()):
    d.text((10,r_*T+T//2),n,fill=(235,230,220))
    for j,i in enumerate(idx):
        bgc=Image.new("RGBA",(FS,FS),(28,26,26,255)); im=Image.alpha_composite(bgc,fr[i]).convert("RGB").resize((T,T)); sheet.paste(im,(260+j*T,r_*T))
sheet.save("transitions_sheet.jpg",quality=88)
gifs=[]
for n in ["sonnet_to_opus","opus_to_fable","fable_to_sonnet_deathsave"]:
    fr=[Image.alpha_composite(Image.new("RGBA",(FS,FS),(28,26,26,255)),im).convert("RGB").resize((360,360)) for im in keyf[n]]
    fr=fr+[fr[-1]]*8
    fr[0].save(f"tr_{n}.gif",save_all=True,append_images=fr[1:],duration=42,loop=0); gifs.append(f"tr_{n}.gif")
print(gifs)
