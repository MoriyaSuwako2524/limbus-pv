
from limbuspv.battle import *
from limbuspv.paths import config
from scipy import ndimage
SFXD=L+r"\battle_assets\sfx_recorded"; XD=SFXD+r"\don_magicalgirl"
random.seed(9)
T=float(os.environ.get("T_OVR","4.5")); IX0,DX0=650,1270; T_PV=25.0
bgA=ChaplainBG("Battle_The_Chaplain_1_BG.png")
S={n:claude(n,"idle") for n in ["idle","sp_ctx_a_compress","sp_ctx_b_release"]}
_op=Image.open(os.environ.get("OPEN_PATH",os.path.join(CH,"sp_ctx_a_open.png"))).convert("RGBA"); _op=_op.crop(_op.getbbox()); S["sp_ctx_a_open"]=scl(_op,M*SCJ["claude"].get("sp_ctx_a_open",SCJ["claude"]["sp_ctx_a_compress"]))
D={n:ds(n) for n in ["ds_idle","ds_guard"]}
RD=L+r"\vfx\runes\sonnet\glow"; RG=[Image.open(os.path.join(RD,f)).convert("RGBA") for f in sorted(os.listdir(RD))[:14]]
RG=[r.crop(r.getbbox()) for r in RG]; RG=[r.resize((int(64*r.width/max(r.size)),int(64*r.height/max(r.size))),Image.LANCZOS) for r in RG]
RGs=[r.resize((max(1,int(r.width*0.32)),max(1,int(r.height*0.32))),Image.LANCZOS) for r in RG]
CI=Image.open(L+r"\vfx\magic_circles\circle_sonnet.png").convert("RGBA").resize((420,420),Image.LANCZOS)
TA=0.35; SUCK=(0.40,2.05); FRZ=2.05; IGN=2.22; HOLD=2.05; REL=2.50; WAVE=(2.50,3.30); BUFF=(2.70,3.70); TEND=3.55
hits=[]; BOOM=REL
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
SCRIPT=[make_script(i) for i in range(40)]
def add_glow(cv,lay,strength=1.0,blur=10):
    a=np.asarray(lay).astype(np.float32); rgb=a[...,:3]*(a[...,3:]/255)
    g=np.stack([gaussian_filter(rgb[...,c],blur) for c in range(3)],-1)
    base=np.asarray(cv.convert("RGBA")).astype(np.float32); base[...,:3]+=(rgb*0.9+g*1.6)*strength
    return Image.fromarray(np.clip(base,0,255).astype(np.uint8))

def _bbox_book(im):
    a=np.asarray(im).astype(int); r,g,b,al=[a[...,i] for i in range(4)]
    m=(al>200)&(r>60)&(r<120)&(g>30)&(g<75)&(b>15)&(b<55)&(r-b>35)
    lab,k=ndimage.label(ndimage.binary_closing(m,iterations=3)); sz=ndimage.sum(m,lab,range(1,k+1)); o=ndimage.find_objects(lab)[int(np.argmax(sz))]
    return (o[1].start+o[1].stop)/2,(o[0].start+o[0].stop)/2
def cast_x(t):
    x=IX0
    if t>=REL: x+=26*back_out(seg(t,REL,REL+0.18))
    if t>=TEND: x=IX0+(x-IX0)*(1-ease2(seg(t,TEND,TEND+0.5)))
    return x
def chest(t):
    im=S["sp_ctx_a_compress"]; bx,by=_bbox_book(im); return (cast_x(t)-im.width/2+bx, GY-im.height+5+by)
def palm(t):
    im=S["sp_ctx_b_release"]; return (cast_x(t)+im.width/2-12, GY-im.height*0.72)
def ds_x(t):
    wave_hit=REL+0.26
    return DX0+46*ease(seg(t,wave_hit,wave_hit+0.2))*(1-ease2(seg(t,3.5,4.1)))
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

# --- particles sucked in (page scraps, script strokes, glowing runes) ---
PARTS=[]
rr=random.Random(4)
for i in range(110):
    kind=rr.choice(["rune","rune","script","scrap"]); t0=rr.uniform(SUCK[0]-0.1,SUCK[1]-0.45); dur=rr.uniform(0.55,1.0)
    ang=rr.uniform(0,6.283); rad=rr.uniform(380,980); spin=rr.choice([-1,1])*rr.uniform(1.2,2.4)
    PARTS.append(dict(k=kind,t0=t0,dur=dur,ang=ang,rad=rad,spin=spin,g=rr.randint(0,99),w=rr.randint(10,22)))
