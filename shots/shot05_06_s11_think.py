
from limbuspv.battle import *
from limbuspv.paths import config
SFXD=L+r"\battle_assets\sfx_recorded"
random.seed(5)
T=float(os.environ.get("T_OVR","6.0")); IX0,DX0=650,1270; T_PV=11.0
bgA=ChaplainBG("Battle_The_Chaplain_1_BG.png")
POSE2=os.environ.get("POSE2","skill1_cast")
S={n:claude(n,"skill1_cast" if n.startswith("c2_") else "idle") for n in ["idle","s1_1a_think","s1_1b_lookup","skill1_cast"]+([POSE2] if POSE2!="skill1_cast" else [])}
_pre=Image.open(os.environ.get("PRE_PATH",os.path.join(CH,"c2_a_reach.png"))).convert("RGBA"); _pre=_pre.crop(_pre.getbbox()); S["c2_a_reach"]=scl(_pre,M*SCJ["claude"].get("c2_a_reach",0.70))
D={n:ds(n) for n in ["ds_idle","ds_hurt"]}
RD=L+r"\vfx\runes\sonnet\glow"; RG=[Image.open(os.path.join(RD,f)).convert("RGBA") for f in sorted(os.listdir(RD))[:14]]
RG=[r.crop(r.getbbox()) for r in RG]; RG=[r.resize((int(64*r.width/max(r.size)),int(64*r.height/max(r.size))),Image.LANCZOS) for r in RG]
RGb=[r.resize((max(1,int(r.width*0.36)),max(1,int(r.height*0.36))),Image.LANCZOS) for r in RG]
CI=Image.open(L+r"\vfx\magic_circles\circle_sonnet.png").convert("RGBA").resize((420,420),Image.LANCZOS)
GC=[ghost(S["skill1_cast"],a,(255,190,160)) for a in (0.45,0.25)]; GC2=[ghost(S["c2_a_reach"],a,(255,190,160)) for a in (0.45,0.25)]
TCUT=[2.0,2.6,2.95]; FIRE0=3.05; NSHOT=28; DT=0.026; FLY=0.24; TEND=5.1
T2=4.00; TGRIP=4.58; RING_IN=(4.05,4.32); RING_C=(4.58,4.68); BOOM=4.68; NR=22; PRE="c2_a_reach"
shots=[(FIRE0+i*DT, random.choice(RGb), random.uniform(-70,70), random.uniform(-55,45)) for i in range(NSHOT)]
hits=[s[0]+FLY for s in shots]; H1=hits[0]
def _sgly():
    d_=L+r"\vfx\runes\sonnet\glow"; g_=[Image.open(os.path.join(d_,f)).convert("RGBA") for f in sorted(os.listdir(d_))[:14]]
    g_=[r.crop(r.getbbox()) for r in g_]; return [r.resize((max(1,int(64*r.width/max(r.size)*0.32)),max(1,int(64*r.height/max(r.size)*0.32))),Image.LANCZOS) for r in g_]
SGLY=_sgly()


ringg=[random.choice(RGb) for _ in range(NR)]
def add_glow(cv,lay,strength=1.0,blur=10):
    a=np.asarray(lay).astype(np.float32); rgb=a[...,:3]*(a[...,3:]/255)
    g=np.stack([gaussian_filter(rgb[...,c],blur) for c in range(3)],-1)
    base=np.asarray(cv.convert("RGBA")).astype(np.float32); base[...,:3]+=(rgb*0.9+g*1.6)*strength
    return Image.fromarray(np.clip(base,0,255).astype(np.uint8))
def cast_x(t): return IX0-8*ease2(seg(t,TCUT[1],TCUT[2]))*(1-seg(t,TCUT[2],TCUT[2]+0.05))+48*back_out(seg(t,TCUT[2],TCUT[2]+0.18))*(t>=TCUT[2])-8*(t>=TCUT[2])+18*back_out(seg(t,T2,T2+0.15))*(t>=T2)+10*back_out(seg(t,TGRIP,TGRIP+0.12))*(t>=TGRIP)
def ds_x(t):
    if t<H1: return DX0
    kb=sum(3.6*ease(seg(t,h,h+0.12))+5*math.exp(-(t-h)/0.04)*(t>=h) for h in hits)+70*ease(seg(t,BOOM,BOOM+0.18))
    return DX0+kb*(1-ease2(seg(t,TEND,TEND+0.65)))
