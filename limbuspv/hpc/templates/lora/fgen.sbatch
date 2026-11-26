#!/bin/bash
#SBATCH --job-name=lcb_fgen
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:30:00
#SBATCH -o ${WORK}/limbus_lora/logs/fgen_%j.log
set -e
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
R=${WORK}/limbus_lora; cd $R/sd-scripts
for M in 0.6 0.8 1.0 ; do
python sdxl_gen_img.py --ckpt $R/models/NoobAI-XL-v1.1.safetensors --outdir $R/fgen/out_w$M \
  --network_module networks.lora --network_weights $R/outputs/lora_v1/lcbstyle_v1-000008.safetensors --network_mul $M \
  --from_file $R/fgen/fable_prompts.txt --steps 30 --scale 6 --sampler euler_a --images_per_prompt 1 --batch_size 1 --bf16 --sdpa
done
echo GEN_DONE
