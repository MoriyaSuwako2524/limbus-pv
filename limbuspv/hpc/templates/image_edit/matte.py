
from rembg import remove, new_session
from PIL import Image
im=Image.open("${WORK}/limbus_lora/outputs/gen_v3_cast/im_20261122170014_000_3303.png").convert("RGB")
s=new_session("isnet-anime")
m=remove(im, session=s, only_mask=True, post_process_mask=False)
m.save("${WORK}/limbus_lora/outputs/c44_mask.png"); print("MASK_OK", m.size)
