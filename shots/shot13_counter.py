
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

random.seed(13)
T=float(os.environ.get("T_OVR","6.0")); IX0,DX0=650,1270; T_PV=50.0; TIER="opus"
bgA=stage_for("opus")
S={n:claude(n,"idle") for n in ["idle","d2_a_block","d2_b_shoot","d2_c_smug"]}
D={n:ds(n) for n in ["ds_idle","ds_move","ds_attack","ds_guard","ds_hurt"]}
RGa=glyphset("opus",0.5); RGs=glyphset("opus",0.32)
CI=Image.open(L+r"\vfx\magic_circles\circle_opus.png").convert("RGBA").resize((420,420),Image.LANCZOS)
GDm=[ghost(D["ds_move"],a,(150,170,230)) for a in (0.45,0.28,0.14)]
GDa=[ghost(D["ds_attack"],a,(150,170,230)) for a in (0.5,0.32,0.18)]
def lunge_fx(cv,t,x0,wind,lunge,hit_end,glint_y=GY-175):
    """shared enemy-attack fx: weapon glint while coiled, speed streaks during the lunge"""
    l=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(l)
    if wind[0]+0.06<=t<wind[0]+0.30:
        q=seg(t,wind[0]+0.06,wind[0]+0.30); gx,gy=x0-55,glint_y; L_=10+70*math.sin(math.pi*q); a_=int(255*math.sin(math.pi*q))
        for (dx_,dy_,k_) in ((1,0,1),(0,1,1),(0.7,0.7,0.45),(0.7,-0.7,0.45)):
            d.line([(gx-dx_*L_*k_,gy-dy_*L_*k_),(gx+dx_*L_*k_,gy+dy_*L_*k_)],fill=(255,236,236,a_),width=3 if k_==1 else 2)
        d.ellipse([gx-6,gy-6,gx+6,gy+6],fill=(255,250,250,a_))
    if lunge[0]<=t<hit_end:
        rr=random.Random(int(t*60)); a_=int(220*(1-seg(t,lunge[1],hit_end)))
        for i in range(9):
            y=GY-40-rr.uniform(0,230); ln=rr.uniform(120,320); d.line([(x0+30,y),(x0+30+ln,y)],fill=(255,240,240,a_),width=rr.choice([2,3]))
    cv.alpha_composite(l); return cv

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
def inkify(g,fill,edge):
    g=ImageOps.expand(g,border=3,fill=(0,0,0,0)); a=np.asarray(g.getchannel("A")).astype(np.float32)/255
    a=np.clip(a*1.7,0,1); e=maximum_filter(a,size=3); out=np.zeros((*a.shape,4),np.uint8); core=a>0.35
    for c_ in range(3): out[...,c_]=np.where(core,fill[c_],edge[c_])
    out[...,3]=(np.maximum(a,e)*255).astype(np.uint8); return Image.fromarray(out)
IK=[inkify(r,(255,214,120),(70,40,8)) for r in glyphset("opus",0.42)]
RED=(232,52,62); REDG=(255,120,120); GOLD=(255,215,140)
# ---- timeline ----
DASH=(0.20,0.45); WIND=(0.45,0.82); LUNGE=(0.82,0.90); IMP=0.92; TBL=0.70; TSM=1.75; TSH=2.55
SHOT0=2.62; SFLY=0.26; NB=7; BHIT=[SHOT0+SFLY+0.05+i*0.06 for i in range(NB)]
WRAP=(3.42,3.85); SNAP=3.92; TID=4.75; RINGEND=5.55
EXT=float(os.environ.get("EXT13","0")); RINGEND+=EXT   # extra hold: camera stays on DeepSeek showing the counter effect
DSTOP=905; DREC=1150; HOLDX=DSTOP+70
def ds_state(t):
    if t<DASH[0]: return "ds_idle",DX0
    if t<DASH[1]: return "ds_move",DX0-(DX0-HOLDX)*ease(seg(t,*DASH))
    if t<WIND[1]: return "ds_attack",HOLDX+16*ease2(seg(t,WIND[0],WIND[0]+0.18))+1.6*math.sin(t*70)*seg(t,WIND[0]+0.12,WIND[1])
    if t<IMP+0.02: return "ds_attack",(HOLDX+16)+((DSTOP-30)-(HOLDX+16))*seg(t,*LUNGE)**2.2
    if t<1.55: return "ds_guard",(DSTOP-30)+(DREC-(DSTOP-30))*ease(seg(t,IMP,IMP+0.35))
    if t<BHIT[0]: return "ds_idle",DREC
    if t<TID+0.3: return "ds_hurt",DREC+26*ease(seg(t,BHIT[0],BHIT[0]+0.2))+22*ease(seg(t,SNAP,SNAP+0.2))
    x0=DREC+48; return "ds_idle",x0+(DX0-x0)*ease2(seg(t,TID+0.3,T-0.2))
