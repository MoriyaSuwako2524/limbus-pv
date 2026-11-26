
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

random.seed(16)
T=float(os.environ.get("T_OVR","7.4")); IX0,DX0=650,1270; T_PV=69.0
bgF=stage_for("fable"); bgS=stage_for("sonnet")
S={n:claude(n,"idle") for n in ["idle","hurt","sp_fab_a_kneel","sp_fab_b_reach","sp_fab_c_rise"]}
D={n:ds(n) for n in ["ds_idle","ds_move","ds_attack","ds_guard"]}
RGa=glyphset("fable",0.5); RGs=glyphset("fable",0.32)
CIF=Image.open(L+r"\vfx\magic_circles\circle_fable.png").convert("RGBA").resize((420,420),Image.LANCZOS)
CIS=Image.open(L+r"\vfx\magic_circles\circle_sonnet.png").convert("RGBA").resize((420,420),Image.LANCZOS)
SQD=L+r"\vfx\transitions\fable_to_sonnet_deathsave"; SEQ=[Image.open(os.path.join(SQD,f)).convert("RGBA").resize((420,420),Image.LANCZOS) for f in sorted(os.listdir(SQD)) if f.endswith(".png")]
GDm=[ghost(D["ds_move"],a,(230,150,160)) for a in (0.45,0.28,0.14)]
GDa=[ghost(D["ds_attack"],a,(255,140,150)) for a in (0.5,0.32,0.18,0.08)]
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
# ---- timeline ----
DASH=(0.15,0.42); WIND=(0.42,0.74); LUNGE=(0.74,0.82); HOLDX=1010; IMP=0.84; THURT=IMP; TKN=1.50; BEATS=(1.85,2.55); CRACK=(1.95,2.40); SHAT=2.40
SEQ0=2.48; FPS_SEQ=24; SEQ1=SEQ0+len(SEQ)/FPS_SEQ; HEAL=(2.90,4.45); TRE=4.05; TRISE=4.62; CUT=4.67; TID=5.90
DSTOP=880; DREC=1180
def ds_state(t):
    if t<DASH[0]: return "ds_idle",DX0
    if t<DASH[1]: return "ds_move",DX0-(DX0-HOLDX)*ease(seg(t,*DASH))
    if t<WIND[1]:   # stops in front of her and coils back: weapon drawn, tiny tremble
        q=ease2(seg(t,WIND[0],WIND[0]+0.18)); tr=1.6*math.sin(t*70)*seg(t,WIND[0]+0.12,WIND[1])
        return "ds_attack",HOLDX+16*q+tr
    if t<LUNGE[1]: q=seg(t,*LUNGE)**2.2; return "ds_attack",(HOLDX+16)+((DSTOP-40)-(HOLDX+16))*q   # explosive dash
    if t<IMP+0.18: return "ds_attack",DSTOP-40
    if t<1.5: return "ds_idle",(DSTOP-40)+(DREC-(DSTOP-40))*ease(seg(t,IMP+0.18,1.45))
    if t<CUT: return "ds_idle",DREC
    if t<CUT+0.6: return "ds_guard",DREC+30*ease(seg(t,CUT,CUT+0.15))*(1-ease2(seg(t,CUT+0.3,CUT+0.6)))
    return "ds_idle",DREC+(DX0-DREC)*ease2(seg(t,TID,T-0.2))
def cast_x(t):
    x=IX0-46*ease(seg(t,IMP,IMP+0.16))
    if IMP<=t<TKN: x+=11*math.exp(-(t-IMP)/0.22)*math.sin((t-IMP)*95)
    return x+46*ease2(seg(t,TRISE-0.1,TRISE+0.4))
