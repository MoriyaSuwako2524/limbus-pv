
from limbuspv.battle import *
from limbuspv.paths import config
from scipy.ndimage import maximum_filter
SFXD=L+r"\battle_assets\sfx_recorded"; XD=SFXD+r"\don_magicalgirl"
def glyphset(tier,k):
    d_=L+r"\vfx\runes\\"[:-1]+tier+r"\glow"; g_=[Image.open(os.path.join(d_,f)).convert("RGBA") for f in sorted(os.listdir(d_))[:14]]
    g_=[r.crop(r.getbbox()) for r in g_]; g_=[r.resize((int(64*r.width/max(r.size)),int(64*r.height/max(r.size))),Image.LANCZOS) for r in g_]
    return [r.resize((max(1,int(r.width*k)),max(1,int(r.height*k))),Image.LANCZOS) for r in g_]
def ga(g,a):
    if a>=0.999: return g
    g=g.copy(); g.putalpha(g.getchannel("A").point(lambda v,a=a:int(v*max(0,a)))); return g
def lerp(a,b,q): return (a[0]+(b[0]-a[0])*q, a[1]+(b[1]-a[1])*q)
SR=48000
def mk_mix(T): return np.zeros((int(T*SR),2),np.float32)
def addarr(mix,a,t0,vol):
    i=int(t0*SR)
    if i<0: a=a[-i:]; i=0
    n=min(len(a),len(mix)-i)
    if n>0: mix[i:i+n]+=a[:n]*vol
def addp(mix,p,t0,vol): a,_=load_wav(p); addarr(mix,a,t0,vol)
def ping(mix,t0,f=2600,vol=0.12):
    n=int(0.35*SR); tt_=np.arange(n)/SR; x=np.sin(2*np.pi*f*tt_)*np.exp(-tt_/0.08)+0.4*np.sin(2*np.pi*f*1.5*tt_)*np.exp(-tt_/0.05); addarr(mix,np.stack([x,x],1),t0,vol)
def thump(mix,t0,vol=0.6,f=52):
    n=int(0.5*SR); tt_=np.arange(n)/SR; x=np.sin(2*np.pi*f*tt_*(1-0.3*tt_))*np.exp(-tt_/0.12); addarr(mix,np.stack([x,x],1),t0,vol)
def bgm_seg(T,T_PV,name):
    subprocess.run([FF,"-y","-loglevel","error","-ss",str(T_PV),"-t",str(T),"-i",L+r"\battle_assets\bgm_passion_red.mp3","-ac","2","-ar","48000",name])
    b,_=load_wav(name); return b
def make_cam(KF,T):
    def _raw(t):
        for (a,b) in zip(KF,KF[1:]):
            if a[0]<=t<=b[0]: q=ease2(seg(t,a[0],b[0])); return (a[1]+(b[1]-a[1])*q, a[2]+(b[2]-a[2])*q, a[3]+(b[3]-a[3])*q)
        return KF[-1][1:]
    tt=np.arange(-0.5,T+0.5,1/120); C=np.array([_raw(x) for x in tt]); C=np.stack([gaussian_filter(C[:,i],0.06*120,mode="nearest") for i in range(3)],1)
    return lambda t: tuple(C[min(max(int(round((t+0.5)*120)),0),len(C)-1)])
def ground_circle(cv,img,t,cx,rot_speed,alpha,glow_fn,k=0.9):
    c=img.rotate(-(t+6)*rot_speed,resample=Image.BICUBIC).resize((340,96),Image.LANCZOS)
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); lay.alpha_composite(ga(c,alpha),(int(cx-170),int(GY-48))); return glow_fn(cv,lay,k,8)


from PIL import ImageFont
from scipy import ndimage
random.seed(12)
T=10.8; IX0=600; T_PV=52.0; TIER="opus"
bgA=stage_for("opus")
S={n:claude(n,"idle") for n in ["idle","s3_2a_objection","s3_2b_argue","s3_2c_push","s3_1a_chant","c3_b_close","d2_c_smug"]}
ED=SCJ["extra_enemies_dir"]; ESC=SCJ["extra_enemies"]
def xen(n): return scl(crop(Image.open(os.path.join(ED,n+".png")).convert("RGBA")),M*ESC[n])
D={"ds_idle":ds("ds_idle"),"ds_hurt":ds("ds_hurt"),"gem_idle":xen("gem_idle"),"gem_hurt":xen("gem_hurt"),"grok_idle":xen("grok_idle"),"grok_hurt":xen("grok_hurt")}
EN={"gem":dict(x=1085,gy=GY-78,ph=0.9,dark=0.84),"grok":dict(x=1530,gy=GY-66,ph=2.1,dark=0.87),"ds":dict(x=1305,gy=GY+6,ph=0.0,dark=1.0)}
ORDER=["gem","grok","ds"]
RG=glyphset("opus",1.0); RGa=glyphset("opus",0.5); RGs=glyphset("opus",0.32)
CIfull=Image.open(L+r"\vfx\magic_circles\circle_opus.png").convert("RGBA")
CI=CIfull.resize((420,420),Image.LANCZOS); CIB=CIfull.resize((1300,1300),Image.LANCZOS)
GOLD=(255,214,120); GOLDG=(255,226,160); DARK=(70,44,8); WHITE=(255,252,240)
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
OPA=os.environ.get("OP_ASSETS",L+r"\vfx\opus_s32")
def _ldir(sub):
    d_=os.path.join(OPA,sub)
    return [Image.open(os.path.join(d_,f)).convert("RGBA") for f in sorted(os.listdir(d_)) if f.endswith(".png")] if os.path.isdir(d_) else []
