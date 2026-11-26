
from limbuspv.battle import *
from limbuspv.paths import config
SFXD=L+r"\battle_assets\sfx_recorded"; XD=SFXD+r"\don_magicalgirl"
FROM=os.environ.get("TR_FROM","sonnet"); TO=os.environ.get("TR_TO","opus")
random.seed(12)
T=float(os.environ.get("T_OVR","2.6")); IX0,DX0=650,1270; T_PV=38.0 if TO=="opus" else 56.0
bgOld=stage_for(FROM); bgNew=stage_for(TO)
S={n:claude(n,"idle") for n in ["idle"]}
_PV=CH   # switch sprites (sw_*) live with the other Claude chibis
def _ld(n): im=Image.open(os.path.join(_PV,n+".png")).convert("RGBA"); im=im.crop(im.getbbox()); f=M*SCJ["claude"][n]; return im.resize((max(1,int(im.width*f)),max(1,int(im.height*f))),Image.LANCZOS)
_SJ=json.load(open(config("sprite_scale.json"))); SCJ["claude"].update({k:v for k,v in _SJ["claude"].items() if k.startswith("sw_")})
S["sw_a_raise"]=_ld("sw_a_raise"); S["sw_b_pray"]=_ld("sw_b_pray")
_bk=Image.open(os.path.join(_PV,"sw_book_layer.png")).convert("RGBA"); _f=M*SCJ["claude"]["sw_a_raise"]
BOOK=_bk.resize((max(1,int(_bk.width*_f)),max(1,int(_bk.height*_f))),Image.LANCZOS)
_ob=Image.open(os.path.join(_PV,"sw_book_open.png")).convert("RGBA"); _fo=M*SCJ["claude"]["c3_0_release"]*1.35
BOOKO=_ob.resize((max(1,int(_ob.width*_fo)),max(1,int(_ob.height*_fo))),Image.LANCZOS)
_r=S["sw_a_raise"]; BOOK_IN_RAISE=(_r.width-BOOK.width/2-2, BOOK.height/2)   # book centre inside raise sprite (top-right)
D={n:ds(n) for n in ["ds_idle","ds_guard"]}
SEQD=L+r"\vfx\transitions\\"[:-1]+FROM+"_to_"+TO
SEQ=[Image.open(os.path.join(SEQD,f)).convert("RGBA") for f in sorted(os.listdir(SEQD)) if f.endswith(".png")]
SEQg=[s.resize((470,132),Image.LANCZOS) for s in SEQ]; SEQv=[s.resize((430,430),Image.LANCZOS) for s in SEQ]
def glyphs(tier):
    RD=L+r"\vfx\runes\\"[:-1]+tier+r"\glow"; RG=[Image.open(os.path.join(RD,f)).convert("RGBA") for f in sorted(os.listdir(RD))[:14]]
    RG=[r.crop(r.getbbox()) for r in RG]; RG=[r.resize((int(64*r.width/max(r.size)),int(64*r.height/max(r.size))),Image.LANCZOS) for r in RG]
    return [r.resize((max(1,int(r.width*0.5)),max(1,int(r.height*0.5))),Image.LANCZOS) for r in RG]
RGold=glyphs(FROM) if FROM!="sonnet" else None; RGnew=glyphs(TO)
TCH=0.20; TPRAY=0.78; SEQ0=0.80; FPS_SEQ=24; BURST=SEQ0+12/FPS_SEQ; TREL=BURST; TIDLE=1.98; TBACK=1.80

_ci=lambda n: Image.open(L+r"\vfx\magic_circles\circle_"+n+".png").convert("RGBA").resize((420,420),Image.LANCZOS)
CIold=_ci(FROM); CInew=_ci(TO); SEQs=[q.resize((420,420),Image.LANCZOS) for q in SEQ]
_yy,_xx=np.mgrid[0:420,0:420]; _rr=np.hypot(_xx-210,_yy-210)/210
_core=np.clip((_rr-0.25)/0.35,0.18,1.0)          # dim the filled bright core of the transition frames
def _decore(im):
    a=np.asarray(im).astype(np.float32); a[...,3]*=_core; return Image.fromarray(a.clip(0,255).astype(np.uint8),"RGBA")
