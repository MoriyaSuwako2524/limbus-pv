#!/bin/bash
#SBATCH --job-name=lora_setup
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH -c 8
#SBATCH --mem=32G
#SBATCH -t 02:00:00
#SBATCH -o ${WORK}/limbus_lora/logs/setup_%j.log
set -e
ROOT=${WORK}/limbus_lora
ENV=${WORK}/software/envs/lora
export HF_HOME=${WORK}/hf_cache
export PIP_CACHE_DIR=${WORK}/pip_cache
module load miniforge/latest
cd $ROOT
[ -d $ENV ] || conda create -y -p $ENV python=3.11
source activate $ENV || conda activate $ENV
python -V
pip install -q torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu128
[ -d sd-scripts ] || git clone -q https://github.com/kohya-ss/sd-scripts.git
cd sd-scripts
git log -1 --format='sd-scripts %h %cd'
pip install -q -r requirements.txt
pip install -q bitsandbytes prodigyopt onnxruntime-gpu huggingface_hub[hf_transfer] onnx
python - <<'EOF'
import torch, diffusers, transformers
print("torch", torch.__version__, "cuda", torch.version.cuda, "diffusers", diffusers.__version__, "transformers", transformers.__version__)
from huggingface_hub import list_repo_files, hf_hub_download
for repo in ["Laxhar/noobai-XL-1.1", "Laxhar/noobai-XL-1.0"]:
    try:
        fs = [f for f in list_repo_files(repo) if f.endswith(".safetensors")]
        print(repo, fs)
        if fs:
            p = hf_hub_download(repo, fs[0], local_dir="${WORK}/limbus_lora/models")
            print("DOWNLOADED", p); break
    except Exception as e:
        print("FAIL", repo, type(e).__name__, str(e)[:300])
EOF
ls -la $ROOT/models
echo SETUP_DONE
