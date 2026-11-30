"""Rebuild the Dawn reference shots with the L080 dragon sprites, at 30 fps."""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import drawing as art
from cues import SHOTS

FPS = 30
W,H = 960,540
art.W,art.H,art.P=W,H,W/320
art.yy,art.xx=np.mgrid[0:144,0:256].astype('float32')*1.25
DATA=json.loads((HERE/'tracks.json').read_text(encoding='utf8'))
for name,anchor in {'guard':(.49,.98),'evade':(.44,.91),'skill1':(.42,.97),'skill3':(.47,.91)}.items():
    art.anchors[name]=anchor
    art.sprites[name]=art.transparent(name)

def interp(value,coords):
    return float(np.interp(value,*zip(*coords)))

def pulse(t,width):
    return math.exp(-(t/width)**2)

@lru_cache(maxsize=1)
def sword_ghost():
    # Extract the straight sword from the original attack, including the hilt.
    src=art.strike
    p0=art.armpt(390,98)
    p1=art.armpt(800,143)
    crop=src.crop(tuple(round(v) for v in (*p0,*p1)))
    return art.tint(crop,(244,158,79),.94)

@lru_cache(maxsize=50)
def idle_drawing(step):
    # Local motion in the fringe and wing tips. The grip, blade and feet
    # keep the identity map. The deformation also returns to its start pose.
    im=art.sprites['idle']
    w,h=im.size
    phase=step*2*math.pi/48
    def displacement(x,y):
        u,v=x/w,y/h
        head=math.exp(-(((u-.40)/.22)**2+((v-.17)/.17)**2))
        wing=math.exp(-(((u-.076)/.09)**2+((v-.47)/.17)**2))
        return (x-2.8*head*math.sin(phase)-4.2*wing*math.sin(phase-.65),
                y+3.8*head*math.sin(phase)-3.7*wing*math.sin(phase-.65))
    mesh=[]
    for y in range(0,h,45):
        for x in range(0,w,45):
            x1,y1=min(x+45,w),min(y+45,h)
            box=(x,y,x1,y1)
            quad=[displacement(a,b) for a,b in ((x,y),(x,y1),(x1,y1),(x1,y))]
            mesh.append((box,tuple(z for pair in quad for z in pair)))
    return im.transform(im.size,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)

@lru_cache(maxsize=270)
def scaled_sprite(pose,angle,height,ghost):
    if pose=='swing': im,anchor=art.articulated(angle)
    elif pose.startswith('foe_'):
        im=art.enemy[pose[4:]]
        anchor=(im.width*.5,im.height*.99)
    else:
        im=idle_drawing(angle) if pose=='breath' else art.sprites[pose]
        ax,ay=art.anchors['idle' if pose=='breath' else pose]
        anchor=(im.width*ax,im.height*ay)
    base=art.enemy_height if pose.startswith('foe_') else art.ref_height
    scale=height/base
    im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.LANCZOS)
    if ghost: im=art.tint(im,(124,114,188),ghost/100)
    return im,(anchor[0]*scale,anchor[1]*scale)

def actor(pic,pose,angle,x,y,h,ghost=0):
    im,(ax,ay)=scaled_sprite(pose,angle,round(h*art.P),ghost)
    pos=(round(x*art.P-ax),round(y*art.P-ay))
    if pic.mode=='RGBA': pic.alpha_composite(im,pos)
    else: pic.paste(im,pos,im)

@lru_cache(maxsize=24)
def observations(shot):
    raw=np.array(DATA[shot]['samples'])
    # Unwrap measured ellipse axes modulo pi before interpolation.
    raw[:,6]=np.unwrap(raw[:,6]*2)*.5
    valid=raw[:,7]>=0
    if valid.any():
        for j in (7,8):
            a=np.interp(np.arange(len(raw)),np.flatnonzero(valid),raw[valid,j])
            raw[:,j]=ndimage.gaussian_filter1d(ndimage.median_filter(a,3),.75)
    return raw

