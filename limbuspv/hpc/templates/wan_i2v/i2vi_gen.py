import os, sys, time, torch, numpy as np
os.environ["HF_HOME"]="${WORK}/hf_cache"
from diffusers import WanImageToVideoPipeline
from PIL import Image
D="${WORK}/limbus_lora/i2vi"
P={'hand': "Close-up of a girl's hand holding the edge of her white frilled skirt. The fingers gently lift the skirt hem a little higher, and the frilled ruffles sway softly with the motion, then settle. ", 'flower': 'Close-up of an orange metal flower ornament and a brown braided headband in long orange hair. The hair strands and the braid sway gently and continuously in a soft breeze; the flower petals stay crisp. ', 'face': "Close-up of a calm anime girl's face with orange hair and freckles. She blinks once naturally and slowly, then keeps her eyes open; her bangs sway very slightly. Same calm expression throughout. ", 'full': 'A girl with very long orange hair holding the edge of her white frilled skirt keeps exactly the same pose. Her long hair flows naturally and continuously in a soft breeze, loose strands drifting. She blinks once naturally. Golden particles float softly. '}
pipe=WanImageToVideoPipeline.from_pretrained("Wan-AI/Wan2.2-I2V-A14B-Diffusers", torch_dtype=torch.bfloat16)
pipe.enable_model_cpu_offload()
neg=("色调艳丽，过曝，细节模糊不清，字幕，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，手指融合，"
     "镜头移动，镜头推拉，转头，说话，张嘴，面部变形，五官变化，姿势改变，3D渲染，写实")
key=sys.argv[1]
img=Image.open(f"{D}/{key}_720.png").convert("RGB")
prompt="A high-quality 2D anime illustration gently comes to life. "+P[key]+"Static camera, no camera movement, no zoom, smooth subtle motion, consistent anime line art."
for seed in [int(s) for s in sys.argv[2:]]:
    t0=time.time(); gg=torch.Generator("cuda").manual_seed(seed)
    out=pipe(image=img,prompt=prompt,negative_prompt=neg,height=720,width=1280,num_frames=81,
             guidance_scale=3.5,guidance_scale_2=3.5,num_inference_steps=40,generator=gg,output_type="np").frames[0]
    od=f"{D}/out_{key}_s{seed}"; os.makedirs(od,exist_ok=True)
    for i,f in enumerate(out): Image.fromarray((np.clip(f,0,1)*255).round().astype(np.uint8)).save(f"{od}/f_{i:03d}.png")
    print("SEED_DONE",key,seed,f"{time.time()-t0:.0f}s",flush=True)
print("GEN_DONE",key)