CTRACK=[(0,"idle"),(THURT,"hurt"),(TKN,"sp_fab_a_kneel"),(TRE,"sp_fab_b_reach"),(TRISE,"sp_fab_c_rise"),(TID,"idle")]
def tier_at(t): return "fable" if t<CUT else "sonnet"
def heart(t): return max([math.exp(-((t-b)/0.06)**2) for b in BEATS]+[0])
# ---- ground circle: fable cracks -> shatters -> deathsave sequence -> sonnet ----
def circle_layer(t,cx):
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay); glow=0.9
    if t<SHAT:
        flick=1-0.5*(CRACK[0]<=t and random.Random(int(t*30)).random()<0.35)
        c=CIF.rotate(-(t+6)*25*(1-0.8*seg(t,IMP,CRACK[0])),resample=Image.BICUBIC).resize((340,96),Image.LANCZOS)
        lay.alpha_composite(ga(c,flick*(1-0.35*seg(t,IMP,CRACK[1]))),(int(cx-170),int(GY-48)))
        if t>=CRACK[0]:
            q=ease(seg(t,*CRACK)); rr=random.Random(5)
            for i in range(9):
                an=rr.uniform(0,6.283); L_=150*q*rr.uniform(0.5,1); pts=[(cx,GY)]
                for s in range(4): an+=rr.uniform(-0.5,0.5); pts.append((pts[-1][0]+math.cos(an)*L_/4,pts[-1][1]+math.sin(an)*L_/4*0.28))
                d.line(pts,fill=(255,235,230,230),width=2)
    elif t<SHAT+0.55:   # shards fly up and fall
        p=seg(t,SHAT,SHAT+0.55); rr=random.Random(7)
        for i in range(22):
            an=rr.uniform(0,6.283); r0=rr.uniform(20,160); x0,y0=cx+math.cos(an)*r0,GY+math.sin(an)*r0*0.28
            vx=math.cos(an)*rr.uniform(60,160); vy=-rr.uniform(120,260)
            x=x0+vx*p; y=y0+vy*p+520*p*p; s=rr.uniform(5,12)*(1-0.5*p); rot=rr.uniform(0,6.283)+p*6
            poly=[(x+s*math.cos(rot+k*2.1),y+s*0.7*math.sin(rot+k*2.1)) for k in range(3)]
            col=(242,74,74) if i%3 else (255,190,170)
            d.polygon(poly,fill=col+(int(235*(1-p)),))
    if t>=SEQ0:   # deathsave sequence on the ground, holds last frame = sonnet circle, then the live sonnet circle
        k=min(int((t-SEQ0)*FPS_SEQ),len(SEQ)-1)
        img=SEQ[k] if t<SEQ1 else Image.blend(SEQ[-1],CIS,min(1,seg(t,SEQ1,SEQ1+0.2)))
        c=img.rotate(-(t+6)*25*seg(t,SEQ1,SEQ1+0.4),resample=Image.BICUBIC).resize((340,96),Image.LANCZOS)
        a=0.35+0.65*seg(t,SEQ0,SEQ0+0.3)
        lay.alpha_composite(ga(c,a),(int(cx-170),int(GY-48)))
        if CUT-0.05<=t<CUT+0.6:   # sonnet circle flare
            p=seg(t,CUT-0.05,CUT+0.6); r=180+260*ease(p)
            d.ellipse([cx-r,GY-r*0.28,cx+r,GY+r*0.28],outline=(255,170,130,int(240*(1-p))),width=max(1,int(9*(1-p))))
            glow=0.9+1.2*(1-p)
    return lay,glow