def palm(t): return (cast_x(t)+S["skill1_cast"].width/2-14, GY-225)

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
def _rightmost(im,y0f,y1f):
    a=np.asarray(im)[...,3]>60; h,w=a.shape; sub=a[int(h*y0f):int(h*y1f)]
    cols=np.where(sub.any(0))[0]; x=int(cols.max()); ys=np.where(sub[:,max(x-3,0):x+1].any(1))[0]
    return x, int(h*y0f)+int(ys.mean())
_RP=_rightmost(S["c2_a_reach"],0.2,0.6); _GF=_rightmost(S[POSE2],0.2,0.6)
def reach_palm(t): im=S["c2_a_reach"]; return (cast_x(t)-im.width/2+_RP[0]-14, GY-im.height+5+_RP[1])
def grip_fist(t): x,y=reach_palm(t); return (x-14, y+4)
def hit_shake(t):
    a=sum(2.6*math.exp(-(t-h)/0.045) for h in hits if 0<=t-h<0.2)
    if TGRIP<=t<TGRIP+0.15: a+=3*math.exp(-(t-TGRIP)/0.05)
    if BOOM<=t<BOOM+0.3: a+=9*math.exp(-(t-BOOM)/0.09)
    return min(a,10)
def ring_glyphs(t,dx):
    out=[]; ccx,ccy=dx,GY-150
    if not (RING_IN[0]<=t<BOOM): return out
    cont=ease2(seg(t,*RING_C)); hold=seg(t,RING_IN[1],TGRIP); sq=0.08*hold*(0.5+0.5*math.sin(t*40))*(t<TGRIP)
    rx,ry=(150*(1-cont)*(1-sq)+6),(58*(1-cont)*(1-sq)+3); spin=t*(2.2-1.6*hold*(t<TGRIP))+6*cont**2
    for i,g in enumerate(ringg):
        appear=seg(t,RING_IN[0]+i*(RING_IN[1]-RING_IN[0])/NR,RING_IN[0]+(i+1)*(RING_IN[1]-RING_IN[0])/NR)
        if appear<=0: continue
        an=spin+i*2*math.pi/NR; gg=g.copy(); dep=0.75+0.25*math.sin(an)
        gg=gg.resize((max(1,int(gg.width*dep)),max(1,int(gg.height*dep))))
        gg.putalpha(gg.getchannel("A").point(lambda v,a_=appear*(0.55+0.45*(math.sin(an)>0)):int(v*a_)))
        out.append((gg,ccx+rx*math.cos(an),ccy+ry*math.sin(an),math.sin(an)>0))
    return out

# official-style camera: smooth push-in around each cut (ease-in-out ~0.3 s), short hold, slow ease-out pull back (~0.8 s)
PUNCH=[  # one push per coin: (start-ref time, peak, focus, rise, hold, fall)
 (TCUT[2],1.32,'c1',0.40,0.55,0.55),   # coin 1: cast -> stream volley
 (T2,1.36,'c2',0.40,0.60,0.95)]        # coin 2: grip -> ring -> burst
def bump(t,tc,rise,hold,fall):
    t0=tc-rise*0.4                       # start slightly before the cut, peak a bit after it
    if t<t0: return 0.0
    if t<t0+rise: return ease2(seg(t,t0,t0+rise))
    if t<t0+rise+hold: return 1.0
    return 1-ease2(seg(t,t0+rise+hold,t0+rise+hold+fall))
def cam(t,cx_,dx):
    mid=(IX0+DX0)/2
    base=1.0+0.03*seg(t,0,1.8)+0.12*ease2(seg(t,1.8,2.95))-0.15*ease2(seg(t,TEND+0.1,TEND+0.9))
    bx=(cx_+dx)/2 if t<TEND else (cx_+dx)/2*(1-ease2(seg(t,TEND+0.2,TEND+1.0)))+mid*ease2(seg(t,TEND+0.2,TEND+1.0))
    if t<1.8: bx=mid
    elif t<2.95: q=ease2(seg(t,1.8,2.95)); bx=mid*(1-q)+(cx_*0.65+dx*0.35)*q
    by=GY-190; best=(1.0,0.0,bx,by)
    for (tc,P,f,ri,ho,fa) in PUNCH:
        w=bump(t,tc,ri,ho,fa)
        if w<=0: continue
        zz=1+(P-1)*w
        if zz>best[0]:
            tx={'c1':cx_*0.6+dx*0.4,'c2':(cx_*0.45+dx*0.55)*(1-ease2(seg(t,BOOM-0.2,BOOM+0.05)))+(cx_*0.25+dx*0.75)*ease2(seg(t,BOOM-0.2,BOOM+0.05))}[f]; best=(zz,w,bx+(tx-bx)*w,by+((GY-155)-by)*w)
    return base*best[0],best[2],best[3]