def cast_x(t):
    x=IX0-10*ease(seg(t,IMP,IMP+0.12))*(1-ease2(seg(t,1.2,1.7)))
    if t>=TSH: x+=14*back_out(seg(t,TSH,TSH+0.16))*(1-ease2(seg(t,TID,TID+0.4)))
    return x
def dlevel(t): return int(t>=BHIT[0])+int(t>=SNAP)
CTRACK=[(0,"idle"),(TBL,"d2_a_block"),(TSM,"d2_c_smug"),(TSH,"d2_b_shoot"),(TID,"idle")]
def fingertip(t):
    im=S["d2_b_shoot"]; a=np.asarray(im)[...,3]>60; h,w=a.shape; sub=a[int(h*0.15):int(h*0.55)]
    cols=np.where(sub.any(0))[0]; x=int(cols.max()); ys=np.where(sub[:,max(x-3,0):x+1].any(1))[0]
    return (cast_x(t)-w/2+x+4, GY-h+5+int(h*0.15)+int(ys.mean()))
FT=fingertip(TSH+0.2)
def en_c(t): return (ds_state(t)[1]-10, GY-150)
# ---- star shield ----
def star_shield(lay,gl,t):
    if not (TBL+0.02<=t<1.75): return
    sx,sy=cast_x(t)+108,GY-158
    q=back_out(seg(t,TBL+0.02,TBL+0.2)); fade=1-ease2(seg(t,1.35,1.75)); hitk=max(0,1-abs(t-IMP)/0.12) if t>=IMP-0.03 else 0
    R=118*q; sq=0.46; d=ImageDraw.Draw(lay); g=ImageDraw.Draw(gl)
    a=int(235*fade); af=int(70*fade+120*hitk)
    pts=[]
    for i in range(16):
        r_=R if i%2==0 else R*0.42; an=-math.pi/2+i*math.pi/8+0.15*math.sin(t*2)
        pts.append((sx+r_*math.cos(an)*sq, sy+r_*math.sin(an)))
    d.polygon(pts,fill=GOLD+(int(af*0.6),),outline=(255,236,190,a))
    for k,rr_ in enumerate((R*1.08,R*0.78)):
        d.ellipse([sx-rr_*sq,sy-rr_,sx+rr_*sq,sy+rr_],outline=GOLD+(int(a*(0.9-0.3*k)),),width=3-k)
    for i in range(10):   # rune ticks on the rim
        an=i*0.628+t*1.2; gx,gy=sx+R*0.93*sq*math.cos(an),sy+R*0.93*math.sin(an)
        gg=ga(RGs[i%len(RGs)],fade*0.9); gl.alpha_composite(gg,(int(gx-gg.width/2),int(gy-gg.height/2)))
    if t>=IMP:   # impact: cracks + ripple + sparks
        p=seg(t,IMP,IMP+0.45); rr=random.Random(4)
        for i in range(9):
            an=rr.uniform(0,6.283); L_=R*rr.uniform(0.4,0.95)*ease(min(1,p*4)); x0,y0=sx+rr.uniform(-6,6),sy+rr.uniform(-10,10)
            pts=[(x0,y0)]
            for s in range(4): an+=rr.uniform(-0.4,0.4); pts.append((pts[-1][0]+math.cos(an)*L_/4*sq,pts[-1][1]+math.sin(an)*L_/4))
            d.line(pts,fill=(255,250,235,int(a*(1-0.6*p))),width=2)
        rp=R*(1+1.2*ease(p)); g.ellipse([sx-rp*sq,sy-rp,sx+rp*sq,sy+rp],outline=(255,240,210,int(255*(1-p))),width=max(1,int(8*(1-p))))
        for i in range(18):
            an=rr.uniform(-1.4,1.4); sp=rr.uniform(80,260); x=sx+math.cos(an)*sp*ease(p)*0.9; y=sy+math.sin(an)*sp*ease(p)+120*p*p
            g.ellipse([x-2,y-2,x+2,y+2],fill=(255,230,170,int(255*(1-p))))
    if 1.35<=t<1.75:   # dissolve into motes
        p=seg(t,1.35,1.75); rr=random.Random(9)
        for i in range(26):
            an=rr.uniform(0,6.283); r0=R*rr.uniform(0.1,1); x=sx+r0*sq*math.cos(an); y=sy+r0*math.sin(an)-60*p*rr.uniform(0.5,1.2)
            g.ellipse([x-2,y-2,x+2,y+2],fill=GOLD+(int(220*(1-p)),))
