
import torch, os
from PIL import Image, ImageFilter
from diffusers import StableDiffusionXLInpaintPipeline, EulerAncestralDiscreteScheduler
R="${WORK}/limbus_lora"; D=f"{R}/orn"; O=f"{R}/outputs/orn_v2"; os.makedirs(O,exist_ok=True)
pipe=StableDiffusionXLInpaintPipeline.from_single_file(f"{R}/models/NoobAI-XL-v1.1.safetensors",torch_dtype=torch.bfloat16).to("cuda")
pipe.scheduler=EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights(f"{R}/outputs/lora_v1",weight_name="lcbstyle_v1-000008.safetensors",adapter_name="lcb"); pipe.set_adapters(["lcb"],[0.8])
full=Image.open(f"{R}/outputs/gen_v3_cast/im_20261122170014_000_3303.png").convert("RGB")
rm=Image.open(f"{D}/old_flower_mask.png").convert("L"); lay=Image.open(f"{D}/orn_layer_small.png").convert("RGBA"); hm=Image.open(f"{D}/orn_small_mask.png").convert("L")
box=(860,20,1180,340); S=(1024,1024)
def inp(img,mask,prompt,neg,st,seed):
    c=img.crop(box).resize(S,Image.LANCZOS); m=mask.crop(box).resize(S,Image.LANCZOS)
    g=torch.Generator("cuda").manual_seed(seed)
    o=pipe(prompt=prompt,negative_prompt=neg,image=c,mask_image=m,width=1024,height=1024,strength=st,num_inference_steps=36,guidance_scale=6.0,generator=g).images[0]
    o=o.resize((box[2]-box[0],box[3]-box[1]),Image.LANCZOS); r=img.copy(); r.paste(o,box[:2],mask.crop(box).filter(ImageFilter.GaussianBlur(3))); return r
Q="masterpiece, best quality, newest, absurdres, lcbstyle, uptie art, ishmael (project moon), limbus company, 1girl, "
for s in range(3):
    clean=inp(full,rm,Q+"orange hair, hair, headband, dark background","worst quality, low quality, flower, hair flower, hair ornament, yellow flower",1.0,6000+s)
    clean.save(f"{O}/clean_{s}.png")
    col=clean.copy(); col.paste(lay,(0,0),lay)
    for st in (0.35,0.5):
        h=inp(col,hm,Q+"orange hair, small hair ornament, orange metal flower hair ornament, many pointed petals, bronze center, black ribbon, hair bow, detailed","worst quality, low quality, lowres, blurry, yellow flower, real flower, extra flowers",st,7000+s)
        h.save(f"{O}/orn2_c{s}_s{int(st*100)}.png"); print("done",s,st,flush=True)