def pose_at(t,events):
    first=events[0][0]
    if t<first-.30:
        return ('idle' if t<.12 else ('move' if t<first*.50 else 'atk3')),0
    for i,(start,kind) in enumerate(events):
        age=t-start
        if -.30<=age<0:
            if age>-.12 and kind in ('down','rise','sweep','cross','storm'):
                prep,contact={'down':(-56,16),'rise':(38,-12),'sweep':(-33,1),
                              'cross':(-41,12),'storm':(-49,8)}[kind]
                reach=art.smooth(age,-.12,0)
                return 'swing',int(round((prep+(contact-prep)*reach)/6)*6)
            return {'thrust':'atk3','down':'skill2','rise':'atk2','guard':'guard',
                    'blades':'skill1','storm':'skill2','cross':'atk2','sweep':'atk3'}[kind],0
        gap=events[i+1][0]-start if i+1<len(events) else 1.6
        if 0<=age<min(.62,gap-.18):
            if kind=='guard': return 'guard',0
            if kind=='blades': return 'skill1',0
            if kind=='storm' and age>.17: return 'skill3',0
            if kind=='thrust': return ('atk1' if age<.32 else 'atk3'),0
            # Use a single arm drawing and shoulder pivot for the entire arc.
            # The first 67 ms share the contact drawing (hit-stop).
            p=interp(age,[(0,0),(.067,0),(.17,.83),(.29,1),(.62,1)])
            a,b={'sweep':(1,14),'rise':(-12,-47),'down':(16,49),
                 'cross':(12,32),'storm':(8,45)}[kind]
            return 'swing',int(round((a+(b-a)*p)/6)*6)
    return ('idle' if t>events[-1][0]+.69 else 'atk3'),0

def stage(shot,t,row):
    events=SHOTS[shot]
    first,last=events[0][0],events[-1][0]
    age=t-first
    if shot=='Skill_1-1a': return art.project(t*art.FPS)
    if age<0:
        x,y,ex,ey,h=art.project(min(88,88*t/first))
        if '1-2' in shot: x+=27*(1-t/first)
    else:
        x,y,ex,ey,h=112,115,220,108,50
    zoom=sum(pulse((t-st-.055)/(.13 if kind=='guard' else .21),1)
             for st,kind in events)
    close=min(1,row[1]*3.4)
    if age>=0:
        h+=zoom*19+close*22
        x-=zoom*11
        ex+=zoom*22+close*15
        y+=zoom*8+close*6
        ey+=zoom*3
        ret=art.smooth(t,last+.42,last+.92)
        h=h*(1-ret)+38*ret
        x=x*(1-ret)+102*ret
        ex=ex*(1-ret)+164*ret
        y=y*(1-ret)+106*ret
        ey=ey*(1-ret)+106*ret
    # Pull the stage toward the measured hair centre, especially on pans.
    if row[7]>=0:
        hx,hy=row[7:9]
        shift=np.clip(hx-x-3,-31,31)*(.73 if age>=0 else .31)
        x+=shift
        ex+=shift*.52
        y+=np.clip(hy+h*.63-y,-10,10)*.45
    return x,y,ex,ey,h