# ---- red rune string ----
def string_pts(t):
    """thread from fingertip to enemy, a travelling sine wave; head reaches target at SHOT0+SFLY"""
    if t<SHOT0 or t>=WRAP[0]+0.02: return None
    tgt=en_c(t); q=ease(seg(t,SHOT0,SHOT0+SFLY)); head=lerp(FT,tgt,q)
    n=40; pts=[]; dx_,dy_=head[0]-FT[0],head[1]-FT[1]; Ln=math.hypot(dx_,dy_)+1; nx,ny=-dy_/Ln,dx_/Ln
    amp=26*(1-seg(t,BHIT[-1],WRAP[0]))
    for i in range(n+1):
        s=i/n; w=amp*math.sin(s*3*math.pi-t*18)*math.sin(math.pi*s)
        pts.append((FT[0]+dx_*s+nx*w, FT[1]+dy_*s+ny*w))
    return pts
def draw_string(lay,gl,t):
    pts=string_pts(t)
    if pts:
        d=ImageDraw.Draw(lay); d.line(pts,fill=RED+(235,),width=3); ImageDraw.Draw(gl).line(pts,fill=REDG+(160,),width=7)
        # beads: runes threaded on the string; each slides to the target and bursts on BHIT[i]
        for i in range(NB):
            if t>=BHIT[i]: continue
            s0=0.15+0.1*i; s=min(1.0,s0+max(0,(t-(BHIT[i]-0.18)))/0.18*(1-s0)) if t>BHIT[i]-0.18 else s0
            k=min(len(pts)-1,int(s*(len(pts)-1))); x,y=pts[k]; g=IK[i%len(IK)]
            lay.alpha_composite(g,(int(x-g.width/2),int(y-g.height/2)))
    # wrap: the thread coils into a ring around the enemy, runes orbit on it
    if WRAP[0]<=t<RINGEND:
        cx,cy=en_c(t); q=ease2(seg(t,*WRAP)); rx=150-60*q; ry=rx*0.38
        fade=1-ease2(seg(t,RINGEND-0.5,RINGEND)); a=int(235*fade); d=ImageDraw.Draw(lay); g=ImageDraw.Draw(gl)
        if t<WRAP[1]:   # coil in from the left
            span=int(360*q); d.arc([cx-rx,cy-ry,cx+rx,cy+ry],180,180+span,fill=RED+(a,),width=3)
        else:
            for k,(dy_,s_) in enumerate(((-55,0.85),(0,1.0),(55,0.9))):
                rxx=rx*s_; ryy=rxx*0.38; d.ellipse([cx-rxx,cy+dy_-ryy,cx+rxx,cy+dy_+ryy],outline=RED+(a,),width=2+(k==1))
                g.ellipse([cx-rxx,cy+dy_-ryy,cx+rxx,cy+dy_+ryy],outline=REDG+(int(a*0.5),),width=6)
        nrun=12
        for i in range(nrun):
            an=i*2*math.pi/nrun+t*(2.2 if t<SNAP else 0.9)*(1 if i%2 else -1)*0+t*1.6
            dy_=(-55,0,55)[i%3] if t>=WRAP[1] else 0; s_=(0.85,1.0,0.9)[i%3] if t>=WRAP[1] else 1
            x=cx+rx*s_*math.cos(an); y=cy+dy_+rx*s_*0.38*math.sin(an)
            gg=ga(IK[i%len(IK)],fade*(1.0 if math.sin(an)>0 else 0.55)); lay.alpha_composite(gg,(int(x-gg.width/2),int(y-gg.height/2)))