def frame(t):
    tr=tier_at(t); bg=(bgF if t<CUT else bgS).frame(t+T_PV).convert("RGB")
    k_dim=0.35*seg(t,IMP,1.2)*(1-ease(seg(t,CUT,CUT+0.4)))
    bg=ImageEnhance.Brightness(bg).enhance(1-k_dim)
    if IMP<=t<CUT: bg=Image.blend(bg,ImageOps.grayscale(bg).convert("RGB"),0.55*seg(t,IMP,1.3)*(1-0.6*ease2(seg(t,HEAL[0],HEAL[1]))))
    cv=bg.convert("RGBA")
    cx_=cast_x(t); dp,dx=ds_state(t)
    shadow(cv,cx_,96); shadow(cv,dx,110)
    cv=backrow(cv,t,T_PV)
    lay,gk=circle_layer(t,cx_)
    if HEAL[0]<=t<HEAL[1]+0.2: gk+=0.8*min(1,seg(t,HEAL[0],HEAL[0]+0.3))*(1-seg(t,HEAL[1],HEAL[1]+0.2))*(0.75+0.25*math.sin(t*9))
    cv=add_glow(cv,lay,gk,8)
    if DASH[0]<=t<DASH[1]+0.05:
        f=lambda tt:DX0-(DX0-HOLDX)*ease(seg(tt,*DASH))
        for k,d_ in enumerate((0.04,0.08,0.12)): put(cv,GDm[k],f(t-d_))
    if LUNGE[0]<=t<IMP+0.12:   # lunge afterimages + speed streaks
        fl=lambda tt: ds_state(min(max(tt,LUNGE[0]),LUNGE[1]))[1]
        for k,d_ in enumerate((0.015,0.03,0.05,0.075)):
            if t-d_>=LUNGE[0]-0.01: put(cv,ga(GDa[k],1-seg(t,LUNGE[1],IMP+0.12)),fl(t-d_))
        sl=Image.new("RGBA",(W,H),(0,0,0,0)); sd=ImageDraw.Draw(sl); rr=random.Random(int(t*60)); a_=int(220*(1-seg(t,LUNGE[1],IMP+0.12)))
        x0=ds_state(t)[1]
        for i in range(9):
            y=GY-40-rr.uniform(0,230); ln=rr.uniform(120,320); sd.line([(x0+30,y),(x0+30+ln,y)],fill=(255,235,235,a_),width=rr.choice([2,3]))
        cv.alpha_composite(sl)
    aura=1-ease(seg(t,IMP,1.6))
    if aura>0.02:
        a0=cv.copy(); a0=tier_aura(a0,t+T_PV,cx_,"fable",RGa,False); cv=Image.blend(cv,a0,aura)
    im=blend_pose(CTRACK,t,"c"); fk=max([0.8*(1-seg(t,tc,tc+0.07)) for tc,_ in CTRACK[1:] if tc<=t<tc+0.07]+[0])
    if IMP<=t<IMP+0.12: fk=max(fk,0.9*(1-seg(t,IMP,IMP+0.12)))
    if THURT<=t<HEAL[1]:   # red hurt tint, washed out by the heal
        k_=(0.45*(1-0.5*seg(t,IMP+0.1,TKN))) * (1-ease2(seg(t,HEAL[0],HEAL[1]))); im=Image.merge("RGBA",[ch.point(lambda v,i=i,k_=k_:int(v*(1-k_)+(240 if i==0 else 40)*k_)) if i<3 else ch for i,ch in enumerate(im.split())])
    ret_put(cv,flashed(im,fk),cx_,t,"c")
    if aura>0.02:
        a1=cv.copy(); a1=tier_aura(a1,t+T_PV,cx_,"fable",RGa,True); cv=Image.blend(cv,a1,aura)
    di=breathe(D[dp],t+T_PV,2.35,1.7) if dp=="ds_idle" else D[dp]
    _tr,_lv=dstate("ds","sonnet",0)
    if _lv: di=corrupt_sprite(di,t,_lv,_tr,seed=3)
    ret_put(cv,di,dx,t,"ds")
    if _lv: cv=corrupt_glyphs(cv,t,_lv,_tr,dx-10,GY-150,tier_glyphs(_tr),seed=5)
    fx=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(fx)
    if WIND[0]+0.06<=t<WIND[0]+0.30:   # killing-intent glint as she coils
        q=seg(t,WIND[0]+0.06,WIND[0]+0.30); gx,gy=ds_state(t)[1]-55,GY-175; L_=10+70*math.sin(math.pi*q); a_=int(255*math.sin(math.pi*q))
        for (dx_,dy_) in ((1,0),(0,1),(0.7,0.7),(0.7,-0.7)):
            k_=1 if dx_ in (0,1) else 0.45
            d.line([(gx-dx_*L_*k_,gy-dy_*L_*k_),(gx+dx_*L_*k_,gy+dy_*L_*k_)],fill=(255,230,230,a_),width=3 if k_==1 else 2)
        d.ellipse([gx-6,gy-6,gx+6,gy+6],fill=(255,250,250,a_))
    if IMP<=t<IMP+0.45:   # heavy hit on Claude
        p=seg(t,IMP,IMP+0.45); x,y=cx_+40,GY-160; a=int(255*(1-p)**1.2)
        for rr_,wd in ((30+200*ease(p),12),(18+120*ease(p),7)): d.ellipse([x-rr_,y-rr_*0.8,x+rr_,y+rr_*0.8],outline=(250,90,90,a),width=max(1,int(wd*(1-p))))
        for k in range(16):
            an=k*0.393+0.2; r0=30+120*ease(p); r1=r0+80*(1-p); d.line([(x+math.cos(an)*r0,y+math.sin(an)*r0*0.8),(x+math.cos(an)*r1,y+math.sin(an)*r1*0.8)],fill=(255,210,200,a),width=4)
    if HEAL[0]<=t<HEAL[1]+0.2:   # the circle mends her: rings climb the body, motes converge in, body glow pulses
        hp=seg(t,HEAL[0],HEAL[1]); fade=min(1,seg(t,HEAL[0],HEAL[0]+0.25))*(1-seg(t,HEAL[1],HEAL[1]+0.2)); rr=random.Random(21)
        top_=GY-175
        for j in range(4):
            q=((t-HEAL[0])*0.9+j/4)%1.0; yy=GY-6-(GY-top_)*ease2(q); w_=150*(1-0.45*q); a_=int(210*fade*math.sin(math.pi*q))
            d.ellipse([cx_-w_,yy-w_*0.26,cx_+w_,yy+w_*0.26],outline=(255,190,150,a_),width=2)
        for i in range(30):
            ph=(rr.uniform(0,1)+(t-HEAL[0])*rr.uniform(0.6,1.1))%1.0; an=rr.uniform(0,6.283); r0=rr.uniform(120,230)*(1-ease2(ph))
            x=cx_+math.cos(an)*r0; y=GY-80+math.sin(an)*r0*0.45-40*ph; s=2+2*(1-ph)
            d.ellipse([x-s,y-s,x+s,y+s],fill=(255,214,180,int(230*fade*math.sin(math.pi*ph))))
        pul=0.5+0.5*math.sin((t-HEAL[0])*9); gw=int(70*fade*(0.6+0.4*pul))
        d.ellipse([cx_-80,GY-170,cx_+80,GY+5],fill=(255,170,130,gw))
    if TRISE<=t<TRISE+0.7:   # motes rising as she stands
        p=seg(t,TRISE,TRISE+0.7); rr=random.Random(3)
        for i in range(24):
            x=cx_+rr.uniform(-110,110); y=GY-rr.uniform(0,60)-220*p*rr.uniform(0.6,1.2); s=rr.uniform(2,4)
            d.ellipse([x-s,y-s,x+s,y+s],fill=(255,180,140,int(230*(1-p))))
    cv=add_glow(cv,fx,0.5,7); cv.alpha_composite(fx)
    z,cxx,cyy=cam(t)
    sh=0
    if IMP<=t<TKN: sh+=16*math.exp(-(t-IMP)/0.2)
    if SHAT<=t<SHAT+0.3: sh+=4*math.exp(-(t-SHAT)/0.08)
    if CUT<=t<CUT+0.4: sh+=6*math.exp(-(t-CUT)/0.1)
    out=camera(cv,z,cxx,cyy,min(sh,14))
    o=np.asarray(out.convert("RGB")).astype(np.float32)
    if IMP<=t<IMP+0.35:   # red flash + chromatic split
        k_=1-seg(t,IMP,IMP+0.35); s_=int(4+12*k_); o2=o.copy(); o2[...,0]=np.roll(o[...,0],s_,1); o2[...,2]=np.roll(o[...,2],-s_,1); o=o2
        o=o*(1-0.5*k_)+np.array([255,40,40])*0.5*k_
    hb=heart(t)*(t<CUT)
    if hb>0.01 or (IMP<=t<CUT):   # heartbeat red vignette
        yy,xx=np.ogrid[0:H,0:W]; v=np.clip(((xx-W/2)/(W*0.55))**2+((yy-H/2)/(H*0.55))**2,0,1.6)
        k_=(0.25+0.45*hb)*(1-0.85*ease2(seg(t,HEAL[0],HEAL[1])))*np.clip(v-0.35,0,1)[...,None]; o=o*(1-k_)+np.array([150,10,20])*k_
    out=Image.fromarray(np.clip(o,0,255).astype(np.uint8))
    if CUT<=t<CUT+0.12: out=Image.blend(out,Image.new("RGB",(W,H),(255,236,224)),0.7*(1-seg(t,CUT,CUT+0.12)))
    return out