FL_ASSET=_ldir("flowers"); NOTE_ASSET=_ldir("notes")
if os.path.exists(os.path.join(OPA,"op_turn.png")):
    _tp=Image.open(os.path.join(OPA,"op_turn.png")).convert("RGBA"); _tp=_tp.crop(_tp.getbbox()); S["op_turn"]=scl(_tp,M*SCJ["claude"].get("op_turn",0.72))
FSYM=r"C:\Windows\Fonts\seguisym.ttf"
def nimg(txt,size,col=GOLD,edge=DARK,sw=3):
    f=ImageFont.truetype(FSYM,size); bb=f.getbbox(txt,stroke_width=sw); w,h=bb[2]-bb[0]+8,bb[3]-bb[1]+8
    im=Image.new("RGBA",(w,h),(0,0,0,0)); ImageDraw.Draw(im).text((4-bb[0],4-bb[1]),txt,font=f,fill=col+(255,),stroke_width=sw,stroke_fill=edge+(255,)); return im
NOTES_S=[nimg(c_,34) for c_ in "♪♫♩♬"]; NOTE_M=nimg("♪",52,GOLDG); NOTE_B=nimg("♪",190,GOLDG,DARK,5); CHORD=nimg("♫",260,GOLDG,DARK,6)
def _fit(im,h): return im.resize((max(1,int(im.width*h/im.height)),h),Image.LANCZOS)
if NOTE_ASSET:
    NOTE_B=_fit(NOTE_ASSET[0],200); CHORD=_fit(NOTE_ASSET[1 % len(NOTE_ASSET)],270)
    NOTE_M=_fit(NOTE_ASSET[2 % len(NOTE_ASSET)],56); NOTES_S=[_fit(n_,40) for n_ in NOTE_ASSET]
NOTES_ST=[_fit(n_,h_) for n_ in (NOTE_ASSET or [nimg(c_,60) for c_ in "♪♫♩♬"]) for h_ in (38,54,72)]
# ---------------- timeline ----------------
TARG=0.30; EXP=(0.40,1.10); TCH=1.15; BLOOM=(2.25,3.85)
BIND0={"gem":3.30,"ds":3.50,"grok":3.70}; BDUR=0.55
TSTAFF=4.55; STF=(4.62,5.02)
C1,C2,C3=5.30,6.00,6.70; COINS=[(C1,"gem"),(C2,"ds"),(C3,"grok")]; FLIP=0.16; DROP=0.14
NAIL={n:c+FLIP+DROP for c,n in COINS}
C4=7.40; STREAM=(7.48,8.28); FINAL=8.34; TSMUG=9.25; TEND=10.10
CCX,CCY,RX,RY=1080,GY+14,880,236
CTRACK=[(0,"idle"),(TARG,"op_turn" if "op_turn" in S else "s3_2b_argue"),(TCH,"s3_1a_chant"),(TSTAFF,"s3_2c_push"),(C1-0.12,"s3_2a_objection"),(C2-0.12,"s3_2b_argue"),(C3-0.12,"s3_2a_objection"),(C4,"s3_2c_push"),(FINAL+0.12,"c3_b_close"),(TSMUG,"d2_c_smug"),(TEND,"idle")]
def cast_x(t):
    x=IX0
    for tc in (TARG,TSTAFF,C2-0.12):
        if t>=tc: x+=12*back_out(seg(t,tc,tc+0.15))*(1-ease2(seg(t,tc+0.45,tc+0.8)))
    return x
def origin(n,x): im=S[n]; return (x-im.width/2, GY-im.height+5)
def bookc(im):
    a=np.asarray(im).astype(int); r,g,b,al=[a[...,i] for i in range(4)]
    m=(al>200)&(r>60)&(r<130)&(g>30)&(g<80)&(b>15)&(b<60)&(r-b>35)
    lab,k=ndimage.label(ndimage.binary_closing(m,iterations=3)); sz=ndimage.sum(m,lab,range(1,k+1)); o=ndimage.find_objects(lab)[int(np.argmax(sz))]
    return (o[1].start+o[1].stop)/2,(o[0].start+o[0].stop)/2
def topmost_right(im):
    a=np.asarray(im)[...,3]>60; h,w=a.shape; ys,xs=np.nonzero(a[:,int(w*0.55):]); i=np.argmin(ys); return xs[i]+int(w*0.55), ys[i]
BK_CH=bookc(S["s3_1a_chant"]); BK_P=bookc(S["s3_2c_push"]); FING=topmost_right(S["s3_2a_objection"])
def at(n,pt,t): ox,oy=origin(n,cast_x(t)); return (ox+pt[0],oy+pt[1])
# ---------------- big circle ----------------
def circle_state(t):
    q=ease2(seg(t,*EXP)); cx=IX0+(CCX-IX0)*q; rx=60+(RX-60)*q; ry=18+(RY-18)*q
    fade=1-ease2(seg(t,FINAL+0.35,FINAL+1.3)); return cx,CCY,rx,ry,fade
