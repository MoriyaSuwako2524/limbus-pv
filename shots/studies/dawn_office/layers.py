"""Export an aligned transparent cast and additive fire plate for Skill 1-1a."""
import subprocess
from render import art,frame,DATA,FPS,H,W,HERE

def export(out):
    out.mkdir(exist_ok=True,parents=True)
    shot='Skill_1-1a'
    n=round(DATA[shot]['duration']*FPS)
    layers=[('cast','rgba','cast_alpha.mov',['-c:v','qtrle','-pix_fmt','argb']),
            ('effects','rgb24','fire_add.mp4',['-c:v','libx264','-crf','16','-pix_fmt','yuv420p'])]
    for layer,fmt,name,codec in layers:
        cmd=[art.FF,'-v','error','-y','-f','rawvideo','-pix_fmt',fmt,'-s',f'{W}x{H}',
             '-r',str(FPS),'-i','-','-an',*codec,str(out/name)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for i in range(n):proc.stdin.write(frame(i/FPS,shot,layer).tobytes())
            proc.stdin.close()
        if proc.returncode: raise RuntimeError(layer)

if __name__=='__main__': export(HERE/'layers'/'Skill_1-1a')
