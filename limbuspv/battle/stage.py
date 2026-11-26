"""Animated Chaplain stages (halo-ring rotation, god rays, floor glint, dust) and the glitched Opus/Fable variants."""
from .base import *
class ChaplainBG:
    """Animated stage: wheel rotation/pulse, god rays, floor glint, dust."""
    RINGS={"Battle_The_Chaplain_1_BG.png":dict(c=(996,154),bands=[(124,158,-9.0),(168,206,6.0)]),
           "Battle_The_Chaplain_2_BG.png":dict(c=(996,154),bands=[(124,158,-11.0),(166,208,7.5)]),
           "Battle_The_Chaplain_3_BG.png":dict(c=(996,150),bands=[(124,158,-14.0),(166,208,10.0)])}
    def __init__(self,name="Battle_The_Chaplain_1_BG.png"):
        BG0=Image.open(L+r"\battle_assets\backgrounds\\"[:-1]+name).convert("RGB")
        bw=BG0.resize((W+160,int((W+160)*BG0.height/BG0.width)),Image.LANCZOS); off=bw.height-H-40
        self.ring=None
        cfg=self.RINGS.get(name)
        if cfg:   # separate the halo rings as additive light layers so they can rotate
            s=bw.width/BG0.width; RCX,RCY=cfg["c"][0]*s,cfg["c"][1]*s; R=int(max(b[1] for b in cfg["bands"])*s)+14
            a=np.asarray(bw).astype(np.float32); y0,y1=int(RCY-R),int(RCY+R); x0,x1=int(RCX-R),int(RCX+R)
            pad=max(0,-y0); patch=np.zeros((y1-y0,x1-x0,3),np.float32); patch[pad:]=a[max(y0,0):y1,x0:x1]
            yy,xx=np.mgrid[0:patch.shape[0],0:patch.shape[1]]; rr=np.hypot(xx-(RCX-x0),yy-(RCY-y0))
            layers=[]; base=patch.copy(); valid=np.zeros(rr.shape,bool); valid[pad:]=True
            band_all=np.zeros(rr.shape,bool)
            for (r0,r1,spd) in cfg["bands"]:
                band_all|=(rr>=r0*s)&(rr<=r1*s)
            keep=(~band_all)&valid; w=gaussian_filter(keep.astype(np.float32),9)
            est=np.stack([gaussian_filter(patch[...,c]*keep,9) for c in range(3)],-1)/np.maximum(w[...,None],1e-3)
            gw=np.clip(((patch[...,0]-patch[...,2])/np.maximum(patch[...,0],1)-0.12)/0.18,0,1)   # gold-ness (rays are near white)
            low=(yy>(RCY-y0)+6).astype(np.float32)
            for (r0,r1,spd) in cfg["bands"]:
                m=np.clip(np.minimum(rr-r0*s,r1*s-rr)/4+0.5,0,1)*valid
                add=np.clip(patch-est,0,None)*(m*gw)[...,None]
                base=base-add
                src=add*low[...,None]                       # clean lower half only (upper half overlaps ceiling molding)
                rot180=np.asarray(Image.fromarray(np.clip(src,0,255).astype(np.uint8)).rotate(180,resample=Image.BICUBIC,center=(RCX-x0,RCY-y0))).astype(np.float32)
                layers.append((src+rot180*(1-low)[...,None],spd))
            self.ring=dict(x0=x0,y0=y0,pad=pad,base=base,layers=layers,off=off)
            bwa=a.copy(); bwa[max(y0,0):y1,x0:x1]=base[pad:]
            self.bw_base=bwa
        self.c=np.asarray(bw.crop((80,off,80+W,off+H))).astype(np.float32)
        if cfg: self.c_base=self.bw_base[off:off+H,80:80+W].copy()
        Lm=self.c.mean(2); top=Lm[:300]; ys,xs=np.where(top>top.max()*0.92)
        self.WX,self.WY,self.WR=int(xs.mean()),int(ys.mean()),200
        WX,WY,WR=self.WX,self.WY,self.WR
        self.disk=Image.fromarray(self.c.astype(np.uint8)).crop((WX-WR,WY-WR,WX+WR,WY+WR))
        rr=np.hypot(*np.mgrid[-WR:WR,-WR:WR]); self.dmask=np.clip((WR-rr)/40,0,1).astype(np.float32)
        gold=(self.c[...,0]>120)&(self.c[...,0]>self.c[...,2]*1.5); gm=gaussian_filter(gold.astype(np.float32),1.2); gm[:330]=0; self.gm=gm
        yy,xx=np.mgrid[0:H,0:W].astype(np.float32); self.xx,self.yy=xx,yy
        self.ang=np.arctan2(yy-WY,xx-WX); dist=np.hypot(xx-WX,yy-WY); self.rayfall=np.exp(-dist/650).astype(np.float32)*(yy>WY)
        self.glow=np.exp(-((xx-WX)**2+(yy-WY)**2)/(2*150**2))
        rng=np.random.default_rng(7); NP=70; self.NP=NP
        self.P=dict(x=rng.uniform(0,W,NP),y=rng.uniform(0,H,NP),vy=rng.uniform(-25,-8,NP),vx=rng.uniform(-6,6,NP),r=rng.uniform(1.2,3.2,NP),ph=rng.uniform(0,6.28,NP),f=rng.uniform(1.5,4,NP))
    def frame(self,t):
        WX,WY,WR=self.WX,self.WY,self.WR; pulse=0.5+0.5*math.sin(2*math.pi*t/2.2)
        if self.ring:
            a=self.c_base.copy(); g=self.ring
            for (add,spd) in g["layers"]:
                im=Image.fromarray(np.clip(add,0,255).astype(np.uint8)).rotate(spd*t,resample=Image.BICUBIC)
                ra=np.asarray(im).astype(np.float32)*(0.95+0.15*pulse)
                Y0=g["y0"]-g["off"]; X0=g["x0"]-80; h,w=ra.shape[:2]
                ys,ye=max(Y0,0),min(Y0+h,H); xs,xe=max(X0,0),min(X0+w,W)
                if ye>ys and xe>xs: a[ys:ye,xs:xe]+=ra[ys-Y0:ye-Y0,xs-X0:xe-X0]
        else:
            a=self.c.copy()
            rot=np.asarray(self.disk.rotate(t*12,resample=Image.BICUBIC)).astype(np.float32)
            ry=max(WR-WY,0); sl=(slice(max(WY-WR,0),WY+WR),slice(WX-WR,WX+WR))
            a[sl]+=(rot[ry:]*self.dmask[ry:,:,None])*(0.16+0.12*pulse)*np.clip(rot[ry:].mean(2,keepdims=True)/255-0.35,0,1)*1.6
        a+=(self.glow*(6+10*pulse))[...,None]*np.array([1,0.85,0.55],np.float32)
        rays=(np.clip(np.sin(self.ang*9+t*0.6),0,1)**6+0.6*np.clip(np.sin(self.ang*14-t*0.45+1),0,1)**8)*self.rayfall*(22+8*pulse)
        a+=rays[...,None]*np.array([1,0.9,0.7],np.float32)
        band=np.exp(-(((self.xx*0.6+self.yy)-(-600+(t%3.0)/3.0*3200))**2)/(2*120**2))
        a+=(self.gm*band*120)[...,None]*np.array([1,0.85,0.5],np.float32)
        im=Image.fromarray(np.clip(a,0,255).astype(np.uint8)).convert("RGBA")
        l=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(l); P=self.P
        for i in range(self.NP):
            x=(P["x"][i]+P["vx"][i]*t+8*math.sin(t*0.9+P["ph"][i]))%W; y=(P["y"][i]+P["vy"][i]*t)%H
            al=int(150*(0.5+0.5*math.sin(t*P["f"][i]+P["ph"][i]))); r_=P["r"][i]
            d.ellipse([x-r_,y-r_,x+r_,y+r_],fill=(255,222,150,al))
        im.alpha_composite(l.filter(ImageFilter.GaussianBlur(1.2)))
        return im
