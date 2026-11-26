
import torch, os, glob
from PIL import Image
from diffusers import StableDiffusionXLImg2ImgPipeline, EulerAncestralDiscreteScheduler
R="${WORK}/limbus_lora"; O=f"{R}/outputs/chibi_rr_v1"; os.makedirs(O,exist_ok=True)
pipe=StableDiffusionXLImg2ImgPipeline.from_single_file(f"{R}/models/NoobAI-XL-v1.1.safetensors",torch_dtype=torch.bfloat16).to("cuda")
pipe.scheduler=EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights(f"{R}/outputs/lcbsd_v1",weight_name="lcbsd_v1.safetensors",adapter_name="sd"); pipe.set_adapters(["sd"],[1.0])
look=("ishmael (project moon), limbus company, 1girl, solo, orange hair, very long hair, yellow eyes, freckles, orange flower hair ornament, black hair bow, white hair ribbon, "
      "white blouse, high collar, frilled collar, brown neck ribbon, black corset, cross-laced, white layered skirt, gold embroidery, brooch, tassel, black boots, holding book")
pz={"idle":"standing, idle","move":"running, moving","guard":"guarding, defensive stance, open book, hand up","evade":"dodging, evading, jumping","hurt":"hurt, recoiling, one eye closed"}
NEG="worst quality, low quality, lowres, blurry, text, letters, logo, black hair, glasses, wings, 3d, realistic, gradient, multiple views"
for k in pz:
    src=Image.open(f"{R}/chibi_in/{k}.png").convert("RGB"); W,H=src.size
    for st in (0.25,0.35,0.45):
        g=torch.Generator("cuda").manual_seed(8100)
        o=pipe(prompt=f"lcbsd, chibi, full body, grey background, simple background, {pz[k]}, {look}",negative_prompt=NEG,image=src,
               strength=st,num_inference_steps=40,guidance_scale=5.5,generator=g).images[0].resize((W,H),Image.LANCZOS)
        o.save(f"{O}/{k}_s{int(st*100)}.png"); print("done",k,st,flush=True)