RIM=[(i,RGa[i%len(RGa)]) for i in range(40)]
def draw_circle(cv,t):
    if t<EXP[0]: return cv
    cx,cy,rx,ry,fade=circle_state(t)
    if fade<=0.01: return cv
    boost=1+0.5*seg(t,C4,FINAL)+1.6*max(0,1-abs(t-FINAL)/0.25)
    c=CIB.rotate(-t*9,resample=Image.BILINEAR).resize((max(2,int(2*rx)),max(2,int(2*ry))),Image.BILINEAR)
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); lay.alpha_composite(ga(c,0.9*fade),(int(cx-rx),int(cy-ry)))
    d=ImageDraw.Draw(lay)
    for k,(s_,w_) in enumerate(((1.0,3),(0.72,2),(0.40,2))):
        d.ellipse([cx-rx*s_,cy-ry*s_,cx+rx*s_,cy+ry*s_],outline=GOLDG+(int(200*fade),),width=w_)
    for i,g in RIM:
        for (s_,dirn,off) in ((0.86,1,0),(0.56,-1,0.4)):
            if i%2 and s_<0.6: continue
            an=i*2*math.pi/40+dirn*t*0.35+off; x=cx+rx*s_*math.cos(an); y=cy+ry*s_*math.sin(an)
            g2=g.resize((max(1,int(g.width*0.8)),max(1,int(g.height*0.45)))) ; lay.alpha_composite(ga(g2,0.85*fade),(int(x-g2.width/2),int(y-g2.height/2)))
    if EXP[0]<=t<EXP[1]+0.2:   # expanding leading edge
        q=seg(t,EXP[0],EXP[1]+0.2); d.ellipse([cx-rx*1.03,cy-ry*1.03,cx+rx*1.03,cy+ry*1.03],outline=WHITE+(int(255*(1-q)),),width=max(1,int(8*(1-q))))
    return add_glow(cv,lay,0.7*boost,9)
# ---------------- rune flowers ----------------
def make_flower(size,seed):
    rr=random.Random(seed); n=rr.choice([5,6,7,8]); can=int(size*2.6); im=Image.new("RGBA",(can,can),(0,0,0,0)); c0=can/2; d=ImageDraw.Draw(im)
    if seed%2==0:   # petals built from rune glyphs
        for k in range(n):
            an=k*360/n+rr.uniform(-8,8); g=RG[(seed+k)%len(RG)]; g=g.resize((max(1,int(size*0.62)),max(1,int(size*0.62*g.height/g.width))),Image.LANCZOS).rotate(-an,resample=Image.BICUBIC,expand=True)
            r_=size*0.48; x=c0+r_*math.sin(math.radians(an)); y=c0-r_*math.cos(math.radians(an)); im.alpha_composite(g,(int(x-g.width/2),int(y-g.height/2)))
    else:           # leaf petals with a rune heart
        for k in range(n):
            an=math.radians(k*360/n+rr.uniform(-6,6)); L_=size*0.85; w_=size*0.26
            tip=(c0+L_*math.sin(an),c0-L_*math.cos(an)); sx,sy=math.cos(an),math.sin(an)
            mid=(c0+L_*0.5*math.sin(an),c0-L_*0.5*math.cos(an))
            d.polygon([(c0,c0),(mid[0]+sx*w_,mid[1]+sy*w_),tip,(mid[0]-sx*w_,mid[1]-sy*w_)],fill=GOLD+(235,),outline=DARK+(255,))
            d.line([(c0,c0),tip],fill=WHITE+(200,),width=1)
        g=RG[seed%len(RG)]; g=g.resize((int(size*0.55),int(size*0.55*g.height/g.width)),Image.LANCZOS); im.alpha_composite(g,(int(c0-g.width/2),int(c0-g.height/2)))
    d=ImageDraw.Draw(im); r_=size*0.16; d.ellipse([c0-r_,c0-r_,c0+r_,c0+r_],fill=WHITE+(255,),outline=DARK+(255,),width=2)
    return im.resize((can,int(can*0.62)),Image.LANCZOS)
FSPR=[make_flower(60,s) for s in range(14)]
if FL_ASSET:   # GPT-drawn rune flowers, normalised to the same footprint as the procedural ones
    FSPR=[]
    for im_ in FL_ASSET:
        w0=int(60*2.6); FSPR.append(im_.resize((w0,max(1,int(w0*im_.height/im_.width))),Image.LANCZOS))
_fc={}
def fspr(v,sc):
    k=(v,max(1,int(sc*24)))
    if k not in _fc: b=FSPR[v]; s=k[1]/24; _fc[k]=b.resize((max(1,int(b.width*s)),max(1,int(b.height*s))),Image.BILINEAR)
    return _fc[k]
FLOW=[]; rr=random.Random(31)
centers=[]
while len(centers)<46:
    u,v=rr.uniform(-1,1),rr.uniform(-1,1)
    if u*u+v*v<=0.92: centers.append((CCX+u*RX,CCY+v*RY))
for (ux,uy) in centers:
    for j in range(rr.randint(3,6)):
        x=ux+rr.gauss(0,34); y=uy+rr.gauss(0,12)
        if ((x-CCX)/RX)**2+((y-CCY)/RY)**2>0.97: continue
        dist=math.hypot((x-IX0)/RX,(y-GY)/RY)
        FLOW.append(dict(x=x,y=y,tb=BLOOM[0]+dist/1.75*(BLOOM[1]-BLOOM[0])+rr.uniform(0,0.12),v=rr.randrange(len(FSPR)),sc=rr.uniform(0.42,0.95),h=rr.uniform(6,40),ph=rr.uniform(0,6.28)))
FLOW.sort(key=lambda f_:f_["y"])
def band_of(y):
    if y<GY-78: return 0
    if y<GY+4: return 1
    return 2
def draw_flowers(lays,t):
    if t<BLOOM[0]: return
    fin=seg(t,FINAL,FINAL+0.12); glowk=1+0.6*seg(t,C4,FINAL)
    for f_ in FLOW:
        if t<f_["tb"]-0.12 or fin>=1: continue
        lay=lays[band_of(f_["y"])]; d=ImageDraw.Draw(lay)
        st=ease(seg(t,f_["tb"]-0.12,f_["tb"])); hs=f_["h"]*st; sw=2*math.sin(t*1.6+f_["ph"])
        top=(f_["x"]+sw,f_["y"]-hs)
        if hs>1: d.line([(f_["x"],f_["y"]),top],fill=DARK+(220,),width=4); d.line([(f_["x"],f_["y"]),top],fill=GOLD+(255,),width=2)
        b=back_out(seg(t,f_["tb"],f_["tb"]+0.24))
        if b<=0.02: continue
        s=f_["sc"]*b*(1-fin)*(1+0.12*math.sin(t*3+f_["ph"])*(t>C4)); g=fspr(f_["v"],s)
        lay.alpha_composite(g,(int(top[0]-g.width/2),int(top[1]-g.height/2)))
