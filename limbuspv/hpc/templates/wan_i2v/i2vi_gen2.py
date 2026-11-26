import os, sys, time, torch, numpy as np
os.environ["HF_HOME"]="${WORK}/hf_cache"
from diffusers import WanImageToVideoPipeline
from PIL import Image
D="${WORK}/limbus_lora/i2vi"
P={'hand': "Close-up of a girl's hand gripping the hem of her white frilled skirt. She clearly lifts the skirt upward: the hand rises noticeably and pulls the skirt hem high, the fabric is drawn up and gathers into folds, the layered ruffles swing and flutter, then the hand holds the skirt raised. Clear, deliberate upward motion. ", 'full': 'A girl with very long orange hair holding the edge of her white frilled skirt. She breathes gently: her chest and shoulders rise and fall slowly and visibly, her body sways very slightly, her head tilts a little. Her long hair flows naturally in a soft breeze. She blinks once. Golden particles float softly. '}
pipe=WanImageToVideoPipeline.from_pretrained("Wan-AI/Wan2.2-I2V-A14B-Diffusers", torch_dtype=torch.bfloat16)
pipe.enable_model_cpu_offload()
neg=("色调艳丽，过曝，细节模糊不清，字幕，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，手指融合，"
     "镜头移动，镜头推拉，说话，张嘴，面部变形，五官变化，静止不动的画面，静态，3D渲染，写实")
key=sys.argv[1]
img=Image.open(f"{D}/{key}_720.png").convert("RGB")
prompt="A high-quality 2D anime illustration comes to life. "+P[key]+"Static camera, no camera movement, no zoom, smooth natural motion, consistent anime line art."
for seed in [int(s) for s in sys.argv[2:]]:
    t0=time.time(); gg=torch.Generator("cuda").manual_seed(seed)
    out=pipe(image=img,prompt=prompt,negative_prompt=neg,height=720,width=1280,num_frames=81,
             guidance_scale=5.0,guidance_scale_2=5.0,num_inference_steps=40,generator=gg,output_type="np").frames[0]
    od=f"{D}/out2_{key}_s{seed}"; os.makedirs(od,exist_ok=True)
    for i,f in enumerate(out): Image.fromarray((np.clip(f,0,1)*255).round().astype(np.uint8)).save(f"{od}/f_{i:03d}.png")
    print("SEED_DONE",key,seed,f"{time.time()-t0:.0f}s",flush=True)
print("GEN_DONE",key)
