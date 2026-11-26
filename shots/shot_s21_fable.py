
from limbuspv.battle import *
from limbuspv.paths import config
SFXD=L+r"\battle_assets\sfx_recorded"; XD=SFXD+r"\don_magicalgirl"
random.seed(7)
T=float(os.environ.get("T_OVR","5.0")); IX0,DX0=650,1270; T_PV=58.0
bgA=stage_for("fable"); TIER="fable"
POSE3=os.environ.get("POSE3","s2_1b_typeset")
POSE3D=os.environ.get("POSE3D",POSE3)
S={n:claude(n,"idle") for n in ["idle","s2_1a_spread","s2_1b_typeset","s2_1c_unleash","c3_b_close","c3_0_release"]+([POSE3D] if POSE3D!=POSE3 else [])+([POSE3] if POSE3 not in ("s2_1b_typeset",) else [])}
D={n:ds(n) for n in ["ds_idle","ds_hurt"]}
RD=L+r"\vfx\runes\fable\glow"; RG=[Image.open(os.path.join(RD,f)).convert("RGBA") for f in sorted(os.listdir(RD))[:14]]
RG=[r.crop(r.getbbox()) for r in RG]; RG=[r.resize((int(64*r.width/max(r.size)),int(64*r.height/max(r.size))),Image.LANCZOS) for r in RG]
RGa=[r.resize((max(1,int(r.width*0.5)),max(1,int(r.height*0.5))),Image.LANCZOS) for r in RG]
def GLY_OF(tr,_c={}):
    if tr not in _c:
        d_=L+r"\vfx\runes\\"[:-1]+tr+r"\glow"; g_=[Image.open(os.path.join(d_,f)).convert("RGBA") for f in sorted(os.listdir(d_))[:14]]
        g_=[r.crop(r.getbbox()) for r in g_]; _c[tr]=[r.resize((max(1,int(64*r.width/max(r.size)*0.32)),max(1,int(64*r.height/max(r.size)*0.32))),Image.LANCZOS) for r in g_]
    return _c[tr]
RGs=[r.resize((max(1,int(r.width*0.32)),max(1,int(r.height*0.32))),Image.LANCZOS) for r in RG]
RGm=[r.resize((max(1,int(r.width*0.45)),max(1,int(r.height*0.45))),Image.LANCZOS) for r in RG]
CI=Image.open(L+r"\vfx\magic_circles\circle_fable.png").convert("RGBA").resize((420,420),Image.LANCZOS)
# ---- timeline ----
TSP=0.35                      # spread (wind-up)
C1=0.95; BUILD=(1.0,1.5); NB=6; BAR0=1.52; BDT=0.06; BFLY=0.14      # coin 1: typeset panel, bars fire
C2=2.00; FLYP=(2.05,2.30); SHAT=2.30; NRAIN=70; RAIN=(2.32,2.80)
REL=2.92     # coin 2: panel flies up, shatters into rune rain
C3=3.32; BRK=(3.36,3.60); LOCK=3.60; CRUSH=(3.80,3.92); BOOM=3.92     # coin 3: frame lock + crush
TEND=4.32
bars=[BAR0+i*BDT for i in range(NB)]; barhits=[b+BFLY for b in bars]
rain=[(random.uniform(*RAIN), random.choice(RGm), random.uniform(-95,95), random.uniform(0.16,0.24)) for _ in range(NRAIN)]
rainhits=sorted([r0+fl for (r0,g,x,fl) in rain])
hits=barhits+rainhits+[BOOM]; H1=barhits[0]
PW,PH=250,170    # panel size
def add_glow(cv,lay,strength=1.0,blur=10):
    a=np.asarray(lay).astype(np.float32); rgb=a[...,:3]*(a[...,3:]/255)
    g=np.stack([gaussian_filter(rgb[...,c],blur) for c in range(3)],-1)
    base=np.asarray(cv.convert("RGBA")).astype(np.float32); base[...,:3]+=(rgb*0.9+g*1.6)*strength
    return Image.fromarray(np.clip(base,0,255).astype(np.uint8))

def cast_x(t):
    x=IX0
    x+= -6*ease2(seg(t,TSP,C1))*(t<C1)
    if t>=C1: x+=36*back_out(seg(t,C1,C1+0.18))-6
    if t>=C2: x+=22*back_out(seg(t,C2,C2+0.16))
    if t>=REL: x+=-14*ease2(seg(t,REL,REL+0.2))
    if t>=C3: x+=30*back_out(seg(t,C3,C3+0.16))
    if t>=TEND: x=IX0+(x-IX0)*(1-ease2(seg(t,TEND+0.1,TEND+0.6)))
    return x