SHARD=[(rr.uniform(0,6.283),rr.uniform(320,760),rr.randint(0,99),rr.choice(["rune","scrap","script"])) for _ in range(46)]
MOTES=[(rr.uniform(-70,70),rr.uniform(0,1),rr.uniform(0.7,1.3),rr.uniform(1.2,2.6)) for _ in range(34)]
def pimg(kind,g,w,sc=1.0):
    if kind=="rune": im=RGs[g%len(RGs)]
    elif kind=="script":
        s_=SCRIPT[g%len(SCRIPT)]; im=Image.new("RGBA",s_.size,(255,214,170,0)); im.putalpha(s_.getchannel("A"))
    else:
        im=Image.new("RGBA",(w,int(w*0.7)),(0,0,0,0)); ImageDraw.Draw(im).rectangle([0,0,w-1,int(w*0.7)-1],fill=(236,226,200,230),outline=(201,164,92,255))
    if sc!=1.0: im=im.resize((max(1,int(im.width*sc)),max(1,int(im.height*sc))),Image.BILINEAR)
    return im
def ptime(t):
    if t<FRZ: return t
    if t<IGN: return FRZ
    return FRZ+(t-IGN)*7.0
_ct=np.arange(-0.5,T+0.5,1/240); _sp=np.array([(0 if FRZ<=x<IGN else (-4.5 if x>=IGN else 1+3*ease2(seg(x,*SUCK)))) for x in _ct])
_ang=np.cumsum(_sp)/240*25
def circ_ang(t): return -float(_ang[min(max(int((t+0.5)*240),0),len(_ang)-1)])-12*25
def frame(t):
    suckp=seg(t,*SUCK)
    dim=(0.25*ease(seg(t,TA,TA+0.4))+0.25*ease2(suckp))*(1-ease2(seg(t,REL,REL+0.5)))+0.12*(1-ease2(seg(t,REL+0.3,4.0)))*(t>=REL)
    bg=bgA.frame(t+T_PV).convert("RGB")
    if t<REL+0.4:   # slight desaturation while context is being compressed
        k=0.45*ease2(suckp)*(1-seg(t,REL,REL+0.4)); bg=Image.blend(bg,ImageOps.grayscale(bg).convert("RGB"),k)
    cv=ImageEnhance.Brightness(bg).enhance(1-dim).convert("RGBA")
    cx_=cast_x(t); dx=ds_x(t); chx,chy=chest(t)
    shadow(cv,cx_,96); shadow(cv,dx,110)
    # ground circle: brightens during compression, flares on release, settles bright (buff)
    k=0.8+0.6*ease2(suckp)*(t<REL)+1.2*(1-seg(t,REL,REL+0.5))*(t>=REL)+0.5*seg(t,REL,REL+0.5)*(t>=REL)*(1-seg(t,3.6,4.4))
    c=CI.rotate(circ_ang(t),resample=Image.BICUBIC).resize((340,96),Image.LANCZOS)
    if IGN<=t<IGN+0.3: k+=2.2*(1-seg(t,IGN,IGN+0.3))
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); lay.alpha_composite(c,(int(cx_-170),int(GY-48))); cv=add_glow(cv,lay,0.9*k,8)
    # floor shockwave (under characters)
    if WAVE[0]<=t<WAVE[1]:
        p=seg(t,*WAVE); fw=Image.new("RGBA",(W,H),(0,0,0,0)); fd=ImageDraw.Draw(fw)
        for (lag,wd,col) in ((0,10,(255,214,170)),(0.08,5,(217,119,87)),(0.16,3,(255,240,225))):
            q=ease(max(p-lag,0)/(1-lag)); rx=40+1150*q; ry=12+300*q; a_=int(235*(1-q)**1.2)
            fd.ellipse([cx_-rx,GY-ry,cx_+rx,GY+ry],outline=col+(a_,),width=max(1,int(wd*(1-q)+1)))
        cv=add_glow(cv,fw,0.8,6)
    if BUFF[0]<=t<4.4:
        k_=seg(t,BUFF[0],BUFF[0]+0.25)*(1-seg(t,3.9,4.4)); pul=0.7+0.3*math.sin(t*6)
        au=Image.new("RGBA",(W,H),(0,0,0,0)); ad=ImageDraw.Draw(au)
        ad.ellipse([cx_-95,GY-310,cx_+95,GY+12],fill=(255,170,120,int(55*k_*pul)))
        cv=add_glow(cv,au.filter(ImageFilter.GaussianBlur(24)),0.9,4)
    CTRACK=[(0,"idle"),(TA,"sp_ctx_a_compress"),(IGN,"sp_ctx_a_open"),(REL,"sp_ctx_b_release"),(TEND,"idle")]
    im=blend_pose(CTRACK,t,"c")
    fk=max([0.8*(1-seg(t,tc,tc+0.07)) for tc in (TA,IGN,REL,TEND) if tc<=t<tc+0.07]+[0])
    ret_put(cv,flashed(im,fk),cx_,t,"c")
    di=blend_pose([(0,"ds_idle"),(REL+0.24,"ds_guard"),(3.55,"ds_idle")],t,"d")
    _tr,_lv=dstate("ds","sonnet",0)
    if _lv: di=corrupt_sprite(di,t,_lv,_tr,seed=3)
    ret_put(cv,flashed(di,0.5*(1-seg(t,REL+0.26,REL+0.32)) if REL+0.26<=t<REL+0.32 else 0),dx,t,"ds")
    if _lv: cv=corrupt_glyphs(cv,t,_lv,_tr,dx-10,GY-150,tier_glyphs(_tr),seed=5)
    fx=Image.new("RGBA",(W,H),(0,0,0,0)); fd=ImageDraw.Draw(fx); top=[]
    # contracting rings toward the chest
    tw=t; t=ptime(t)
    if SUCK[0]<=t<HOLD+0.15 and not (FRZ<=tw<IGN):
        for j in range(8):
            r0=SUCK[0]+j*0.27
            if r0<=t<r0+0.55:
                q=ease2(seg(t,r0,r0+0.55)); R=320*(1-q)+6; a_=int(170*math.sin(math.pi*q)*(0.5+0.5*suckp))
                fd.ellipse([chx-R,chy-R*0.62,chx+R,chy+R*0.62],outline=(255,190,150,a_),width=2)
    # particles spiralling in
    for P_ in PARTS:
        if P_["t0"]<=t<P_["t0"]+P_["dur"]:
            q=seg(t,P_["t0"],P_["t0"]+P_["dur"]); qq=q**2.2
            R=P_["rad"]*(1-qq); an=P_["ang"]+P_["spin"]*qq*2.2
            x=chx+R*math.cos(an); y=chy+R*math.sin(an)*0.62
            R2=P_["rad"]*(1-max(q-0.08,0)**2.2); an2=P_["ang"]+P_["spin"]*max(q-0.08,0)**2.2*2.2
            fd.line([(chx+R2*math.cos(an2),chy+R2*math.sin(an2)*0.62),(x,y)],fill=(255,180,140,int(140*q)),width=1)
            g=pimg(P_["k"],P_["g"],P_["w"],1.6-1.2*qq); a_=min(1,q*4)*(1-max(0,(q-0.9)/0.1))
            g=g.copy(); g.putalpha(g.getchannel("A").point(lambda v,a_=a_:int(v*a_))); top.append((g,x,y))
    t=tw
    # growing orb at the chest
    if SUCK[0]+0.2<=t<REL+0.02:
        q=ease2(seg(t,SUCK[0]+0.2,HOLD)); fl=(0.85+0.15*math.sin(t*47)) if not (FRZ<=t<IGN) else 1.0
        r_=3+11*q
        if t>=IGN: r_*=1-0.45*ease2(seg(t,IGN,IGN+0.1))          # condensed to a hard bright point after ignition
        for rr_,aa,col in ((r_*2.4,45,(217,119,87)),(r_*1.5,120,(255,190,150)),(r_,255,(255,248,240))):
            fd.ellipse([chx-rr_,chy-rr_,chx+rr_,chy+rr_],fill=col+(int(aa*fl*(0.4+0.6*q)),))
    # IGNITION ("I'm on"): star-cross flare at the chest + a thin ring racing outward from her body
    if IGN<=t<REL+0.05:
        p=seg(t,IGN,IGN+0.22); a_=int(255*(1-0.55*p)); L_=30+150*ease(p)*(1-0.4*seg(t,IGN+0.22,REL))
        for (dx_,dy_,ln) in ((1,0,L_),(0,1,L_*0.8),(0.7,0.7,L_*0.35),(0.7,-0.7,L_*0.35)):
            for sgn in (1,-1):
                fd.line([(chx,chy),(chx+sgn*dx_*ln,chy+sgn*dy_*ln)],fill=(255,248,236,a_),width=3 if ln==L_ else 2)
        if t<IGN+0.32:
            q=seg(t,IGN,IGN+0.32); Rr=40+520*ease(q); fd.ellipse([cx_-Rr,chy-Rr*0.55,cx_+Rr,chy+Rr*0.55],outline=(255,226,196,int(230*(1-q))),width=max(1,int(4*(1-q))))
    # release burst: flash core + shrapnel + vertical ring around her
    if REL<=t<REL+0.6:
        p=seg(t,REL,REL+0.6); a_=int(255*(1-p)**1.3); pmx,pmy=palm(t); px,py=(chx+pmx)/2+20,chy-6
        rc=42*(1-p)**2; fd.ellipse([px-rc,py-rc,px+rc,py+rc],fill=(255,248,240,a_))
        Rv=40+260*ease(p); fd.ellipse([px-Rv*0.35,py-Rv,px+Rv*0.35,py+Rv],outline=(255,214,170,a_),width=max(1,int(6*(1-p))))
        Rr=30+340*ease(p); fd.ellipse([px-Rr,py-Rr*0.8,px+Rr,py+Rr*0.8],outline=(217,119,87,a_),width=max(1,int(8*(1-p))))
        for (an,dist,g,kind) in SHARD:
            d_=40+dist*ease(p); x=px+math.cos(an)*d_; y=py+math.sin(an)*d_*0.6
            gi=pimg(kind,g,14); gi=gi.copy(); gi.putalpha(gi.getchannel("A").point(lambda v,a_=(1-p):int(v*a_))); top.append((gi,x,y))
    # buff aura (breath / protection, no UI): coral aura + rising motes
    if BUFF[0]<=t<4.4:
        k_=seg(t,BUFF[0],BUFF[0]+0.25)*(1-seg(t,3.9,4.4)); pul=0.7+0.3*math.sin(t*6)
        for (ox,ph,sp,sz) in MOTES:
            q=((t-BUFF[0])*0.55*sp+ph)%1; x=cx_+ox+6*math.sin(t*3+ph*9); y=GY-10-300*q
            a_=int(230*math.sin(math.pi*q)*k_); fd.ellipse([x-sz,y-sz,x+sz,y+sz],fill=(255,220,170,a_))
        for j in range(2):   # two thin hexagonal glints (protection) sweeping up the body
            q=seg(t,BUFF[0]+0.15+j*0.35,BUFF[0]+0.75+j*0.35)
            if 0<q<1:
                yy_=GY-20-260*ease2(q); a_=int(200*math.sin(math.pi*q)); hw=105-25*abs(0.5-q)
                pts=[(cx_-hw,yy_),(cx_-hw*0.5,yy_-14),(cx_+hw*0.5,yy_-14),(cx_+hw,yy_),(cx_+hw*0.5,yy_+14),(cx_-hw*0.5,yy_+14)]
                fd.polygon(pts,outline=(255,214,170,a_))
    gl=Image.new("RGBA",(W,H),(0,0,0,0))
    for g,x,y in top: gl.alpha_composite(g,(int(x-g.width/2),int(y-g.height/2)))
    cv=add_glow(cv,fx,0.8,6); cv=add_glow(cv,gl,0.25,8); cv.alpha_composite(gl)
    cv=pfx_overlay(cv,t,"sonnet",emit=[(x,y) for g,x,y in top if max(g.size)<=40])
    z,cxx,cyy=cam(t,cx_,dx)
    out=camera(cv,z,cxx,cyy,hit_shake(t))
    if REL<=t<REL+0.07: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,244,232)),0.35*(1-seg(t,REL,REL+0.07)))
    if IGN<=t<IGN+0.05: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,250,240)),0.22*(1-seg(t,IGN,IGN+0.05)))
    return out