_raw_cam=cam
_tt=np.arange(-0.5,T+0.5,1/120)
_C=np.array([_raw_cam(x,(cast_x(x) if x<TEND else (IX0+65)-65*ease(seg(x,TEND,TEND+0.5))),ds_x(x)) for x in _tt])
_C=np.stack([gaussian_filter(_C[:,i],0.07*120,mode="nearest") for i in range(3)],1)
def cam(t,cx_,dx):
    i=int(round((t+0.5)*120)); return tuple(_C[min(max(i,0),len(_C)-1)])
def frame(t):
    dim=(0.30*ease(seg(t,2.0,2.4))+0.15*ease(seg(t,TCUT[2],TCUT[2]+0.1))+0.1*ease(seg(t,T2,T2+0.1)))*(1-ease(seg(t,TEND,TEND+0.7)))
    cv=ImageEnhance.Brightness(bgA.frame(t+T_PV).convert("RGB")).enhance(1-dim).convert("RGBA")
    cp="idle" if t<TCUT[0] else "s1_1a_think" if t<TCUT[1] else "s1_1b_lookup" if t<TCUT[2] else "skill1_cast" if t<TEND else "idle"
    cx_=cast_x(t) if t<TEND else (IX0+65)-65*ease(seg(t,TEND,TEND+0.5))
    dp="ds_hurt" if H1<=t<TEND else "ds_idle"; dx=ds_x(t)
    shadow(cv,cx_,96); shadow(cv,dx,110)
    k=ease(seg(t,0.25,0.9))*(0.8+0.25*math.sin(t*6)*(TCUT[0]<=t<TCUT[2]))*(1+0.5*(TCUT[2]<=t<TEND))
    if k>0:
        c=CI.rotate(-t*25*(1+2*(TCUT[2]<=t<TEND)),resample=Image.BICUBIC).resize((340,96),Image.LANCZOS)
        lay=Image.new("RGBA",(W,H),(0,0,0,0)); lay.alpha_composite(c,(int(cx_-170),int(GY-48))); cv=add_glow(cv,lay,0.9*k,8)
    if 0.25<=t<0.9:
        p=seg(t,0.25,0.9); l=Image.new("RGBA",(W,H),(0,0,0,0)); r=60+180*ease(p)
        ImageDraw.Draw(l).ellipse([cx_-r,GY-r*0.28,cx_+r,GY+r*0.28],outline=(255,170,130,int(255*(1-p))),width=5); cv=add_glow(cv,l,0.6,4)
    for tc,gs in ((TCUT[2],GC),(T2,GC2)):
        if tc<=t<tc+0.25:
            for g,d_ in zip(gs,(0.04,0.08)): put(cv,g,cast_x(t-d_))
    CTRACK=[(0,"idle"),(TCUT[0],"s1_1a_think"),(TCUT[1],"s1_1b_lookup"),(TCUT[2],"skill1_cast"),(T2,"c2_a_reach"),(TGRIP,POSE2),(TEND,"idle")]
    im=blend_pose(CTRACK,t,"c")
    fk=max([0.8*(1-seg(t,tc,tc+0.07)) for tc in TCUT+[T2,TGRIP,TEND] if tc<=t<tc+0.07]+[0])
    ret_put(cv,flashed(im,fk),cx_,t,"c")
    di=blend_pose([(0,"ds_idle"),(H1,"ds_hurt"),(TEND,"ds_idle")],t,"d")
    SLV=min(3,sum(1 for h in hits if t>=h))
    _tr,_lv=dstate("ds","sonnet",SLV); di=corrupt_sprite(di,t,_lv,_tr,seed=3)
    bl=Image.new("RGBA",(W,H),(0,0,0,0)); bd=ImageDraw.Draw(bl)
    if RING_IN[0]<=t<RING_C[0]:
        bd.ellipse([dx-150,GY-150-58,dx+150,GY-150+58],outline=(255,160,120,int(140*seg(t,*RING_IN))),width=2)
    for (gg,x,y,front) in ring_glyphs(t,dx):
        if not front: bl.alpha_composite(gg,(int(x-gg.width/2),int(y-gg.height/2)))
    cv=add_glow(cv,bl,0.3,6); cv.alpha_composite(bl)
    hk=max([0.6*(1-seg(t,h,h+0.05)) for h in hits[::5] if h<=t<h+0.05]+[0.95*(1-seg(t,BOOM,BOOM+0.12)) if BOOM<=t<BOOM+0.12 else 0,0])
    ret_put(cv,flashed(di,hk),dx,t,"ds")
    cv=corrupt_glyphs(cv,t,_lv,_tr,dx-10,GY-150,SGLY,seed=5)
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); dr=ImageDraw.Draw(lay); top=[]
    if TCUT[0]<=t<TCUT[2]:
        for i in range(10):
            ph=(t*0.8+i/10)%1; x=cx_+70*math.cos(i*1.3+t*1.3); y=GY-140-140*ph
            r=RG[(i*3)%len(RG)].resize((18,18)); r.putalpha(r.getchannel("A").point(lambda v,a_=math.sin(math.pi*ph):int(v*a_))); top.append((r,x,y))
    # attack 1: scattered token stream from the palm
    for (t0,g,arc,yo) in shots:
        if t0<=t<t0+FLY:
            p=seg(t,t0,t0+FLY); (px,py)=palm(t0); tx,ty=dx-20,GY-150+yo
            pts=[(px+(tx-px)*q, py+(ty-py)*q-arc*math.sin(math.pi*q)) for q in np.linspace(max(p-0.35,0),p,8)]
            for j in range(len(pts)-1): dr.line([pts[j],pts[j+1]],fill=(255,150,110,int(40+200*j/len(pts))),width=1+j//3)
            top.append((g,*pts[-1]))
    for h,(t0,g,arc,yo) in zip(hits,shots):
        if h<=t<h+0.22:
            p=seg(t,h,h+0.22); x,y=dx-20,GY-150+yo; r=8+38*ease(p); a=int(255*(1-p))
            dr.ellipse([x-r,y-r*0.8,x+r,y+r*0.8],outline=(255,150,110,a),width=max(1,int(4*(1-p))))
            rc=12*(1-p); dr.ellipse([x-rc,y-rc,x+rc,y+rc],fill=(255,245,230,a))
            for kk in range(8):
                an=kk*0.785+h*7; dr.line([(x+math.cos(an)*r*0.5,y+math.sin(an)*r*0.4),(x+math.cos(an)*r*1.3,y+math.sin(an)*r)],fill=(255,220,180,a),width=2)
    # attack 2 ring: front half only (back half drawn behind the enemy)
    for (gg,x,y,front) in ring_glyphs(t,dx):
        if front: top.append((gg,x,y))
    ccx,ccy=dx,GY-150
    if RING_IN[0]+0.08<=t<TGRIP+0.04:   # light threads: open palm -> ring (she is holding it)
        px,py=reach_palm(t); a_=int(210*seg(t,RING_IN[0]+0.08,RING_IN[1])*(1-seg(t,TGRIP,TGRIP+0.04)))
        for kk in range(5):
            an=kk*2*math.pi/5+t*1.1; ex,ey=ccx+150*math.cos(an)*0.98,ccy+58*math.sin(an)
            mx_,my_=(px+ex)/2,(py+ey)/2-18*math.sin(t*5+kk)
            dr.line([(px,py),(mx_,my_),(ex,ey)],fill=(255,190,150,a_),width=2)
        pr=10+4*math.sin(t*14); dr.ellipse([px-pr,py-pr,px+pr,py+pr],fill=(255,230,205,int(a_*0.9)))
    if TGRIP<=t<TGRIP+0.18:   # fist flash
        q=seg(t,TGRIP,TGRIP+0.18); fx_,fy_=grip_fist(t); r_=10+50*ease(q)
        dr.ellipse([fx_-r_,fy_-r_,fx_+r_,fy_+r_],outline=(255,240,225,int(255*(1-q))),width=4); dr.ellipse([fx_-14*(1-q),fy_-14*(1-q),fx_+14*(1-q),fy_+14*(1-q)],fill=(255,250,240,int(255*(1-q))))
    if RING_IN[0]<=t<BOOM and t>=RING_C[0]:
        cont=ease2(seg(t,*RING_C)); al=int(200*cont); rr_=10+40*(1-cont); dr.ellipse([ccx-rr_,ccy-rr_,ccx+rr_,ccy+rr_],fill=(255,235,215,al))
    if BOOM<=t<BOOM+0.45:
        p=seg(t,BOOM,BOOM+0.45); a=int(255*(1-p)**1.3)
        for rr_,wd in ((30+190*ease(p),10),(20+120*ease(p),6)):
            dr.ellipse([ccx-rr_,ccy-rr_*0.75,ccx+rr_,ccy+rr_*0.75],outline=(255,150,110,a),width=max(1,int(wd*(1-p))))
        rc=70*(1-p)**2; dr.ellipse([ccx-rc,ccy-rc,ccx+rc,ccy+rc],fill=(255,248,240,a))
        for kk in range(16):
            an=kk*0.3927+0.2; r0=40+120*ease(p); r1=r0+70*(1-p)
            dr.line([(ccx+math.cos(an)*r0,ccy+math.sin(an)*r0*0.75),(ccx+math.cos(an)*r1,ccy+math.sin(an)*r1*0.75)],fill=(255,225,190,a),width=3)
        for i,g in enumerate(ringg):   # glyph shrapnel
            an=i*2*math.pi/NR+0.5; d_=40+260*ease(p)
            gg=g.copy(); gg.putalpha(gg.getchannel("A").point(lambda v,a_=(1-p):int(v*a_))); top.append((gg,ccx+math.cos(an)*d_,ccy+math.sin(an)*d_*0.6))
    glyl=Image.new("RGBA",(W,H),(0,0,0,0))
    for g,x,y in top: glyl.alpha_composite(g,(int(x-g.width/2),int(y-g.height/2)))
    cv=add_glow(cv,lay,0.75,6); cv=add_glow(cv,glyl,0.25,8); cv.alpha_composite(glyl)
    cv=pfx_overlay(cv,t,"sonnet",emit=[(x,y) for g,x,y in top if max(g.size)<=40])
    z,cxx,cyy=cam(t,cx_,dx)
    shk=hit_shake(t)
    out=camera(cv,z,cxx,cyy,shk)
    if t<0.2: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,255,255)),1-seg(t,0,0.2))
    if BOOM<=t<BOOM+0.06: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,240,225)),0.35*(1-seg(t,BOOM,BOOM+0.06)))
    return out