# ---------------- vines binding enemies ----------------
VINES={}
for n in ORDER:
    vs=[]
    for i in range(6):
        a0=i*2*math.pi/6+0.3; pts=[]
        for k in range(42):
            h=k/41; ang=a0+h*1.35*2*math.pi; r=(80-38*h); pts.append((h,ang,r))
        vs.append(pts)
    VINES[n]=vs
def vine_growth(n,t): return ease(seg(t,BIND0[n],BIND0[n]+BDUR))
def en_x(n,t):
    x=EN[n]["x"]
    if BIND0[n]+0.2<=t<NAIL[n]: x+=1.8*math.sin(t*55+len(n))
    if t>=FINAL: x+=46*ease(seg(t,FINAL,FINAL+0.2))*(1-ease2(seg(t,TEND-0.2,T-0.1)))
    return x
def en_c(n,t): return (en_x(n,t)-10,EN[n]["gy"]-145)
def draw_vines(lay_back,lay_front,glb,glf,n,t):
    g_=vine_growth(n,t)
    if g_<=0 or t>=FINAL+0.12: return
    tight=1-0.16*ease2(seg(t,NAIL[n],NAIL[n]+0.15))-0.08*seg(t,C4,FINAL)
    ex=EN[n]["x"]-8; gy=EN[n]["gy"]; Ht=265
    db=ImageDraw.Draw(lay_back); dfr=ImageDraw.Draw(lay_front)
    for vi,pts in enumerate(VINES[n]):
        P=[]
        for (h,ang,r) in pts:
            if h>g_: break
            P.append((ex+r*tight*math.cos(ang+0.25*t), gy-Ht*h+r*tight*0.26*math.sin(ang+0.25*t), math.sin(ang+0.25*t), h))
        for k in range(1,len(P)):
            a,b=P[k-1],P[k]; dd=dfr if b[2]>0 else db; w=max(2,int(6*(1-b[3])+2))
            dd.line([a[:2],b[:2]],fill=DARK+(230,),width=w+3); dd.line([a[:2],b[:2]],fill=GOLD+(255,),width=w)
            if k%7==0:
                gg=RGs[(vi*5+k)%len(RGs)]; (glf if b[2]>0 else glb).alpha_composite(gg,(int(b[0]-gg.width/2),int(b[1]-gg.height/2)))
            if k%5==0:   # thorns
                dd.line([b[:2],(b[0]+7*math.cos(k),b[1]-9)],fill=GOLD+(255,),width=2)
        if P and g_<1: x,y=P[-1][:2]; dfr.ellipse([x-5,y-5,x+5,y+5],fill=WHITE+(255,))
        if g_>=1 and P:   # bud at the tip
            x,y=P[-1][:2]; s=0.35+0.05*math.sin(t*4+vi); fg=fspr(vi%len(FSPR),s); (glf).alpha_composite(fg,(int(x-fg.width/2),int(y-fg.height/2)))
# ---------------- musical staff + notes ----------------
def bez(p0,p1,p2,s): return ((1-s)**2*p0[0]+2*(1-s)*s*p1[0]+s*s*p2[0],(1-s)**2*p0[1]+2*(1-s)*s*p1[1]+s*s*p2[1])
SP0=None
def staff_pts(t):
    b=at("s3_2c_push",BK_P,TSTAFF+0.1); return b,(980,150),(1720,250)
def staff_xy(s,line,t):
    p0,p1,p2=staff_pts(t); x,y=bez(p0,p1,p2,s); x2,y2=bez(p0,p1,p2,min(1,s+0.01)); dx,dy=x2-x,y2-y; Ln=math.hypot(dx,dy)+1e-6; nx,ny=-dy/Ln,dx/Ln
    sp=10*(0.4+0.6*s); return (x+nx*(line-2)*sp, y+ny*(line-2)*sp+3*math.sin(t*2.2+s*8))
def s_for_x(xt):
    p0,p1,p2=staff_pts(0); best=min(np.linspace(0,1,400),key=lambda s:abs(bez(p0,p1,p2,s)[0]-xt)); return float(best)
COIN_S={n:s_for_x(EN[n]["x"]) for n in ORDER}
SNOTES=[]; rr=random.Random(9)
for i in range(14):
    s=0.18+i*0.058
    if any(abs(s-cs)<0.03 for cs in COIN_S.values()): continue
    SNOTES.append(dict(s=s,line=rr.choice([0.5,1,1.5,2,2.5,3,3.5]),g=NOTES_S[rr.randrange(len(NOTES_S))],tb=STF[0]+0.1+i*0.035))
def draw_staff(lay,gl,t):
    if t<STF[0] or t>=FINAL+0.15: return
    un=ease(seg(t,*STF)); fade=1-seg(t,FINAL,FINAL+0.15); d=ImageDraw.Draw(lay)
    for ln in range(5):
        P=[staff_xy(s,ln,t) for s in np.linspace(0,un,40)]
        if len(P)>1: d.line(P,fill=DARK+(int(160*fade),),width=4); d.line(P,fill=GOLDG+(int(235*fade),),width=2)
    if un<1: x,y=staff_xy(un,2,t); d.ellipse([x-7,y-7,x+7,y+7],fill=WHITE+(255,))
    rain=0
    for nt in SNOTES:
        if t<nt["tb"]: continue
        x,y=staff_xy(nt["s"],nt["line"],t); pop=1+0.6*math.exp(-(t-nt["tb"])/0.07)
        if t>=C4: continue
        g=nt["g"] if pop<1.05 else nt["g"].resize((int(nt["g"].width*pop),int(nt["g"].height*pop)))
        gl.alpha_composite(ga(g,fade),(int(x-g.width/2),int(y-g.height/2)))
    for (c,n) in COINS:   # coin notes waiting on the staff (bigger, pulsing)
        if t<STF[0]+0.25 or t>=c: continue
        x,y=staff_xy(COIN_S[n],1.5,t); pul=1+0.1*math.sin(t*9)+0.35*max(0,1-abs(t-(c-0.1))/0.1)
        g=NOTE_M.resize((int(NOTE_M.width*pul),int(NOTE_M.height*pul))); gl.alpha_composite(g,(int(x-g.width/2),int(y-g.height/2)))
