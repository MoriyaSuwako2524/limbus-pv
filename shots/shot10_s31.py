
from limbuspv.battle import *
from limbuspv.paths import config
from scipy import ndimage
from scipy.ndimage import maximum_filter, distance_transform_edt
from PIL import ImageChops
TIER=os.environ.get("TIER3","sonnet")
SFXD=L+r"\battle_assets\sfx_recorded"; XD=SFXD+r"\don_magicalgirl"
random.seed(10)
T=float(os.environ.get("T_OVR","8.4")); IX0=600; T_PV=30.0
bgA=ChaplainBG("Battle_The_Chaplain_1_BG.png") if TIER=="sonnet" else stage_for(TIER)
INK={"sonnet":((217,119,87),(64,32,20),(255,150,110)),"opus":((214,160,52),(70,44,8),(255,215,140)),"fable":((214,42,48),(58,6,10),(250,110,105))}[TIER]
ACC,EDGE,GLOW=INK
CHANT_OVR=os.path.join(CH,"s3_1a_chant.png")   # was a workspace copy, byte-identical
S={n:claude(n,"idle") for n in ["idle","s3_1b_unfold_nobook","s3_1c_fire","s3_1d_finish","c2_b_snap","c2_a_grip"]}
_ch=Image.open(CHANT_OVR).convert("RGBA"); _ch=_ch.crop(_ch.getbbox()); S["s3_1a_chant"]=scl(_ch,M*SCJ["claude"]["s3_1a_chant"])
_bk_full=Image.open(os.path.join(CH,"s3_1b_book_layer.png")).convert("RGBA"); _f=M*SCJ["claude"]["s3_1b_unfold"]
BOOK=_bk_full.resize((max(1,int(_bk_full.width*_f)),max(1,int(_bk_full.height*_f))),Image.LANCZOS)
UNF_BOOK=((237-1+_bk_full.width/2)*_f,(107-2+_bk_full.height/2)*_f)
ED=SCJ["extra_enemies_dir"]; ESC=SCJ["extra_enemies"]
def xen(n): return scl(crop(Image.open(os.path.join(ED,n+".png")).convert("RGBA")),M*ESC[n])
D={"ds_idle":ds("ds_idle"),"ds_hurt":ds("ds_hurt"),"gem_idle":xen("gem_idle"),"gem_hurt":xen("gem_hurt"),"grok_idle":xen("grok_idle"),"grok_hurt":xen("grok_hurt")}
EN={"gem":dict(x=1085,gy=GY-78,ph=0.9,dark=0.84,rx=82),"grok":dict(x=1530,gy=GY-66,ph=2.1,dark=0.87,rx=100),"ds":dict(x=1305,gy=GY+6,ph=0.0,dark=1.0,rx=95)}
RD=L+r"\vfx\runes\\"[:-1]+TIER+r"\glow"; RG=[Image.open(os.path.join(RD,f)).convert("RGBA") for f in sorted(os.listdir(RD))[:14]]
RG=[r.crop(r.getbbox()) for r in RG]; RG=[r.resize((int(64*r.width/max(r.size)),int(64*r.height/max(r.size))),Image.LANCZOS) for r in RG]
RGa=[r.resize((max(1,int(r.width*0.5)),max(1,int(r.height*0.5))),Image.LANCZOS) for r in RG]
RGs=[r.resize((max(1,int(r.width*0.32)),max(1,int(r.height*0.32))),Image.LANCZOS) for r in RG]
CIRC=Image.open(L+r"\vfx\magic_circles\circle_"+TIER+".png").convert("RGBA")
# ---- timeline ----
TCH=0.30; TS0=0.55; TS1=0.95; WRITE0=0.75; WSTEP=0.06; WDUR=0.7; TUN=2.05; CIRC_T=(2.10,2.25)
LIFT0=2.25; GRP={"gem":2.25,"grok":2.47,"ds":2.69}; NCH=10; CDT=0.075; FLY=0.55; OMEGA=3.0
C1,C2,C3,C4=4.00,4.65,5.30,6.00
COIN={"ds":C1,"grok":C2,"gem":C3}; HITD={"ds":0.28,"grok":0.28,"gem":0.30}
HIT={n:COIN[n]+HITD[n] for n in COIN}; UF={n:COIN[n]+0.07 for n in COIN}
TEAR=6.32; TEARH={"gem":TEAR+0.05,"grok":TEAR+0.09,"ds":TEAR+0.13}; TFN=6.95; TEND=7.65
def make_script(seed,h=12):
    """abstract magic-script glyph: 2-4 strokes (no legible letters)"""
    rr=random.Random(seed); w=rr.randint(7,12); im=Image.new("RGBA",(w+4,h+4),(0,0,0,0)); d=ImageDraw.Draw(im)
    for _ in range(rr.randint(2,4)):
        k=rr.random()
        if k<0.35: x=rr.randint(2,w); d.line([(x,2),(x+rr.randint(-2,2),h)],fill=(255,255,255,255),width=2)
        elif k<0.6: y=rr.randint(3,h-1); d.line([(2,y),(w,y+rr.randint(-2,2))],fill=(255,255,255,255),width=1)
        elif k<0.85: d.arc([2,rr.randint(2,5),w,h],rr.choice([0,90,180,270]),rr.choice([150,200,250])+rr.choice([0,90]),fill=(255,255,255,255),width=2)
        else: x,y=rr.randint(3,w-1),rr.randint(3,h-1); d.ellipse([x-1,y-1,x+1,y+1],fill=(255,255,255,255))
    return im
SCRIPT=[make_script(i) for i in range(60)]
def add_glow(cv,lay,strength=1.0,blur=10):
    a=np.asarray(lay).astype(np.float32); rgb=a[...,:3]*(a[...,3:]/255)
    g=np.stack([gaussian_filter(rgb[...,c],blur) for c in range(3)],-1)
    base=np.asarray(cv.convert("RGBA")).astype(np.float32); base[...,:3]+=(rgb*0.9+g*1.6)*strength
    return Image.fromarray(np.clip(base,0,255).astype(np.uint8))
TR=0.075
def pose_img(name,t,phase=0.0,period=2.7,char="c"):
    base=(S if char=="c" else D)[name]
    amp=0.011 if name in ("idle","ds_idle") else 0.006
    return breathe(base,t+T_PV,period,phase,amp=amp,sway=1.6 if amp>0.008 else 1.0)