def fx(pic,t,start,kind,row,x,y,ex,h,ordinal):
    age=t-start
    if not 0<=age<.72:return pic
    f=age*60
    life=interp(age,[(0,.4),(.035,1),(.11,1),(.26,.84),(.46,.39),(.72,0)])
    if life<.015:return pic
    gray,area,ox,oy,major,minor,slope,*_=row
    s=h/58
    # Use only the statistical centre and spread of orange in the source.
    # The ribbon, noise, leading edge and scattered embers are drawn afresh.
    mix=min(.90,max(0,(area-.012)*9))
    cx=(x+.64*h)*(1-mix)+ox*mix
    cy=(y-.54*h)*(1-mix)+oy*mix
    hot=Image.new('RGB',pic.size)
    d=ImageDraw.Draw(hot)
    grow=.65+.35*art.smooth(age,0,.14)
    rx=(52*s*(1-mix)+max(22,major)*mix)*grow
    ry=(25*s*(1-mix)+max(10,minor)*mix)*grow
    default={'down':.80,'rise':-.53,'sweep':.14,'guard':-.18,'cross':-.48,'storm':.15,'blades':-.22,'thrust':-.045}[kind]
    slope=(slope+math.pi/2)%math.pi-math.pi/2
    tilt=default+np.clip(slope-default,-.48,.48)*mix
    if kind=='guard':
        cx=x+h*.29;cy=y-h*.54;rx,ry=h*.27,h*.48
        tilt=-.17
    if kind=='sweep': ry*=.63
    if kind=='down':
        rx=max(rx*.74,h*.60)
        ry=max(ry*1.07,h*.73)
        tilt=.29
    if kind=='rise':
        ry=max(ry*.80,h*.31)
        tilt=min(-.30,tilt)
    if kind=='thrust':
        half=max(42*s,rx)
        dx=art.xx-cx;dy=art.yy-cy
        v=dy-.065*dx*math.sin(ordinal+1)
        wave=art.fb(dx*.25-f*.68,v*.65)
        field=art.unit(1-abs(dx)/(half*1.5))*art.unit(1-abs(v+wave*3*s)/(5*s+1))*art.unit(.9+wave*.63)*1.8
        for i in range(11):
            b,c,e,g,j,k,m,n=art.particles[i+ordinal]
            reach=half*(.5+.75*b)
            yc=cy+(c-.5)*ry*.84
            art.streak(d,cx+(g-.43)*half,yc,reach*(.40+c*.55),(.5-e)*6*s,
                       (.32+1.55*m)*s,art.scaled((255,215+int(35*j),155),life*(.48+.50*k)))
        art.streak(d,cx+half*.76,cy,half*.46,-5*s,1.8*s,art.scaled((255,249,220),life))
    else:
        if kind in ('cross','storm'): rx*=1.18;ry*=1.13
        field=art.ring_fire(0,cx,cy,rx,ry,tilt,f,1 if kind=='guard' else 2)
        dx,dy=art.xx-cx,art.yy-cy
        u=(dx*math.cos(tilt)+dy*math.sin(tilt))/rx
        v=(-dx*math.sin(tilt)+dy*math.cos(tilt))/ry
        # Each gesture has a different leading sector and a dissipating tail.
        if kind in ('down','rise','sweep','blades'):
            gate={'down':u*.87-v*.42,'rise':v*.94+u*.14,
                  'sweep':-v+.20*u,'blades':u*.92+v*.23}[kind]
            sector=art.unit((gate+.68)*.84)
            field*=sector
            mist=art.fb(u*12+f*.41,v*16-f*.48)
            dist=np.sqrt(u*u+v*v)
            band=art.unit(1-abs(dist-.86-.083*mist)/.22)
            field+=band*art.unit(.43+.50*mist)*sector**2*1.55
        if kind in ('cross','storm'):
            field+=art.ring_fire(0,cx+rx*.13,cy,rx*.85,ry*.77,-tilt-.62,f+3,1)*.86
        if kind=='storm':
            field+=art.plume(cx,cy,rx*.93,ry*.85,f)*1.23
        direction=-1 if kind=='rise' else 1
        start_angle={'down':-2.42,'rise':2.72,'sweep':-2.84,'blades':-1.6}.get(kind,-1.3)
        end=start_angle+direction*(.55+2.92*min(1,age/.13))
        for ofs,thin in [(0,1.15),(.08,.36)]:
            art.slash_edge(d,cx,cy,rx*(1+ofs),ry*(1+ofs),tilt,start_angle,end,thin*s,
                           art.scaled((255,244,201),life))
        if kind=='guard':
            for i in range(6):
                a0=i*math.pi/3+age*.57
                art.slash_edge(d,cx,cy,.78*rx,.81*ry,tilt,a0,a0+.73,.65*s,
                               art.scaled((255,211,117),life))
    # Place the contact flash on the opponent's near side. The guard catches
    # the strike at the front of Faust's sword instead.
    impact_x=(cx+rx*.68 if kind=='guard' else ex-h*.17)
    impact_y=(cy if kind=='guard' else y-h*.51)
    hit=math.exp(-max(0,age-.045)*13)
    for j in range(12):
        a,b,c,e,g,k,*_=art.particles[j+ordinal*4]
        angle=a*math.tau
        reach=(3+13*c)*s*(.65+age*4)
        vx,vy=math.cos(angle),math.sin(angle)
        art.streak(d,impact_x+vx*reach,impact_y+vy*reach,vx*reach*.71,vy*reach*.71,
                   (.24+1.10*e)*s,art.scaled((255,224,153),hit))
    field+=art.plume(impact_x,impact_y,max(2,11*s),max(3,16*s),f)*hit*1.9
    if kind in ('blades','cross','storm'):
        # Detached projections all retain the same native sword length.
        im=sword_ghost()
        z=h*art.P/art.ref_height
        im=im.resize((max(2,round(im.width*z)),max(2,round(im.height*z))),Image.Resampling.LANCZOS)
        for j in range(3):
            phase=age*6+j*2.095
            px=cx+math.cos(phase)*rx*.90
            py=cy+math.sin(phase)*ry*.92
            copy=im.rotate(-math.degrees(math.atan2(ry*math.cos(phase),-rx*math.sin(phase))),Image.Resampling.BICUBIC,expand=True)
            pic.paste(copy,(round(px*art.P-copy.width/2),round(py*art.P-copy.height/2)),copy)
    field+=art.groundlight(0,cx,y+2,rx*1.05,max(1,3*s),.15)
    # Particle origins sample the visible arc instead of the whole frame.
    points=[(cx+rx*math.cos(a)*math.cos(tilt)-ry*math.sin(a)*math.sin(tilt),
             cy+rx*math.cos(a)*math.sin(tilt)+ry*math.sin(a)*math.cos(tilt)) for a in np.linspace(-1.6,2,15)]
    art.scatter(d,f,points,s*.77,34)
    energy=art.palette(field*life*(1.02+min(.45,area)))
    glow=energy.filter(ImageFilter.GaussianBlur(3)).point(lambda v:round(v*.48))
    energy=ImageChops.add(energy,glow).resize(pic.size,Image.Resampling.BILINEAR)
    return ImageChops.add(ImageChops.add(pic,energy),hot)