def nail_pos(n,t):
    c=[cc for cc,nn in COINS if nn==n][0]; x0,y0=staff_xy(COIN_S[n],1.5,c); ex,ey=en_x(n,t)-6, EN[n]["gy"]-118
    if t<c+FLIP:
        q=ease2(seg(t,c,c+FLIP)); return (x0,y0-40*q), 0.28+0.72*q, 180*q, 1
    if t<c+FLIP+DROP:
        q=seg(t,c+FLIP,c+FLIP+DROP)**2; return (x0+(ex-x0)*q, (y0-40)+(ey-(y0-40))*q), 1.0, 180, 2
    return (ex,ey),1.0,180,3
def draw_nails(lay,gl,t):
    d=ImageDraw.Draw(lay)
    for (c,n) in COINS:
        if t<c or t>=FINAL+0.12: continue
        (x,y),sc,rot,ph=nail_pos(n,t)
        g=NOTE_B.resize((max(1,int(NOTE_B.width*sc)),max(1,int(NOTE_B.height*sc))),Image.LANCZOS).rotate(rot,resample=Image.BICUBIC,expand=True)
        if ph==2:
            for k in range(1,5): d.line([(x,y-k*26),(x,y-k*26-20)],fill=GOLDG+(int(200*(1-k/5)),),width=3)
        if ph==3:
            gy=EN[n]["gy"]; pul=0.6+0.4*math.sin(t*7+len(n)); d.line([(x+2,y+60),(x+2,gy+6)],fill=WHITE+(int(220*pul),),width=4)
            r_=60+6*math.sin(t*5); d.ellipse([x-r_,gy-r_*0.25,x+r_,gy+r_*0.25],outline=GOLDG+(int(200*pul),),width=3)
        gl.alpha_composite(g,(int(x-g.width/2),int(y-g.height/2)))
# ---------------- enemies ----------------
def dlevel(n,t): return min(3,int(t>=BIND0[n]+BDUR*0.6)+int(t>=NAIL[n])+int(t>=FINAL))
def en_img(n,t):
    e=EN[n]; hurt=BIND0[n]+0.25<=t<TEND-0.2
    im=D[n+"_hurt"] if hurt else breathe(D[n+"_idle"],t+T_PV+e["ph"],2.35+0.2*e["ph"],1.7+e["ph"])
    if e["dark"]<1: im=Image.merge("RGBA",[ch.point(lambda v,dk=e["dark"]:int(v*dk)) if i<3 else ch for i,ch in enumerate(im.split())])
    im=corrupt_sprite(im,t,dlevel(n,t),TIER,seed=len(n))
    fk=max([0.95*(1-seg(t,h,h+0.12)) for h in (NAIL[n],FINAL) if h<=t<h+0.12]+[0.45*(1-seg(t,h,h+0.05)) for h in STRHIT[n] if h<=t<h+0.05]+[0.4*(1-seg(t,BIND0[n]+0.25,BIND0[n]+0.33)) if BIND0[n]+0.25<=t<BIND0[n]+0.33 else 0])
    return flashed(im,fk) if fk>0 else im
def burst(d,x,y,p,big=1.0):
    a=int(255*(1-p)**1.2)
    for rr_,wd in ((30+170*big*ease(p),10),(18+100*big*ease(p),6)): d.ellipse([x-rr_,y-rr_*0.8,x+rr_,y+rr_*0.8],outline=GOLDG+(a,),width=max(1,int(wd*(1-p))))
    rc=60*big*(1-p)**2; d.ellipse([x-rc,y-rc,x+rc,y+rc],fill=WHITE+(a,))
    for k in range(14):
        an=k*0.449; r0=30+110*big*ease(p); r1=r0+60*(1-p); d.line([(x+math.cos(an)*r0,y+math.sin(an)*r0*0.8),(x+math.cos(an)*r1,y+math.sin(an)*r1*0.8)],fill=(255,236,190,a),width=3)
PETALS=[]; rr=random.Random(5)
for f_ in FLOW[::2]:
    PETALS.append(dict(x=f_["x"],y=f_["y"]-f_["h"],vx=rr.uniform(-40,40),vy=rr.uniform(-260,-120),g=RGs[rr.randrange(len(RGs))],life=rr.uniform(0.9,1.6),rot=rr.uniform(-90,90)))
# ---------------- movement: the note stream ----------------
STRM=[]; rr=random.Random(41)
for i in range(120):
    tg=ORDER[i%3]; t0=STREAM[0]+(STREAM[1]-STREAM[0]-0.22)*(i/119)+rr.uniform(-0.02,0.02)
    STRM.append(dict(t0=t0,fl=rr.uniform(0.20,0.30),tg=tg,oy=rr.uniform(-90,60),up=rr.uniform(80,260),wob=rr.uniform(-30,30),g=NOTES_ST[rr.randrange(len(NOTES_ST))],rot=rr.uniform(-25,25)))
