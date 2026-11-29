"""Sprite preparation, rigid shoulder pivot and hand-drawn-style flame primitives."""
import math
from functools import lru_cache

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from scipy import ndimage

from cues import asset_root
ROOT=asset_root()
FOLDER=ROOT/'sd_chibi/faust_dragon/twohorn_v5_L080'
FF=imageio_ffmpeg.get_ffmpeg_exe()
FPS=60000/1001
N=318
W,H=1280,720
P=W/320
TAU=2*math.pi
sin,cos,exp=math.sin,math.cos,math.exp

# frame, Faust foot x/y, opponent foot x/y, upright height; camera pans and
# impact zooms are baked into these projected anchors, not into the sprites.
keys=np.array([
 (0,83,93,233,94,23),(6,83,93,233,94,23),(9,76,93,244,94,25),
 (15,44,97,276,97,33),(18,33,99,286,99,40),(21,33,101,290,101,41),
 (27,52,102,273,103,41),(35,86,104,235,106,41),(45,138,104,193,105,40),
 (49,148,105,190,105,40),(52,145,106,188,106,40),(57,145,106,187,106,40),
 (74,141,106,181,106,40),(88,133,106,178,106,40),
 (89,134,111,179,106,48),(90,126,119,213,109,61),(92,94,129,272,111,81),
 (94,91,130,290,111,84),(96,96,128,276,110,78),(100,101,123,253,106,67),
 (106,99,118,231,101,55),(117,99,115,220,99,50),(129,99,115,220,99,50),
 (140,99,115,225,100,51),(156,100,115,226,100,51),(159,106,115,234,100,51),
 (166,129,114,262,99,53),(169,142,117,287,98,58),(175,132,119,320,95,66),
 (181,141,120,345,96,70),(186,148,121,351,97,73),(188,153,121,355,96,75),
 (189,199,125,405,98,81),(190,247,122,445,104,87),(191,245,117,429,106,95),
 (193,198,131,354,115,101),(196,134,133,281,116,98),(200,94,130,257,114,94),
 (204,84,130,244,114,91),(206,88,127,240,114,81),(209,95,121,223,107,69),
 (214,101,117,219,106,58),(219,101,117,219,106,55),(224,148,115,219,107,54),
 (227,165,116,242,108,61),(232,116,125,268,115,86),(236,103,122,249,114,76),
 (241,118,115,217,111,56),(246,124,108,199,108,41),(250,125,105,191,105,37),
 (270,110,106,170,106,37),(292,101,106,158,106,37),(317,101,106,158,106,37)],float)
def project(f):return [np.interp(f,keys[:,0],v) for v in keys[:,1:].T]
def ramp(x,a,b):return min(1,max(0,(x-a)/(b-a)))
def smooth(x,a,b):
    u=ramp(x,a,b);return u*u*(3-2*u)
def curve(x,pairs):return float(np.interp(x,*zip(*pairs)))
def unit(x):return np.clip(x,0,1)

def transparent(name):
    im=Image.open(next(FOLDER.glob('*_'+name+'.png'))).convert('RGB')
    a=np.asarray(im,dtype=np.int16);delta=np.max(abs(a-128),axis=2)
    labs,_=ndimage.label(delta<13);sizes=np.bincount(labs.ravel())
    empty=(labs!=0)&(sizes[labs]>300)
    rgba=im.convert('RGBA');rgba.putalpha(Image.fromarray((~empty).astype('uint8')*255))
    return rgba.crop(rgba.getbbox())

# Pivot coordinates are relative to the cropped drawings. The artwork is
# uniformly scaled in the source sheet; sword length never sets actor height.
anchors={'idle':(.40,.965),'atk1':(.35,.975),'atk2':(.69,.98),
         'atk3':(.51,.88),'move':(.40,.965),'skill2':(.36,.985)}
sprites={k:transparent(k) for k in anchors}
ref_height=sprites['idle'].height*.97
enemy={}
for k in ('idle','move','hurt','guard'):
    im=Image.open(ROOT/f'enemy_deepseek/unified/transparent/ds_{k}.png').convert('RGBA')
    enemy[k]=im.crop(im.getbbox())