KF=[(0,1.0,960,GY-190),(0.15,1.0,960,GY-190),(WIND[0],1.04,900,GY-195),(LUNGE[0],1.10,860,GY-195),(IMP,1.06,880,GY-195),(IMP+0.3,1.22,IX0+120,GY-185),(TKN,1.24,IX0+100,GY-180),(TKN+0.4,1.30,IX0+60,GY-150),
    (HEAL[0],1.32,IX0+50,GY-145),(TRE,1.36,IX0+40,GY-140),(TRISE-0.05,1.36,IX0+40,GY-150),(CUT+0.3,1.16,IX0+110,GY-200),(TID,1.05,900,GY-195),(T,1.0,960,GY-190)]
cam=make_cam(KF,T)
mix=mk_mix(T)
addp(mix,SFXD+r"\evade_whoosh_1.wav",DASH[0],0.45); ping(mix,WIND[0]+0.08,4200,0.10); addp(mix,SFXD+r"\evade_whoosh_3.wav",LUNGE[0]-0.03,0.75)
PD=os.environ.get("PD_DIR",L+r"\battle_assets\sfx_recorded\panic_defeat")
addp(mix,XD+r"\xd_s2_hit.wav",IMP-0.01,0.9); thump(mix,IMP,1.0)   # pd_heavy_hit removed (tonal "ruai" sweep); addp(mix,XD+r"\xd_s3_burst.wav",IMP,0.45)
addp(mix,PD+r"\pd_stagger.wav",TKN-0.04,0.85)          # panic / stagger cue as she drops to one knee
for b_ in BEATS: thump(mix,b_,0.9); thump(mix,b_+0.16,0.5)