STRHIT={n:[s["t0"]+s["fl"] for s in STRM if s["tg"]==n] for n in ORDER}
def stream_src(t): return at("s3_2c_push",BK_P,t)
def draw_stream(lay,gl,t):
    if not (STREAM[0]-0.05<=t<FINAL+0.1): return
    d=ImageDraw.Draw(lay); bx,by=stream_src(t)
    grow=ease(seg(t,STREAM[0]-0.05,STREAM[0]+0.25)); fade=1-seg(t,FINAL-0.05,FINAL+0.1)
    for k,n in enumerate(ORDER):   # three flowing staff ribbons, one per enemy
        cx,cy=en_c(n,t); ctl=((bx+cx)/2,min(by,cy)-170-50*k)
        for ln in range(5):
            P=[]
            for s in np.linspace(0,grow,34):
                x,y=bez((bx,by),ctl,(cx,cy),s); P.append((x,y+(ln-2)*7*(0.3+0.7*s)+6*math.sin(t*14-s*16+k)))
            if len(P)>1: d.line(P,fill=DARK+(int(140*fade),),width=3); d.line(P,fill=GOLDG+(int(220*fade),),width=1)
    for s in STRM:
        if s["t0"]<=t<s["t0"]+s["fl"]:
            p=seg(t,s["t0"],s["t0"]+s["fl"]); sx,sy=stream_src(s["t0"]); cx,cy=en_c(s["tg"],t); cy+=s["oy"]*0.5
            x,y=bez((sx,sy),((sx+cx)/2+s["wob"],min(sy,cy)-s["up"]),(cx,cy),ease(p))
            g=s["g"].rotate(s["rot"]+40*p,resample=Image.BICUBIC,expand=True); gl.alpha_composite(g,(int(x-g.width/2),int(y-g.height/2)))
    if t<FINAL:   # glowing book mouth
        pul=0.75+0.25*math.sin(t*38)
        for rr_,aa in ((60,60),(36,130),(18,230)): d.ellipse([bx-rr_*pul,by-rr_*pul*0.8,bx+rr_*pul,by+rr_*pul*0.8],fill=GOLDG+(int(aa*grow),))
