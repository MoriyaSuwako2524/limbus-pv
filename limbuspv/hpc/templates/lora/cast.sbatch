#!/bin/bash
#SBATCH --job-name=lcb_cast
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:00:00
#SBATCH -o ${WORK}/limbus_lora/logs/cast_%j.log
set -e
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
R=${WORK}/limbus_lora; cd $R/sd-scripts
python sdxl_gen_img.py --ckpt $R/models/NoobAI-XL-v1.1.safetensors --outdir $R/outputs/gen_v3_cast \
  --network_module networks.lora --network_weights $R/outputs/lora_v1/lcbstyle_v1-000008.safetensors --network_mul 1.0 \
  --from_file $R/cast_prompts.txt --steps 30 --scale 5.5 --sampler euler_a --images_per_prompt 1 --batch_size 1 --bf16 --sdpa
echo GEN_DONE
