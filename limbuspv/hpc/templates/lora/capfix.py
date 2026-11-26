
import json, os, glob, re
D="${WORK}/limbus_lora/datasets/dataset_raw"
meta=json.load(open(f"{D}/meta.json"))
cmap={"Yi_Sang":"yi sang (project moon)","Faust":"faust (project moon)","Don_Quixote":"don quixote (project moon)","Hong_Lu":"hong lu (project moon)",
"Meursault":"meursault (project moon)","Heathcliff":"heathcliff (project moon)","Ishmael":"ishmael (project moon)","Rodion":"rodion (project moon)",
"Sinclair":"sinclair (project moon)","Outis":"outis (project moon)","Gregor":"gregor (project moon)"}
kind={"normal":"identity art","uptie":"uptie art","ego":"ego art, circular frame"}
n=0
for m in meta:
    stem=os.path.splitext(m["file"])[0]; tf=f"{D}/{stem}.txt"
    tags=open(tf).read().strip() if os.path.exists(tf) else ""
    ch=cmap.get(m["sinner"], "ryoshu (project moon)" if m["sinner"].startswith("Ry") else m["sinner"].lower())
    tl=[t.strip() for t in tags.split(",") if t.strip() and "project moon" not in t]
    cap=", ".join(["lcbstyle", kind[m["kind"]], ch, "limbus company"]+tl)
    open(tf,"w").write(cap); n+=1
print("captions written", n); print(open(tf).read()[:300])