# ---------------- frame ----------------
def frame(t):
    cx_=cast_x(t)
    dom=ease2(seg(t,EXP[0],EXP[1]))*(1-ease2(seg(t,FINAL+0.4,TEND)))
    clo=ease2(seg(t,TCH,TCH+0.35))*(1-ease2(seg(t,BLOOM[0]+0.2,BLOOM[0]+1.0)))
    bg=bgA.frame(t+T_PV).convert("RGB")
    bg=Image.blend(bg,ImageOps.grayscale(bg).convert("RGB"),0.45*dom)
    bg=ImageEnhance.Brightness(bg).enhance(1-0.5*dom-0.2*clo)
    if dom>0.01:
        a=np.asarray(bg).astype(np.float32)+np.array([60,42,10])*0.22*dom; bg=Image.fromarray(a.clip(0,255).astype(np.uint8))
    cv=bg.convert("RGBA")
    if clo>0.01:   # spotlight behind her during the chant close-up
        sp=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(sp).ellipse([cx_-170,GY-360,cx_+170,GY+10],fill=GOLDG+(int(70*clo),)); cv=add_glow(cv,sp.filter(ImageFilter.GaussianBlur(40)),0.8,4)
    for n in ORDER: shadow(cv,en_x(n,t),110 if n=="ds" else 100,EN[n]["gy"])
    shadow(cv,cx_,96)
    small=1-ease2(seg(t,EXP[0],EXP[1]))
    if small>0.02: cv=ground_circle(cv,CI,t,cx_,25,small,add_glow,0.9)
    cv=draw_circle(cv,t)
    FL=[Image.new("RGBA",(W,H),(0,0,0,0)) for _ in range(3)]; draw_flowers(FL,t)
    VB={n:(Image.new("RGBA",(W,H),(0,0,0,0)),Image.new("RGBA",(W,H),(0,0,0,0)),Image.new("RGBA",(W,H),(0,0,0,0)),Image.new("RGBA",(W,H),(0,0,0,0))) for n in ORDER}
    for n in ORDER: draw_vines(VB[n][0],VB[n][1],VB[n][2],VB[n][3],n,t)
    def comp_lay(cv,l,k=0.45): 
        if l.getbbox(): cv=add_glow(cv,l,k,6); cv.alpha_composite(l)
        return cv
    cv=comp_lay(cv,FL[0])
    for n in ["gem","grok"]:
        cv=comp_lay(cv,VB[n][0],0.4); cv.alpha_composite(VB[n][2])
        put(cv,en_img(n,t),en_x(n,t),EN[n]["gy"]); cv=corrupt_glyphs(cv,t,dlevel(n,t),TIER,en_x(n,t)-10,EN[n]["gy"]-145,RGs,seed=len(n))
        cv=comp_lay(cv,VB[n][1],0.4); cv.alpha_composite(VB[n][3])
    cv=comp_lay(cv,FL[1])
    cv=tier_aura(cv,t+T_PV,cx_,TIER,RGa,False)
    im=blend_pose(CTRACK,t,"c"); fk=max([0.8*(1-seg(t,tc,tc+0.07)) for tc,_ in CTRACK[1:] if tc<=t<tc+0.07]+[0])
    put(cv,flashed(im,fk),cx_)
    cv=tier_aura(cv,t+T_PV,cx_,TIER,RGa,True)
    cv=comp_lay(cv,VB["ds"][0],0.4); cv.alpha_composite(VB["ds"][2])
    put(cv,en_img("ds",t),en_x("ds",t),EN["ds"]["gy"]); cv=corrupt_glyphs(cv,t,dlevel("ds",t),TIER,en_x("ds",t)-10,EN["ds"]["gy"]-145,RGs,seed=2)
    cv=comp_lay(cv,VB["ds"][1],0.4); cv.alpha_composite(VB["ds"][3])
    cv=comp_lay(cv,FL[2])
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay); gl=Image.new("RGBA",(W,H),(0,0,0,0))
    # chant: notes + runes drifting up from the open book
    if TCH<=t<TSTAFF:
        bx,by=at("s3_1a_chant",BK_CH,t)
        for i in range(10):
            ph=((t-TCH)*0.7+i/10)%1; x=bx+30*math.sin(i*2.1+t*1.5)+20*ph*math.cos(i); y=by-10-150*ph
            g=NOTES_S[i%4] if i%2 else RGs[i%len(RGs)]; gl.alpha_composite(ga(g,math.sin(math.pi*ph)*0.95),(int(x-g.width/2),int(y-g.height/2)))
        r_=24+6*math.sin(t*12); d.ellipse([bx-r_,by-r_*0.7,bx+r_,by+r_*0.7],fill=GOLDG+(70,))
    if TARG<=t<EXP[0]+0.3:   # slam of the book that unleashes the circle
        q=seg(t,TARG,EXP[0]+0.3); r_=20+120*ease(q); d.ellipse([cx_-r_,GY-r_*0.28,cx_+r_,GY+r_*0.28],outline=WHITE+(int(255*(1-q)),),width=4)
    # bloom front ring
    if BLOOM[0]<=t<BLOOM[1]+0.2:
        q=seg(t,BLOOM[0],BLOOM[1]+0.2); rx=40+(RX*1.85)*ease(q); ry=rx*RY/RX
        d.ellipse([IX0-rx,GY-ry,IX0+rx,GY+ry],outline=GOLDG+(int(140*(1-q)),),width=3)
    draw_staff(lay,gl,t); draw_nails(lay,gl,t)
    for (c,n) in COINS:
        h=NAIL[n]
        if h<=t<h+0.5: x,y=en_c(n,t); burst(d,x,y,seg(t,h,h+0.5),0.9)
        if c-0.12<=t<c+0.15:   # conductor cue
            fx,fy=at("s3_2a_objection",FING,t) if CTRACK and c!=C2 else at("s3_2b_argue",(S["s3_2b_argue"].width*0.92,S["s3_2b_argue"].height*0.42),t)
            q=seg(t,c-0.12,c+0.15); r_=6+30*q; d.ellipse([fx-r_,fy-r_,fx+r_,fy+r_],outline=WHITE+(int(255*(1-q)),),width=3)
    draw_stream(lay,gl,t)
    for n in ORDER:
        for h in STRHIT[n]:
            if h<=t<h+0.16:
                x,y=en_c(n,t); p=seg(t,h,h+0.16); oy=random.Random(int(h*997)).uniform(-70,40); r_=6+26*ease(p)
                d.ellipse([x-r_,y+oy-r_*0.8,x+r_,y+oy+r_*0.8],outline=GOLDG+(int(230*(1-p)),),width=2)
    if FINAL<=t<FINAL+1.2:   # grand finale: pillars, burst, petals
        p=seg(t,FINAL,FINAL+0.9)
        for n in ORDER:
            x,y=en_c(n,t); w_=80*(1-seg(t,FINAL,FINAL+0.4)); d.rectangle([x-w_/2,0,x+w_/2,EN[n]["gy"]+20],fill=WHITE+(int(220*(1-seg(t,FINAL,FINAL+0.4))),))
            burst(d,x,y,seg(t,FINAL,FINAL+0.6),1.5)
        for k,(lag,wd) in enumerate(((0,16),(0.1,8),(0.22,4))):
            q=ease(max(0,p-lag)/(1-lag)); rx=RX*(0.3+1.1*q); ry=rx*RY/RX; d.ellipse([CCX-rx,CCY-ry,CCX+rx,CCY+ry],outline=(WHITE if k==1 else GOLDG)+(int(240*(1-q)),),width=max(1,int(wd*(1-q))))
        if t<FINAL+0.5:
            q=seg(t,FINAL-0.05,FINAL+0.5); g=CHORD.resize((int(CHORD.width*(0.8+0.5*q)),int(CHORD.height*(0.8+0.5*q)))); gl.alpha_composite(ga(g,1-q),(int(1250-g.width/2),int(330-g.height/2)))
    if FINAL<=t<FINAL+1.7:
        for pt in PETALS:
            q=t-FINAL
            if q<pt["life"]: gl.alpha_composite(ga(pt["g"],1-q/pt["life"]),(int(pt["x"]+pt["vx"]*q),int(pt["y"]+pt["vy"]*q+40*q*q)))
    cv=add_glow(cv,lay,0.6,7); cv.alpha_composite(lay); cv=add_glow(cv,gl,0.35,6); cv.alpha_composite(gl)
    z,cxx,cyy=cam(t)
    sh=0
    if EXP[1]-0.05<=t<EXP[1]+0.3: sh+=4*math.exp(-(t-EXP[1]+0.05)/0.08)
    for n in ORDER:
        h=NAIL[n]
        if 0<=t-h<0.35: sh+=7*math.exp(-(t-h)/0.08)
        b=BIND0[n]+0.25
        if 0<=t-b<0.2: sh+=2*math.exp(-(t-b)/0.06)
    if C4<=t<FINAL: sh+=1.5*seg(t,C4,FINAL)
    sh+=sum(0.6*math.exp(-(t-h)/0.04) for n in ORDER for h in STRHIT[n] if 0<=t-h<0.12)
    if FINAL<=t<FINAL+0.8: sh+=14*math.exp(-(t-FINAL)/0.15)
    out=camera(cv,z,cxx,cyy,min(sh,14))
    if FINAL<=t<FINAL+0.14: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,246,226)),0.7*(1-seg(t,FINAL,FINAL+0.14)))
    if EXP[1]-0.05<=t<EXP[1]+0.05: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,246,226)),0.25*(1-seg(t,EXP[1]-0.05,EXP[1]+0.05)))
    return out
