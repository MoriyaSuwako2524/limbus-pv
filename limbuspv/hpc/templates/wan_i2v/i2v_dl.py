import os
os.environ["HF_HOME"]="${WORK}/hf_cache"
from huggingface_hub import snapshot_download
p=snapshot_download("Wan-AI/Wan2.2-I2V-A14B-Diffusers", max_workers=8)
print("DL_DONE",p)
