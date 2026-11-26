
import os, glob
D="${WORK}/limbus_lora/datasets/sd_dataset"
drop={"grey background","gray background","simple background","full body","chibi","solo"}
n=0
for f in glob.glob(f"{D}/*.jpg"):
    base=open(f[:-4]+".cap").read().strip()
    tags=open(f[:-4]+".txt").read().strip() if os.path.exists(f[:-4]+".txt") else ""
    extra=[t.strip() for t in tags.split(",") if t.strip() and t.strip() not in drop and "project moon" not in t and t.strip() not in base]
    open(f[:-4]+".txt","w").write(base+(", "+", ".join(extra) if extra else "")); n+=1
print("captions merged",n); print(open(f[:-4]+".txt").read()[:300])