# ---- frame ----
def frame(t):
    dim=0.30*ease(seg(t,DASH[0],IMP))*(1-ease(seg(t,1.4,1.9)))+0.25*ease(seg(t,TSH,SHOT0+0.2))*(1-ease(seg(t,SNAP+0.2,TID+0.3)))
    cv=ImageEnhance.Brightness(bgA.frame(t+T_PV).convert("RGB")).enhance(1-dim).convert("RGBA")
    cx_=cast_x(t); dp,dx=ds_state(t)
    shadow(cv,cx_,96); shadow(cv,dx,110)
    cv=backrow(cv,t,T_PV)
    cv=ground_circle(cv,CI,t,cx_,25*(1+1.2*(TBL<=t<1.6 or TSH<=t<SNAP+0.3)),1.0,add_glow,0.9)
    if DASH[0]<=t<DASH[1]+0.05:
        f=lambda tt:DX0-(DX0-HOLDX)*ease(seg(tt,*DASH))
        for k,d_ in enumerate((0.04,0.08,0.12)): put(cv,GDm[k],f(t-d_))
    if LUNGE[0]<=t<IMP+0.1:
        for k,d_ in enumerate((0.015,0.03,0.05)): put(cv,ga(GDa[k],1-seg(t,LUNGE[1],IMP+0.1)),ds_state(max(min(t-d_,LUNGE[1]),LUNGE[0]))[1])
    cv=tier_aura(cv,t+T_PV,cx_,TIER,RGa,False)
    im=blend_pose(CTRACK,t,"c"); fk=max([0.8*(1-seg(t,tc,tc+0.07)) for tc,_ in CTRACK[1:] if tc<=t<tc+0.07]+[0])
    ret_put(cv,flashed(im,fk),cx_,t,"c")
    cv=tier_aura(cv,t+T_PV,cx_,TIER,RGa,True)
    di=breathe(D[dp],t+T_PV,2.35,1.7) if dp=="ds_idle" else D[dp]
    hk=max([0.7*(1-seg(t,h,h+0.05)) for h in BHIT if h<=t<h+0.05]+[0.95*(1-seg(t,SNAP,SNAP+0.12)) if SNAP<=t<SNAP+0.12 else 0, 0.5*(1-seg(t,IMP,IMP+0.08)) if IMP<=t<IMP+0.08 else 0])
    lv=dlevel(t); DTR,DLVi=debuff_state(t,TIER,lv)
    di=corrupt_sprite(di,t,DLVi,DTR,seed=3)
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); gl=Image.new("RGBA",(W,H),(0,0,0,0))
    # ring back half drawn before the enemy would need splitting; keep simple: thread behind enemy at low alpha, runes in front
    ret_put(cv,flashed(di,hk),dx,t,"ds")
    cv=corrupt_glyphs(cv,t,DLVi,DTR,dx-10,GY-150,RGs,seed=5)
    cv=lunge_fx(cv,t,dx,WIND,LUNGE,IMP+0.08)
    star_shield(lay,gl,t); draw_string(lay,gl,t)
    d=ImageDraw.Draw(lay)
    for h in BHIT:
        if h<=t<h+0.22:
            p=seg(t,h,h+0.22); x,y=en_c(t); x+=random.Random(int(h*100)).uniform(-30,30); y+=random.Random(int(h*77)).uniform(-60,40); r=8+40*ease(p)
            d.ellipse([x-r,y-r*0.8,x+r,y+r*0.8],outline=REDG+(int(240*(1-p)),),width=3); d.ellipse([x-6*(1-p),y-6*(1-p),x+6*(1-p),y+6*(1-p)],fill=(255,245,235,int(255*(1-p))))
    if SNAP<=t<SNAP+0.5:
        p=seg(t,SNAP,SNAP+0.5); x,y=en_c(t); a=int(255*(1-p)**1.2)
        for rr_,wd in ((30+170*ease(p),10),(18+100*ease(p),6)): d.ellipse([x-rr_,y-rr_*0.8,x+rr_,y+rr_*0.8],outline=REDG+(a,),width=max(1,int(wd*(1-p))))
        rc=60*(1-p)**2; d.ellipse([x-rc,y-rc,x+rc,y+rc],fill=(255,248,240,a))
        for k in range(14):
            an=k*0.449; r0=30+110*ease(p); r1=r0+60*(1-p); d.line([(x+math.cos(an)*r0,y+math.sin(an)*r0*0.8),(x+math.cos(an)*r1,y+math.sin(an)*r1*0.8)],fill=(255,225,200,a),width=3)
    cv=add_glow(cv,gl,0.55,7); cv.alpha_composite(lay); cv=add_glow(cv,lay,0.25,5)
    cv=pfx_overlay(cv,t,"opus",layer=gl)
    z,cxx,cyy=cam(t)
    sh=0
    if IMP<=t<IMP+0.35: sh+=7*math.exp(-(t-IMP)/0.08)
    sh+=sum(2.2*math.exp(-(t-h)/0.04) for h in BHIT if 0<=t-h<0.15)
    if SNAP<=t<SNAP+0.5: sh+=9*math.exp(-(t-SNAP)/0.1)
    out=camera(cv,z,cxx,cyy,min(sh,10))
    if IMP<=t<IMP+0.08: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,246,230)),0.4*(1-seg(t,IMP,IMP+0.08)))
    if SNAP<=t<SNAP+0.08: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,236,236)),0.35*(1-seg(t,SNAP,SNAP+0.08)))
    return out