def blend_pose(track,t,char="c"):
    """track: list of (t0,name). returns (img) with short crossfade + scale pop on each cut"""
    cur=[p for p in track if p[0]<=t][-1]; i=track.index(cur)
    per,ph=(2.7,0.0) if char=="c" else (2.35,1.7)
    im=pose_img(cur[1],t,ph,per,char); dtc=t-cur[0]
    if i>0 and dtc<TR:
        q=dtc/TR; s_=1.07-0.07*ease(q)
        im=im.resize((int(im.width*s_),int(im.height*s_)),Image.BICUBIC)
        prev=pose_img(track[i-1][1],t,ph,per,char)
        w=max(im.width,prev.width); h=max(im.height,prev.height)
        cvs=Image.new("RGBA",(w,h),(0,0,0,0)); a=Image.new("RGBA",(w,h),(0,0,0,0))
        cvs.alpha_composite(prev,((w-prev.width)//2,h-prev.height))
        prev_l=cvs.copy(); prev_l.putalpha(prev_l.getchannel("A").point(lambda v:int(v*(1-q))))
        a.alpha_composite(im,((w-im.width)//2,h-im.height))
        out=Image.new("RGBA",(w,h),(0,0,0,0)); out.alpha_composite(prev_l); out.alpha_composite(a); return out
    return im
def back_out(x):  # overshoot ease
    x=min(max(x,0),1); c1=1.7; return 1+(c1+1)*(x-1)**3+c1*(x-1)**2
def ga(g,a):
    if a>=0.999: return g
    g=g.copy(); g.putalpha(g.getchannel("A").point(lambda v,a=a:int(v*max(0,a)))); return g
def lerp(a,b,q): return (a[0]+(b[0]-a[0])*q, a[1]+(b[1]-a[1])*q)
# ================= page (tiered) =================
def _noise(rng,s,amp): return gaussian_filter(rng.standard_normal((H,W)).astype(np.float32),s)*amp
def make_page():
    rng=np.random.default_rng(3); yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    vig=np.clip(((xx-W/2)/(W*0.62))**2+((yy-H/2)/(H*0.7))**2,0,1)
    if TIER=="sonnet":
        base=np.array([240,234,218],np.float32)
        a=np.ones((H,W,3),np.float32)*base+(_noise(rng,2,5)+_noise(rng,40,60))[...,None]*np.array([1,0.95,0.85])
        a*=1-0.35*vig[...,None]*np.array([0.9,1.0,1.15]); line=(170,140,100); margin=(222,160,140)
    else:   # parchment: warmer, mottled, fibres, browned edges, rolled top/bottom
        base=np.array([228,206,162],np.float32)
        mott=_noise(rng,60,70)+_noise(rng,14,10)+_noise(rng,2,4)
        fib=gaussian_filter(rng.standard_normal((H,W)).astype(np.float32),(0.6,9))*9
        a=np.ones((H,W,3),np.float32)*base+(mott+fib)[...,None]*np.array([1,0.9,0.72])
        for k in range(7):   # faint stains
            cx,cy,r=rng.uniform(150,W-150),rng.uniform(120,H-120),rng.uniform(40,130)
            st=np.exp(-(((xx-cx)/r)**2+((yy-cy)/(r*rng.uniform(0.5,1)))**2)); a-=st[...,None]*rng.uniform(8,20)*np.array([0.6,0.8,1.1])
        burn=np.clip(vig*1.15-0.25,0,1)**1.6
        a=a*(1-burn[...,None])+np.array([118,74,36])*burn[...,None]
        roll=np.exp(-((yy-0)/34)**2)+np.exp(-((yy-H)/34)**2); a*=1-0.35*roll[...,None]
        line=(150,112,66); margin=(190,140,60) if TIER=="opus" else (170,60,50)
    im=Image.fromarray(np.clip(a,0,255).astype(np.uint8)).convert("RGBA"); d=ImageDraw.Draw(im)
    for y in range(140,H-60,46): d.line([(120,y),(W-120,y)],fill=line+(255,),width=1)
    im=Image.blend(Image.fromarray(np.clip(a,0,255).astype(np.uint8)).convert("RGBA"),im,0.16)
    ImageDraw.Draw(im).line([(190,60),(190,H-40)],fill=margin+(255,),width=2)
    return im
PAPER=make_page()
HOLES=[]; CRACKS=[]
if TIER=="fable":   # rune-damage: torn holes / gashes with burnt red rims, radiating cracks
    rr=random.Random(44); hm=Image.new("L",(W,H),0); hd=ImageDraw.Draw(hm)
    spots=[]
    while len(spots)<15:
        cx,cy=rr.uniform(220,W-150),rr.uniform(90,H-110)
        if abs(cx-IX0)<190 and GY-360<cy<GY+60: continue
        if any(abs(cx-e["x"])<120 and GY-330<cy<GY+40 for e in EN.values()): continue
        spots.append((cx,cy))
    for k,(cx,cy) in enumerate(spots):
        big=k<4; r=rr.uniform(40,70) if big else rr.uniform(8,26); el=rr.uniform(1.6,2.8) if big else rr.uniform(0.8,1.4); rot=rr.uniform(0,math.pi)
        pts=[]
        for a_ in np.linspace(0,2*math.pi,19)[:-1]:
            rad=r*rr.uniform(0.45,1.25); x_,y_=math.cos(a_)*rad*el,math.sin(a_)*rad
            pts.append((cx+x_*math.cos(rot)-y_*math.sin(rot),cy+x_*math.sin(rot)+y_*math.cos(rot)))
        hd.polygon(pts,fill=255); HOLES.append((cx,cy,r*(el if big else 1)))
        for j in range(rr.randint(2,4)):   # cracks radiating from the hole, grow over time
            an=rr.uniform(0,2*math.pi); L_=rr.uniform(60,190)*(1.5 if big else 1); seg_=[(cx+math.cos(an)*r*0.8,cy+math.sin(an)*r*0.8)]
            for s in range(7): an+=rr.uniform(-0.5,0.5); seg_.append((seg_[-1][0]+math.cos(an)*L_/7,seg_[-1][1]+math.sin(an)*L_/7))
            CRACKS.append((seg_,rr.uniform(0,1)))
    hmA=np.asarray(hm).astype(np.float32)/255
    rim=np.clip(gaussian_filter(hmA,7)*2.4-hmA*2.4,0,1); scorch=np.clip(gaussian_filter(hmA,22)*2.0-hmA,0,1)
    pa=np.asarray(PAPER).astype(np.float32)
    pa[...,:3]=pa[...,:3]*(1-scorch[...,None]*0.45)+np.array([120,70,40])*scorch[...,None]*0.45
    pa[...,:3]=pa[...,:3]*(1-rim[...,None]*0.9)+np.array([70,12,10])*rim[...,None]*0.9
    void=np.array([34,6,10],np.float32); pa[...,:3]=pa[...,:3]*(1-hmA[...,None])+void*hmA[...,None]
    HOLEGLOW=Image.fromarray((np.stack([np.full_like(hmA,255),np.full_like(hmA,72),np.full_like(hmA,58),np.clip(gaussian_filter(hmA,3)-hmA,0,1)*255*1.8],-1)).clip(0,255).astype(np.uint8))
    PAPER=Image.fromarray(pa.clip(0,255).astype(np.uint8))
    # corrupted text patches: blocks of red broken glyphs
    CORR=Image.new("RGBA",(W,H),(0,0,0,0)); cd=ImageDraw.Draw(CORR); CPATCH=[]
    for k in range(9):
        y=140+46*rr.randint(0,17); x=rr.uniform(250,W-500); w_=rr.uniform(120,330); CPATCH.append((x,y-34,x+w_,y+8))
TEXT=Image.new("RGBA",(W,H),(0,0,0,0)); ROWS=[]
rr=random.Random(21); SC2=[g.resize((int(g.width*2),int(g.height*2)),Image.BILINEAR) for g in SCRIPT]
BASEINK=(92,64,46) if TIER!="fable" else (84,44,36)
for i,y in enumerate(range(140,H-90,46)):
    x0=rr.randint(230,330); n_=rr.randint(40,68); xs=x0
    for j in range(n_):
        g=SC2[rr.randrange(len(SC2))]; col=ACC if rr.random()<0.11 else BASEINK
        g2=Image.new("RGBA",g.size,col+(0,)); g2.putalpha(g.getchannel("A").point(lambda v:int(v*0.36)))
        TEXT.alpha_composite(g2,(xs,y-g.height+4)); xs+=g.width+rr.randint(3,9)
        if rr.random()<0.12: xs+=14
    ROWS.append((y,x0,xs,WRITE0+i*WSTEP))
if TIER=="fable":   # broken text over the holes; corrupted patches re-inked red and sliced
    TEXT.putalpha(ImageChops.multiply(TEXT.getchannel("A"),ImageOps.invert(hm.filter(ImageFilter.MaxFilter(9)))))
    for (x0_,y0_,x1_,y1_) in CPATCH:
        bx=tuple(int(v) for v in (x0_,y0_,x1_,y1_)); pc=TEXT.crop(bx); a_=np.asarray(pc).copy()
        a_[...,0]=200; a_[...,1]=30; a_[...,2]=38; a_[...,3]=np.clip(a_[...,3].astype(int)*2.6,0,255)
        for s in range(0,a_.shape[0],5): a_[s:s+2]=np.roll(a_[s:s+2],random.randint(-9,9),1)
        TEXT.paste(Image.fromarray(a_),bx[:2])
def page_frame(t):
    m=Image.new("L",(W,H),0); d=ImageDraw.Draw(m); tips=[]
    for (y,x0,x1,t0) in ROWS:
        p=seg(t,t0,t0+WDUR)
        if p>0:
            xe=x0+(x1-x0)*p; d.rectangle([0,y-40,xe,y+8],fill=255)
            if p<1: tips.append((xe,y))
    for ch in CHUNKS:
        if t>=ch["tl"]: d.rectangle(ch["box"],fill=0)
    lift=seg(t,LIFT0,GRP["ds"]+1.2)
    if lift>0: m=m.point(lambda v,k=1-0.25*lift:int(v*k))
    im=PAPER.copy(); tx=TEXT.copy(); tx.putalpha(ImageChops.multiply(tx.getchannel("A"),m)); im.alpha_composite(tx)
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
    for ch in CHUNKS:
        if t>=ch["tl"]:
            x0_,y0_,x1_,y1_=ch["box"]; od.rectangle([x0_,y0_+3,x1_,y1_-3],fill=EDGE+(26,))
            od.line([(x0_,y0_+3),(x1_,y0_+3)],fill=GLOW+(90,),width=1); od.line([(x0_,y1_-3),(x1_,y1_-3)],fill=GLOW+(90,),width=1)
    im.alpha_composite(ov); d=ImageDraw.Draw(im)
    for (xe,y) in tips: d.ellipse([xe-5,y-14,xe+5,y-4],fill=GLOW+(230,))
    if TIER=="fable":
        dmg=min(1.0,0.45+0.55*seg(t,TS1,C4))          # damage keeps spreading while the spell runs
        fl=0.6+0.4*math.sin(t*23)*math.sin(t*7.1); im=add_glow(im,ga(HOLEGLOW,fl),0.6,6)
        d=ImageDraw.Draw(im)
        for seg_,ph in CRACKS:
            n_=max(2,int(len(seg_)*min(1,dmg*1.2-ph*0.3)))
            d.line(seg_[:n_],fill=(60,10,10,230),width=3); d.line(seg_[:n_],fill=(235,70,60,int(150+90*fl)),width=1)
        rg=np.random.default_rng(int(t*15)); a=np.asarray(im).copy()
        for _ in range(rg.integers(2,5)):   # torn-data strips (partial width)
            y0=int(rg.uniform(60,H-60)); hh=int(rg.uniform(3,12)); sh=int(rg.uniform(-22,22)); xa=int(rg.uniform(150,W-700)); xb=xa+int(rg.uniform(160,600))
            a[y0:y0+hh,xa:xb]=np.roll(a[y0:y0+hh,xa:xb],sh,1); a[y0:y0+hh,xa:xb,0]=np.minimum(255,a[y0:y0+hh,xa:xb,0].astype(int)+35)
        if rg.random()<0.35*dmg+0.1:   # datamosh block with RGB split
            bw,bh=int(rg.uniform(120,320)),int(rg.uniform(40,110)); bx_,by_=int(rg.uniform(200,W-bw-100)),int(rg.uniform(80,H-bh-80))
            blk=a[by_:by_+bh,bx_:bx_+bw].copy(); dx_=int(rg.uniform(-30,30)); dy_=int(rg.uniform(-12,12))
            blk[...,0]=np.roll(blk[...,0],4,1); blk[...,2]=np.roll(blk[...,2],-4,1)
            yy0,xx0=max(0,by_+dy_),max(0,bx_+dx_); a[yy0:yy0+bh,xx0:xx0+bw]=blk[:H-yy0,:W-xx0]
        im=Image.fromarray(a); d=ImageDraw.Draw(im)
        for (cx,cy,r) in HOLES:   # pixel-block clusters flickering at the hole rims
            for j in range(int(3+5*dmg)):
                an=rg.uniform(0,6.283); rad=r*rg.uniform(0.9,1.9); bs=int(rg.uniform(5,14)); px,py=cx+math.cos(an)*rad,cy+math.sin(an)*rad*0.8
                col=[(225,52,50),(30,8,12),(245,232,205),(150,20,24)][int(rg.integers(4))]; d.rectangle([px,py,px+bs,py+bs],fill=col+(230,))
        for k,(cx,cy,r) in enumerate(HOLES):   # red pixels dripping out, broken glyph bits rising
            for j in range(5):
                ph=((t*0.9+j*0.2+k*0.13)%1.0); px=cx+((k*37+j*53)%int(2*r+1))-r; py=cy+r*0.6+ph*110
                s_=3+(j%2)*2; d.rectangle([px,py,px+s_,py+s_],fill=(240,60,55,int(220*(1-ph))))
            if k%2==0:
                ph=((t*0.6+k*0.31)%1.0); g=IKs[k%len(IKs)]; gg=ga(g,0.8*math.sin(math.pi*ph))
                im.alpha_composite(gg,(int(cx-g.width/2+8*math.sin(t*3+k)),int(cy-r-20-ph*80)))
        im.putalpha(255)
        if rg.random()<0.12: # brief whole-page chromatic flicker
            a=np.asarray(im).copy(); a[...,0]=np.roll(a[...,0],5,1); a[...,2]=np.roll(a[...,2],-5,1); im=Image.fromarray(a)
    return im
# ================= helpers =================
def freeze_img(im,k):
    if k<=0: return im
    g=ImageOps.grayscale(im.convert("RGB")).convert("RGB"); g=Image.blend(g,Image.new("RGB",g.size,(120,104,90)),0.25)
    out=Image.blend(im.convert("RGB"),g,k).convert("RGBA"); out.putalpha(im.getchannel("A")); return out
def wipe_mask(t,cx,cy):
    p=ease2(seg(t,TS0,TS1)); r=p*2300
    m=Image.new("L",(W,H),0); ImageDraw.Draw(m).ellipse([cx-r,cy-r,cx+r,cy+r],fill=255); return m.filter(ImageFilter.GaussianBlur(18))
def _bbox_book(im):
    a=np.asarray(im).astype(int); r,g,b,al=[a[...,i] for i in range(4)]
    m=(al>200)&(r>60)&(r<120)&(g>30)&(g<75)&(b>15)&(b<55)&(r-b>35)
    lab,k=ndimage.label(ndimage.binary_closing(m,iterations=3)); sz=ndimage.sum(m,lab,range(1,k+1)); o=ndimage.find_objects(lab)[int(np.argmax(sz))]
    return (o[1].start+o[1].stop)/2,(o[0].start+o[0].stop)/2
def rightmost(im,y0f,y1f):
    a=np.asarray(im)[...,3]>60; h,w=a.shape; sub=a[int(h*y0f):int(h*y1f)]
    cols=np.where(sub.any(0))[0]; x=int(cols.max()); ys=np.where(sub[:,max(x-3,0):x+1].any(1))[0]
    return x, int(h*y0f)+int(ys.mean())
BKC={n:_bbox_book(S[n]) for n in ["s3_1a_chant","c2_b_snap","c2_a_grip","s3_1d_finish"]}
TIP={"c2_b_snap":rightmost(S["c2_b_snap"],0.15,0.5),"s3_1c_fire":rightmost(S["s3_1c_fire"],0.12,0.5),"c2_a_grip":rightmost(S["c2_a_grip"],0.25,0.6),"s3_1b_unfold_nobook":rightmost(S["s3_1b_unfold_nobook"],0.2,0.5)}
def origin(name,x): im=S[name]; return (x-im.width/2, GY-im.height+5)
def cast_x(t):
    x=IX0
    for tc in (C1,C2,C3): 
        if t>=tc: x+=10*math.exp(-(t-tc)/0.09)
    if t>=C4: x-=16*ease2(seg(t,C4,C4+0.2))*(1-ease2(seg(t,TFN,TFN+0.4)))
    return x
POSEAT={C1:"c2_b_snap",C2:"s3_1c_fire",C3:"c2_a_grip"}
def fingertip(tc): n=POSEAT[tc]; ox,oy=origin(n,cast_x(tc+0.02)); return (ox+TIP[n][0]+2, oy+TIP[n][1])
def bk_pos(name,t):
    if name=="float": ox,oy=origin("s3_1b_unfold_nobook",cast_x(t)); return (ox+UNF_BOOK[0], oy+UNF_BOOK[1]+4*math.sin(t*4))
    ox,oy=origin(name,cast_x(t)); bx,by=BKC[name]; return (ox+bx,oy+by)
def book_state(t):
    if TUN-0.05<=t<C1+0.02:
        if t<TUN+0.30: return lerp(bk_pos("s3_1a_chant",t),bk_pos("float",t),ease2(seg(t,TUN-0.05,TUN+0.30)))
        if t<C1-0.20: return bk_pos("float",t)
        return lerp(bk_pos("float",t),bk_pos("c2_b_snap",C1+0.05),ease2(seg(t,C1-0.20,C1+0.02)))
    if C4<=t<TFN+0.02:
        if t<C4+0.25: return lerp(bk_pos("c2_a_grip",C4),bk_pos("float",t),ease2(seg(t,C4,C4+0.25)))
        if t<TFN-0.22: return bk_pos("float",t)
        return lerp(bk_pos("float",t),bk_pos("s3_1d_finish",TFN+0.05),ease2(seg(t,TFN-0.22,TFN+0.02)))
    return None
def inkify(g,fill=ACC,edge=EDGE):
    g=ImageOps.expand(g,border=3,fill=(0,0,0,0)); a=np.asarray(g.getchannel("A")).astype(np.float32)/255
    a=np.clip(a*1.7,0,1); e=maximum_filter(a,size=3)
    out=np.zeros((*a.shape,4),np.uint8); core=a>0.35
    for c in range(3): out[...,c]=np.where(core,fill[c],edge[c])
    out[...,3]=(np.maximum(a,e)*255).astype(np.uint8); return Image.fromarray(out)
IK=[inkify(r.resize((max(1,int(r.width*0.40)),max(1,int(r.height*0.40))),Image.LANCZOS)) for r in RG]
IKs=[inkify(r.resize((max(1,int(r.width*0.28)),max(1,int(r.height*0.28))),Image.LANCZOS)) for r in RG]
# ================= enemies =================
def en_x(n,t):
    e=EN[n]; x=e["x"]
    if ENTER and n!="ds": x+=1150*(1-ease(seg(t,0.0,0.6)))
    if t>=HIT[n]: x+=40*ease(seg(t,HIT[n],HIT[n]+0.2))
    if t>=TEARH[n]: x+=30*ease(seg(t,TEARH[n],TEARH[n]+0.2))
    return x-(70*ease2(seg(t,7.0,7.8)) if t>=7.0 else 0)
def en_center(n,t): e=EN[n]; return (en_x(n,t)-10, e["gy"]-145)
def frz(n,t):
    if t<UF[n]: return 0.8*ease2(seg(t,TS0,TS1))
    return 0.8*(1-ease2(seg(t,UF[n],UF[n]+0.12)))
def dlevel(n,t): return int(t>=HIT[n])+int(t>=TEARH[n])
def dst(n,t): return dstate(n,TIER,dlevel(n,t))
def dgl(tr): return RGs if tr==TIER else tier_glyphs(tr)
ENTER=os.environ.get("ENTER","")=="1"
def en_img(n,t):
    e=EN[n]; hurt=HIT[n]<=t<TEND-0.1
    if hurt: im=D[n+"_hurt"]
    else:
        tt=TS0 if TS0<=t<UF[n] else t
        im=breathe(D[n+"_idle"],tt+T_PV+e["ph"],2.35+0.2*e["ph"],1.7+e["ph"])
    im=freeze_img(im,frz(n,t))
    if e["dark"]<1: im=Image.merge("RGBA",[ch.point(lambda v,dk=e["dark"]:int(v*dk)) if i<3 else ch for i,ch in enumerate(im.split())])
    im=corrupt_sprite(im,t,dst(n,t)[1],dst(n,t)[0],seed=len(n))
    fk=0
    for h in (HIT[n],TEARH[n]):
        if h<=t<h+0.1: fk=max(fk,0.9*(1-seg(t,h,h+0.1)))
    if UF[n]<=t<UF[n]+0.08: fk=max(fk,0.5*(1-seg(t,UF[n],UF[n]+0.08)))
    return flashed(im,fk) if fk>0 else im
# ================= text ribbons: page rows peel off and wrap the enemies =================
CW=26; CHUNKS=[]; rr=random.Random(31)
RINGS=[(-78,0.80,1),(-18,1.0,-1),(40,1.12,1)]          # (height offset, radius scale, direction) per ribbon
used=set()
for n in ["gem","grok","ds"]:
    for ri,(dy,rs,dr_) in enumerate(RINGS):
        t0=GRP[n]+ri*0.05
        okrows=[k for k,r in enumerate(ROWS) if r[3]+WDUR<=t0 and k not in used] or [k for k in range(len(ROWS)) if k not in used]
        k=rr.choice(okrows); used.add(k); y,x0,x1,_=ROWS[k]
        sx=rr.uniform(x0+10,max(x0+11,min(x1,W-60)-NCH*CW-10)); sx=min(sx,W-60-NCH*CW); an0=rr.uniform(0,2*math.pi)
        for j in range(NCH):
            bx=(int(sx+j*CW),y-36,int(sx+(j+1)*CW),y+8)
            pc=PAPER.crop(bx); tx_=TEXT.crop(bx); ta=np.asarray(tx_).astype(np.float32)
            ta[...,3]=np.clip(ta[...,3]*2.4,0,255); acc=(ta[...,0]>150)
            for cc_ in range(3): ta[...,cc_]=np.where(acc,ACC[cc_],EDGE[cc_]*0.8)
            pc.alpha_composite(Image.fromarray(ta.astype(np.uint8)))
            pd=ImageDraw.Draw(pc); pd.line([(0,0),(CW,0)],fill=GLOW+(255,),width=2); pd.line([(0,43),(CW,43)],fill=GLOW+(255,),width=2)
            pc.putalpha(236); out=pc
            CHUNKS.append(dict(n=n,ri=ri,j=j,tl=t0+j*CDT,src=((bx[0]+bx[2])/2,(bx[1]+bx[3])/2),box=bx,img=out,dy=dy,rs=rs,dir=dr_,an0=an0,up=rr.uniform(140,240)))
for n in ["gem","grok","ds"]:
    cs=[ch for ch in CHUNKS if ch["n"]==n]
    for i,ch in enumerate(sorted(cs,key=lambda q:(q["ri"],q["j"]))): ch["col"]=i
def orbit_xy(ch,t):
    n=ch["n"]; cx,cy=en_center(n,t); rx=EN[n]["rx"]*ch["rs"]; ry=rx*0.36
    an=ch["an0"]+ch["dir"]*OMEGA*(t-ch["tl"]-FLY)
    x,y=cx+rx*math.cos(an), cy+ch["dy"]+ry*math.sin(an)+4*math.sin(t*2.5+ch["ri"])
    tang=math.degrees(math.atan2(ch["dir"]*ry*math.cos(an), -ch["dir"]*rx*math.sin(an)))
    return (x,y), math.sin(an), tang
def chunk_state(ch,t):
    """-> (img, (x,y), angle_deg, alpha, depth) or None"""
    n=ch["n"]
    if t<ch["tl"]: return None
    tc=COIN[n]; hit=HIT[n]
    if t<ch["tl"]+FLY:
        q=ease(seg(t,ch["tl"],ch["tl"]+FLY)); (dx_,dy_),dep,tang=orbit_xy(ch,ch["tl"]+FLY)
        P0=ch["src"]; ctl=((P0[0]+dx_)/2+40, min(P0[1],dy_)-ch["up"])
        x=(1-q)**2*P0[0]+2*(1-q)*q*ctl[0]+q*q*dx_; y=(1-q)**2*P0[1]+2*(1-q)*q*ctl[1]+q*q*dy_
        vx=2*(1-q)*(ctl[0]-P0[0])+2*q*(dx_-ctl[0]); vy=2*(1-q)*(ctl[1]-P0[1])+2*q*(dy_-ctl[1])
        ang=math.degrees(math.atan2(vy,vx))*q*0.8 + tang*(q**3)*0.2
        return (ch["img"],(x,y),ang,1.0,1)
    (x,y),dep,tang=orbit_xy(ch,t); a=1.0 if dep>0 else 0.55
    if t<tc+0.08: return (ch["img"],(x,y),tang,a,dep)
    cx,cy=en_center(n,t); q=seg(t,tc+0.08,hit)
    if t>=hit: return None
    if n=="ds":       # coin 1: the ribbons spiral inward and drill into her
        f=1-ease2(q); an=14*q*q*ch["dir"]
        rx_,ry_=x-cx,(y-cy-ch["dy"]*(1-q))
        xr=rx_*math.cos(an)-ry_*math.sin(an)*2.5; yr=rx_*math.sin(an)/2.5+ry_*math.cos(an)
        return (ch["img"],(cx+xr*f,cy+ch["dy"]*(1-q)+yr*f),tang+an*57,1.0,dep)
    if n=="grok":     # coin 2: ribbons tighten into a blade ring and snap shut
        k=1-0.78*ease2(q); return (ch["img"],(cx+(x-cx)*k,cy+(y-cy)*k*(1-q)),tang*(1-q),1.0,dep)
    if n=="gem":      # coin 3: ribbons unwind into one vertical lance overhead, then plunge
        top=(cx, cy-200-ch["col"]*9)
        if t<tc+0.20: q2=ease2(seg(t,tc+0.08,tc+0.20)); return (ch["img"],lerp((x,y),top,q2),tang*(1-q2)+90*q2,1.0,1)
        dq=ease(seg(t,tc+0.20,hit))**2; return (ch["img"],(top[0],top[1]+(cy-top[1]+ch["col"]*3)*dq),90,1.0,1)
    return None
def draw_chunks(lay,t,front):
    glow=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow)
    for ch in sorted(CHUNKS,key=lambda q:q["j"]):
        st=chunk_state(ch,t)
        if not st: continue
        img,(x,y),ang,a,dep=st
        if (dep>0)!=front: continue
        g=img if front else ImageEnhance.Brightness(img).enhance(0.72)
        g=g.rotate(-ang,resample=Image.BICUBIC,expand=True) if abs(ang)>2 else g
        lay.alpha_composite(ga(g,a),(int(x-g.width/2),int(y-g.height/2)))
        gd.ellipse([x-18,y-18,x+18,y+18],fill=GLOW+(int(40*a),))
    lay.alpha_composite(glow.filter(ImageFilter.GaussianBlur(8)))
# ================= page tear (coin 4) =================
SH=[]; rr=random.Random(9)
sd=[(IX0+rr.gauss(0,60),GY-170+rr.gauss(0,50)) for _ in range(5)]+[(rr.uniform(0,W),rr.uniform(0,H)) for _ in range(24)]
_q=4; gy_,gx_=np.mgrid[0:H//_q,0:W//_q]; best=np.full(gy_.shape,1e9); LAB=np.zeros(gy_.shape,np.int32)
for k,(sx,sy) in enumerate(sd):
    d_=np.hypot(gx_*_q-sx,gy_*_q-sy)*(1+0.12*np.sin(gx_*0.21+k)*np.cos(gy_*0.17-k)); m_=d_<best; best[m_]=d_[m_]; LAB[m_]=k
LAB=np.kron(LAB,np.ones((_q,_q),np.int32))[:H,:W]
BND=(LAB!=np.roll(LAB,1,0))|(LAB!=np.roll(LAB,1,1)); BND[:2]=BND[-2:]=False; BND[:,:2]=BND[:,-2:]=False
_yy,_xx=np.mgrid[0:H,0:W]; DIST=np.hypot(_xx-IX0,_yy-(GY-170)); del _yy,_xx
SHARDS=[]
for k in range(len(sd)):
    sl=ndimage.find_objects((LAB==k).astype(np.int32))
    if not sl or sl[0] is None: continue
    ys,xs=sl[0]; mk_=Image.fromarray(((LAB[ys,xs]==k)*255).astype(np.uint8))
    c=((xs.start+xs.stop)/2,(ys.start+ys.stop)/2); v=(c[0]-IX0,c[1]-(GY-170)); Lv=math.hypot(*v)+1
    SHARDS.append(dict(box=(xs.start,ys.start,xs.stop,ys.stop),mask=mk_,c=c,u=(v[0]/Lv,v[1]/Lv),sp=rr.uniform(260,520),rot=rr.uniform(-40,40)))
def crack_layer(t):
    r=1900*ease(seg(t,C4+0.10,TEAR)); m=BND&(DIST<r)
    a=np.zeros((H,W,4),np.uint8); a[m]=GLOW+(200,); tip=m&(DIST>r-60); a[tip]=(255,250,240,255)
    im=Image.fromarray(a); dk=np.zeros((H,W,4),np.uint8); m2=ndimage.binary_dilation(m,iterations=1)&~m; dk[m2]=EDGE+(150,)
    out=Image.fromarray(dk); out.alpha_composite(im); return out
def shards_over(cv,pg,t):
    p=seg(t,TEAR,TEAR+0.45)
    for s in SHARDS:
        x0,y0,x1,y1=s["box"]; piece=pg.crop((x0,y0,x1,y1)); piece.putalpha(ImageChops.multiply(piece.getchannel("A"),s["mask"]))
        dd=s["sp"]*1.6*(p**1.1); gx=s["u"][0]*dd; gy=s["u"][1]*dd+420*p*p
        sc=1+0.15*p; piece=piece.resize((max(1,int(piece.width*sc)),max(1,int(piece.height*sc))))
        piece=piece.rotate(s["rot"]*p,resample=Image.BICUBIC,expand=True); piece=ga(piece,1-p**1.1)
        cv.alpha_composite(piece,(int(s["c"][0]+gx-piece.width/2),int(s["c"][1]+gy-piece.height/2)))
    return cv
# ================= frame =================
def stop_amt(t): return ease2(seg(t,TS0,TS1)) if t<TEAR else 1-ease2(seg(t,TEAR,TEAR+0.25))
def fx_comp(cv,lay,glow,blur=6,pp=1.0):
    cv.alpha_composite(lay)
    if glow*(1-0.6*pp)>0.02: cv=add_glow(cv,lay,glow*(1-0.6*pp),blur)
    return cv
def circ_img(d,rot,alpha): c=CIRC.resize((d,d),Image.LANCZOS).rotate(rot,resample=Image.BICUBIC); return ga(c,alpha)
def burst(dr,x,y,p,seed):
    a=int(255*(1-p)**1.2)
    for rr_,wd in ((30+170*ease(p),10),(18+100*ease(p),6)): dr.ellipse([x-rr_,y-rr_*0.8,x+rr_,y+rr_*0.8],outline=GLOW+(a,),width=max(1,int(wd*(1-p))))
    rc=60*(1-p)**2; dr.ellipse([x-rc,y-rc,x+rc,y+rc],fill=(255,248,240,a))
    for k in range(14):
        an=k*0.449+seed*5; r0=30+110*ease(p); r1=r0+60*(1-p); dr.line([(x+math.cos(an)*r0,y+math.sin(an)*r0*0.8),(x+math.cos(an)*r1,y+math.sin(an)*r1*0.8)],fill=(255,232,200,a),width=3)
ORDER=["gem","grok","ds"]
CTRACK=[(0,"idle"),(TCH,"s3_1a_chant"),(TUN,"s3_1b_unfold_nobook"),(C1,"c2_b_snap"),(C2,"s3_1c_fire"),(C3,"c2_a_grip"),(C4,"s3_1b_unfold_nobook"),(TFN,"s3_1d_finish"),(TEND,"idle")]
def frame(t):
    cx_=cast_x(t); chx,chy=cx_,GY-170; pp=stop_amt(t)
    live=bgA.frame(t+T_PV).convert("RGBA")
    if t<TS0: cv=live
    elif t<TEAR:
        if t>=TS1+0.05: cv=page_frame(t)
        else:
            st=bgA.frame(TS0+T_PV).convert("RGB"); st=Image.blend(st,ImageOps.grayscale(st).convert("RGB"),0.6).convert("RGBA")
            cv=Image.composite(page_frame(t),st,wipe_mask(t,chx,chy)); r=ease2(seg(t,TS0,TS1))*2300
            if 4<r<2300:
                l=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(l).ellipse([chx-r,chy-r,chx+r,chy+r],outline=GLOW+(220,),width=8); cv=fx_comp(cv,l,0.8,8,0)
        if t>=C4+0.10: cv=fx_comp(cv,crack_layer(t),0.45,4,0)
    else:
        cv=live
        if t<TEAR+0.45: cv=shards_over(cv,page_frame(TEAR-0.01),t)
    for nm in ORDER: shadow(cv,en_x(nm,t),110 if nm=="ds" else 100,EN[nm]["gy"])
    shadow(cv,cx_,96)
    endk=1-ease2(seg(t,TEAR,TEAR+0.45))
    if t>=CIRC_T[1] and endk>0:
        q=ease(seg(t,CIRC_T[1],CIRC_T[1]+0.25)); c=circ_img(420,-t*30,q*endk).resize((int(420*(0.4+0.6*q)),int(118*(0.4+0.6*q))),Image.LANCZOS)
        l=Image.new("RGBA",(W,H),(0,0,0,0)); l.alpha_composite(c,(int(cx_-c.width/2),int(GY-c.height/2))); cv=fx_comp(cv,l,0.6,6,pp)
    if t>=LIFT0 and t<C4:
        bl=Image.new("RGBA",(W,H),(0,0,0,0)); draw_chunks(bl,t,False); cv=fx_comp(cv,bl,0.25,5,pp*0.5)
    for nm in ["gem","grok"]:
        ret_put(cv,en_img(nm,t),en_x(nm,t),t,nm,EN[nm]["gy"])
        cv=corrupt_glyphs(cv,t,dst(nm,t)[1],dst(nm,t)[0],en_x(nm,t)-10,EN[nm]["gy"]-145,dgl(dst(nm,t)[0]),seed=len(nm))
    im=blend_pose(CTRACK,t,"c"); tcs=[c[0] for c in CTRACK[1:]]
    fk=max([0.8*(1-seg(t,tc,tc+0.07)) for tc in tcs if tc<=t<tc+0.07]+[0])
    if TIER!="sonnet": cv=tier_aura(cv,t+T_PV,cx_,TIER,RGa,False)
    ret_put(cv,flashed(im,fk),cx_,t,"c")
    if TIER!="sonnet": cv=tier_aura(cv,t+T_PV,cx_,TIER,RGa,True)
    bs=book_state(t)
    if bs:
        l=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(l).ellipse([bs[0]-34,bs[1]-28,bs[0]+34,bs[1]+28],fill=GLOW+(90,)); cv=fx_comp(cv,l.filter(ImageFilter.GaussianBlur(10)),0.4,4,pp)
        bi=BOOK.rotate(6*math.sin(t*3.1),resample=Image.BICUBIC,expand=True); cv.alpha_composite(bi,(int(bs[0]-bi.width/2),int(bs[1]-bi.height/2)))
    ret_put(cv,en_img("ds",t),en_x("ds",t),t,"ds",EN["ds"]["gy"])
    cv=corrupt_glyphs(cv,t,dst("ds",t)[1],dst("ds",t)[0],en_x("ds",t)-10,EN["ds"]["gy"]-145,dgl(dst("ds",t)[0]),seed=2)
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); dr=ImageDraw.Draw(lay); gl=Image.new("RGBA",(W,H),(0,0,0,0))
    def gput(g,x,y,a=1.0): gg=ga(g,a); gl.alpha_composite(gg,(int(x-gg.width/2),int(y-gg.height/2)))
    for ch in CHUNKS:   # small flash where each piece of text peels off the page
        if ch["tl"]<=t<ch["tl"]+0.16:
            q=seg(t,ch["tl"],ch["tl"]+0.16); x,y=ch["src"]; dr.rectangle([x-CW/2-2,y-22,x+CW/2+2,y+22],outline=GLOW+(int(200*(1-q)),),width=2)
    if t>=LIFT0: draw_chunks(gl,t,True)
    # snaps: fingertip spark + thread to the target
    for nm in ["ds","grok","gem"]:
        tc=COIN[nm]
        if tc<=t<tc+0.26:
            q=seg(t,tc,tc+0.26); fx,fy=fingertip(tc); r_=6+40*ease(q); a=int(255*(1-q))
            dr.ellipse([fx-r_,fy-r_,fx+r_,fy+r_],outline=(255,246,232,a),width=3)
            for k in range(4): an=k*math.pi/2+0.4; ln=26*(1-q)+4; dr.line([(fx,fy),(fx+math.cos(an)*ln,fy+math.sin(an)*ln)],fill=(255,250,240,a),width=3)
            if q<0.5: cx,cy=en_center(nm,t); dr.line([(fx,fy),(cx,cy)],fill=GLOW+(int(200*(1-2*q)),),width=2)
    # attack-specific fx
    if C1+0.08<=t<HIT["ds"]:   # spiral trail
        cx,cy=en_center("ds",t); q=seg(t,C1+0.08,HIT["ds"]); pts=[]
        for k in range(40): s_=k/39; an=s_*10+t*20; rad=EN["ds"]["rx"]*(1-ease2(q))*(1-s_*0.6)+4; pts.append((cx+rad*math.cos(an),cy+rad*0.42*math.sin(an)))
        dr.line(pts,fill=ACC+(170,),width=2)
    if C2+0.08<=t<HIT["grok"]:
        cx,cy=en_center("grok",t); q=seg(t,C2+0.08,HIT["grok"]); rx=EN["grok"]["rx"]*(1-0.75*ease2(q))
        dr.ellipse([cx-rx,cy-rx*0.42*(1-q),cx+rx,cy+rx*0.42*(1-q)+1],outline=(255,246,232,230),width=3)
    if HIT["grok"]<=t<HIT["grok"]+0.28:   # X cut
        cx,cy=en_center("grok",t); q=seg(t,HIT["grok"],HIT["grok"]+0.28); a=int(255*(1-q)); Ls=170*ease(min(1,q*3))
        for sg in (1,-1):
            a0=(cx-Ls*0.8,cy-sg*Ls*0.6); a1=(cx+Ls*0.8,cy+sg*Ls*0.6); w_=max(1,int(9*(1-q)))
            dr.line([a0,a1],fill=GLOW+(a,),width=w_+4); dr.line([a0,a1],fill=(255,250,240,a),width=w_)
    if C3+0.20<=t<HIT["gem"]+0.25:   # lance streak + pillar
        cx,cy=en_center("gem",t); q=seg(t,C3+0.20,HIT["gem"])
        top=cy-200-3*NCH*9; yb=top+(cy-top)*ease(q)**2
        dr.line([(cx,top),(cx,yb)],fill=GLOW+(int(200*(1-seg(t,HIT["gem"],HIT["gem"]+0.25))),),width=5)
        if t>=HIT["gem"]: q2=seg(t,HIT["gem"],HIT["gem"]+0.25); w_=40*(1-q2); dr.rectangle([cx-w_/2,cy-420,cx+w_/2,cy+60],fill=(255,246,232,int(160*(1-q2))))
    for nm in ORDER:
        for h,sd_ in ((HIT[nm],len(nm)),(TEARH[nm],len(nm)+3)):
            if h<=t<h+0.5: x,y=en_center(nm,t); burst(dr,x,y,seg(t,h,h+0.5),sd_)
    if TEAR-0.05<=t<TEAR+0.25:
        q=seg(t,TEAR-0.05,TEAR+0.25); r_=60+1400*ease(q); dr.ellipse([chx-r_,chy-r_*0.7,chx+r_,chy+r_*0.7],outline=GLOW+(int(220*(1-q)),),width=10)
    cv=fx_comp(cv,lay,0.7,6,pp*0.5); cv=fx_comp(cv,gl,0.30,5,pp*0.5)
    cv=pfx_overlay(cv,t,TIER,layer=gl)
    z,cxx,cyy=cam(t); out=camera(cv,z,cxx,cyy,hit_shake(t))
    if TS0<=t<TS0+0.06: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,244,232)),0.3*(1-seg(t,TS0,TS0+0.06)))
    if TEAR<=t<TEAR+0.10: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,244,232)),0.5*(1-seg(t,TEAR,TEAR+0.10)))
    return out
