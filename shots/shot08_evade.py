
from limbuspv.battle import *
from limbuspv.paths import config
SFXD=L+r"\battle_assets\sfx_recorded"
random.seed(3)
T=float(os.environ.get("T_OVR","3.0")); T_PV=22.0
IX0=650; DX0=1270; DSTOP=956; TC=0.86
DASH=(0.25,0.50); WIND=(0.50,0.84); LUNGE=(0.84,0.92); HOLDX=DSTOP+70
bgA=ChaplainBG("Battle_The_Chaplain_1_BG.png")
SCl={n:claude(n) for n in ["idle","evade"]}
SDs={n:ds(n) for n in ["ds_idle","ds_move","ds_attack"]}
GC=[ghost(SCl["evade"],a,(140,185,255)) for a in (0.5,0.3,0.16)]
GDm=[ghost(SDs["ds_move"],a,(150,170,230)) for a in (0.45,0.28,0.14)]
GDa=[ghost(SDs["ds_attack"],a,(150,170,230)) for a in (0.5,0.32,0.18)]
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

def whiff(cv,x,y,p):
    if not (0<p<1): return
    l=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(l); A=int(220*(1-p))
    for i in range(5):
        yy=y-70+i*33; Ln=155*(0.6+0.4*math.sin(i*1.7)); x0=x-270*p
        d.line([(x0,yy),(x0+Ln,yy)],fill=(255,255,255,A),width=3)
    cv.alpha_composite(l)
def frame(t):
    dim=0.45*ease(seg(t,DASH[0],0.8))*(1-ease(seg(t,1.85,2.4)))
    cv=ImageEnhance.Brightness(bgA.frame(t+T_PV).convert("RGB")).enhance(1-dim).convert("RGBA"); dg=[]; cg=[]
    if t<DASH[0]: dp="ds_idle"; dx=DX0
    elif t<DASH[1]:
        dp="ds_move"; f=lambda tt:DX0-(DX0-HOLDX)*ease(seg(tt,*DASH)); dx=f(t); dg=[(GDm[k],f(t-d_)) for k,d_ in enumerate((0.04,0.08,0.12))]
    elif t<WIND[1]:   # stops in front of her, coils back, trembles
        dp="ds_attack"; dx=HOLDX+16*ease2(seg(t,WIND[0],WIND[0]+0.18))+1.6*math.sin(t*70)*seg(t,WIND[0]+0.12,WIND[1])
    elif t<1.75:      # explosive lunge
        dp="ds_attack"; f=lambda tt:(HOLDX+16)+((DSTOP-96)-(HOLDX+16))*seg(tt,*LUNGE)**2.2-12*seg(tt,LUNGE[1],1.75); dx=f(t)
        dg=[(GDa[k],f(max(t-d_,LUNGE[0]))) for k,d_ in enumerate((0.015,0.03,0.05))] if t<LUNGE[1]+0.12 else []
    else: dp="ds_idle"; dx=(DSTOP-108)+(DX0-(DSTOP-108))*ease(seg(t,1.85,2.4))
    if t<TC: cp="idle"; ix=IX0
    elif t<1.75:
        cp="evade"; f=lambda tt:IX0-192*ease(seg(tt,TC,TC+0.16))-8*seg(tt,TC+0.16,1.75); ix=f(t)
        cg=[(GC[k],f(t-d_)) for k,d_ in enumerate((0.03,0.06,0.09))] if t<TC+0.3 else []
    else: cp="idle"; ix=(IX0-200)+200*ease(seg(t,1.85,2.3))
    shadow(cv,ix,96); shadow(cv,dx,110)
    for g,x in dg+cg: put(cv,g,x)
    ci=breathe(SCl[cp],t+T_PV,2.7,0.0) if cp=="idle" else SCl[cp]
    di=breathe(SDs[dp],t+T_PV,2.35,1.7) if dp=="ds_idle" else SDs[dp]
    ret_put(cv,flashed(ci,0.8*(1-seg(t,TC,TC+0.07)) if TC<=t<TC+0.07 else 0),ix,t,"c")
    _tr,_lv=dstate("ds","sonnet",0)
    if _lv: di=corrupt_sprite(di,t,_lv,_tr,seed=3)
    ret_put(cv,flashed(di,0.8*(1-seg(t,LUNGE[0],LUNGE[0]+0.07)) if LUNGE[0]<=t<LUNGE[0]+0.07 else 0),dx,t,"ds")
    if _lv: cv=corrupt_glyphs(cv,t,_lv,_tr,dx-10,GY-150,tier_glyphs(_tr),seed=5)
    cv=lunge_fx(cv,t,dx,WIND,LUNGE,LUNGE[1]+0.12)
    whiff(cv,dx-70,GY-150,seg(t,LUNGE[1],LUNGE[1]+0.35))
    z=1+0.12*ease(seg(t,DASH[0],WIND[0]+0.2))+0.13*ease(seg(t,LUNGE[0]-0.05,LUNGE[1]+0.1))-0.25*ease(seg(t,1.85,2.5)); k=ease(seg(t,DASH[0],0.9))-ease(seg(t,1.85,2.5))
    cx=W/2+((ix+dx)/2-W/2)*k; cy=GY-190
    return camera(cv,z,cx,cy,5 if TC<=t<TC+0.1 else 0)
SR=48000; mix=np.zeros((int(T*SR),2),np.float32)
a,_=load_wav(SFXD+r"\evade_whoosh_1.wav"); i0=int((TC-0.05)*SR); n=min(len(a),len(mix)-i0); mix[i0:i0+n]+=a[:n]
_n=int(0.35*SR); _t=np.arange(_n)/SR; _p=np.sin(2*np.pi*4200*_t)*np.exp(-_t/0.08)+0.4*np.sin(2*np.pi*6300*_t)*np.exp(-_t/0.05); _i=int((WIND[0]+0.08)*SR); mix[_i:_i+_n]+=np.stack([_p,_p],1)*0.10
subprocess.run([FF,"-y","-loglevel","error","-ss",str(T_PV),"-t",str(T),"-i",L+r"\battle_assets\bgm_passion_red.mp3","-ac","2","-ar","48000","bgm_seg8.wav"])
bgm,_=load_wav("bgm_seg8.wav"); n=min(len(bgm),len(mix)); mix[:n]+=bgm[:n]*0.4
kf=render(frame,T,"pv_shot08_evade_1080p.mp4",mix,keys=(8,14,18,22,25,26,27,29,34,45,60,80))
sheet(kf,"pv_shot08_evade_sheet.jpg")
