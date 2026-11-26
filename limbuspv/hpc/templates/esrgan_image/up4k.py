
import torch, os, urllib.request
import torch.nn as nn, torch.nn.functional as F
from PIL import Image
import numpy as np
R="${WORK}/limbus_lora"; D=f"{R}/up4k"; M=f"{R}/models/RealESRGAN_x4plus_anime_6B.pth"
if not os.path.exists(M):
    urllib.request.urlretrieve("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth", M)
class RDB5(nn.Module):
    def __init__(s,nf=64,gc=32):
        super().__init__(); s.conv1=nn.Conv2d(nf,gc,3,1,1); s.conv2=nn.Conv2d(nf+gc,gc,3,1,1); s.conv3=nn.Conv2d(nf+2*gc,gc,3,1,1); s.conv4=nn.Conv2d(nf+3*gc,gc,3,1,1); s.conv5=nn.Conv2d(nf+4*gc,nf,3,1,1); s.l=nn.LeakyReLU(0.2,True)
    def forward(s,x):
        x1=s.l(s.conv1(x)); x2=s.l(s.conv2(torch.cat((x,x1),1))); x3=s.l(s.conv3(torch.cat((x,x1,x2),1))); x4=s.l(s.conv4(torch.cat((x,x1,x2,x3),1))); x5=s.conv5(torch.cat((x,x1,x2,x3,x4),1)); return x5*0.2+x
class RRDB(nn.Module):
    def __init__(s,nf=64): super().__init__(); s.rdb1=RDB5(nf); s.rdb2=RDB5(nf); s.rdb3=RDB5(nf)
    def forward(s,x): return s.rdb3(s.rdb2(s.rdb1(x)))*0.2+x
class RRDBNet(nn.Module):
    def __init__(s,nb=6,nf=64):
        super().__init__(); s.conv_first=nn.Conv2d(3,nf,3,1,1); s.body=nn.Sequential(*[RRDB(nf) for _ in range(nb)]); s.conv_body=nn.Conv2d(nf,nf,3,1,1)
        s.conv_up1=nn.Conv2d(nf,nf,3,1,1); s.conv_up2=nn.Conv2d(nf,nf,3,1,1); s.conv_hr=nn.Conv2d(nf,nf,3,1,1); s.conv_last=nn.Conv2d(nf,3,3,1,1); s.l=nn.LeakyReLU(0.2,True)
    def forward(s,x):
        f=s.conv_first(x); f=f+s.conv_body(s.body(f))
        f=s.l(s.conv_up1(F.interpolate(f,scale_factor=2,mode="nearest"))); f=s.l(s.conv_up2(F.interpolate(f,scale_factor=2,mode="nearest")))
        return s.conv_last(s.l(s.conv_hr(f)))
net=RRDBNet(); sd=torch.load(M,map_location="cpu"); sd=sd.get("params_ema",sd.get("params",sd)); net.load_state_dict(sd,strict=True); net=net.cuda().eval().half()
def up(img,tile=512,pad=16):
    x=torch.from_numpy(np.asarray(img,np.float32)/255).permute(2,0,1)[None].cuda().half()
    _,_,H,W=x.shape; out=torch.zeros(1,3,H*4,W*4,device="cuda",dtype=torch.half)
    for y in range(0,H,tile):
        for xx in range(0,W,tile):
            y0,y1=max(0,y-pad),min(H,y+tile+pad); x0,x1=max(0,xx-pad),min(W,xx+tile+pad)
            with torch.no_grad(): o=net(x[:,:,y0:y1,x0:x1])
            oy,ox=(y-y0)*4,(xx-x0)*4; th,tw=min(tile,H-y)*4,min(tile,W-xx)*4
            out[:,:,y*4:y*4+th,xx*4:xx*4+tw]=o[:,:,oy:oy+th,ox:ox+tw]
    return Image.fromarray((out[0].float().clamp(0,1).permute(1,2,0).cpu().numpy()*255).round().astype(np.uint8))
for n in ["identity","uptie"]:
    im=Image.open(f"{D}/{n}_in.png").convert("RGB"); W,H=im.size
    th=round(W*9/16); 
    if th<=H: t=(H-th)//2; im=im.crop((0,t,W,t+th))
    else: tw=round(H*16/9); l=(W-tw)//2; im=im.crop((l,0,l+tw,H))
    big=up(im); print(n,"x4",big.size,flush=True)
    big.resize((3840,2160),Image.LANCZOS).save(f"{D}/{n}_4k.png",optimize=True); print("saved",n,flush=True)
