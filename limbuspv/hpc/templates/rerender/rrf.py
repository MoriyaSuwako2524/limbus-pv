import torch, os, numpy as np
from PIL import Image
from diffusers import StableDiffusionXLImg2ImgPipeline, EulerAncestralDiscreteScheduler
R="${WORK}/limbus_lora"; D=f"{R}/rrf"; O=f"{D}/out"; os.makedirs(O,exist_ok=True)
pipe=StableDiffusionXLImg2ImgPipeline.from_single_file(f"{R}/models/NoobAI-XL-v1.1.safetensors",torch_dtype=torch.bfloat16).to("cuda")
pipe.scheduler=EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights(f"{R}/outputs/lora_v1",weight_name="lcbstyle_v1-000008.safetensors",adapter_name="lcb")
P=("masterpiece, best quality, newest, absurdres, lcbstyle, uptie art, ishmael (project moon), limbus company, 1girl, solo, orange hair, very long hair, floating hair, "
   "yellow eyes, glowing eyes, freckles, blush, smirk, smug, grin, braided hairband, orange flower hair ornament, black hair bow, white hair ribbon, white blouse, high collar, "
   "frilled collar, brown neck ribbon, puffy long sleeves, black corset, cross-laced corset, white layered skirt, frilled skirt, gold embroidery, orange flower brooch, tassel, "
   "holding book, outstretched hand, reaching towards viewer, magic circle, red glow, glowing runes, floating paper, embers, dark background, from below, cowboy shot")
NEG="worst quality, low quality, lowres, blurry, bad hands, extra digits, fused fingers, watermark, signature, text, chain, necklace, 3d, realistic"
src=Image.open(f"{D}/fable_a.png").convert("RGB"); W,H=src.size
inp=src.resize((1536,1024),Image.LANCZOS)
for w in (0.7,1.0):
    pipe.set_adapters(["lcb"],[w])
    for st in (0.30,0.40):
        g=torch.Generator("cuda").manual_seed(4242)
        out=pipe(prompt=P,negative_prompt=NEG,image=inp,strength=st,num_inference_steps=40,guidance_scale=5.5,generator=g).images[0].resize((W,H),Image.LANCZOS)
        out.save(f"{O}/fable_a_w{int(w*10)}_s{int(st*100)}.png"); print("done",w,st,flush=True)
print("RRF_DONE")