def _cx(a,b,w): return a*(1-w)+b*w
KF=[(0,1.0,960,GY-190),(TARG,1.0,960,GY-190),(EXP[1],1.0,980,GY-170),(TCH,1.04,IX0+80,GY-200),(TCH+0.45,1.80,IX0+15,GY-205),(BLOOM[0],1.86,IX0+15,GY-208),
    (2.9,1.42,IX0+260,GY-185),(BLOOM[1],1.0,960,GY-170),(4.25,1.06,1180,GY-185),(TSTAFF,1.0,1000,GY-230),(STF[1],1.0,1020,GY-235),
    (C1+0.32,1.20,_cx(IX0,1085,0.68),GY-215),(C2-0.12,1.06,1120,GY-225),(C2+0.32,1.20,_cx(IX0,1305,0.7),GY-205),(C3-0.12,1.06,1180,GY-220),(C3+0.32,1.20,_cx(IX0,1530,0.72),GY-210),
    (C4,1.02,1000,GY-200),(STREAM[0]+0.3,1.12,_cx(IX0,1305,0.5),GY-215),(FINAL-0.05,1.08,1080,GY-210),(FINAL+0.15,1.16,1150,GY-195),(FINAL+0.8,1.10,1120,GY-195),(TEND,1.0,960,GY-190),(T,1.0,960,GY-190)]
cam=make_cam(KF,T)
mix=mk_mix(T)
def bell(t0,f,vol=0.12,dec=0.9):
    n=int(dec*1.8*SR); tt=np.arange(n)/SR
    x=(np.sin(2*np.pi*f*tt)+0.5*np.sin(2*np.pi*2*f*tt)*np.exp(-tt/0.3)+0.25*np.sin(2*np.pi*3.01*f*tt)*np.exp(-tt/0.15))*np.exp(-tt/dec)*(1-np.exp(-tt/0.004))
    addarr(mix,np.stack([x,x],1),t0,vol)
addp(mix,XD+r"\xd_s3_open.wav",TARG,0.5)
rev,_=load_wav(XD+r"\xd_s3_burst.wav"); rev=rev[::-1].copy(); pk=int(np.argmax(np.abs(rev).max(1))); addarr(mix,rev,EXP[1]-pk/SR,0.55); thump(mix,EXP[1],0.6,55)
n_=int((BLOOM[0]+0.4-TCH)*SR); tt=np.arange(n_)/SR; env=np.clip(tt/0.4,0,1)*np.clip((tt[-1]-tt)/0.5,0,1)
pad=sum(np.sin(2*np.pi*f*tt)*a for f,a in ((220,1),(329.6,0.7),(440,0.5),(659.3,0.25)))*env*0.06; addarr(mix,np.stack([pad,pad],1),TCH,1.0)
addp(mix,XD+r"\xd_s2_sparkle.wav",TCH,0.35)
for k,f in enumerate([523,587,659,784,880,1047,1175,1319,1568,1760]): bell(BLOOM[0]+k*0.16,f,0.05,0.5)
for n in ORDER: addp(mix,XD+r"\xd_s1_slash.wav",BIND0[n]+0.2,0.35); thump(mix,BIND0[n]+0.25,0.4,80)
addp(mix,XD+r"\xd_s2_sparkle.wav",STF[0],0.3)
for i,nt in enumerate(SNOTES): bell(nt["tb"],[784,880,1047,1175,1319][i%5],0.03,0.3)
for (c,n),f in zip(COINS,(523.3,659.3,784.0)):
    bell(c,f,0.14,1.1); bell(NAIL[n],f/2,0.12,0.8); addp(mix,XD+r"\xd_s2_hit.wav",NAIL[n],0.7); thump(mix,NAIL[n],0.6,70)
addp(mix,XD+r"\xd_s2_cast.wav",C4,0.45); addp(mix,XD+r"\xd_s2_rapid.wav",STREAM[0],0.5); addp(mix,XD+r"\xd_s2_rapid.wav",STREAM[0]+0.4,0.45)
for i,h in enumerate(sorted(sum(STRHIT.values(),[]))[::4]): bell(h,[1047,1175,1319,1568,1760][i%5],0.025,0.25)
for f in (261.6,329.6,392.0,523.3,659.3): bell(FINAL,f,0.10,1.6)
addp(mix,XD+r"\xd_s3_burst.wav",FINAL-0.01,1.0); thump(mix,FINAL,0.9,44); addp(mix,XD+r"\xd_s2_hit.wav",FINAL+0.03,0.6); addp(mix,XD+r"\xd_s2_sparkle.wav",FINAL+0.4,0.35)
b=bgm_seg(T,T_PV,"bgm_seg12.wav"); n=min(len(b),len(mix)); b=b[:n]; tt_=np.arange(n)/SR
vol=0.4-0.18*np.clip((tt_-TCH)/0.3,0,1)*(tt_<BLOOM[0]+0.6)-0.2*((tt_>=FINAL-0.3)&(tt_<FINAL))
mix[:n]+=b*vol[:,None]
if os.environ.get("RENDER","1")=="1":
    keys=[int(x*30) for x in (0.6,1.0,1.7,2.4,2.9,3.4,3.9,4.9,5.6,6.3,7.0,7.6,7.9,8.15,8.36,8.7,9.4,10.4)]
    kf=render(frame,T,"pv_shot12_s32_opus_1080p.mp4",mix,keys=keys); sheet(kf,"pv_shot12_s32_opus_sheet.jpg",cols=6)
