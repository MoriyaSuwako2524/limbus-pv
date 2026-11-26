
import torch, os, numpy as np
from PIL import Image, ImageFilter, ImageDraw
from diffusers import StableDiffusionXLImg2ImgPipeline, EulerAncestralDiscreteScheduler
from rembg import remove, new_session
R="${WORK}/limbus_lora"; D=f"{R}/rr"; O=f"{R}/outputs/rr_v1"; os.makedirs(O,exist_ok=True)
pipe=StableDiffusionXLImg2ImgPipeline.from_single_file(f"{R}/models/NoobAI-XL-v1.1.safetensors",torch_dtype=torch.bfloat16).to("cuda")
pipe.scheduler=EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights(f"{R}/outputs/lora_v1",weight_name="lcbstyle_v1-000008.safetensors",adapter_name="lcb"); pipe.set_adapters(["lcb"],[1.0])
sess=new_session("isnet-anime")
common=("ishmael (project moon), limbus company, 1girl, solo, orange hair, very long hair, floating hair, yellow eyes, freckles, "
        "orange flower hair ornament, black hair bow, white hair ribbon, white blouse, high collar, frilled collar, brown neck ribbon, frilled bib, "
        "black corset, cross-laced corset, white layered skirt, frilled skirt, gold embroidery, orange flower brooch, black bow, tassel")
NEG="worst quality, low quality, lowres, blurry, bad hands, extra digits, watermark, signature, text, chain, necklace, 3d, realistic"
jobs={"identity":("identity_gpt.png","masterpiece, best quality, newest, absurdres, lcbstyle, identity art, "+common+", holding skirt, cowboy shot"),
      "uptie":("uptie_gpt.png","masterpiece, best quality, newest, absurdres, lcbstyle, uptie art, "+common+", from below, cowboy shot, serious")}
for name,(f,P) in jobs.items():
    src=Image.open(f"{D}/{f}").convert("RGB"); W,H=src.size
    w2,h2=(1536,864); inp=src.resize((w2,h2),Image.LANCZOS)
    cm=remove(src,session=sess,only_mask=True).convert("L")
    cm.save(f"{O}/{name}_charmask.png")
    # face box from mask: topmost band of character, narrow
    m=np.array(cm)>128; ys,xs=np.where(m)
    for st in (0.25,0.35,0.45):
        g=torch.Generator("cuda").manual_seed(4242)
        out=pipe(prompt=P,negative_prompt=NEG,image=inp,strength=st,num_inference_steps=40,guidance_scale=5.5,generator=g).images[0].resize((W,H),Image.LANCZOS)
        soft=cm.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6))
        res=Image.composite(out,src,soft) if name=="uptie" else out
        res.save(f"{O}/{name}_s{int(st*100)}.png"); print("done",name,st,flush=True)