def hit_shake(t):
    a=0
    for n in ORDER:
        h=HIT[n]
        if 0<=t-h<0.35: a+=5*math.exp(-(t-h)/0.08)
    if C4+0.1<=t<TEAR: a+=1.5*seg(t,C4+0.1,TEAR)
    if TEAR<=t<TEAR+0.7: a+=11*math.exp(-(t-TEAR-0.05)/0.14)
    return min(a,12)
def _cx(a,b,w): return a*(1-w)+b*w
KF=[(0.0,1.0,960,GY-190),(0.3,1.0,960,GY-190),(1.9,1.13,780,GY-205),(2.35,1.0,1000,GY-200),(3.45,1.02,1040,GY-200),
    (C1+0.3,1.26,_cx(IX0,1305,0.6),GY-195),(C2-0.03,1.25,_cx(IX0,1305,0.6),GY-195),
    (C2+0.3,1.26,_cx(IX0,1530,0.6),GY-200),(C3-0.03,1.25,_cx(IX0,1530,0.6),GY-200),
    (C3+0.3,1.28,_cx(IX0,1085,0.55),GY-225),(C4-0.03,1.27,_cx(IX0,1085,0.55),GY-225),
    (C4+0.28,1.0,1000,GY-195),(TEAR,1.01,1000,GY-195),(TEAR+0.14,1.10,1060,GY-190),(TEAR+0.6,1.07,1050,GY-190),(7.5,1.0,960,GY-190),(T,1.0,960,GY-190)]