SEQs=[_decore(q) for q in SEQs]
def _fade(im,a): im=im.copy(); im.putalpha(im.getchannel("A").point(lambda v,a=a:int(v*a))); return im
def circ_layers(t,cx_):
    """Old-tier circle sits under the feet -> lifts to waist height and opens up -> morphs into the new-tier circle
    (transition sequence) -> settles back under the feet. Returns (back_half, front_half, glow strength)."""
    up=ease2(seg(t,TCH+0.08,SEQ0)); dn=ease2(seg(t,BURST+0.12,TBACK-0.02)); lift=up*(1-dn)
    tend=SEQ0+len(SEQs)/FPS_SEQ
    if t<SEQ0-0.12: im=CIold
    elif t<SEQ0: im=Image.blend(CIold,SEQs[0],seg(t,SEQ0-0.12,SEQ0))
    elif t<tend-0.2: im=SEQs[min(int((t-SEQ0)*FPS_SEQ),len(SEQs)-1)]
    elif t<tend: im=Image.blend(SEQs[-1],CInew,seg(t,tend-0.2,tend))
    else: im=CInew
    spin=1+2.2*lift
    ang=-(t+6)*25 - 55*ease2(seg(t,TCH,BURST))*1.0 - 40*ease2(seg(t,BURST,tend))
    w=int(340*(1+0.18*lift)); h=int(96+92*lift)
    c=im.rotate(ang,resample=Image.BICUBIC).resize((w,h),Image.LANCZOS)
    yc=GY-170*lift + 3*math.sin(t*6)*lift
    x0,y0=int(cx_-w/2),int(yc-h/2)
    back=Image.new("RGBA",(W,H),(0,0,0,0)); front=Image.new("RGBA",(W,H),(0,0,0,0))
    back.alpha_composite(c.crop((0,0,w,h//2)),(x0,y0)); front.alpha_composite(_fade(c.crop((0,h//2,w,h)),1-0.35*lift),(x0,y0+h//2))
    g=0.9*(1+0.35*lift)
    if lift>0.02:   # thin light pillar linking the lifted circle to its floor footprint
        d=ImageDraw.Draw(back); col=TIERCOL[TO if t>=BURST else FROM]["glow"] if FROM!="sonnet" or t>=BURST else (255,190,140)
        for i_ in range(6):
            yy=GY-6*i_; a_=int(70*lift*(1-i_/6)); d.ellipse([cx_-150,yy-30,cx_+150,yy+30],outline=col+(a_,),width=2)
    return back,front,g

hits=[]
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

def frame(t):
    after=t>=BURST
    bg=(bgNew if after else bgOld).frame(t+T_PV).convert("RGB")
    dim=0.30*ease2(seg(t,TPRAY,BURST))*(1-ease2(seg(t,BURST,BURST+0.5)))
    cv=ImageEnhance.Brightness(bg).enhance(1-dim).convert("RGBA")
    cx_=IX0; dx=DX0+18*ease(seg(t,BURST+0.05,BURST+0.2))*(1-ease2(seg(t,1.7,2.3)))
    shadow(cv,cx_,96); shadow(cv,dx,110)
    cv=backrow(cv,t,T_PV)
    CL=circ_layers(t,cx_); cv=add_glow(cv,CL[0],CL[2],8)   # floating tier circle: back half
    # tier aura: old fades out while charging, new appears at burst
    if FROM!="sonnet" and not after: cv=tier_aura(cv,t+T_PV,cx_,FROM,RGold,False)
    if after: cv=tier_aura(cv,t+T_PV,cx_,TO,RGnew,False)
    CT=[(0,"idle"),(TCH,"sw_a_raise"),(TPRAY,"sw_b_pray"),(TIDLE,"idle")]
    im=blend_pose(CT,t,"c")
    fk=max([0.8*(1-seg(t,tc,tc+0.07)) for tc in (TCH,TPRAY,TIDLE) if tc<=t<tc+0.07]+[0])
    ret_put(cv,flashed(im,fk),cx_,t,"c")
    # floating book: leaves the raised hands at TPRAY, rises above her head, hovers with a glow, comes back down before idle
    if TPRAY-0.02<=t<TBACK+0.36:
        r_=S["sw_a_raise"]; ox,oy=cx_-r_.width/2, GY-r_.height+5; hand=(ox+BOOK_IN_RAISE[0], oy+BOOK_IN_RAISE[1])
        top=(cx_+4, GY-S["sw_b_pray"].height-70)
        if t<TPRAY+0.40: q=ease2(seg(t,TPRAY,TPRAY+0.40)); p_=(hand[0]+(top[0]-hand[0])*q, hand[1]+(top[1]-hand[1])*q)
        elif t<TBACK: p_=(top[0], top[1]+5*math.sin((t-TPRAY)*5))
        else:
            idl=S["idle"]; hb=(cx_+idl.width*0.12, GY-idl.height*0.55); q=ease2(seg(t,TBACK,TBACK+0.34))
            p_=(top[0]+(hb[0]-top[0])*q+70*math.sin(math.pi*q), top[1]+(hb[1]-top[1])*q)   # arcs out in front, not through her head
        sc_=1.0 if t<TBACK else 1-0.45*ease2(seg(t,TBACK,TBACK+0.34))
        op=ease2(seg(t,TPRAY+0.05,TPRAY+0.30))*(1-ease2(seg(t,TBACK,TBACK+0.12)))      # closed -> open flat -> closed
        def _sz(im_,k_): return im_.resize((max(1,int(im_.width*k_)),max(1,int(im_.height*k_))),Image.LANCZOS)
        wob=2.5*math.sin(t*3)
        bc=_sz(BOOK,sc_).rotate(wob,resample=Image.BICUBIC,expand=True); bo=_sz(BOOKO,sc_*(0.6+0.4*op)).rotate(wob*0.5,resample=Image.BICUBIC,expand=True)
        Wd=max(bc.width,bo.width); Hd=max(bc.height,bo.height); bi=Image.new("RGBA",(Wd,Hd),(0,0,0,0))
        bc.putalpha(bc.getchannel("A").point(lambda v,a=1-op:int(v*a))); bo.putalpha(bo.getchannel("A").point(lambda v,a=op:int(v*a)))
        bi.alpha_composite(bc,((Wd-bc.width)//2,(Hd-bc.height)//2)); bi.alpha_composite(bo,((Wd-bo.width)//2,(Hd-bo.height)//2))
        if op>0.6 and TPRAY+0.3<=t<TBACK:   # pages glow + runes drifting up off the open pages
            for i_ in range(6):
                qq=((t*0.9+i_/6)%1); gx=p_[0]-26+i_*10+6*math.sin(t*3+i_); gy=p_[1]-10-60*qq
                gg_=RGnew[i_%len(RGnew)]; gg_=gg_.copy(); gg_.putalpha(gg_.getchannel("A").point(lambda v,a=math.sin(math.pi*qq):int(v*a)))
                cv.alpha_composite(gg_,(int(gx-gg_.width/2),int(gy-gg_.height/2)))
        gl=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(gl); pul=0.75+0.25*math.sin(t*8)
        col=TIERCOL[TO]["glow"] if t>=BURST else (255,200,150)
        gd.ellipse([p_[0]-46,p_[1]-46,p_[0]+46,p_[1]+46],fill=col+(int(110*pul),)); cv=add_glow(cv,gl.filter(ImageFilter.GaussianBlur(14)),0.7,4)
        # thin light beam between book and praying hands
        if TPRAY+0.3<=t<TBACK:
            bl=Image.new("RGBA",(W,H),(0,0,0,0)); bd=ImageDraw.Draw(bl); a_=int(120*seg(t,TPRAY+0.3,TPRAY+0.5))
            bd.line([(p_[0],p_[1]+bi.height/2),(cx_+6,GY-S["sw_b_pray"].height*0.62)],fill=col+(a_,),width=3); cv=add_glow(cv,bl,0.6,5)
        if t>TBACK+0.26: bi.putalpha(bi.getchannel("A").point(lambda v,a=1-seg(t,TBACK+0.26,TBACK+0.36):int(v*a)))   # hand-off to the idle sprite's book
        cv.alpha_composite(bi,(int(p_[0]-bi.width/2),int(p_[1]-bi.height/2)))
    cv=add_glow(cv,CL[1],CL[2],8)   # floating tier circle: front half
    if FROM!="sonnet" and not after: cv=tier_aura(cv,t+T_PV,cx_,FROM,RGold,True)
    if after: cv=tier_aura(cv,t+T_PV,cx_,TO,RGnew,True)
    di=blend_pose([(0,"ds_idle"),(BURST+0.05,"ds_guard"),(1.8,"ds_idle")],t,"d")
    DTR,DLVi=debuff_state(t,TO,0)
    if DLVi: di=corrupt_sprite(di,t,DLVi,DTR,seed=3)
    ret_put(cv,di,dx,t,"ds")
    if DLVi: cv=corrupt_glyphs(cv,t,DLVi,DTR,dx-10,GY-150,[r.resize((max(1,int(r.width*0.64)),max(1,int(r.height*0.64)))) for r in glyphs(DTR)],seed=5)
    # charge: glyphs of the new tier spiral into Claude before the burst
    fx=Image.new("RGBA",(W,H),(0,0,0,0)); dr=ImageDraw.Draw(fx)
    if TPRAY<=t<BURST:
        q=seg(t,TPRAY,BURST)
        for i in range(18):
            ph=(i/18+t*0.9)%1; r=260*(1-ph)+20; an=i*2.4+t*4
            g=RGnew[i%len(RGnew)]; x=cx_+r*math.cos(an); y=GY-S["sw_b_pray"].height-70+r*0.55*math.sin(an)
            fx.alpha_composite(g,(int(x-g.width/2),int(y-g.height/2)))
        cyb=GY-S["sw_b_pray"].height-70; rr_=40+30*q; dr.ellipse([cx_-rr_,cyb-rr_,cx_+rr_,cyb+rr_],outline=TIERCOL[TO]["main"]+(int(160*q),),width=3)
    if BURST<=t<BURST+0.5:   # shockwave rings
        p=seg(t,BURST,BURST+0.5); a=int(255*(1-p)**1.2)
        for rr_,wd in ((60+900*ease(p),10),(30+520*ease(p),6)):
            dr.ellipse([cx_-rr_,GY-170-rr_*0.6,cx_+rr_,GY-170+rr_*0.6],outline=TIERCOL[TO]["main"]+(a,),width=max(1,int(wd*(1-p))))
        for i in range(24):
            an=i*0.2618; d_=40+520*ease(p); g=RGnew[i%len(RGnew)]
            gg=g.copy(); gg.putalpha(gg.getchannel("A").point(lambda v,a=(1-p):int(v*a))); fx.alpha_composite(gg,(int(cx_+d_*math.cos(an)-g.width/2),int(GY-170+d_*0.6*math.sin(an)-g.height/2)))
    cv=add_glow(cv,fx,0.7,6); cv.alpha_composite(fx)
    z,cxx,cyy=cam(t)
    out=camera(cv,z,cxx,cyy,shake(t))
    if BURST<=t<BURST+0.14:
        col=(255,246,230) if TO=="opus" else (255,200,200)
        out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),col),0.75*(1-seg(t,BURST,BURST+0.14)))
    if TO=="fable" and (BURST-0.03<=t<BURST+0.35 or 1.0<=t<1.06):
        o=np.asarray(out.convert("RGB")).copy(); rg=np.random.default_rng(int(t*30)); sh_=int(6+14*(1-seg(t,BURST,BURST+0.35)))
        o[...,0]=np.roll(o[...,0],sh_,1); o[...,2]=np.roll(o[...,2],-sh_,1)
        for _ in range(9):
            y0=int(rg.integers(0,H-40)); h_=int(rg.integers(6,46)); o[y0:y0+h_]=np.roll(o[y0:y0+h_],int(rg.integers(-80,80)),1)
        out=Image.fromarray((o.astype(np.float32)*np.array([1.15,0.88,0.88])).clip(0,255).astype(np.uint8))
    return out
def shake(t):
    a=0.8*ease2(seg(t,TCH,BURST))*(t<BURST)
    if BURST<=t<BURST+0.4: a+=(9 if TO=="opus" else 12)*math.exp(-(t-BURST)/0.1)
    return a
KF=[(0,1.0,960,GY-190),(TCH,1.02,930,GY-200),(TPRAY+0.1,1.12,IX0+60,GY-230),(BURST,1.30,IX0+90,GY-220),(BURST+0.15,1.26,IX0+120,GY-205),(2.45,1.0,960,GY-190),(3.0,1.0,960,GY-190)]
def _raw(t):
    for a,b in zip(KF,KF[1:]):
        if a[0]<=t<=b[0]: q=ease2(seg(t,a[0],b[0])); return (a[1]+(b[1]-a[1])*q,a[2]+(b[2]-a[2])*q,a[3]+(b[3]-a[3])*q)
    return KF[-1][1:]
_tt=np.arange(-0.5,T+0.5,1/120); _C=np.array([_raw(x) for x in _tt]); _C=np.stack([gaussian_filter(_C[:,i],0.05*120,mode="nearest") for i in range(3)],1)
def cam(t): i=int(round((t+0.5)*120)); return tuple(_C[min(max(i,0),len(_C)-1)])
SR=48000; mix=np.zeros((int(T*SR),2),np.float32)
def addarr(a,t0,vol):
    i=int(t0*SR); n=min(len(a),len(mix)-i)
    if n>0: mix[i:i+n]+=a[:n]*vol
def addp(p,t0,vol): a,_=load_wav(p); addarr(a,t0,vol)
rev,_=load_wav(XD+r"\xd_s3_burst.wav"); rev=rev[::-1].copy(); pk=int(np.argmax(np.abs(rev).max(1))); addarr(rev,BURST-pk/SR,0.7)
addp(XD+r"\xd_s2_sparkle.wav",TCH+0.05,0.4); addp(XD+r"\xd_s3_open.wav",TPRAY,0.55); addp(XD+r"\xd_s3_burst.wav",BURST-0.01,1.0); addp(XD+r"\xd_s2_sparkle.wav",BURST+0.25,0.5)
if TO=="fable":
    n=int(0.9*SR); tt_=np.arange(n)/SR; x=np.sin(2*np.pi*42*tt_)*np.exp(-tt_/0.35)*0.6+np.random.default_rng(1).standard_normal(n)*np.exp(-tt_/0.08)*0.15
    addarr(np.stack([x,x],1),BURST,0.9)
subprocess.run([FF,"-y","-loglevel","error","-ss",str(T_PV),"-t",str(T),"-i",L+r"\battle_assets\bgm_passion_red.mp3","-ac","2","-ar","48000","bgm_tr.wav"])
bgm,_=load_wav("bgm_tr.wav"); n=min(len(bgm),len(mix)); mix[:n]+=bgm[:n]*0.4
OUT="pv_shot11_switch_opus" if TO=="opus" else "pv_shot14_switch_fable"
if os.environ.get("RENDER","1")=="1":
    kf=render(frame,T,OUT+"_1080p.mp4",mix,keys=(4,12,22,30,38,44,48,54,62,72))
    sheet(kf,OUT+"_sheet.jpg",cols=5)
