"""Sin-coloured afterimages (official style): motion trails while sliding and a lingering ghost of the
previous pose after a pose cut. Colour = env SIN for Claude, ENEMY_SIN for enemies."""
from .base import *
from .base import _RET
# ===================== return beat + sin-coloured afterimages =====================
SINCOL={"wrath":(236,58,46),"sloth":(246,204,52),"lust":(246,142,42),"gluttony":(140,206,64),
        "pride":(56,104,236),"gloom":(44,150,196),"envy":(158,72,214),"none":(232,232,236)}
SIN=os.environ.get("SIN","none")
ENEMY_SIN={"ds":"gluttony","grok":"lust","gem":"gloom"}
_HIST={}
def _tint(im,col,a):
    arr=np.asarray(im.convert("RGBA")).astype(np.float32)
    lum=(arr[...,0]*0.3+arr[...,1]*0.59+arr[...,2]*0.11)/255.0
    k=(0.62+0.55*lum)[...,None]; rgb=np.clip(np.array(col,np.float32)[None,None,:]*k+40*lum[...,None],0,255)
    al=arr[...,3]*a
    return Image.fromarray(np.dstack([rgb,al]).astype(np.uint8),"RGBA")
def _sig(im): return (im.width,im.height)
def ret_put(cv,im,x,t,who="c",gy=None,dy=0):
    """put() plus official-style afterimages: tinted ghosts trail any horizontal slide, and the
    previous pose lingers and fades for ~0.22 s after a pose cut. Claude uses the shot's sin colour,
    enemies a pale neutral."""
    _RET["t"]=t
    col=SINCOL.get(SIN,SINCOL["none"]) if who=="c" else SINCOL[ENEMY_SIN.get(who,"none")]
    H_=_HIST.setdefault(who,[])
    if H_ and t<H_[-1][0]-1e-6: H_.clear()          # time went backwards (stills): reset
    # pose-cut ghost
    last_cut=None
    for k in range(len(H_)-1,0,-1):
        a,b=H_[k],H_[k-1]
        if t-a[0]>0.24: break
        sa,sb=_sig(a[1]),_sig(b[1])
        if abs(sa[0]-sb[0])>0.035*sb[0] or abs(sa[1]-sb[1])>0.035*sb[1]: last_cut=(a[0],b); break
    if last_cut:
        tc,(tp,pim,px,pgy,pdy)=last_cut; u=(t-tc)/0.24
        g=_tint(pim,col,0.45*(1-u)**1.4)
        s=1+0.05*u; g=g.resize((max(1,int(g.width*s)),max(1,int(g.height*s))),Image.BICUBIC)
        put(cv,g,px+(px-x)*0.25*u,pgy,pdy)
    # motion trail
    for lag,a in ((0.035,0.36),(0.07,0.25),(0.105,0.16),(0.14,0.08)):
        hit=None
        for e in reversed(H_):
            if e[0]<=t-lag+1e-4: hit=e; break
        if hit and abs(hit[2]-x)>7: put(cv,_tint(hit[1],col,a),hit[2],hit[3],hit[4])
    put(cv,im,x,gy,dy)
    H_.append((t,im,x,gy,dy))
    while H_ and t-H_[0][0]>0.4: H_.pop(0)
    return cv

