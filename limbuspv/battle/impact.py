"""Impact kit measured from the official PV (punch zoom, 1-frame pop, pre-hit duck).
NOTE: tested on shot 05-06 and rejected by the user; no production shot uses it."""
from .base import *
# ===================== impact kit (measured from official PV, 1.mp4 battle 8.5-51 s) =====================
# Official hits: camera punches in within ONE frame (median x1.6, range 1.15-2.45), recovers ~75% in 4-6 frames,
# then settles over ~0.7-1.0 s on big hits. Each punch carries a 1-frame brightness pop. Pre-hit audio sits ~24 dB
# under the hit peak; hit sounds are bright (only ~23% energy <150 Hz).
def impact_cam(t, events):
    """events: list of dict(t=hit time, P=peak zoom, fx,fy=focus point (canvas px), fast=0.15, slow=0.7, ff=0.75, pre=0.0)
    returns (zoom multiplier, focus weight, fx, fy)."""
    m=1.0; best=(0.0,None,None)
    for e in events:
        th=e['t']; P=e.get('P',1.6); fast=e.get('fast',0.15); slow=e.get('slow',0.7); ff=e.get('ff',0.75); pre=e.get('pre',0.0)
        if th-0.07<=t<th and pre>0:          # optional 2-frame anticipation creep
            w=pre*(t-(th-0.07))/0.07
        elif t>=th:
            d=t-th
            if d>fast+slow: continue
            wf=ff*max(0.0,1-d/fast)**2
            ws=(1-ff)*max(0.0,1-d/(fast+slow))**2 if d<fast+slow else 0
            w=wf+ws
        else: continue
        mm=1+(P-1)*w
        if mm>m: m=mm
        if w>best[0]: best=(w,e.get('fx'),e.get('fy'))
    return m,best[0],best[1],best[2]

def impact_pop(img, t, events, amt=0.22, dur=1/30):
    """1-frame brightness pop at each hit (additive toward warm white)."""
    from PIL import Image as _I
    for e in events:
        if e['t']<=t<e['t']+dur*1.01:
            a=amt*e.get('pop',1.0)
            return _I.blend(img.convert('RGB'),_I.new('RGB',img.size,(255,246,236)),a)
    return img

def impact_audio(mix, sr, events, pre=0.15, duck_db=-7.0, low_cut=0.5):
    """Pre-hit dip (mix ducked over `pre` s before each big hit, snapping back at the hit) and
    a low-shelf reduction below 150 Hz on the whole SFX bus (low_cut = remaining low-band gain)."""
    import numpy as _np
    n=len(mix); g=_np.ones(n,_np.float32); tt=_np.arange(n)/sr
    for e in events:
        if e.get('P',1.6)<1.25: continue
        th=e['t']; a=(tt>=th-pre)&(tt<th)
        depth=10**(duck_db/20); ramp=_np.clip((tt[a]-(th-pre))/(pre*0.4),0,1)
        g[a]=_np.minimum(g[a],1-(1-depth)*ramp)
    out=mix*g[:,None] if mix.ndim==2 else mix*g
    if low_cut<1.0:
        from scipy.signal import butter, sosfiltfilt
        sos=butter(2,150/(sr/2),'low',output='sos')
        lowb=sosfiltfilt(sos,out,axis=0).astype(_np.float32)
        out=out-(1-low_cut)*lowb
    return out.astype(_np.float32)
