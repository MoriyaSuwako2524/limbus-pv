
import torch, os, numpy as np
from PIL import Image
from diffusers import StableDiffusionXLPipeline, EulerAncestralDiscreteScheduler
from rembg import remove, new_session
R="${WORK}/limbus_lora"; O=f"{R}/outputs/sd_ipa_v1"; os.makedirs(O,exist_ok=True)
# --- reference crops: character on grey, square
sess=new_session("isnet-anime"); refs=[]
for n in ["identity","uptie"]:
    im=Image.open(f"{R}/up4k/{n}_in.png").convert("RGB")
    m=remove(im,session=sess,only_mask=True).convert("L"); a=np.array(m)>128; ys,xs=np.where(a)
    x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
    bg=Image.new("RGB",im.size,(128,128,128)); comp=Image.composite(im,bg,m).crop((x0,y0,x1,y1))
    s=max(comp.size); sq=Image.new("RGB",(s,s),(128,128,128)); sq.paste(comp,((s-comp.width)//2,(s-comp.height)//2))
    sq=sq.resize((768,768),Image.LANCZOS); sq.save(f"{O}/ref_{n}.png"); refs.append(sq)
pipe=StableDiffusionXLPipeline.from_single_file(f"{R}/models/NoobAI-XL-v1.1.safetensors",torch_dtype=torch.bfloat16)
pipe.load_ip_adapter("h94/IP-Adapter",subfolder="sdxl_models",weight_name="ip-adapter-plus_sdxl_vit-h.safetensors",image_encoder_folder="models/image_encoder")
pipe.to("cuda"); pipe.scheduler=EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights(f"{R}/outputs/lcbsd_v1",weight_name="lcbsd_v1.safetensors",adapter_name="sd"); pipe.set_adapters(["sd"],[1.0])
look=("ishmael (project moon), limbus company, 1girl, solo, orange hair, very long hair, yellow eyes, freckles, "
      "orange flower hair ornament, black hair bow, white hair ribbon, white blouse, high collar, frilled collar, brown neck ribbon, "
      "black corset, white layered skirt, gold trim, holding book")
NEG=("worst quality, low quality, lowres, blurry, black hair, brown hair, marigold, glasses, wings, text, letters, banner, logo, "
     "multiple views, reference sheet, multiple girls, extra legs, bad hands")
poses={"idle":("standing, idle, holding book",(896,1152)),
       "move":("running, moving, from side, motion lines",(1216,832)),
       "guard":("guarding, defensive stance, holding book up, magic barrier",(896,1152)),
       "evade":("dodging, evading, leaning back, jumping",(1216,832)),
       "hurt":("hurt, recoiling, eyes closed, wince",(896,1152))}
for sc in (0.45,0.65):
    pipe.set_ip_adapter_scale(sc)
    for k,(pz,(W,H)) in poses.items():
        for s in range(3):
            g=torch.Generator("cuda").manual_seed(7000+s)
            im=pipe(prompt=f"lcbsd, chibi, full body, grey background, simple background, {pz}, {look}",negative_prompt=NEG,
                    ip_adapter_image=[refs],width=W,height=H,num_inference_steps=30,guidance_scale=5.5,generator=g).images[0]
            im.save(f"{O}/{k}_ipa{int(sc*100)}_{s}.png"); print("done",k,sc,s,flush=True)