def ds_x(t):
    if t<H1: return DX0
    kb=sum(10*ease(seg(t,h,h+0.1))+5*math.exp(-(t-h)/0.04)*(t>=h) for h in barhits)
    kb+=sum(1.2*ease(seg(t,h,h+0.08)) for h in rainhits)
    kb+=-20*ease2(seg(t,BRK[0],LOCK))          # pulled slightly in by the frame
    kb+=85*ease(seg(t,BOOM,BOOM+0.18))
    return DX0+kb*(1-ease2(seg(t,TEND,TEND+0.65)))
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
def hit_shake(t):
    a=sum(2.6*math.exp(-(t-h)/0.045) for h in hits if 0<=t-h<0.2)
    if BOOM<=t<BOOM+0.3: a+=9*math.exp(-(t-BOOM)/0.09)
    return min(a*1.5,13)


def _bbox(im):
    a=np.asarray(im).astype(int); r,g,b,al=[a[...,i] for i in range(4)]
    m=(al>200)&(r>60)&(r<120)&(g>30)&(g<75)&(b>15)&(b<55)&(r-b>35)
    lab,k=ndimage.label(ndimage.binary_closing(m,iterations=3)); sz=ndimage.sum(m,lab,range(1,k+1)); o=ndimage.find_objects(lab)[int(np.argmax(sz))]
    return o[1].start,o[0].start,o[1].stop,o[0].stop
from scipy import ndimage
_rel=S["c3_0_release"]; bx0,by0,bx1,by1=_bbox(_rel); BKBOX=(bx0-4,max(0,by0-16),bx1+5,by1+3)
BOOK=_rel.crop(BKBOX)
_ra=np.asarray(_rel).copy(); _ra[BKBOX[1]:BKBOX[3],BKBOX[0]:BKBOX[2],3]=0; S["c3_0_release_nobook"]=Image.fromarray(_ra)
_fr=S[POSE3]; FB=_bbox(_fr)
CB=_bbox(S["c3_b_close"]); CBW=CB[2]-CB[0]
def sprite_origin(name,x):
    im=S[name]; return (x-im.width/2, GY-im.height+5)
def book_state(t,cx_):
    """free-flying book: lifts off the palm at REL, HOVERS in place through coin 3, then returns to her hands for c3_b_close"""
    if not (REL<=t<TEND+0.02): return None
    ox,oy=sprite_origin("c3_0_release",cast_x(REL+0.05))
    sx,sy=ox+(BKBOX[0]+BKBOX[2])/2, oy+(BKBOX[1]+BKBOX[3])/2
    lift=ease2(seg(t,REL,REL+0.32))
    hx,hy=sx+6, sy-34                                   # hover point
    x=sx+(hx-sx)*lift; y=sy+(hy-sy)*lift+4*math.sin((t-REL)*4.2)*lift
    rot=6*math.sin((t-REL)*3.1)
    RET0=BOOM+0.12
    if t>=RET0:                                         # return to her hands (book position in c3_b_close)
        cx2,cy2=sprite_origin("c3_b_close",cast_x(TEND)); tx,ty=cx2+(CB[0]+CB[2])/2, cy2+(CB[1]+CB[3])/2
        q=ease2(seg(t,RET0,TEND)); x=x+(tx-x)*q; y=y+(ty-y)*q-30*math.sin(math.pi*q); rot*=1-q
        scl_=1+(CBW/BOOK.width-1)*q
    else: scl_=1.0
    img=BOOK.resize((max(1,int(BOOK.width*scl_)),max(1,int(BOOK.height*scl_))),Image.LANCZOS).rotate(rot,resample=Image.BICUBIC,expand=True)
    return img,x,y,1.0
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


# ===================== Fable page damage (env PAGEDMG = burn | tear | corrupt) =====================
from scipy.ndimage import gaussian_filter as _gf
PAGEDMG=os.environ.get("PAGEDMG","")
_NOW=[0.0]
_rs=np.random.RandomState(31)
_N1=_gf(_rs.rand(PH,PW),9); _N2=_gf(_rs.rand(PH,PW),3)
_N=(_N1-_N1.min())/(_N1.max()-_N1.min())*0.75+(_N2-_N2.min())/(_N2.max()-_N2.min())*0.25
_yy,_xx=np.mgrid[0:PH,0:PW]
_ED=np.minimum(np.minimum(_xx,PW-1-_xx),np.minimum(_yy,PH-1-_yy))/(min(PW,PH)/2)
_HOLES=[(70,55,0.0),(185,118,0.15),(128,140,0.3)]
def _tear_paths():
    rr=random.Random(5); paths=[]
    for (x0,y0,ang,ln) in ((PW*0.62,0,1.75,0.85),(0,PH*0.55,0.12,0.55),(PW,PH*0.30,3.05,0.45)):
        pts=[(x0,y0)]; a=ang
        for k in range(14):
            a+=rr.uniform(-0.55,0.55); st=ln*max(PW,PH)/14
            pts.append((pts[-1][0]+math.cos(a)*st,pts[-1][1]+math.sin(a)*st))
        paths.append(pts)
    return paths