def hit_shake(t):
    a=0
    if SUCK[0]<=t<FRZ: a+=0.9*ease2(seg(t,*SUCK))          # faint rumble while compressing (stops dead on the freeze)
    if IGN<=t<IGN+0.15: a+=2.5*math.exp(-(t-IGN)/0.04)
    if REL<=t<REL+0.4: a+=9*math.exp(-(t-REL)/0.1)
    if REL+0.26<=t<REL+0.5: a+=3*math.exp(-(t-REL-0.26)/0.06)
    return min(a,10)
# camera: slow push onto Claude while compressing, smooth pull out on release to show the wave reaching the enemy
def _rawcam(t,cx_,dx):
    mid=(IX0+DX0)/2; chx,chy=chest(t)
    q=ease2(seg(t,TA,HOLD)); r=ease2(seg(t,REL,REL+0.7)); e=ease2(seg(t,3.6,4.4))
    ig=ease2(seg(t,IGN-0.02,IGN+0.12))*(1-r); z=1.0+0.38*q+0.06*ig-0.30*r*q-0.08*e
    fx=mid+(chx+40-mid)*q; fx=fx+((cx_+dx)/2-fx)*r; fx=fx+(mid-fx)*e
    fy=(GY-190)+((chy+10)-(GY-190))*q*(1-r)
    return z,fx,fy