SR=48000; mix=np.zeros((int(T*SR),2),np.float32)
def addp(p,t0,vol):
    a,_=load_wav(p); i=int(t0*SR); n=min(len(a),len(mix)-i); mix[i:i+n]+=a[:n]*vol
XD=SFXD+r"\don_magicalgirl"
addp(SFXD+r"\battle_start.wav",0.02,0.8)
addp(XD+r"\xd_s2_cast.wav",TCUT[2]-0.03,0.75); addp(XD+r"\xd_s2_rapid.wav",H1-0.02,0.8)
addp(XD+r"\xd_s3_open.wav",T2,0.6); addp(XD+r"\xd_s2_hit.wav",TGRIP,0.55); addp(XD+r"\xd_s3_burst.wav",BOOM-0.02,0.9)
subprocess.run([FF,"-y","-loglevel","error","-ss",str(T_PV),"-t",str(T),"-i",L+r"\battle_assets\bgm_passion_red.mp3","-ac","2","-ar","48000","bgm_seg.wav"])
bgm,_=load_wav("bgm_seg.wav"); n=min(len(bgm),len(mix)); mix[:n]+=bgm[:n]*0.4
kf=render(frame,T,"pv_shot05_06_1080p.mp4",mix,keys=(70,92,105,121,126,133,137,138,141,150,160,170))
sheet(kf,"pv_shot05_06_sheet.jpg",cols=5)
