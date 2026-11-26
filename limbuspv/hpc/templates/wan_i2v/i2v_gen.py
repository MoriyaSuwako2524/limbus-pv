import os, sys, time, torch, numpy as np
os.environ["HF_HOME"]="${WORK}/hf_cache"
from diffusers import WanImageToVideoPipeline
from PIL import Image
D="${WORK}/limbus_lora/i2v"
pipe=WanImageToVideoPipeline.from_pretrained("Wan-AI/Wan2.2-I2V-A14B-Diffusers", torch_dtype=torch.bfloat16)
pipe.enable_model_cpu_offload()
img=Image.open(f"{D}/identity_720.png").convert("RGB")
prompt=("A high-quality 2D anime illustration gently comes to life. A girl with very long flowing orange hair stands still in warm golden backlight. "
 "Her long hair sways softly and continuously in a light breeze, loose strands drifting and fluttering. "
 "The hand on the left of the image, holding the edge of her white frilled skirt, moves slightly and the skirt ruffles sway a little. "
 "The hand at her collar moves very subtly. She breathes softly; her face, eyes and expression stay calm and unchanged. "
 "Small glowing golden particles float in the air. Static camera, no camera movement, no zoom, smooth subtle motion, consistent anime line art.")
neg=("色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，"
     "画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走，镜头移动，镜头推拉，转头，说话，张嘴，面部变形，五官变化，3D渲染，写实")
for seed in [int(s) for s in sys.argv[1:]]:
    t0=time.time(); g=torch.Generator("cuda").manual_seed(seed)
    out=pipe(image=img,prompt=prompt,negative_prompt=neg,height=720,width=1280,num_frames=81,
             guidance_scale=3.5,guidance_scale_2=3.5,num_inference_steps=40,generator=g,output_type="np").frames[0]
    od=f"{D}/out_s{seed}"; os.makedirs(od,exist_ok=True)
    for i,f in enumerate(out): Image.fromarray((np.clip(f,0,1)*255).round().astype(np.uint8)).save(f"{od}/f_{i:03d}.png")
    print("SEED_DONE",seed,len(out),f"{time.time()-t0:.0f}s",flush=True)
print("GEN_DONE")
