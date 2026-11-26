
import torch, os
from PIL import Image
from diffusers import StableDiffusionXLInpaintPipeline, EulerAncestralDiscreteScheduler
R="${WORK}/limbus_lora"; D=f"{R}/inpaint"; O=f"{R}/outputs/inpaint_v1"; os.makedirs(O,exist_ok=True)
pipe=StableDiffusionXLInpaintPipeline.from_single_file(f"{R}/models/NoobAI-XL-v1.1.safetensors",torch_dtype=torch.bfloat16).to("cuda")
pipe.scheduler=EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights(f"{R}/outputs/lora_v1",weight_name="lcbstyle_v1-000008.safetensors",adapter_name="lcb"); pipe.set_adapters(["lcb"],[1.0])
base=Image.open(f"{D}/p21_base.png").convert("RGB"); W,H=base.size
mA=Image.open(f"{D}/p21_maskA.png").convert("L"); mB=Image.open(f"{D}/p21_maskB.png").convert("L")
Q="masterpiece, best quality, newest, absurdres, lcbstyle, uptie art, ishmael (project moon), limbus company, "
NEG="worst quality, low quality, lowres, bad hands, extra digits, extra fingers, signature, watermark, sword, spear, polearm"
PB=Q+"hand holding book, holding thick book, brown leather book, hardcover, gold emblem on cover, eight-pointed star emblem, ornate book, glowing book, frilled sleeve cuff"
PA=Q+"glowing golden thread, thread through needle eye, flowing thread, threads made of glowing text, floating letters, orange light, sparkle, warm light"
def run(img,mask,prompt,seed,strength):
    g=torch.Generator("cuda").manual_seed(seed)
    return pipe(prompt=prompt,negative_prompt=NEG,image=img,mask_image=mask,width=W,height=H,strength=strength,
                num_inference_steps=32,guidance_scale=6.0,generator=g).images[0]
for s in range(6):
    b=run(base,mB,PB,1000+s,0.92); b.save(f"{O}/book_{s}.png")
    a=run(b,mA,PA,2000+s,0.85)
    # paste back only masked regions to keep untouched pixels exact
    m=Image.composite(Image.new("L",(W,H),255),Image.new("L",(W,H),0),Image.eval(Image.merge("RGB",[mA]*3).convert("L"),lambda v:v))
    out=Image.composite(a,b,mA); out=Image.composite(out,base,Image.eval(Image.fromarray(__import__("numpy").maximum(__import__("numpy").array(mA),__import__("numpy").array(mB))),lambda v:v))
    out.save(f"{O}/final_{s}.png"); print("done",s,flush=True)