def _rawcam(t):
    for (a,b) in zip(KF,KF[1:]):
        if a[0]<=t<=b[0]: q=ease2(seg(t,a[0],b[0])); return (a[1]+(b[1]-a[1])*q, a[2]+(b[2]-a[2])*q, a[3]+(b[3]-a[3])*q)
    return KF[-1][1:]
_tt=np.arange(-0.5,T+0.5,1/120); _C=np.array([_rawcam(x) for x in _tt])
_C=np.stack([gaussian_filter(_C[:,i],0.06*120,mode="nearest") for i in range(3)],1)
def cam(t): i=int(round((t+0.5)*120)); return tuple(_C[min(max(i,0),len(_C)-1)])
# ================= audio =================
SR=48000; mix=np.zeros((int(T*SR),2),np.float32)
def addarr(a,t0,vol):
    i=int(t0*SR); n=min(len(a),len(mix)-i)
    if n>0: mix[i:i+n]+=a[:n]*vol
def addp(p,t0,vol): a,_=load_wav(p); addarr(a,t0,vol)
def ping(t0,f=2600,vol=0.12):
    n=int(0.35*SR); tt_=np.arange(n)/SR; x=np.sin(2*np.pi*f*tt_)*np.exp(-tt_/0.08)+0.4*np.sin(2*np.pi*f*1.5*tt_)*np.exp(-tt_/0.05); addarr(np.stack([x,x],1),t0,vol)