def frame(t,shot='Skill_1-1a',layer='composite'):
    rows=observations(shot)
    u=min(max(t*10,0),len(rows)-1)
    row=rows[int(u)]*(1-u%1)+rows[min(int(u)+1,len(rows)-1)]*(u%1)
    if shot=='Idle_Animation':
        pic=Image.new('RGB',(W,H),(77,77,78))
        art.shadow(pic,156,159,141)
        actor(pic,'breath',int(t/DATA[shot]['duration']*48)%48,156,159,141)
        return pic
    events=SHOTS[shot]
    x,y,ex,ey,h=stage(shot,t,row)
    gray=int(np.clip(row[0],47,127))
    if layer=='cast': pic=Image.new('RGBA',(W,H))
    elif layer=='effects': pic=Image.new('RGB',(W,H))
    else: pic=Image.new('RGB',(W,H),(gray,gray,max(0,gray-3)))
    first,last=events[0][0],events[-1][0]
    age=t-max((v for v,_ in events if v<=t),default=-10)
    group=(shot in ('Skill_3-2','Defense_2'))
    if group and layer!='effects':
        for j in (2,1):
            ox=ex+j*(21+h*.12);oy=ey-(j%2)*12
            art.shadow(pic,ox,oy,h*.86)
            actor(pic,'foe_hurt' if 0<=age-.075*j<.23 else 'foe_guard',0,ox,oy,h*.86)
    recoil=(12*math.sin(min(1,age/.25)*math.pi)*math.exp(-age*3)) if 0<=age<.25 else 0
    ex+=recoil
    if layer!='effects':
        art.shadow(pic,x,y,h);art.shadow(pic,ex,ey,h*.97)
        foe='hurt' if age<.32 else ('guard' if first-.4<t<last+.65 else 'idle')
        actor(pic,'foe_'+foe,0,ex,ey,h*.97)
        pose,angle=pose_at(t,events)
        if pose=='move' or 0<=age<.18:
            for j in (2,1):
                actor(pic,pose,angle,x-j*h*.18,y+h*.008*j,h,8+j%2*6)
        actor(pic,pose,angle,x,y,h)
    if layer=='cast':return pic
    for j,(start,kind) in enumerate(events):
        if start<=t<start+.72: pic=fx(pic,t,start,kind,row,x,y,ex,h,j)
    if .66< t-last <1.21 and row[1]>.007:
        burn=art.plume(ex,ey-h*.30,h*.20,h*.37,(t-last)*60)
        emission=art.palette(burn*min(1,row[1]*35)).resize(pic.size,Image.Resampling.BILINEAR)
        pic=ImageChops.add(pic,emission)
    return pic

