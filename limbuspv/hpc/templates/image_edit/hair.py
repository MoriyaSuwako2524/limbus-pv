
import torch, os
from PIL import Image, ImageFilter
from diffusers import StableDiffusionXLInpaintPipeline, EulerAncestralDiscreteScheduler
from rembg import remove, new_session
R="${WORK}/limbus_lora"; O=f"{R}/outputs/hair_v1"; os.makedirs(O,exist_ok=True)
pipe=StableDiffusionXLInpaintPipeline.from_single_file(f"{R}/models/NoobAI-XL-v1.1.safetensors",torch_dtype=torch.bfloat16).to("cuda")
pipe.scheduler=EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights(f"{R}/outputs/lora_v1",weight_name="lcbstyle_v1-000008.safetensors",adapter_name="lcb"); pipe.set_adapters(["lcb"],[0.9])
full=Image.open(f"{R}/outputs/gen_v3_cast/im_20261122170014_000_3303.png").convert("RGB")
mk=Image.open(f"{R}/hair/hair_mask.png").convert("L")
box=(660,0,1060,400); S=(1024,1024)
P=("masterpiece, best quality, newest, absurdres, lcbstyle, uptie art, ishmael (project moon), limbus company, 1girl, orange hair, "
   "neat hair, hair close to head, smooth bangs, flat hair top, sleek hair, dark background")
N="worst quality, low quality, lowres, messy hair, voluminous hair, big hair, hair bun, ahoge, puffy hair"
sess=new_session("isnet-anime")
for st in (0.55,0.7,0.85):
  for s in range(3):
    c=full.crop(box).resize(S,Image.LANCZOS); m=mk.crop(box).resize(S,Image.LANCZOS)
    g=torch.Generator("cuda").manual_seed(9000+s)
    o=pipe(prompt=P,negative_prompt=N,image=c,mask_image=m,width=1024,height=1024,strength=st,num_inference_steps=36,guidance_scale=6.0,generator=g).images[0]
    o=o.resize((box[2]-box[0],box[3]-box[1]),Image.LANCZOS)
    r=full.copy(); r.paste(o,box[:2],mk.crop(box)); tag=f"s{int(st*100)}_{s}"
    r.save(f"{O}/hair_{tag}.png"); remove(r,session=sess,only_mask=True).save(f"{O}/hair_{tag}_mask.png"); print("done",tag,flush=True)
