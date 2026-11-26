from rembg import remove, new_session
from PIL import Image
im=Image.open("${WORK}/limbus_lora/up4k/uptie_4k.png").convert("RGB")
s=new_session("isnet-anime")
m=remove(im.resize((1920,1080),Image.LANCZOS), session=s, only_mask=True, post_process_mask=False)
m.save("${WORK}/limbus_lora/up4k/uptie_mask.png"); print("MASK_OK", m.size)