enemy_height=enemy['idle'].height

# Split the attacking arm at the shoulder. A hard-drawn arm can now traverse
# its arc on the contact frames while retaining the original sleeve and sword.
strike=sprites['atk1'];aw,ah=strike.size
def armpt(x,y):return x*aw/800,y*ah/411
mask=Image.new('L',strike.size);md=ImageDraw.Draw(mask)
md.polygon([armpt(x,y) for x,y in [(281,123),(305,115),(310,94),(800,91),(800,185),(375,185),(337,162),(312,148),(288,160)]],fill=255)
alpha=strike.getchannel('A')
arm=strike.copy();arm.putalpha(ImageChops.multiply(alpha,mask))
body=strike.copy();body.putalpha(ImageChops.subtract(alpha,mask))
pivot=armpt(296,137)
@lru_cache(maxsize=80)
def articulated(angle):
    pad=round(aw*.47);size=(aw+pad*2,ah+pad*2)
    canvas=Image.new('RGBA',size);canvas.paste(body,(pad,pad))
    moving=Image.new('RGBA',size);moving.paste(arm,(pad,pad))
    moving=moving.rotate(-angle,Image.Resampling.BICUBIC,center=(pad+pivot[0],pad+pivot[1]))
    canvas.alpha_composite(moving)
    box=canvas.getbbox();a=anchors['atk1']
    return canvas.crop(box),(aw*a[0]+pad-box[0],ah*a[1]+pad-box[1])

def tint(im,col,a):
    # Match the toolkit's luminance tint without loading the Claude cast.
    ar=np.asarray(im,dtype=np.float32);lum=ar[:,:,:3]@np.array([.30,.59,.11],np.float32)/255
    rgb=(.62+.55*lum[:,:,None])*np.array(col)+40*lum[:,:,None]
    return Image.fromarray(np.dstack((np.clip(rgb,0,255),ar[:,:,3]*a)).astype('uint8'))

def shadow(pic,x,y,h,k=1):
    w=max(12,round(h*.90*P));hh=max(6,round(h*.19*P))
    yy,xx=np.ogrid[-1:1:complex(hh),-1:1:complex(w)]
    a=np.uint8(np.exp(-2.8*(xx**2+yy**2))*np.maximum(0,1-(xx**2+yy**2)**2)*132*k)
    pic.paste((9,7,8),(round(x*P-w/2),round(y*P-hh*.4),round(x*P-w/2)+w,round(y*P-hh*.4)+hh),Image.fromarray(a))

# Periodic band-limited turbulence. Distort radial distance and flame density
# separately; the blade's white leading edge stays readable inside the fire.
gen=np.random.default_rng(173)
tile=ndimage.gaussian_filter(gen.standard_normal((256,256)).astype('float32'),2.0,mode='wrap')
tile=(tile-tile.mean())/tile.std()
def noise(x,y):
    ix=np.asarray(x,dtype=np.int32)%256;iy=np.asarray(y,dtype=np.int32)%256
    return tile[iy,ix]
def fb(x,y):
    return .55*noise(x,y)+.32*noise(2.1*x+49,2.1*y-12)+.13*noise(4.7*x,4.7*y+67)
