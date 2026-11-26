#!/bin/bash
#SBATCH --job-name=noob_test
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 00:40:00
#SBATCH -o ${WORK}/limbus_lora/logs/test_%j.log
set -e
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
export HF_HOME=${WORK}/hf_cache
cd ${WORK}/limbus_lora/sd-scripts
nvidia-smi -L
python sdxl_gen_img.py --ckpt ../models/NoobAI-XL-v1.1.safetensors --outdir ../outputs/base_test \
  --from_file ../base_test_prompts.txt --W 832 --H 1216 --steps 28 --scale 5 --sampler euler_a \
  --images_per_prompt 2 --batch_size 2 --bf16 --sdpa
ls ../outputs/base_test
