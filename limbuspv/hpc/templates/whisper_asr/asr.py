import os,glob,torch
os.environ["HF_HOME"]="${WORK}/hf_cache"
from transformers import pipeline
asr=pipeline("automatic-speech-recognition",model="openai/whisper-large-v3",torch_dtype=torch.float16,device="cuda:0")
import wave, numpy as np
from scipy.signal import resample_poly
for f in sorted(glob.glob("${WORK}/limbus_lora/asr/*.wav")):
    w=wave.open(f); sr=w.getframerate(); ch=w.getnchannels(); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype("float32")/32768; a=a.reshape(-1,ch) if ch>1 else a
    a=a.mean(1) if a.ndim>1 else a
    a=resample_poly(a,16000,sr).astype("float32") if sr!=16000 else a
    aud={"raw":a,"sampling_rate":16000}
    r=asr(dict(aud),generate_kwargs={"task":"transcribe"},return_timestamps=True)
    print("RES_auto",os.path.basename(f),"|",r["text"].strip(),flush=True)
    for lang in ("korean","chinese","japanese"):
        r=asr(dict(aud),generate_kwargs={"task":"transcribe","language":lang})
        print("RES_"+lang,os.path.basename(f),"|",r["text"].strip(),flush=True)
print("ASR_DONE")
