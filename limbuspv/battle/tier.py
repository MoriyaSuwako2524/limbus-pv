"""Tier aura (Opus/Fable runes orbiting Claude) and the rune-corruption debuff drawn on enemies."""
from .base import *
# ===================== tier aura + rune-corruption debuff =====================
TIERCOL={"opus":dict(main=(255,205,110),dark=(150,105,30),glow=(255,215,140)),
         "fable":dict(main=(242,74,74),dark=(110,15,25),glow=(250,110,105)),
         "sonnet":dict(main=(232,128,92),dark=(120,50,28),glow=(255,175,135))}
def debuff_state(t,new_tier,new_level):
    """DeepSeek debuff with PV-wide continuity (DEBUFF_INIT json), legacy DEBUFF_CARRY fallback."""
    from .continuity import dstate   # lazy: continuity imports tier
    return dstate("ds",new_tier,new_level)
def _glow_add(cv,lay,strength=0.6,blur=6):
    a=np.asarray(lay).astype(np.float32); rgb=a[...,:3]*(a[...,3:]/255)
    g=np.stack([gaussian_filter(rgb[...,c],blur) for c in range(3)],-1)
    base=np.asarray(cv.convert("RGBA")).astype(np.float32); base[...,:3]+=(rgb*0.6+g*1.5)*strength
    return Image.fromarray(np.clip(base,0,255).astype(np.uint8))
def _ga(g,a):
    g=g.copy(); g.putalpha(g.getchannel("A").point(lambda v,a=a:int(v*max(0,min(1,a))))); return g
def tier_aura(cv,t,cx,tier,glyphs,front,gy=None):
    """Glyphs orbiting Claude while Opus/Fable is active. Call once with front=False before drawing Claude, once with front=True after."""
    if tier not in TIERCOL: return cv
    gy=GY if gy is None else gy; C=TIERCOL[tier]; fab=(tier=="fable")
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    n=14 if fab else 10; sp=1.6 if fab else 0.9
    if not front:   # soft body aura + ground ring
        au=Image.new("RGBA",(W,H),(0,0,0,0)); ad=ImageDraw.Draw(au); pul=0.75+0.25*math.sin(t*(7 if fab else 4))
        ad.ellipse([cx-90,gy-300,cx+90,gy+10],fill=C["glow"]+(int((60 if fab else 42)*pul),))
        cv=_glow_add(cv,au.filter(ImageFilter.GaussianBlur(26)),0.8,4)
        d.ellipse([cx-118,gy-16,cx+118,gy+16],outline=C["main"]+(int(120*pul),),width=2)
    for i in range(n):
        an=t*sp+i*2*math.pi/n; s=math.sin(an)
        if (s>0)!=front: continue
        rad=104+10*math.sin(t*2+i); y=gy-150+40*math.sin(t*1.3+i*0.7)*0.5+s*30
        x=cx+rad*math.cos(an)
        if fab:
            rg=np.random.default_rng(int(t*20)*31+i)
            if rg.random()<0.18: x+=rg.integers(-12,12); y+=rg.integers(-6,6)
            if rg.random()<0.10: continue                      # flicker out
        g=glyphs[i%len(glyphs)]; dep=0.75+0.25*s
        g=g.resize((max(1,int(g.width*dep)),max(1,int(g.height*dep))))
        lay.alpha_composite(_ga(g,0.55+0.45*s),(int(x-g.width/2),int(y-g.height/2)))
    # rising motes
    for i in range(8 if fab else 5):
        q=((t*0.5+i/8)%1); x=cx+(-60+i*17)%120-60; y=gy-20-280*q
        d.ellipse([x-2,y-2,x+2,y+2],fill=C["main"]+(int(200*math.sin(math.pi*q)),))
    cv=_glow_add(cv,lay,0.35,6); cv.alpha_composite(lay); return cv