class GlitchStageBG(ChaplainBG):
    """Chaplain 2/3: halo + light-wings pulse (no rotation, the wings are not circular), god rays, dust,
    and a data-mosh shimmer on the corrupted pixel floor. level: 1=Opus (mild), 2=Fable (strong, red-shifted)."""
    def __init__(self,name,level=1,seed=11):
        super().__init__(name); self.level=level
        a=self.c; Lm=a.mean(2); yy,xx=self.yy,self.xx
        self.bright=np.clip((Lm-170)/60,0,1)*(yy<H*0.42)                    # halo + wings + rays
        mx=a.max(2); mn=a.min(2); sat=(mx-mn)/np.maximum(mx,1)
        fl=(yy>H*0.40)&(sat>0.28)&(Lm>35)
        self.floor=gaussian_filter(fl.astype(np.float32),3)>0.35
        self.rng=np.random.default_rng(seed)
    def frame(self,t):
        pulse=0.5+0.5*math.sin(2*math.pi*t/2.0)
        if self.ring:
            a=self.c_base.copy(); g=self.ring
            a+=(self.c_base*self.bright[...,None])*(0.10+0.16*pulse)        # halo / wing breathing
            for (add,spd) in g["layers"]:
                im=Image.fromarray(np.clip(add,0,255).astype(np.uint8)).rotate(spd*t,resample=Image.BICUBIC)
                ra=np.asarray(im).astype(np.float32)*(0.95+0.2*pulse)
                if self.level==2 and int(t*15)%11==0: ra=ra*np.array([1.3,0.6,0.6],np.float32)   # occasional red flicker (Fable)
                Y0=g["y0"]-g["off"]; X0=g["x0"]-80; h,w=ra.shape[:2]
                ys,ye=max(Y0,0),min(Y0+h,H); xs,xe=max(X0,0),min(X0+w,W)
                if ye>ys and xe>xs: a[ys:ye,xs:xe]+=ra[ys-Y0:ye-Y0,xs-X0:xe-X0]
        else:
            a=self.c.copy(); a+=(self.c*self.bright[...,None])*(0.10+0.16*pulse)
        a+=(self.glow*(8+12*pulse))[...,None]*np.array([1,0.85,0.55],np.float32)
        rays=(np.clip(np.sin(self.ang*9+t*0.6),0,1)**6+0.6*np.clip(np.sin(self.ang*14-t*0.45+1),0,1)**8)*self.rayfall*(18+8*pulse)
        a+=rays[...,None]*np.array([1,0.9,0.7],np.float32)
        # floor data-mosh: blocks re-drawn at 12 fps
        k=int(t*12); r=np.random.default_rng(1000+k)
        nb=int((10 if self.level==1 else 26)*(0.6+0.8*r.random()))
        ys,xs=np.nonzero(self.floor[::8,::8]); 
        for _ in range(nb):
            i=r.integers(len(ys)); y=ys[i]*8; x=xs[i]*8
            bh=int(r.integers(4,14 if self.level==1 else 26)); bw=int(r.integers(40,180 if self.level==1 else 320))
            sh=int(r.integers(-40,40)*(1 if self.level==1 else 2.2))
            y1=min(H,y+bh); x1=min(W,x+bw); xs0=min(max(x+sh,0),W-(x1-x))
            blk=self.c[y:y1,xs0:xs0+(x1-x)].copy()
            if self.level==2 and r.random()<0.5: blk=blk*np.array([1.35,0.55,0.55],np.float32)
            elif r.random()<0.3: blk=blk[...,[2,0,1]]
            a[y:y1,x:x1]=blk*(1.05+0.25*r.random())
        if self.level==2 and r.random()<0.18:                             # occasional red scanline flash on the floor
            y=int(r.integers(int(H*0.45),H-4)); a[y:y+2,:]=a[y:y+2,:]*np.array([1.6,0.6,0.6],np.float32)
        im=Image.fromarray(np.clip(a,0,255).astype(np.uint8)).convert("RGBA")
        l=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(l); P=self.P
        col=(255,222,150) if self.level==1 else (255,150,140)
        for i in range(self.NP):
            x=(P["x"][i]+P["vx"][i]*t+8*math.sin(t*0.9+P["ph"][i]))%W; y=(P["y"][i]+P["vy"][i]*t)%H
            al=int(150*(0.5+0.5*math.sin(t*P["f"][i]+P["ph"][i]))); r_=P["r"][i]
            d.ellipse([x-r_,y-r_,x+r_,y+r_],fill=col+(al,))
        im.alpha_composite(l.filter(ImageFilter.GaussianBlur(1.2)))
        return im
def stage_for(tier):
    if tier=="sonnet": return ChaplainBG("Battle_The_Chaplain_1_BG.png")
    if tier=="opus": return GlitchStageBG("Battle_The_Chaplain_2_BG.png",1)
    return GlitchStageBG("Battle_The_Chaplain_3_BG.png",2)
