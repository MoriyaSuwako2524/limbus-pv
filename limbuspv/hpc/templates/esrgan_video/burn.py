import json, subprocess
FFB="${WORK}/software/envs/lora/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
D="${WORK}/limbus_lora/burn4k"; O="${WORK}/limbus_lora/upv/out"
open(f"{D}/list.txt","w").write("".join(f"file '{O}/c{k}.mp4'\n" for k in range(8)))
wins=json.load(open(f"{D}/v10_timeline.json"))["wins"]
inp=["-f","concat","-safe","0","-i",f"{D}/list.txt","-i",f"{D}/rc10a.wav"]
fc=[]; cur="0:v"
for i,(a,b,p) in enumerate(wins):
    inp+=["-loop","1","-framerate","30","-i",f"{D}/"+p.replace("subs/","subs4k/")]
    fc.append(f"[{i+2}:v]format=rgba,fade=t=in:st={a}:d=0.12:alpha=1,fade=t=out:st={round(b-0.12,3)}:d=0.12:alpha=1[s{i}]")
    fc.append(f"[{cur}][s{i}]overlay=0:0:enable='between(t,{a},{b})':shortest=1[o{i}]"); cur=f"o{i}"
cmd=[FFB,"-y","-loglevel","error","-stats"]+inp+["-filter_complex",";".join(fc),"-map",f"[{cur}]","-map","1:a","-c:v","libx264","-preset","slow","-crf","12","-tune","animation","-pix_fmt","yuv420p","-c:a","aac","-b:a","320k","-movflags","+faststart","-t","90.77",f"{D}/pv_final_4k.mp4"]
r=subprocess.run(cmd); print("RC",r.returncode,flush=True)