def corrupt_sprite(im,t,level,tier,seed=0):
    """Rune-corruption debuff look on an enemy sprite. level 0..3 (stacks per coin), tier sets severity."""
    if level<=0 or tier not in TIERCOL: return im
    fab=(tier=="fable"); a=np.asarray(im.convert("RGBA")).copy(); h,w=a.shape[:2]; C=TIERCOL[tier]
    rg=np.random.default_rng(int(t*24)*101+seed)
    al=a[...,3:4].astype(np.float32)/255
    pul=0.5+0.5*math.sin(t*(9 if fab else 5)+seed)
    son=(tier=="sonnet")
    k=(0.07+0.045*level)*(1.6 if fab else (0.75 if son else 1.0))*(0.7+0.3*pul)
    a[...,:3]=np.clip(a[...,:3]*(1-k)+np.array(C["main"])*k*al+0*al,0,255).astype(np.uint8)
    # horizontal slice tears
    p=(0.40+0.15*level) if not fab else (0.55+0.15*level)
    if son: p*=0.6
    if rg.random()<p:
        for _ in range(int((1+level) if not fab else (2+2*level))):
            y0=int(rg.integers(0,max(1,h-8))); hh=int(rg.integers(2,5+(4 if fab else 2)*level)); sh=int(rg.integers(-3-2*level,4+2*level)*(2.2 if fab else 1))
            a[y0:y0+hh]=np.roll(a[y0:y0+hh],sh,1)
    if fab:   # chromatic split + pixel blocks
        s_=1+level; rr=np.roll(a[...,0],s_,1); bb=np.roll(a[...,2],-s_,1); a[...,0]=np.maximum(a[...,0],rr*(a[...,3]>0)); a[...,2]=bb
        ys,xs=np.nonzero(a[::6,::6,3]>200)
        for _ in range(3*level):
            if len(ys)==0: break
            j=int(rg.integers(len(ys))); y=ys[j]*6; x=xs[j]*6; bs=int(rg.integers(4,9))
            a[y:y+bs,x:x+bs,:3]=C["main"] if rg.random()<0.6 else (20,8,10)
    return Image.fromarray(a)
def corrupt_glyphs(cv,t,level,tier,cx,cy,glyphs,seed=0,size=1.0):
    """Broken glyph shards clinging around the corrupted enemy (more + more broken with level / Fable)."""
    if level<=0 or tier not in TIERCOL: return cv
    fab=(tier=="fable"); C=TIERCOL[tier]; lay=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    n=int(level*(5 if fab else (3 if tier=="sonnet" else 4))); rr=np.random.default_rng(seed)
    for i in range(n):
        an=rr.uniform(0,6.283); r0=rr.uniform(30,85)*size; ph=rr.uniform(0,6.283)
        x=cx+r0*math.cos(an+0.25*math.sin(t*1.5+ph)); y=cy+r0*0.9*math.sin(an+0.25*math.sin(t*1.5+ph))-8*math.sin(t*2+ph)
        g=glyphs[int(rr.integers(len(glyphs)))]; w_,h_=g.size
        cut=int(h_*rr.uniform(0.35,0.65)); top=g.crop((0,0,w_,cut)); bot=g.crop((0,cut,w_,h_))
        gap=(2+2*level+(4 if fab else 0))*(0.6+0.4*math.sin(t*6+ph))
        jit=(rr.integers(-3,4) if fab and math.sin(t*20+ph)>0.6 else 0)
        a_=0.8 if not fab else (0.9 if math.sin(t*13+ph)>-0.7 else 0.25)
        lay.alpha_composite(_ga(top,a_),(int(x-w_/2+jit),int(y-h_/2-gap/2)))
        lay.alpha_composite(_ga(bot,a_),(int(x-w_/2+gap*0.6),int(y-h_/2+cut+gap/2)))
        d.line([(x-w_/2-3,y-h_/2+cut),(x+w_/2+3,y-h_/2+cut+2)],fill=C["dark"]+(int(220*a_),),width=1)
    if not fab:   # thin gold crack-lines over the body (mild data fracture)
        for i in range(level*2):
            y=cy-90+((i*53+int(t*3)*17)%180); d.line([(cx-55,y),(cx-10,y+3),(cx+50,y-2)],fill=C["main"]+(int(150+60*math.sin(t*6+i)),),width=1)
    if fab:   # falling corrupted pixels
        for i in range(level*6):
            q=((t*0.8+i*0.137)%1); x=cx+((i*37)%120-60)*size; y=cy-40+130*q
            d.rectangle([x-2,y-2,x+2,y+2],fill=C["main"]+(int(220*(1-q)),))
    cv=_glow_add(cv,lay,0.3,5); cv.alpha_composite(lay); return cv

