"""PV-wide continuity: the debuff ledger chained shot-to-shot (DEBUFF_INIT/DEBUFF_OUT) and the
persistent back row (Gemini + Grok behind DeepSeek when ROSTER=3)."""
from .base import *
from .tier import corrupt_sprite, corrupt_glyphs
# ===================== PV-wide continuity (debuff ledger + persistent back row) =====================
import json as _json, atexit as _atexit
_DLAST={}
def _dinit():
    s=os.environ.get("DEBUFF_INIT","")
    return _json.loads(s) if s else {}
def dstate(name,tier,own):
    """(tier,level) for enemy `name`. own = this shot's own stacks. Same tier as carried -> max(carry,own);
    a new tier replaces the carried one only once it lands its first stack; until then the carried debuff stays."""
    ini=_dinit().get(name)
    if ini is None and name=="ds" and os.environ.get("DEBUFF_CARRY"):
        a,b=os.environ["DEBUFF_CARRY"].split(":"); ini=[a,int(b)]
    own=int(own)
    if own>0:
        r=(tier,min(3,max(own,ini[1]))) if (ini and ini[0]==tier) else (tier,min(3,own))
    else:
        r=(ini[0],int(ini[1])) if ini else (tier,0)
    _DLAST[name]=[r[0],r[1]]; return r
def _dump_debuff():
    p=os.environ.get("DEBUFF_OUT")
    if not p: return
    out=dict(_dinit()); out.update(_DLAST)
    with open(p,"w") as f: _json.dump(out,f)
_atexit.register(_dump_debuff)
_TG={}
def tier_glyphs(tier,k=0.32):
    key=(tier,k)
    if key not in _TG:
        d_=L+r"\vfx\runes"+"\\"+tier+r"\glow"
        g_=[Image.open(os.path.join(d_,f)).convert("RGBA") for f in sorted(os.listdir(d_))[:14]]
        g_=[r.crop(r.getbbox()) for r in g_]
        _TG[key]=[r.resize((max(1,int(64*r.width/max(r.size)*k)),max(1,int(64*r.height/max(r.size)*k))),Image.LANCZOS) for r in g_]
    return _TG[key]
BACKROW={"gem":dict(x=1085,gyo=-78,ph=0.9,dark=0.84,rx=82),"grok":dict(x=1530,gyo=-66,ph=2.1,dark=0.87,rx=100)}
_XE={}
def _xen(n):
    if n not in _XE:
        _XE[n]=scl(crop(Image.open(os.path.join(SCJ["extra_enemies_dir"],n+".png")).convert("RGBA")),M*SCJ["extra_enemies"][n])
    return _XE[n]
def roster_on(): return os.environ.get("ROSTER","")=="3"
def backrow(cv,t,t_pv=0.0,xoff=0.0,gy=None):
    """Gemini + Grok standing behind DeepSeek (shots after their 3-1 entrance). Call right after the ground shadows."""
    if not roster_on(): return cv
    gy=GY if gy is None else gy
    for n,e in BACKROW.items():
        im=breathe(_xen(n+"_idle"),t+t_pv+e["ph"],2.35+0.2*e["ph"],1.7+e["ph"])
        im=Image.merge("RGBA",[ch.point(lambda v,dk=e["dark"]:int(v*dk)) if i<3 else ch for i,ch in enumerate(im.split())])
        tr,lv=dstate(n,"sonnet",0)
        if lv: im=corrupt_sprite(im,t,lv,tr,seed=len(n))
        x=e["x"]+xoff; g=gy+e["gyo"]
        shadow(cv,x,e["rx"],g); put(cv,im,x,g)
        if lv: cv=corrupt_glyphs(cv,t,lv,tr,x-10,g-145,tier_glyphs(tr),seed=len(n))
    return cv