_TEARS=_tear_paths()
def _page_u(): return min(max((_NOW[0]-BUILD[0])/(SHAT-BUILD[0]),0),1)
def damage_page(im):
    mode=PAGEDMG
    if not mode: return im
    t=_NOW[0]; u=_page_u(); a=np.asarray(im).astype(np.float32)
    if a.shape[0]!=PH or a.shape[1]!=PW: return im
    al=a[...,3]
    if mode=="burn":
        v=_ED*0.62+_N*0.38
        for (hx,hy,h0) in _HOLES:
            d=np.sqrt((_xx-hx)**2+(_yy-hy)**2)/60.0; v=np.minimum(v,d*0.9+_N*0.25+0.12-0.15*max(0,u-h0))
        th=0.10+0.30*u
        fl=0.75+0.25*math.sin(t*31)*math.sin(t*13.7)
        gone=v<th; char=(v>=th)&(v<th+0.035); emb=(v>=th+0.035)&(v<th+0.065); sc=(v>=th+0.065)&(v<th+0.16)
        k=((v-th-0.065)/0.095).clip(0,1)
        a[...,:3]=np.where(sc[...,None],a[...,:3]*(0.35+0.65*k[...,None])+np.array([40,12,0])*(1-k[...,None]),a[...,:3])
        a[...,:3]=np.where(char[...,None],np.array([34,12,8],np.float32),a[...,:3])
        a[...,:3]=np.where(emb[...,None],np.array([255,120+60*fl,50],np.float32),a[...,:3])
        al[gone]=0
    elif mode=="tear":
        gap=3+9*u
        m=Image.new("L",(PW,PH),0); d=ImageDraw.Draw(m)
        for pts in _TEARS:
            n=max(2,int(len(pts)*(0.45+0.55*u)))
            jag=[(x+(3 if i%2 else -3),y+(2 if i%3 else -2)) for i,(x,y) in enumerate(pts[:n])]
            d.line(jag,fill=255,width=int(gap))
        mm=np.asarray(m).astype(np.float32)/255
        edge=(_gf(mm,2.2)>0.08)&(mm<0.5)
        a[...,:3]=np.where(edge[...,None],a[...,:3]*0.45+np.array([60,8,8]),a[...,:3])
        al[:]=al*(1-mm)
        # glow strip inside the gaps (red light leaking through)
        glow=(_gf(mm,1.2)>0.4)
        fl=0.7+0.3*math.sin(t*27)
        a[...,:3]=np.where(glow[...,None],np.array([255,70+40*fl,60],np.float32),a[...,:3]); al[glow]=np.maximum(al[glow],170*fl)
        # the piece right of the main tear slips down a little
        sh=int(5*u)
        if sh>0:
            right=_xx>PW*0.62+(_yy*0.15)
            b=a.copy(); b[sh:][right[sh:]]=a[:-sh][right[sh:]]; b[:sh][right[:sh]]=0; a=b; al=a[...,3]
    elif mode=="corrupt":
        st=int(t*14); rr=random.Random(st)
        out=a.copy()
        for _ in range(int(3+8*u)):                                   # shifted horizontal bands
            y0=rr.randint(0,PH-6); hh=rr.randint(3,14); dx=rr.choice((-1,1))*rr.randint(4,int(10+26*u))
            out[y0:y0+hh]=np.roll(a[y0:y0+hh],dx,axis=1)
        for _ in range(int(2+6*u)):                                   # missing / noise blocks
            bw,bh=rr.randint(10,40),rr.randint(6,22); x0,y0=rr.randint(0,PW-bw),rr.randint(0,PH-bh); k=rr.random()
            if k<0.4: out[y0:y0+bh,x0:x0+bw,3]=0
            elif k<0.75:
                blk=np.random.RandomState(st*7+x0).rand(bh//3+1,bw//3+1)
                blk=np.repeat(np.repeat(blk,3,0),3,1)[:bh,:bw]
                out[y0:y0+bh,x0:x0+bw,:3]=np.where(blk[...,None]>0.5,np.array([226,40,48],np.float32),np.array([24,6,10],np.float32))
                out[y0:y0+bh,x0:x0+bw,3]=np.where(out[y0:y0+bh,x0:x0+bw,3]>0,240,0)
            else:
                out[y0:y0+bh,x0:x0+bw,:3]=255-out[y0:y0+bh,x0:x0+bw,:3]
        sp=int(2+4*u)                                                 # chromatic split
        out[...,0]=np.roll(out[...,0],sp,axis=1); out[...,2]=np.roll(out[...,2],-sp,axis=1)
        if rr.random()<0.12*u: out[...,:3]=out[...,:3]*np.array([1.0,0.35,0.35])
        a=out; al=a[...,3]
    a[...,3]=al
    return Image.fromarray(a.clip(0,255).astype(np.uint8),"RGBA")
def page_hot_points(img,x,y,maxn=22):
    """screen-space emit points on glowing damage pixels of a placed page image"""
    if not PAGEDMG: return []
    a=np.asarray(img).astype(np.int16); hot=(a[...,3]>100)&(a[...,0]>215)&(a[...,1]<190)&(a[...,2]<130)
    ys,xs=np.nonzero(hot)
    if len(xs)==0: return []
    r_=random.Random(int(_NOW[0]*30)); idx=r_.sample(range(len(xs)),min(maxn,len(xs)))
    return [(x-img.width/2+xs[i],y-img.height/2+ys[i]) for i in idx]

def panel_img(prog,lines_on,alpha=1.0,empty=False,fired=0):
    """Floating book page / rune slate: aged parchment, gold double border, rune-glyph lines (no UI)."""
    im=Image.new("RGBA",(PW,PH),(0,0,0,0)); d=ImageDraw.Draw(im); a=int(240*alpha)
    rng=random.Random(9)
    pts=[(6+rng.uniform(-2,2),8),(PW*0.5,4),(PW-7,9+rng.uniform(-2,2)),(PW-4,PH*0.5),(PW-8,PH-7),(PW*0.5,PH-3),(7,PH-9),(3,PH*0.5)]
    d.polygon(pts,fill=(236,226,200,a))
    pa=np.asarray(im).astype(np.float32); yy,xx=np.mgrid[0:PH,0:PW]
    edge=np.minimum(np.minimum(xx,PW-1-xx),np.minimum(yy,PH-1-yy)); shade=np.clip(1-edge/28,0,1)
    pa[...,0]-=10*shade; pa[...,1]-=95*shade; pa[...,2]-=100*shade
    im=Image.fromarray(np.clip(pa,0,255).astype(np.uint8)); d=ImageDraw.Draw(im)
    d.rectangle([12,12,PW-13,PH-13],outline=(201,164,92,a),width=2); d.rectangle([17,17,PW-18,PH-18],outline=(201,164,92,int(a*0.6)),width=1)
    for (cx0,cy0) in ((12,12),(PW-13,12),(12,PH-13),(PW-13,PH-13)): d.ellipse([cx0-4,cy0-4,cx0+4,cy0+4],fill=(176,30,46,a))
    if not empty:
        rr=random.Random(3)
        for i in range(NB):
            if i>=lines_on or i<fired: continue
            y=32+i*20; n_=rr.randint(9,14); ind=rr.choice([0,0,12,24])
            shown=n_ if i<lines_on-1 else max(1,int(n_*prog))
            for j in range(shown):
                g=SCRIPT[(i*11+j*7)%len(SCRIPT)]; col=(176,30,46) if (i+j)%6==0 else (70,48,36)
                g2=Image.new("RGBA",g.size,col+(0,)); g2.putalpha(g.getchannel("A").point(lambda v:int(v*0.85*alpha)))
                im.alpha_composite(g2,(26+ind+j*14,y-g.height//2+4))
    im=damage_page(im)
    return im
def panel_pos(t,cx_,dx):
    return (cx_+265, GY-290)
def frame(t):
    _NOW[0]=t
    dim=(0.30*ease(seg(t,TSP,TSP+0.4))+0.1*ease(seg(t,C1,C1+0.1)))*(1-ease(seg(t,TEND,TEND+0.7)))
    cv=ImageEnhance.Brightness(bgA.frame(t+T_PV).convert("RGB")).enhance(1-dim).convert("RGBA")
    cx_=cast_x(t); dx=ds_x(t)
    shadow(cv,cx_,96); shadow(cv,dx,110)
    cv=backrow(cv,t,T_PV)
    # ground circle (always on in this shot, brighter while casting)
    k=0.8*(1+0.5*(C1<=t<TEND))
    c=CI.rotate(-(t+6)*25*(1+1.5*(C1<=t<TEND)),resample=Image.BICUBIC).resize((340,96),Image.LANCZOS)
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); lay.alpha_composite(c,(int(cx_-170),int(GY-48))); cv=add_glow(cv,lay,0.9*k,8)
    # --- coin 3 back half of the frame (behind enemy) ---
    back=Image.new("RGBA",(W,H),(0,0,0,0)); bd=ImageDraw.Draw(back)
    fx,fy=dx,GY-150
    if BRK[0]<=t<BOOM:
        cl=ease2(seg(t,*CRUSH)); fw,fh=(150-110*cl),(170-125*cl)
        al=int(150*seg(t,BRK[0],LOCK))
        bd.rectangle([fx-fw*0.92,fy-fh*0.92,fx+fw*0.92,fy+fh*0.92],outline=(242,90,90,al),width=2)
    cv=add_glow(cv,back,0.5,6); cv.alpha_composite(back)
    # characters
    CTRACK=[(0,"idle"),(TSP,"s2_1a_spread"),(C1,"s2_1b_typeset"),(C2,"s2_1c_unleash"),(REL,"c3_0_release_nobook"),(C3,POSE3D),(TEND,"c3_b_close"),(TEND+0.4,"idle")]
    im=blend_pose(CTRACK,t,"c")
    fk=max([0.8*(1-seg(t,tc,tc+0.07)) for tc in (TSP,C1,C2,REL,C3,TEND,TEND+0.4) if tc<=t<tc+0.07]+[0])
    cv=tier_aura(cv,t+T_PV,cx_,TIER,RGa,False)
    ret_put(cv,flashed(im,fk),cx_,t,"c")
    cv=tier_aura(cv,t+T_PV,cx_,TIER,RGa,True)
    bs=book_state(t,cx_)
    if bs:
        img,bxx,byy,al=bs; gl=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(gl)
        for rr_,aa in ((46,60),(30,110)): gd.ellipse([bxx-rr_,byy-rr_*0.8,bxx+rr_,byy+rr_*0.8],fill=(250,110,105,int(aa*al)))
        cv=add_glow(cv,gl.filter(ImageFilter.GaussianBlur(10)),0.5,4)
        bi=img.copy(); bi.putalpha(bi.getchannel("A").point(lambda v:int(v*al))); cv.alpha_composite(bi,(int(bxx-bi.width/2),int(byy-bi.height/2)))
    if bs and t>=REL+0.15 and t<BOOM+0.2:   # rune emission from the hovering book
        img,bxx,byy,al=bs; inten=seg(t,REL+0.15,REL+0.45)*(1+0.6*(C3<=t<BOOM))
        em=Image.new("RGBA",(W,H),(0,0,0,0))
        rr=random.Random(77)
        for i in range(26):
            t0_=REL+0.15+rr.uniform(0,BOOM-REL); life=rr.uniform(0.45,0.8)
            ph=((t-t0_)%life)/life; ang=rr.uniform(0,6.283); sp=rr.uniform(40,95)
            gx=bxx+math.cos(ang)*sp*ph; gy=byy+math.sin(ang)*sp*0.55*ph-35*ph
            g=RGs[i%len(RGs)]; a_=math.sin(math.pi*ph)*min(inten,1)
            g2=g.copy(); g2.putalpha(g.getchannel("A").point(lambda v,a_=a_:int(v*a_)))
            em.alpha_composite(g2,(int(gx-g.width/2),int(gy-g.height/2)))
        rng_=Image.new("RGBA",(W,H),(0,0,0,0)); rd=ImageDraw.Draw(rng_)
        pul=0.5+0.5*math.sin(t*7); r0=34+6*pul
        rd.ellipse([bxx-r0,byy-r0*0.42+18,bxx+r0,byy+r0*0.42+18],outline=(250,110,105,int(150*min(inten,1))),width=2)
        cv=add_glow(cv,rng_,0.6,5); cv=add_glow(cv,em,0.35,6); cv.alpha_composite(em)
    di=blend_pose([(0,"ds_idle"),(H1,"ds_hurt"),(TEND,"ds_idle")],t,"d")
    hk=max([0.6*(1-seg(t,h,h+0.05)) for h in barhits+rainhits[::6] if h<=t<h+0.05]+[0.95*(1-seg(t,BOOM,BOOM+0.12)) if BOOM<=t<BOOM+0.12 else 0,0.35 if LOCK<=t<LOCK+0.05 else 0])
    DLV=(seg(t,barhits[0],barhits[0]+0.15)+seg(t,rainhits[0],rainhits[0]+0.15)+seg(t,BOOM,BOOM+0.15))
    DTR,DLVi=debuff_state(t,TIER,int(math.ceil(DLV-1e-6)))
    di=corrupt_sprite(di,t,DLVi,DTR,seed=3)
    ret_put(cv,flashed(di,hk),dx,t,"ds")
    cv=corrupt_glyphs(cv,t,DLVi,DTR,dx-10,GY-150,RGs if DTR==TIER else GLY_OF(DTR),seed=5)
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); dr=ImageDraw.Draw(lay); top=[]
    # wind-up: pages glow, small glyphs lift off the book
    if TSP<=t<C1:
        for i in range(8):
            ph=(t*1.2+i/8)%1; x=cx_+40+50*math.cos(i*1.7+t*2); y=GY-180-110*ph
            r=RGs[(i*5)%len(RGs)]; r=r.copy(); r.putalpha(r.getchannel("A").point(lambda v,a_=math.sin(math.pi*ph):int(v*a_))); top.append((r,x,y))
    # ---- coin 1: threads stitch the panel, then bars fire ----
    px,py=panel_pos(t,cx_,dx)
    if BUILD[0]<=t<C2+0.05:
        bp=seg(t,*BUILD); lines_on=min(NB,int(bp*NB)+1); prog=(bp*NB)%1 if bp<1 else 1
        fired=sum(1 for b in bars if t>=b)
        if t<FLYP[0]:
            scl_=ease2(seg(t,BUILD[0],BUILD[0]+0.15))
            pim=panel_img(prog,lines_on if t<BAR0 else NB,1.0,fired=fired)
            pim=pim.resize((max(1,int(PW*scl_)),max(1,int(PH*(0.2+0.8*scl_)))))
            top.append((pim,px,py))
            if t<BUILD[1]:   # threads from fingertips to the panel corners
                hx,hy=cx_+S["s2_1b_typeset"].width/2-10, GY-200
                for j,(ox,oy) in enumerate([(-PW/2,-PH/2),(PW/2,-PH/2),(-PW/2,PH/2),(PW/2,PH/2),(0,-PH/2)]):
                    wob=6*math.sin(t*25+j)
                    dr.line([(hx,hy),((hx+px+ox)/2,(hy+py+oy)/2+wob),(px+ox,py+oy)],fill=(250,115,110,170),width=1)
    for i,b in enumerate(bars):
        if b<=t<b+BFLY:
            p=seg(t,b,b+BFLY); y0=py-PH/2+44+i*20; x0=px-60
            x=x0+(dx-30-x0)*ease(p); y=y0+((GY-210+i*14)-y0)*p
            for j in range(9):
                g=RGs[(i*7+j*3)%len(RGs)]; top.append((g,x-50+j*13,y))
            for q in range(1,6): dr.line([(x-60-q*22,y),(x-60-(q-1)*22,y)],fill=(242,74,74,int(200*(1-q/6))),width=3)
    for h in barhits:
        if h<=t<h+0.2:
            p=seg(t,h,h+0.2); x,y=dx-25,GY-210+barhits.index(h)*14; a=int(255*(1-p))
            dr.rectangle([x-8-40*p,y-6-14*p,x+8+40*p,y+6+14*p],outline=(242,90,90,a),width=max(1,int(4*(1-p))))
            for kk in range(4): dr.line([(x,y),(x+math.cos(kk*1.57+0.78)*60*p,y+math.sin(kk*1.57+0.78)*40*p)],fill=(255,180,170,a),width=2)
    # ---- coin 2: empty frame flies over the enemy, shatters into rune rain ----
    if FLYP[0]<=t<SHAT:
        p=ease2(seg(t,*FLYP)); qx=px+(dx-px)*p; qy=py+((GY-330)-py)*p-60*math.sin(math.pi*p)
        pim=panel_img(1,0,1.0,empty=True).rotate(-12*p,resample=Image.BICUBIC,expand=True); top.append((pim,qx,qy))
    if SHAT<=t<SHAT+0.3:
        p=seg(t,SHAT,SHAT+0.3); rr=random.Random(11)
        for k_ in range(22):
            ang=rr.uniform(0,6.28); sp=rr.uniform(60,200); w_=rr.randint(8,22)
            x=dx+math.cos(ang)*sp*p; y=GY-330+math.sin(ang)*sp*0.6*p+120*p*p
            dr.rectangle([x-w_/2,y-3,x+w_/2,y+3],fill=(240,238,230,int(230*(1-p))))
        dr.ellipse([dx-70*p-10,GY-330-40*p-6,dx+70*p+10,GY-330+40*p+6],outline=(250,115,110,int(220*(1-p))),width=3)
    for (r0,g,xo,fl) in rain:
        if r0<=t<r0+fl:
            p=seg(t,r0,r0+fl); x=dx+xo*(1-0.4*p); y=(GY-330)+((GY-110-abs(xo)*0.3)-(GY-330))*p*p
            dr.line([(x,y-40),(x,y)],fill=(242,90,90,210),width=2)
            if int((r0*97)%5)==0: dr.rectangle([x-14,y-4,x+14,y+3],fill=(242,74,74,170)); top.append((g,x,y))
    for h in rainhits:
        if h<=t<h+0.12:
            p=seg(t,h,h+0.12); x=dx+[xo for (r0,g,xo,fl) in rain if abs(r0+fl-h)<1e-9][0]*0.6; y=GY-115; a=int(220*(1-p))
            dr.ellipse([x-14*p-3,y-5*p-2,x+14*p+3,y+5*p+2],outline=(250,115,110,a),width=2)
    # ---- coin 3: corner brackets lock a document frame around the enemy, then crush ----
    if BRK[0]<=t<BOOM:
        cl=ease2(seg(t,*CRUSH)); fw,fh=(150-110*cl),(170-125*cl); L_=46*(1-0.6*cl)
        fin=ease(seg(t,*BRK))
        for sx,sy in ((-1,-1),(1,-1),(-1,1),(1,1)):
            ox=sx*(fw+260*(1-fin)); oy=sy*(fh+180*(1-fin)); x=fx+ox; y=fy+oy
            dr.line([(x,y),(x-sx*L_,y)],fill=(252,130,120,240),width=5); dr.line([(x,y),(x,y-sy*L_)],fill=(252,130,120,240),width=5)
        if t>=LOCK:
            al=int(200*(1-0.5*seg(t,LOCK,LOCK+0.2)))
            dr.rectangle([fx-fw,fy-fh,fx+fw,fy+fh],outline=(250,125,110,al),width=2)
            dr.rectangle([fx-fw+7,fy-fh+7,fx+fw-7,fy+fh-7],outline=(201,164,92,int(al*0.7)),width=1)
            for k_ in range(int((2*fw)/18)):
                for yy_ in (fy-fh,fy+fh): xx_=fx-fw+9+k_*18; dr.ellipse([xx_-7,yy_-4,xx_+7,yy_+4],outline=(120,20,30,al),width=2)
            for k_ in range(int((2*fh)/18)):
                for xx_ in (fx-fw,fx+fw): yy_=fy-fh+9+k_*18; dr.ellipse([xx_-4,yy_-7,xx_+4,yy_+7],outline=(120,20,30,al),width=2)
            per=2*(2*fw+2*fh); nG=int(per/26)
            for j in range(nG):
                u=((j/nG)+t*0.25)%1*per
                if u<2*fw: px_,py_=fx-fw+u,fy-fh
                elif u<2*fw+2*fh: px_,py_=fx+fw,fy-fh+(u-2*fw)
                elif u<4*fw+2*fh: px_,py_=fx+fw-(u-2*fw-2*fh),fy+fh
                else: px_,py_=fx-fw,fy+fh-(u-4*fw-2*fh)
                top.append((RGs[j%len(RGs)],px_,py_))
            if t<LOCK+0.12: p=seg(t,LOCK,LOCK+0.12); dr.rectangle([fx-fw-20*p,fy-fh-20*p,fx+fw+20*p,fy+fh+20*p],outline=(255,205,200,int(255*(1-p))),width=4)
    if BOOM<=t<BOOM+0.45:
        p=seg(t,BOOM,BOOM+0.45); a=int(255*(1-p)**1.3)
        for rr_,wd in ((40+200*ease(p),10),(25+120*ease(p),6)):
            dr.rectangle([fx-rr_,fy-rr_*0.8,fx+rr_,fy+rr_*0.8],outline=(242,74,74,a),width=max(1,int(wd*(1-p))))
        rc=70*(1-p)**2; dr.ellipse([fx-rc,fy-rc,fx+rc,fy+rc],fill=(255,248,240,a))
        rr=random.Random(5)
        for k_ in range(26):
            ang=rr.uniform(0,6.28); d_=40+rr.uniform(120,300)*ease(p); w_=rr.randint(10,26)
            x=fx+math.cos(ang)*d_; y=fy+math.sin(ang)*d_*0.6
            dr.rectangle([x-w_/2,y-3,x+w_/2,y+3],fill=(240,238,230,int(220*(1-p))))
    glyl=Image.new("RGBA",(W,H),(0,0,0,0))
    for g,x,y in top: glyl.alpha_composite(g,(int(x-g.width/2),int(y-g.height/2)))
    cv=add_glow(cv,lay,0.75,6); cv=add_glow(cv,glyl,0.22,8); cv.alpha_composite(glyl)
    _em=[(x,y) for g,x,y in top if max(g.size)<=40]
    for g,x,y in top:
        if max(g.size)>40: _em+=page_hot_points(g,x,y)
    cv=pfx_overlay(cv,t,TIER,emit=_em)
    z,cxx,cyy=cam(t,cx_,dx)
    out=camera(cv,z,cxx,cyy,hit_shake(t))
    if BOOM<=t<BOOM+0.06: out=Image.blend(out.convert("RGB"),Image.new("RGB",(W,H),(255,205,200)),0.35*(1-seg(t,BOOM,BOOM+0.06)))
    if BOOM-0.02<=t<BOOM+0.30 or (1.62<=t<1.70):
        o=np.asarray(out.convert("RGB")).copy(); k_=int(t*30); rg=np.random.default_rng(k_)
        sh_=int(8+10*(1-seg(t,BOOM,BOOM+0.3))) if t>=BOOM-0.02 else 6
        o[...,0]=np.roll(o[...,0],sh_,1); o[...,2]=np.roll(o[...,2],-sh_,1)
        for _ in range(7):
            y0=int(rg.integers(0,H-40)); h_=int(rg.integers(6,40)); o[y0:y0+h_]=np.roll(o[y0:y0+h_],int(rg.integers(-60,60)),1)
        o=(o.astype(np.float32)*np.array([1.12,0.9,0.9])).clip(0,255).astype(np.uint8); out=Image.fromarray(o)
    return out
def hit_shake(t):
    a=sum(2.8*math.exp(-(t-h)/0.045) for h in barhits if 0<=t-h<0.2)
    a+=sum(1.2*math.exp(-(t-h)/0.04) for h in rainhits if 0<=t-h<0.15)
    if LOCK<=t<LOCK+0.15: a+=3*math.exp(-(t-LOCK)/0.05)
    if BOOM<=t<BOOM+0.3: a+=9*math.exp(-(t-BOOM)/0.09)
    return min(a*1.5,13)
# ---- camera: slow creep on wind-up, one smooth push per coin ----
def bump(t,tc,rise,hold,fall):
    t0=tc-rise*0.4                       # start slightly before the cut, peak a bit after it
    if t<t0: return 0.0
    if t<t0+rise: return ease2(seg(t,t0,t0+rise))
    if t<t0+rise+hold: return 1.0
    return 1-ease2(seg(t,t0+rise+hold,t0+rise+hold+fall))

PUNCH=[(C1,1.30,'c1',0.40,0.55,0.55),(C2,1.32,'c2',0.40,0.40,0.5),(C3,1.38,'c3',0.40,0.40,0.9)]
def cam(t,cx_,dx):
    mid=(IX0+DX0)/2
    base=1.0+0.12*ease2(seg(t,0.2,C1))-0.12*ease2(seg(t,TEND+0.1,TEND+0.75))
    bx=mid*(1-ease2(seg(t,0.2,C1)))+(cx_*0.6+dx*0.4)*ease2(seg(t,0.2,C1))
    if t>=TEND: q=ease2(seg(t,TEND+0.1,TEND+0.75)); bx=bx*(1-q)+mid*q
    by=GY-190; best=(1.0,0.0,bx,by)
    for (tc,P,f,ri,ho,fa) in PUNCH:
        w=bump(t,tc,ri,ho,fa)
        if w<=0: continue
        zz=1+(P-1)*w
        if zz>best[0]:
            tx={'c1':cx_*0.55+dx*0.45,'c2':cx_*0.4+dx*0.6,'c3':cx_*0.25+dx*0.75}[f]
            ty={'c1':GY-190,'c2':GY-215,'c3':GY-170}[f]
            best=(zz,w,bx+(tx-bx)*w,by+(ty-by)*w)
    return base*best[0],best[2],best[3]
_raw_cam=cam
_tt=np.arange(-0.5,T+0.5,1/120)
_C=np.array([_raw_cam(x,cast_x(x),ds_x(x)) for x in _tt])
_C=np.stack([gaussian_filter(_C[:,i],0.07*120,mode="nearest") for i in range(3)],1)
def cam(t,cx_,dx):
    i=int(round((t+0.5)*120)); return tuple(_C[min(max(i,0),len(_C)-1)])
# ---- audio ----
SR=48000; mix=np.zeros((int(T*SR),2),np.float32)
def addp(p,t0,vol):
    a,_=load_wav(p); i=int(t0*SR); n=min(len(a),len(mix)-i); mix[i:i+n]+=a[:n]*vol
def click(t0,vol=0.18,seed=0):   # soft synthetic key click for the typesetting
    rng=np.random.default_rng(seed); n=int(0.025*SR); env=np.exp(-np.arange(n)/(0.004*SR))
    x=rng.standard_normal(n)*env; x=np.convolve(x,np.ones(6)/6,'same'); i=int(t0*SR)
    if i+n<len(mix): mix[i:i+n]+=np.stack([x,x],1)*vol
addp(XD+r"\xd_s2_sparkle.wav",TSP,0.55)
for j in range(14): click(BUILD[0]+j*(BUILD[1]-BUILD[0])/14+random.uniform(-0.01,0.01),0.16,j)
for b in bars: addp(XD+r"\xd_s1_slash.wav",b,0.22)
addp(XD+r"\xd_s2_hit.wav",barhits[-1],0.55)
addp(XD+r"\xd_s2_cast.wav",C2-0.02,0.6); addp(XD+r"\xd_s2_rapid.wav",RAIN[0]+0.15,0.75)
addp(XD+r"\xd_s3_open.wav",C3,0.6); addp(XD+r"\xd_s3_burst.wav",BOOM-0.02,0.9)
subprocess.run([FF,"-y","-loglevel","error","-ss",str(T_PV),"-t",str(T),"-i",L+r"\battle_assets\bgm_passion_red.mp3","-ac","2","-ar","48000","bgm_seg_fable.wav"])
bgm,_=load_wav("bgm_seg_fable.wav"); n=min(len(bgm),len(mix)); mix[:n]+=bgm[:n]*0.4
if os.environ.get("RENDER","1")=="1":
    kf=render(frame,T,"pv_shot14b_s21_fable_1080p.mp4",mix,keys=(20,36,42,50,56,66,72,80,90,98,104,112,116,122,140))
    sheet(kf,"pv_shot14b_s21_fable_sheet.jpg",cols=5)