_tt=np.arange(-0.5,T+0.5,1/120)
_C=np.array([_rawcam(x,cast_x(x),ds_x(x)) for x in _tt])
_C=np.stack([gaussian_filter(_C[:,i],0.07*120,mode="nearest") for i in range(3)],1)
def cam(t,cx_,dx):
    i=int(round((t+0.5)*120)); return tuple(_C[min(max(i,0),len(_C)-1)])
# ---- audio ----
SR=48000; mix=np.zeros((int(T*SR),2),np.float32)
def addarr(a,t0,vol):
    i=int(t0*SR); n=min(len(a),len(mix)-i); mix[i:i+n]+=a[:n]*vol
def addp(p,t0,vol): a,_=load_wav(p); addarr(a,t0,vol)
rev,_=load_wav(XD+r"\xd_s3_burst.wav"); rev=rev[::-1].copy()          # reversed burst = suction
pk=int(np.argmax(np.abs(rev).max(1)))
addarr(rev,FRZ-pk/SR,0.75)
rv2,_=load_wav(XD+r"\xd_s2_rapid.wav"); rv2=rv2[::-1].copy(); fade=np.linspace(0,1,len(rv2))[:,None]; addarr(rv2*fade,SUCK[0]+0.2,0.35)
def ping(t0,f,vol):
    n=int(0.5*SR); tt_=np.arange(n)/SR; x=np.sin(2*np.pi*f*tt_)*np.exp(-tt_/0.12)+0.5*np.sin(2*np.pi*f*2.01*tt_)*np.exp(-tt_/0.07); addarr(np.stack([x,x],1),t0,vol)
