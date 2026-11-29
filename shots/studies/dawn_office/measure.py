"""Refit shot measurements using the original captures. Output contains numbers only."""
import json
import math
import os
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from scipy import ndimage

from cues import SHOTS, source, asset_root

HERE = Path(__file__).resolve().parent
ROOT = asset_root()
REF = ROOT/'faust_wiki_media/Dawn_Office_Fixer_Faust/animations'
FF = imageio_ffmpeg.get_ffmpeg_exe()

def measure(shot):
    ref = source(REF, shot)
    info = subprocess.run([FF,'-hide_banner','-i',str(ref)],capture_output=True).stderr.decode(errors='replace')
    hh, mm, ss = re.search(r'Duration: (\d+):(\d+):([\d.]+)',info).groups()
    duration = int(hh)*3600 + int(mm)*60 + float(ss)
    raw = subprocess.check_output([FF,'-loglevel','error','-i',str(ref),'-vf','fps=10,scale=240:136',
                                   '-an','-f','rawvideo','-pix_fmt','rgb24','-'])
    samples = np.frombuffer(raw,np.uint8).reshape(-1,136,240,3)
    rows = []
    for i,frame in enumerate(samples):
        r,g,b = frame.astype(float).transpose(2,0,1)
        # Fire fills the top edge of close shots. Read the modal neutral
        # stage tone from the whole frame so the matte does not flash white.
        neutral_stage=(np.maximum(np.maximum(r,g),b)-np.minimum(np.minimum(r,g),b)<15)&(g>=44)&(g<=130)
        gray=(float(np.bincount(g[neutral_stage].astype(int)).argmax()) if neutral_stage.sum()>80
              else float(np.median(frame[:15,::8,1])))
        mask = (r>139)&(r-g>18)&(g-b>16)
        yy,xx = np.nonzero(mask)
        area = len(xx)/mask.size
        x,y,rx,ry,angle = 160,90,46,18,0
        if len(xx)>30:
            pts = np.stack((xx*320/240,yy*180/136))
            x,y = pts.mean(axis=1)
            vals,vecs = np.linalg.eigh(np.cov(pts))
            rx,ry = 1.65*np.sqrt(np.maximum(vals[::-1],1))
            v=vecs[:,-1]
            angle=(math.atan2(v[1],v[0])+math.pi/2)%math.pi-math.pi/2
        # Find the light head among neutral, bright connected components.
        # Constrain the search to the attacker's half of a two-actor shot.
        neutral = (r>max(108,gray+18))&(abs(r-b)<38)&(abs(r-g)<24)&(abs(g-b)<22)
        labs,count=ndimage.label(neutral)
        t=i/10
        first=SHOTS[shot][0][0] if SHOTS[shot] else 1
        u=min(t/max(first,.1),1)
        guide=np.interp(u,[0,.2,.56,1],[82,46,144,145]) if t<first else 112
        if '1-2' in shot and t<first: guide=87+61*u
        best=None
        for j,sl in enumerate(ndimage.find_objects(labs),1):
            if sl is None: continue
            ay,ax=sl
            w=ax.stop-ax.start
            h=ay.stop-ay.start
            cx=(ax.start+w/2)*320/240
            cy=(ay.start+h/2)*180/136
            if not (2<=w<=34 and 2<=h<=25 and 37<cy<112 and abs(cx-guide)<54): continue
            n=(labs[sl]==j).sum()
            if n < 3 or n < .21*w*h: continue
            score=abs(cx-guide)*.06+abs(cy-81)*.07+abs(math.log(w/(6+11*min(1,area*7))))*1.7
            if best is None or score<best[0]: best=(score,cx,cy)
        hx,hy=(best[1:] if best else (-1,-1))
        rows.append([round(z,3) for z in (gray,area,x,y,rx,ry,angle,hx,hy)])
    return {'duration':duration,'samples':rows}

if __name__=='__main__':
    data={s:measure(s) for s in SHOTS}
    (HERE/'tracks.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