yy,xx=np.mgrid[0:360,0:640].astype('float32')*.5
def ring_fire(f,cx,cy,rx,ry,tilt,age,kind):
    x=xx-cx;y=yy-cy;cs=cos(tilt);sn=sin(tilt)
    u=(x*cs+y*sn)/rx;v=(-x*sn+y*cs)/ry
    rad=np.sqrt(u*u+v*v); angle=np.arctan2(v,u)
    tx=u*38+age*.47;ty=v*38-age*.88
    warp=fb(tx,ty)
    gas=fb(2.6*tx+3.6*warp,2.6*ty-2.8*warp)
    fine=noise(tx*7+age,ty*7)
    if kind==1:
        cover=.70+.30*np.cos(angle+.65)
        width=.068; tail=ramp(age,10,19)
    else:
        cover=unit((np.cos(angle+.76)+.81)*1.13)
        width=.078; tail=ramp(age,13,29)
    band=rad-1-.022*warp
    core=np.exp(-((band+.013)/(.013+.015*cover))**2)*(1-tail)
    filament=np.exp(-((band+.083+.024*np.sin(angle*11+age*.22))/.016)**2)*.68
    flame=unit(1-np.abs(band+.047-.063*warp-.04*gas)/(width+.079*unit(warp+.42)))
    lace=unit(.61+.40*gas+.18*warp+.10*fine-tail*.88)
    return (core*1.45+filament*lace+flame*lace*1.4)*cover
def plume(x,y,rx,ry,t):
    u=(xx-x)/rx;v=(yy-y)/ry
    g=fb(u*11+t*.73,v*12+t*1.23)
    q=fb(u*21+3*g-t*.52,v*24-4*g+t*.81)
    return unit(1.13-np.sqrt(u*u+v*v)+.32*g+.17*q)*unit(.75+.40*q)
def palette(field):
    points=[0,.055,.18,.40,.68,.92,1.21,1.52,2.6]
    colors=np.array([(0,0,0),(24,9,2),(75,30,5),(165,72,15),(248,134,33),(255,187,74),(255,225,154),(255,244,215),(255,254,244)])
    return Image.fromarray(np.uint8(np.stack([np.interp(field,points,c) for c in colors.T],axis=2)))
particles=gen.uniform(size=(220,8))
def streak(d,x,y,dx,dy,width,color):
    l=math.hypot(dx,dy)
    if l<.03:return
    ox=-dy/l*width;oy=dx/l*width
    d.polygon([((x-dx)*P,(y-dy)*P),((x+ox)*P,(y+oy)*P),((x+dx*.37)*P,(y+dy*.37)*P),((x-ox)*P,(y-oy)*P)],fill=color)
def brush(d,points,width,col):
    xy=np.asarray(points); tangent=np.gradient(xy,axis=0)
    normal=tangent[:,::-1]*[-1,1]/np.maximum(.001,np.linalg.norm(tangent,axis=1,keepdims=True))
    thickness=width*(np.sin(np.linspace(0,np.pi,len(xy)))**.72)
    edges=normal*thickness[:,None]
    path=np.concatenate([xy+edges,(xy-edges)[::-1]])*P
    d.polygon(list(map(tuple,path)),fill=col)
def slash_edge(d,cx,cy,rx,ry,tilt,start,end,width,col,drift=0):
    a=np.linspace(start,end,55);v=np.linspace(0,1,len(a))
    u=rx*np.cos(a)*(1+drift*v);w=ry*np.sin(a)*(1+drift*v)
    pts=np.column_stack([cx+u*cos(tilt)-w*sin(tilt),cy+u*sin(tilt)+w*cos(tilt)])
    brush(d,pts,width,col)
def scaled(col,k):return tuple(int(c*min(1,max(0,k))) for c in col)
def scatter(draw,age,pts,scale,life=30):
    for a,b,c,e,g,j,k,m in particles:
        v=age-a*8
        if v<0 or v>life*(.4+.6*j):continue
        idx=min(len(pts)-1,int(m*len(pts)));sx,sy=pts[idx]
        ang=b*TAU;speed=(.25+c*1.85)*scale
        dx=cos(ang)*speed;dy=sin(ang)*speed-.36*scale
        px=sx+dx*v;py=sy+dy*v+.010*v*v*scale
        hot=(1-v/life)**.68*(.52+.48*g)
        if hot<.15:continue
        col=tuple(int(hot*z) for z in (255,137+75*k,33+81*k))
        streak(draw,px,py,dx*2,dy*2,(.22+.50*e)*scale,col)
def groundlight(field,x,y,rx,ry,amp):
    return field+amp*np.exp(-((xx-x)/rx)**2-((yy-y)/ry)**2)