ping(IGN,2350,0.16); ping(IGN+0.004,3530,0.10); addp(XD+r"\xd_s2_sparkle.wav",IGN+0.01,0.35)
addp(XD+r"\xd_s3_burst.wav",REL-0.02,0.95)
addp(SFXD+r"\evade_whoosh_2.wav",REL+0.18,0.5)
addp(XD+r"\xd_s2_sparkle.wav",BUFF[0],0.55)
subprocess.run([FF,"-y","-loglevel","error","-ss",str(T_PV),"-t",str(T),"-i",L+r"\battle_assets\bgm_passion_red.mp3","-ac","2","-ar","48000","bgm_seg9.wav"])
bgm,_=load_wav("bgm_seg9.wav"); n=min(len(bgm),len(mix))
tt_=np.arange(n)/SR; duck=1-0.75*np.clip((tt_-(FRZ-0.25))/0.25,0,1)*(tt_<FRZ)-0.95*((tt_>=FRZ)&(tt_<REL))-0.75*(tt_>=REL)*np.clip(1-(tt_-REL)/0.35,0,1)
mix[:n]+=bgm[:n]*(0.4*duck)[:,None]
if os.environ.get("RENDER","1")=="1":
    kf=render(frame,T,"pv_shot09_ctx_1080p.mp4",mix,keys=(9,24,40,58,64,67,70,73,76,84,96,120))
    sheet(kf,"pv_shot09_ctx_sheet.jpg",cols=4)
