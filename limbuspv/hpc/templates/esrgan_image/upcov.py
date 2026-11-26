exec(open("${WORK}/limbus_lora/up4k.py").read().split("for n in [")[0])
for n in ["cov_base","cov_ref","cov_clean"]:
    im=Image.open(f"{D}/{n}_in.png").convert("RGB"); big=up(im); big.save(f"{D}/{n}_x4.png"); print("saved",n,big.size,flush=True)