def audio(path,shot,duration):
    rate=44100
    mix=np.zeros(round(duration*rate))
    gen=np.random.default_rng(1907)
    for start,kind in SHOTS[shot]:
        offset=max(0,round((start-.16)*rate))
        count=min(round(.8*rate),len(mix)-offset)
        t=np.arange(count)/rate-.16
        noise=gen.standard_normal(count)
        hiss=ndimage.gaussian_filter1d(noise,2)
        hit=np.maximum(0,t)
        freq={'guard':860,'thrust':520,'down':290,'storm':165}.get(kind,395)
        env=np.exp(-((t+.047)/.067)**2)
        mix[offset:offset+count]+=.25*hiss*env+(t>=0)*(
            .36*np.sin(2*np.pi*(56*hit+3.2*(1-np.exp(-hit*25))))*np.exp(-hit*15)
            +.14*np.sin(2*np.pi*freq*hit)*np.exp(-hit*21)
            +.44*hiss*np.exp(-hit*(7 if kind=='storm' else 17)))
    with wave.open(str(path),'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE',''))
        wav.writeframes((np.tanh(mix)*29000).astype('<i2').tobytes())

def render(shot,out):
    duration=DATA[shot]['duration']
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'sound.wav'
        audio(wav,shot,duration)
        cmd=[art.FF,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r',str(FPS),'-i','-','-i',str(wav),'-c:v','libx264','-crf','19','-preset','veryfast',
             '-threads','2','-pix_fmt','yuv420p','-c:a','aac','-b:a','96k','-movflags','+faststart',str(out/(shot+'.mp4'))]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for i in range(round(duration*FPS)): proc.stdin.write(frame(i/FPS,shot).tobytes())
            proc.stdin.close()
        if proc.returncode:raise RuntimeError(shot)
    print(shot,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('shots',nargs='*',help='Shot IDs in cues.py, default all')
    p.add_argument('--out',type=Path,default=HERE/'clips')
    p.add_argument('--jobs',type=int,default=1)
    a=p.parse_args()
    shots=a.shots or list(SHOTS)
    if any(s not in SHOTS for s in shots):p.error('Unknown shot ID')
    if a.jobs==1:
        for shot in shots: render(shot,a.out)
    else:
        from concurrent.futures import ProcessPoolExecutor
        from itertools import repeat
        with ProcessPoolExecutor(max_workers=a.jobs) as pool: list(pool.map(render,shots,repeat(a.out)))
