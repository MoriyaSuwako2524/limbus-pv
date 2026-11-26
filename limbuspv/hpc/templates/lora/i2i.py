import torch, os
from PIL import Image
from diffusers import StableDiffusionXLImg2ImgPipeline, EulerAncestralDiscreteScheduler
R="${WORK}/limbus_lora"; D=f"{R}/faust"; O=f"{D}/out_i2i"; os.makedirs(O,exist_ok=True)
pipe=StableDiffusionXLImg2ImgPipeline.from_single_file(f"{R}/models/NoobAI-XL-v1.1.safetensors",torch_dtype=torch.bfloat16).to("cuda")
pipe.scheduler=EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights(f"{R}/outputs/lora_v1",weight_name="lcbstyle_v1-000008.safetensors",adapter_name="lcb")
P="masterpiece, best quality, newest, absurdres, lcbstyle, uptie art, limbus company, 1girl, solo, full body, standing, white hair, very long hair, wavy hair, ahoge, dragon horns, white horns, pointy ears, purple eyes, expressionless, white dress, long dress, side slit, bare shoulders, detached sleeves, wide sleeves, ruffled sleeves, bracelet, white dragon wings, bat wings, white dragon tail, scales, white knot ornament, hair ornament, tassel, white high heels, simple background, white background"
NEG="worst quality, low quality, lowres, blurry, bad hands, extra digits, fused fingers, watermark, signature, text, 3d, realistic, suit, necktie, multiple girls"
src=Image.open(f"{D}/ref.png").convert("RGB").resize((832,1216),Image.LANCZOS)
for w in (0.7,1.0):
    pipe.set_adapters(["lcb"],[w])
    for st in (0.45,0.6):
        for sd in (11,22):
            g=torch.Generator("cuda").manual_seed(sd)
            pipe(prompt=P,negative_prompt=NEG,image=src,strength=st,num_inference_steps=36,guidance_scale=6,generator=g).images[0].save(f"{O}/i2i_w{int(w*10)}_s{int(st*100)}_{sd}.png"); print("done",w,st,sd,flush=True)
