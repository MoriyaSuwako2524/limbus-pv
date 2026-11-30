"""Original v0.1 S1. A single downstroke releases the six glyphs in the brief."""
import math
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image,ImageChops,ImageDraw,ImageFilter,ImageFont
from render import art,actor,interp,HERE,FPS,W,H,audio
from cues import SHOTS

EVENT=1.30
DURATION=3
TEXT='当然！以下是'
FONT=os.environ.get('LIMBUS_CJK_FONT',str(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/msyh.ttc'))

def angle(t):
    return interp(t,[(0,-14),(.75,-18),(.95,-46),(1.12,-60),(1.18,-60),(1.24,-43),
                     (EVENT,6),(EVENT+.066,6),(1.46,43),(1.60,54),(1.78,48),(2.06,19)])

def frame(t):
    age=t-EVENT
    zoom=interp(t,[(0,0),(.47,.19),(.9,.29),(1.17,.38),(1.27,.52),(1.30,1),
                   (1.4,.91),(1.70,.62),(2.04,.53),(2.38,.14),(3,.12)])
    h=64+zoom*46
    x=interp(t,[(0,66),(.13,61),(.50,123),(.80,120),(1.18,116),(1.3,130),(1.49,132),(2.1,127),(2.44,119)])
    y=120+zoom*21
    ex=x+(.86*h)+max(0,43*(1-t/.55))+13*art.smooth(t,1.3,1.55)
    bg=int(interp(t,[(0,104),(.54,99),(.76,53),(1.29,50),(1.32,66),(1.46,46),(2.07,52),(2.42,100)]))
    im=Image.new('RGB',(W,H),(bg-2,bg,bg+2))
    art.shadow(im,ex,y,h*.97);art.shadow(im,x,y,h)
    actor(im,'foe_hurt' if 0<=age<.45 else 'foe_idle',0,ex,y,h*.97)
    if t<.16 or t>2.22:
        actor(im,'idle',0,x,y,h)
    elif t<.52:
        actor(im,'move',0,x,y,h)
    elif t<.75:
        actor(im,'atk2',0,x,y,h)
    else:
        actor(im,'swing',round(angle(t)/3)*3,x,y,h)
    if not .92<t<2.22:return im
    scale=h/art.ref_height
    p=np.array(art.pivot)
    base=np.array([x,y])+(p-np.array([art.aw*.35,art.ah*.975]))*scale
    blade=np.array(art.armpt(795,125))-p
    def blade_point(a,r):
        a=math.radians(a)
        m=np.array(((math.cos(a),-math.sin(a)),(math.sin(a),math.cos(a))))
        return base+(m@blade)*scale*r
    emission=Image.new('RGB',im.size)
    d=ImageDraw.Draw(emission)
    life=interp(t,[(.92,0),(1.16,.38),(1.28,.84),(1.32,1),(1.56,.92),(1.81,.55),(2.22,0)])
    head=angle(min(t,1.6))
    tail=angle(max(1.11,min(t-.24,1.29)))
    for j,(r,thick) in enumerate(((1,1.45),(.974,.72),(.89,.38),(.78,.83))):
        path=[blade_point(a,r) for a in np.linspace(tail,head,44)]
        art.brush(d,path,thick,art.scaled((166,255,225) if j==0 else (16,163,127),life))
    for j,ch in enumerate(TEXT):
        # Each glyph begins on the actual sword then peels away into reading order.
        k=art.smooth(t,1.17+j*.025,1.47+j*.025)
        start=blade_point(angle(t),.45+j*.095)
        end=np.array([x+12+j*13.0,y-h*.83+j*2.7])
        pos=(1-k)*start+k*end
        pos[1]-=max(0,t-1.59)*(9+j)
        size=round(art.P*(5+6.8*k))
        font=ImageFont.truetype(FONT,size)
        col=art.scaled((185,255,229),life)
        d.text(tuple(pos*art.P),ch,font=font,fill=col,stroke_width=1,
               stroke_fill=art.scaled((19,174,140),life),anchor='mm')
    if age>=0:
        for a,b,c,e,g,k,*_ in art.particles[:54]:
            v=max(0,age-a*.09)
            if v==0 or v>.70*(.30+.7*c):continue
            vx,vy=(b-.33)*(40+100*e),(k-.63)*90
            xx=ex-.13*h+v*vx; yy=y-.50*h+v*vy+v*v*26
            art.streak(d,xx,yy,vx*.045,vy*.045,.19+.45*g,
                       art.scaled((122,255,219),max(0,1-v/.61)))
        hit=math.exp(-max(0,age-.035)*16)
        art.streak(d,ex-.13*h,y-.5*h,1.9,-22,1.2,art.scaled((230,255,243),hit))
    glow=emission.resize((320,180)).filter(ImageFilter.GaussianBlur(2.2)).resize(im.size)
    return ImageChops.add(ImageChops.add(im,glow),emission)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        wav=Path(temp)/'s1.wav'
        SHOTS['identity']=[(EVENT,'down')]
        audio(wav,'identity',DURATION)
        cmd=[art.FF,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r',str(FPS),'-i','-','-i',str(wav),'-c:v','libx264','-crf','17','-pix_fmt','yuv420p',
             '-c:a','aac','-movflags','+faststart',str(HERE/'Faust_S1_Glyph_Slash.mp4')]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for i in range(FPS*DURATION):proc.stdin.write(frame(i/FPS).tobytes())
            proc.stdin.close()
        if proc.returncode:raise RuntimeError('S1 render failed')