addp(mix,PD+r"\pd_defeat_hit.wav",SHAT-0.03,0.7); addp(mix,XD+r"\xd_s1_slash.wav",SHAT-0.02,0.25)
for k in range(6): ping(mix,SHAT+k*0.035,3800-k*250,0.05)
addp(mix,XD+r"\xd_s2_sparkle.wav",TRE+0.2,0.3)
rev,_=load_wav(XD+r"\xd_s3_burst.wav"); rev=rev[::-1].copy(); pk=int(np.argmax(np.abs(rev).max(1))); addarr(mix,rev,CUT-pk/SR,0.55)
addp(mix,XD+r"\xd_s3_open.wav",TRISE,0.5); ping(mix,CUT,1500,0.14); ping(mix,CUT+0.02,2250,0.1)
b=bgm_seg(T,T_PV,"bgm_seg16.wav"); n=min(len(b),len(mix)); b=b[:n]
lp=np.stack([np.convolve(b[:,c],np.ones(64)/64,"same") for c in range(2)],1)
tt_=np.arange(n)/SR; kd=np.clip((tt_-IMP)/0.15,0,1)*(tt_<CUT)
vol=np.where(tt_<WIND[0],0.4,np.where(tt_<IMP,0.4-0.22*np.clip((tt_-WIND[0])/0.1,0,1),np.where(tt_<CUT,0.4-0.32*np.clip((tt_-IMP)/0.3,0,1),0.4)))
mix[:n]+=(b*(1-kd)[:,None]+lp*kd[:,None])*vol[:,None]
if os.environ.get("RENDER","1")=="1":
    keys=[int(x*30) for x in (0.3,0.7,0.86,1.0,1.3,1.7,2.0,2.3,2.8,3.3,3.52,3.8,4.4,5.2,6.0)]
    kf=render(frame,T,"pv_shot16_deathsave_1080p.mp4",mix,keys=keys); sheet(kf,"pv_shot16_deathsave_sheet.jpg",cols=5)