def _cx(a,b,w): return a*(1-w)+b*w
KF=[(0,1.0,960,GY-190),(0.2,1.0,960,GY-190),(WIND[0],1.04,900,GY-195),(LUNGE[0],1.08,870,GY-195),(IMP+0.28,1.28,_cx(IX0,DSTOP,0.45),GY-205),(1.45,1.25,_cx(IX0,DSTOP,0.45),GY-205),
    (TSM+0.1,1.12,IX0+120,GY-215),(TSH,1.12,IX0+140,GY-215),(SHOT0+SFLY+0.3,1.26,_cx(IX0,DREC,0.62),GY-200),(WRAP[0],1.24,_cx(IX0,DREC,0.62),GY-200),
    (SNAP+0.25,1.32,_cx(IX0,DREC,0.75),GY-195),(SNAP+0.6,1.29,_cx(IX0,DREC,0.75),GY-195),(TID+0.6+EXT,1.0,960,GY-190),(T,1.0,960,GY-190)]
cam=make_cam(KF,T)
mix=mk_mix(T)
addp(mix,SFXD+r"\evade_whoosh_1.wav",DASH[0],0.4); ping(mix,WIND[0]+0.08,4200,0.10); addp(mix,SFXD+r"\evade_whoosh_3.wav",LUNGE[0]-0.03,0.7)
addp(mix,XD+r"\xd_s3_open.wav",TBL,0.45); ping(mix,TBL+0.05,1900,0.08)
addp(mix,XD+r"\xd_s2_hit.wav",IMP,0.8); ping(mix,IMP,3600,0.16); ping(mix,IMP+0.02,2400,0.12)
addp(mix,XD+r"\xd_s2_sparkle.wav",TSM+0.05,0.3)
addp(mix,XD+r"\xd_s1_slash.wav",SHOT0-0.03,0.5)
for h in BHIT: ping(mix,h,3000+200*(BHIT.index(h)%3),0.07)
addp(mix,XD+r"\xd_s2_rapid.wav",BHIT[0]-0.02,0.5)
addp(mix,XD+r"\xd_s2_sparkle.wav",WRAP[0],0.3)
addp(mix,XD+r"\xd_s3_burst.wav",SNAP,0.8); addp(mix,XD+r"\xd_s2_hit.wav",SNAP+0.03,0.6)
b=bgm_seg(T,T_PV,"bgm_seg13.wav"); n=min(len(b),len(mix)); mix[:n]+=b[:n]*0.4
if os.environ.get("RENDER","1")=="1":
    keys=[int(x*30) for x in (0.3,0.7,0.84,0.95,1.1,1.6,1.95,2.7,2.95,3.2,3.6,3.95,4.3,5.0,5.8)]
    kf=render(frame,T,"pv_shot13_counter_1080p.mp4",mix,keys=keys); sheet(kf,"pv_shot13_counter_sheet.jpg",cols=5)
