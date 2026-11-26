
import torch, os, numpy as np
from PIL import Image, ImageFilter
from diffusers import StableDiffusionXLInpaintPipeline, EulerAncestralDiscreteScheduler
R="${WORK}/limbus_lora"; D=f"{R}/orn"; O=f"{R}/outputs/orn_v1"; os.makedirs(O,exist_ok=True)
pipe=StableDiffusionXLInpaintPipeline.from_single_file(f"{R}/models/NoobAI-XL-v1.1.safetensors",torch_dtype=torch.bfloat16).to("cuda")
pipe.scheduler=EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights(f"{R}/outputs/lora_v1",weight_name="lcbstyle_v1-000008.safetensors",adapter_name="lcb"); pipe.set_adapters(["lcb"],[0.8])
full=Image.open(f"{D}/c44_collage.png").convert("RGB"); fm=Image.open(f"{D}/orn_inpaint_mask.png").convert("L")
box=(820,0,1220,400)   # 400x400 crop around head ornament
crop=full.crop(box).resize((1024,1024),Image.LANCZOS); cm=fm.crop(box).resize((1024,1024),Image.LANCZOS)
P=("masterpiece, best quality, newest, absurdres, lcbstyle, uptie art, ishmael (project moon), limbus company, 1girl, orange hair, "
   "hair ornament, orange metal flower hair ornament, sunflower-shaped brooch, many pointed petals, gold center, jewel, "
   "black ribbon, large black bow, hair bow, white hair ribbon, glossy, detailed, dark background")
N="worst quality, low quality, lowres, blurry, yellow flower, daisy, real flower, extra flowers, text, watermark"
for st in (0.45,0.6):
  for s in range(4):
    g=torch.Generator("cuda").manual_seed(5000+s)
    out=pipe(prompt=P,negative_prompt=N,image=crop,mask_image=cm,width=1024,height=1024,strength=st,
             num_inference_steps=36,guidance_scale=6.0,generator=g).images[0]
    small=out.resize((box[2]-box[0],box[3]-box[1]),Image.LANCZOS)
    res=full.copy(); m=fm.crop(box).filter(ImageFilter.GaussianBlur(4))
    res.paste(small,box[:2],m); res.save(f"{O}/orn_s{int(st*100)}_{s}.png"); print("done",st,s,flush=True)