rngA=np.random.default_rng(4)
def snap(t0,vol=0.5):
    n=int(0.05*SR); tt_=np.arange(n)/SR; nz=rngA.standard_normal(n); nz=nz-np.convolve(nz,np.ones(8)/8,"same")
    x=nz*np.exp(-tt_/0.006)*1.4+0.5*np.sin(2*np.pi*2100*tt_)*np.exp(-tt_/0.015); addarr(np.stack([x,x],1),t0,vol)
def rip(t0,dur=0.45,vol=0.35):
    n=int(dur*SR); nz=rngA.standard_normal(n); nz=np.convolve(nz,np.ones(3)/3,"same")-np.convolve(nz,np.ones(60)/60,"same")
    env=np.zeros(n)
    for k in range(70): s0=int(rngA.uniform(0,n-900)); ln=int(rngA.uniform(200,900)); env[s0:s0+ln]+=np.hanning(ln)*rngA.uniform(0.5,1)
    env*=np.linspace(0.6,1,n)*np.exp(-np.linspace(0,1,n)*1.5); x=nz*env; addarr(np.stack([x,x],1),t0,vol)
rev,_=load_wav(XD+r"\xd_s3_burst.wav"); rev=rev[::-1].copy(); pk=int(np.argmax(np.abs(rev).max(1))); addarr(rev,TS0+0.02-pk/SR,0.6)
addp(XD+r"\xd_s2_sparkle.wav",TCH,0.4)
nW=int((ROWS[-1][3]+WDUR-WRITE0)*SR); nz=rngA.standard_normal(nW); nz=np.convolve(nz,np.ones(3)/3,"same")-np.convolve(nz,np.ones(40)/40,"same")
env=np.zeros(nW)
for k in range(46): s0=int(rngA.uniform(0,nW-6000)); ln=int(rngA.uniform(1500,6000)); env[s0:s0+ln]+=np.hanning(ln)*rngA.uniform(0.4,1.0)
addarr(np.stack([nz*env,nz*env],1)*0.09,WRITE0,1.0)
addp(XD+r"\xd_s3_open.wav",TUN,0.55); ping(CIRC_T[0],1800,0.1); ping(CIRC_T[1],2200,0.1)
for n in ["gem","grok","ds"]: rip(GRP[n],0.7,0.10); addp(XD+r"\xd_s2_sparkle.wav",GRP[n]+0.4,0.25); ping(GRP[n]+FLY+0.2,2600+300*len(n),0.06)
for n in ["ds","grok","gem"]: snap(COIN[n],0.55); ping(COIN[n]+0.02,3400,0.07)
addp(XD+r"\xd_s2_cast.wav",C1+0.06,0.45); addp(XD+r"\xd_s2_hit.wav",HIT["ds"],0.7)
addp(XD+r"\xd_s1_slash.wav",HIT["grok"]-0.04,0.6); addp(XD+r"\xd_s2_hit.wav",HIT["grok"]+0.02,0.5)
addp(XD+r"\xd_s2_sparkle.wav",C3+0.08,0.35); addp(XD+r"\xd_s2_cast.wav",HIT["gem"]-0.08,0.5); addp(XD+r"\xd_s2_hit.wav",HIT["gem"],0.7)
rip(C4+0.10,TEAR-C4-0.05,0.28); rip(TEAR-0.02,0.5,0.45)
addp(XD+r"\xd_s3_burst.wav",TEAR+0.02,1.0); addp(XD+r"\xd_s2_rapid.wav",TEAR+0.05,0.6); addp(XD+r"\xd_s2_hit.wav",TEAR+0.10,0.6); ping(TEAR,1500,0.12)
subprocess.run([FF,"-y","-loglevel","error","-ss",str(T_PV),"-t",str(T),"-i",L+r"\battle_assets\bgm_passion_red.mp3","-ac","2","-ar","48000","bgm_seg10.wav"])
bgm,_=load_wav("bgm_seg10.wav"); n=min(len(bgm),len(mix)); bgm=bgm[:n]
lp=np.stack([np.convolve(bgm[:,c],np.ones(48)/48,"same") for c in range(2)],1)
tt_=np.arange(n)/SR; k_=np.clip((tt_-TS0)/0.25,0,1)*(tt_<TEAR)
mix[:n]+=(bgm*(1-k_)[:,None]+lp*k_[:,None])*(0.4-0.18*k_)[:,None]
OUT={"sonnet":"pv_shot10_s31","opus":"pv_shot11c_s31_opus","fable":"pv_shot14c_s31_fable"}[TIER]
if os.environ.get("RENDER","1")=="1":
    keys=[int(x*30) for x in (0.4,0.9,1.8,2.5,2.9,3.4,3.9,4.1,4.28,4.75,4.93,5.45,5.6,6.15,6.4,6.6,7.0,8.1)]
    kf=render(frame,T,OUT+"_1080p.mp4",mix,keys=keys)
    sheet(kf,OUT+"_sheet.jpg",cols=6)
