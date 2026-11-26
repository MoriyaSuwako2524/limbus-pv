import os, sys, time, subprocess, numpy as np, torch, torch.nn.functional as F
exec(open("${WORK}/limbus_lora/up4k.py").read().split("def up(")[0])
FFB="${WORK}/software/envs/lora/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
D="${WORK}/limbus_lora/upv"; NF=2723; NC=8
k=int(os.environ["SLURM_ARRAY_TASK_ID"]); a=k*NF//NC; b=(k+1)*NF//NC
W,H=1920,1080
dec=subprocess.Popen([FFB,"-loglevel","error","-i",f"{D}/rc10v.mp4","-vf",f"select=between(n\\,{a}\\,{b-1})","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
enc=subprocess.Popen([FFB,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","3840x2160","-r","30","-i","-","-c:v","libx264","-preset","slow","-crf","14","-pix_fmt","yuv420p","-movflags","+faststart",f"{D}/out/c{k}.mp4"],stdin=subprocess.PIPE)
def up2(fr,tile=544,pad=16):
    x=torch.from_numpy(fr.copy()).cuda().permute(2,0,1)[None].half()/255
    out=torch.zeros(1,3,H*4,W*4,device="cuda",dtype=torch.half)
    for y in range(0,H,tile):
        for xx in range(0,W,tile):
            y0,y1=max(0,y-pad),min(H,y+tile+pad); x0,x1=max(0,xx-pad),min(W,xx+tile+pad)
            with torch.no_grad(): o=net(x[:,:,y0:y1,x0:x1])
            oy,ox=(y-y0)*4,(xx-x0)*4; th,tw=min(tile,H-y)*4,min(tile,W-xx)*4
            out[:,:,y*4:y*4+th,xx*4:xx*4+tw]=o[:,:,oy:oy+th,ox:ox+tw]
    with torch.no_grad(): s=F.interpolate(out.float(),size=(2160,3840),mode="bicubic",antialias=True)
    return (s[0].clamp(0,1).permute(1,2,0)*255).round().byte().cpu().numpy()
n=0; t0=time.time()
while True:
    buf=dec.stdout.read(W*H*3)
    if len(buf)<W*H*3: break
    enc.stdin.write(up2(np.frombuffer(buf,np.uint8).reshape(H,W,3)).tobytes()); n+=1
    if n%25==0: print(k,n,b-a,f"{(time.time()-t0)/n:.2f}s/f",flush=True)
enc.stdin.close(); enc.wait(); print("CHUNK_DONE",k,n,b-a,flush=True)
