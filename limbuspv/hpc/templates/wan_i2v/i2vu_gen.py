import os, sys, time, torch, numpy as np
os.environ["HF_HOME"]="${WORK}/hf_cache"
from diffusers import WanImageToVideoPipeline
from PIL import Image
D="${WORK}/limbus_lora/i2vu"
pipe=WanImageToVideoPipeline.from_pretrained("Wan-AI/Wan2.2-I2V-A14B-Diffusers", torch_dtype=torch.bfloat16)
pipe.enable_model_cpu_offload()
img=Image.open(f"{D}/uptie_720.png").convert("RGB")
prompt=("A high-quality 2D anime illustration gently comes to life. The girl keeps exactly the same pose. "
 "Her very long orange hair flows naturally and continuously in a soft breeze, loose strands drifting. "
 "She blinks once naturally, then keeps her eyes open with the same calm expression. "
 "The magic circle and glowing particles behind her shimmer slightly. Everything else stays still. "
 "Static camera, no camera movement, no zoom, smooth subtle motion, consistent anime line art.")
neg=("色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，"
     "画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，杂乱的背景，镜头移动，镜头推拉，转头，说话，张嘴，面部变形，五官变化，姿势改变，手臂移动，3D渲染，写实")
for seed in [int(s) for s in sys.argv[1:]]:
    t0=time.time(); gg=torch.Generator("cuda").manual_seed(seed)
    out=pipe(image=img,prompt=prompt,negative_prompt=neg,height=720,width=1280,num_frames=81,
             guidance_scale=3.5,guidance_scale_2=3.5,num_inference_steps=40,generator=gg,output_type="np").frames[0]
    od=f"{D}/out_s{seed}"; os.makedirs(od,exist_ok=True)
    for i,f in enumerate(out): Image.fromarray((np.clip(f,0,1)*255).round().astype(np.uint8)).save(f"{od}/f_{i:03d}.png")
    print("SEED_DONE",seed,len(out),f"{time.time()-t0:.0f}s",flush=True)
print("GEN_DONE")
