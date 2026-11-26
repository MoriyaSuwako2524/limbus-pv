#!/bin/bash
#SBATCH --job-name=lcb_faust
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:30:00
#SBATCH -o ${WORK}/limbus_lora/logs/faust_%j.log
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
export HF_HOME=${WORK}/hf_cache
R=${WORK}/limbus_lora; cd $R/sd-scripts
for M in 0.7 1.0 ; do
python sdxl_gen_img.py --ckpt $R/models/NoobAI-XL-v1.1.safetensors --outdir $R/faust/out_w$M \
  --network_module networks.lora --network_weights $R/outputs/lora_v1/lcbstyle_v1-000008.safetensors --network_mul $M \
  --from_file $R/faust/prompts.txt --steps 30 --scale 6 --sampler euler_a --images_per_prompt 2 --batch_size 1 --bf16 --sdpa
done
python $R/faust/i2i.py
echo FAUST_DONE
