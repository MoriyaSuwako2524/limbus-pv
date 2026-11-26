"""Pixel-art rune particles (low-res buffer, 3x nearest upscale, stepped palette ramps, Bayer dither).
Style A ember everywhere, Fable mixes in C glitch blocks; density per tier PDENS. Enabled with env PFX=auto."""
from .base import *
from .tier import _glow_add
# ===================== pixel particles (pixel-art style, low-res buffer + nearest upscale) =====================
PFX=os.environ.get("PFX","")
PDENS={"sonnet":0.4,"opus":0.7,"fable":1.0}
PX=3                                   # one art pixel = 3 screen px
PRAMP={"sonnet":[(70,24,14),(150,58,34),(232,128,92),(255,190,150),(255,244,232)],
       "opus":[(64,40,8),(150,105,30),(226,176,62),(255,226,140),(255,250,226)],
       "fable":[(58,6,12),(142,20,32),(226,58,58),(255,138,122),(255,240,232)]}
_BAYER=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32)/16.0
class _PState: parts=[]; last=None; rng=random.Random(7)
def _ramp(tier,u):
    R=PRAMP.get(tier,PRAMP["sonnet"]); u=min(max(u,0),0.999)*(len(R)-1); i=int(u); return R[i] if u-i<0.5 else R[min(i+1,len(R)-1)]
def pixel_particles(t,emit,tier,style=None):
    """emit: list of (x,y[,vx,vy]) screen positions of live runes this frame. Returns an RGBA layer (W,H) or None.
    Stateful: call once per frame in time order (resets when time goes backwards)."""
    style=style or PFX
    if not style: return None
    S=_PState; dt=1/30 if S.last is None else t-S.last
    if dt<0 or dt>0.25: S.parts=[]; dt=1/30
    S.last=t; rg=S.rng
    dens=float(os.environ.get("PFX_DENS","-1"))
    if dens<0: dens=PDENS.get(tier,1.0)
    styles=["ember","glitch"] if (style=="auto" and tier=="fable") else (["ember"] if style=="auto" else style.split("+"))
    for e in emit:
        x,y=e[0],e[1]
        for st in styles:
            base={"ember":2.0,"dither":2.0,"glitch":0.5,"sparkle":0.35}[st]
            if st=="ember" and tier=="fable" and "glitch" in styles: base=1.5
            if st=="glitch" and "ember" in styles: base=0.6
            lam=base*dens; n=int(lam)+(1 if rg.random()<lam-int(lam) else 0)
            for _ in range(n):
                if st=="ember":   p=dict(x=x+rg.uniform(-8,8),y=y+rg.uniform(-6,6),vx=rg.uniform(-40,40),vy=rg.uniform(-90,-20),life=rg.uniform(0.35,0.7),sz=rg.choice((1,1,2)))
                elif st=="dither":p=dict(x=x+rg.uniform(-6,6),y=y+rg.uniform(-6,6),vx=rg.uniform(-20,20),vy=rg.uniform(-35,-5),life=rg.uniform(0.5,0.9),sz=rg.choice((2,3,3,4)))
                elif st=="glitch":p=dict(x=x+rg.uniform(-14,14),y=y+rg.uniform(-10,10),vx=0,vy=0,life=rg.uniform(0.10,0.22),sz=rg.randint(2,7),jit=rg.random())
                else:             p=dict(x=x+rg.uniform(-16,16),y=y+rg.uniform(-14,14),vx=rg.uniform(-10,10),vy=rg.uniform(-25,-5),life=rg.uniform(0.25,0.45),sz=rg.choice((1,2,2,3)))
                p["age"]=0.0; p["st"]=st; S.parts.append(p)
    w,h=W//PX,H//PX; buf=np.zeros((h,w,4),np.float32)
    keep=[]
    for p in S.parts:
        p["age"]+=dt
        if p["age"]>=p["life"]: continue
        keep.append(p); u=p["age"]/p["life"]
        p["x"]+=p["vx"]*dt; p["y"]+=p["vy"]*dt
        if p["st"]=="ember": p["vy"]+=-30*dt; p["vx"]*=0.96
        X=int(p["x"]/PX); Y=int(p["y"]/PX)
        if p["st"]=="ember":
            c=_ramp(tier,1-u*0.9); s=p["sz"] if u<0.6 else 1
            if (int(t*30)+X)%5==0 and u>0.5: continue                   # flicker
            buf[max(Y,0):max(Y+s,0),max(X,0):max(X+s,0)]=c+(255,)
        elif p["st"]=="dither":
            r=p["sz"]*(1+0.6*u); a=(1-u)**1.2
            y0,y1,x0,x1=int(Y-r),int(Y+r)+1,int(X-r),int(X+r)+1
            for yy in range(max(y0,0),min(y1,h)):
                for xx in range(max(x0,0),min(x1,w)):
                    d=((xx-X)**2+(yy-Y)**2)**0.5/max(r,1e-3)
                    if d<=1 and a*(1-d*0.7)>_BAYER[yy%4,xx%4]: buf[yy,xx]=_ramp(tier,0.75-0.6*u-0.25*d)+(255,)
        elif p["st"]=="glitch":
            if int(t*60+p["jit"]*7)%3==0: X+=rg.choice((-3,-2,2,3))
            c=_ramp(tier,0.6+0.4*(1-u)) if p["jit"]<0.75 else ((90,230,240) if p["jit"]<0.88 else (255,255,255))
            buf[max(Y,0):max(Y+1,0),max(X,0):max(X+p["sz"],0)]=c+(255,)
        else:
            k=1 if u<0.5 else 0; arm=p["sz"] if (0.15<u<0.75) else max(1,p["sz"]-1)
            core=_ramp(tier,0.98); armc=_ramp(tier,0.7)
            if 0<=Y<h and 0<=X<w: buf[Y,X]=core+(255,)
            for d_ in range(1,arm+1):
                for (dx_,dy_) in ((d_,0),(-d_,0),(0,d_),(0,-d_)):
                    if 0<=Y+dy_<h and 0<=X+dx_<w: buf[Y+dy_,X+dx_]=armc+(int(255*(1-d_/(arm+1)*0.5)),)
    S.parts=keep
    im=Image.fromarray(buf.clip(0,255).astype(np.uint8),"RGBA").resize((w*PX,h*PX),Image.NEAREST)
    if im.size!=(W,H): c=Image.new("RGBA",(W,H),(0,0,0,0)); c.paste(im,(0,0)); im=c
    return im

def layer_emitters(layer,cell=20,thr=90,maxn=60):
    """Emit points = centres of grid cells where the rune layer is opaque (one per ~glyph)."""
    a=np.asarray(layer.getchannel("A"),np.uint8); h,w=a.shape; hh,ww=h//cell,w//cell
    m=a[:hh*cell,:ww*cell].reshape(hh,cell,ww,cell).max((1,3))
    ys,xs=np.nonzero(m>thr)
    pts=[((x+0.5)*cell,(y+0.5)*cell) for y,x in zip(ys,xs)]
    if len(pts)>maxn: r_=random.Random(len(pts)); pts=r_.sample(pts,maxn)
    return pts
def pfx_overlay(cv,t,tier,emit=None,layer=None):
    if not PFX: return cv
    if emit is None: emit=layer_emitters(layer) if layer is not None else []
    pl=pixel_particles(t,emit,tier)
    if pl is None: return cv
    cv=_glow_add(cv,pl,0.35,4); cv.alpha_composite(pl); return cv


