"""Core battle-shot helpers: canvas constants, sprite loading/scaling, easing, put/shadow,
idle breathing, camera crop, offline render to mp4 and contact sheets.

Split out of the original single-file battle_lib.py; behaviour is unchanged."""
import os, json, math, random, wave, subprocess, numpy as np, imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageOps
from scipy.ndimage import map_coordinates, gaussian_filter
FF=imageio_ffmpeg.get_ffmpeg_exe()
from ..paths import ASSET_ROOT as L, config as _config
W,H,FPS=1920,1080,30; GY=770
CH=L+r"\sd_chibi\final_chibi_transparent"; UD=L+r"\enemy_deepseek\unified\transparent"
SCJ=json.load(open(L+r"\battle_assets\sprite_scale.json"))
_OVR=_config("sprite_scale.json")   # repo copy of the canonical Claude scales (overrides the folder copy)
if os.path.exists(_OVR): SCJ["claude"].update(json.load(open(_OVR))["claude"])
crop=lambda im: im.crop(im.getbbox())
_idle=Image.open(os.path.join(CH,"idle.png"))
M=300/(_idle.height*SCJ["claude"]["idle"])
scl=lambda im,f: im.resize((max(1,int(im.width*f)),max(1,int(im.height*f))),Image.LANCZOS)
def claude(n,ref="idle"):
    f=SCJ["claude"].get(n,SCJ["claude"][ref]); return scl(crop(Image.open(os.path.join(CH,n+".png")).convert("RGBA")),M*f)
def ds(n): return scl(crop(Image.open(os.path.join(UD,n+".png")).convert("RGBA")),M)
ease=lambda t: 1-(1-min(max(t,0),1))**3
ease2=lambda t: (lambda u: u*u*(3-2*u))(min(max(t,0),1))
seg=lambda t,a,b: min(max((t-a)/(b-a),0),1)
def ghost(im,a,tint):
    g=ImageOps.grayscale(im.convert("RGB")).convert("RGB"); g=Image.blend(g,Image.new("RGB",g.size,tint),0.45).convert("RGBA")
    g.putalpha(im.getchannel("A").point(lambda v:int(v*a))); return g
def flashed(im,k):
    if k<=0: return im
    w=Image.new("RGBA",im.size,(255,255,255,0)); w.putalpha(im.getchannel("A").point(lambda v:int(v*k))); return Image.alpha_composite(im,w)
def put(cv,im,x,gy=None,dy=0):
    gy=GY if gy is None else gy; cv.alpha_composite(im,(int(x-im.width/2),int(gy-im.height+5+dy)))
def shadow(cv,x,w,gy=None):
    gy=GY if gy is None else gy
    l=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(l).ellipse([x-w/2,gy-9,x+w/2,gy+9],fill=(0,0,0,110)); cv.alpha_composite(l.filter(ImageFilter.GaussianBlur(6)))
def breathe(im,t,period,phase,amp=0.011,sway=1.6):
    a=np.asarray(im).astype(np.float32); h,w=a.shape[:2]
    s=math.sin(2*math.pi*t/period+phase); s2=math.sin(2*math.pi*t/period+phase-0.9)
    Y,X=np.mgrid[0:h,0:w].astype(np.float32); hn=Y/h
    ysrc=h-(h-Y)/(1+amp*s); xsrc=X-sway*s2*np.exp(-((hn-0.62)/0.22)**2)
    out=np.stack([map_coordinates(a[...,c],[ysrc,xsrc],order=1,mode="constant") for c in range(4)],-1)
    return Image.fromarray(np.clip(out,0,255).astype(np.uint8))
# return beat: the hop was removed (user decision); kept as a no-op so camera() stays unchanged
_RET={"t":-1.0}
RET0=float(os.environ.get("RET0","-1")); RETD=0.42
def ret_zoom(t): return 1.0
def camera(cv,z,cx,cy,shake=0):
    z=z*ret_zoom(_RET["t"])
    if shake: cx+=random.uniform(-shake,shake); cy+=random.uniform(-shake*0.8,shake*0.8)
    cw,ch=W/z,H/z; x0=min(max(cx-cw/2,0),W-cw); y0=min(max(cy-ch/2,0),H-ch)
    return cv.crop((int(x0),int(y0),int(x0+cw),int(y0+ch))).resize((W,H),Image.BICUBIC)
def load_wav(p):
    w=wave.open(p); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32).reshape(-1,w.getnchannels())/32768
    if a.shape[1]==1: a=np.repeat(a,2,1)
    return a[:,:2], w.getframerate()
def render(frame_fn,T,out,audio=None,keys=()):
    N=int(round(T*FPS)); kf={}
    p=subprocess.Popen([FF,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-pix_fmt","yuv420p","-crf","18","_v.mp4"],stdin=subprocess.PIPE)
    for k in range(N):
        fr=frame_fn(k/FPS).convert("RGB"); p.stdin.write(np.asarray(fr).tobytes())
        if k in keys: kf[k]=fr
    p.stdin.close(); p.wait()
    if audio is not None:
        wo=wave.open("_a.wav","wb"); wo.setnchannels(2); wo.setsampwidth(2); wo.setframerate(48000); wo.writeframes((np.clip(audio,-1,1)*32767).astype(np.int16).tobytes()); wo.close()
        subprocess.run([FF,"-y","-loglevel","error","-i","_v.mp4","-i","_a.wav","-c:v","copy","-c:a","aac","-b:a","192k","-shortest",out])
    else: os.replace("_v.mp4",out)
    return kf
def sheet(kf,out,cols=3):
    ks=sorted(kf); rows=(len(ks)+cols-1)//cols; sh=Image.new("RGB",(cols*640,rows*378),(20,20,20)); dr=ImageDraw.Draw(sh)
    for i,k in enumerate(ks):
        x=(i%cols)*640; y=(i//cols)*378; sh.paste(kf[k].resize((640,360)),(x,y)); dr.text((x+4,y+362),f"{k/FPS:.2f}s",fill=(255,220,120))
    sh.save(out,quality=88)
