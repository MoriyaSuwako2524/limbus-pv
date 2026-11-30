"""Build a chaptered side-by-side study and foot-registered transparent keyframes."""
import argparse
import math
import os
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cues import SHOTS,asset_root,source
from render import art,DATA,FPS,HERE,audio

def keyframes(out):
    out.mkdir(exist_ok=True,parents=True)
    angles=[-54,-36,-18,0,18,36,54]
    poses=[art.articulated(a) for a in angles]
    ax=math.ceil(max(anchor[0] for im,anchor in poses))+4
    ay=math.ceil(max(anchor[1] for im,anchor in poses))+4
    w=ax+math.ceil(max(im.width-anchor[0] for im,anchor in poses))+4
    h=ay+math.ceil(max(im.height-anchor[1] for im,anchor in poses))+4
    for a,(im,(x,y)) in zip(angles,poses):
        canvas=Image.new('RGBA',(w,h))
        canvas.alpha_composite(im,(round(ax-x),round(ay-y)))
        canvas.save(out/f'swing_{a:+03}.png')
    (out/'registration.txt').write_text(f'Canvas {w} x {h} px. Foot anchor ({ax}, {ay}) from top left. Positive angles turn clockwise. Same native scale in all seven drawings.\n',encoding='utf8')

def plate(shot,index,n):
    im=Image.new('RGB',(1280,508),(24,24,27))
    d=ImageDraw.Draw(im)
    try: font=lambda size:ImageFont.truetype('arial.ttf',size)
    except OSError: font=ImageFont.load_default
    def label(x,y,text,size,col):
        try:f=font(size)
        except OSError:f=ImageFont.load_default(size=size)
        d.text((x,y),text,font=f,fill=col)
    d.rectangle((24,16,28,39),fill=(220,165,93))
    label(42,10,shot.replace('_',' '),28,(247,240,229))
    label(976,19,f'DAWN OFFICE   /   {index:02} OF {n:02}',17,(205,181,145))
    label(24,57,'REFERENCE   /   DAWN OFFICE FIXER FAUST',14,(205,201,197))
    label(660,57,'REBUILD   /   TWO-HORN FAUST',14,(224,194,151))
    d.rectangle((24,466,1255,468),fill=(89,82,77))
    dur=round(DATA[shot]['duration']*FPS)/FPS
    for t,_ in SHOTS[shot]:
        x=24+round(1231*t/dur)
        d.rectangle((x,462,x+2,473),fill=(240,176,92))
    label(24,480,'CONTACT TIMING',12,(188,183,176))
    label(1163,477,f'{dur:.2f} SEC',14,(214,205,191))
    return im

def compare(out,clips):
    refdir=asset_root()/'faust_wiki_media/Dawn_Office_Fixer_Faust/animations'
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmp=Path(tmp)
        concat=[]
        meta=[';FFMETADATA1']
        sound=[]
        offset=0
        for i,shot in enumerate(SHOTS,1):
            duration=DATA[shot]['duration']
            n=round(duration*FPS)
            plate(shot,i,len(SHOTS)).save(tmp/'plate.png')
            target=tmp/f'{i:02}.mp4'
            # Give the portrait GIF a neutral matte and preserve its aspect.
            src='[0:v]fps=30,scale=640:360:force_original_aspect_ratio=decrease,format=rgba,pad=640:360:(ow-iw)/2:(oh-ih)/2:color=0x4d4d4e[ref];'
            vf=(src+'[1:v]scale=640:360,setsar=1[right];'
                '[2:v]format=rgb24[base];[base][ref]overlay=0:86:eof_action=repeat[left];'
                '[left][right]overlay=640:86[both];'
                f'[both]drawbox=x=640:y=86:w=1:h=360:color=0x29292c:t=fill[lines];'
                f'color=c=0xf0c37e:s=4x10:r=30[pin];[lines][pin]overlay=x=24+1231*t/{n/FPS}:y=459[out]')
            cmd=[art.FF,'-y','-loglevel','error','-i',str(source(refdir,shot)),'-i',str(clips/(shot+'.mp4')),
                 '-loop','1','-framerate','30','-i',str(tmp/'plate.png'),'-filter_complex_threads','2','-filter_complex',vf,
                 '-map','[out]','-an','-frames:v',str(n),'-c:v','libx264','-threads','4','-preset','veryfast',
                 '-crf','21','-pix_fmt','yuv420p',str(target)]
            subprocess.run(cmd,check=True)
            audio(tmp/'a.wav',shot,n/FPS)
            with wave.open(str(tmp/'a.wav'),'rb') as wav: sound.append(wav.readframes(wav.getnframes()))
            meta.extend(['[CHAPTER]','TIMEBASE=1/30',f'START={offset}',f'END={offset+n}','title='+shot.replace('_',' ')])
            offset+=n
            concat.append("file '"+target.name+"'")
        (tmp/'list.txt').write_text('\n'.join(concat)+'\n',encoding='utf8')
        (tmp/'meta.txt').write_text('\n'.join(meta)+'\n',encoding='utf8')
        with wave.open(str(tmp/'track.wav'),'wb') as wav:
            wav.setparams((1,2,44100,0,'NONE',''));wav.writeframes(b''.join(sound))
        subprocess.run([art.FF,'-y','-loglevel','error','-f','concat','-safe','0','-i',str(tmp/'list.txt'),
                        '-i',str(tmp/'track.wav'),'-i',str(tmp/'meta.txt'),'-map','0:v','-map','1:a','-map_chapters','2',
                        '-c:v','copy','-c:a','aac','-b:a','96k','-movflags','+faststart',str(out)],check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--clips',type=Path,default=HERE/'clips')
    p.add_argument('--out',type=Path,default=HERE)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    keyframes(a.out/'keyframes')
    compare(a.out/'Dawn_Motion_Study.mp4',a.clips)
