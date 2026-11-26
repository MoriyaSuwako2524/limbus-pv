#!/bin/bash
#SBATCH --job-name=lcb_gen6
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:00:00
#SBATCH -o ${WORK}/limbus_lora/logs/gen6_%j.log
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
export U2NET_HOME=${WORK}/hf_cache/u2net
R=${WORK}/limbus_lora; cd $R/sd-scripts; rm -rf $R/outputs/gen_v6_orn
for M in 1.0 0.85 ; do
python sdxl_gen_img.py --ckpt $R/models/NoobAI-XL-v1.1.safetensors --outdir $R/outputs/gen_v6_orn/w$M \
  --network_module networks.lora --network_weights $R/outputs/lora_v1/lcbstyle_v1-000008.safetensors --network_mul $M \
  --from_file $R/gen6_prompts.txt --steps 30 --scale 5.5 --sampler euler_a --images_per_prompt 1 --batch_size 1 --bf16 --sdpa
done
sed -i 's#gen_v5_orn/\*.png#gen_v6_orn/*/*.png#' $R/matte5.py; python $R/matte5.py
echo GEN_DONE
