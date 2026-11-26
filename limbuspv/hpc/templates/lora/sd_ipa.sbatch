#!/bin/bash
#SBATCH --job-name=lcbsd_ipa
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:30:00
#SBATCH -o ${WORK}/limbus_lora/logs/sdipa_%j.log
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
export HF_HOME=${WORK}/hf_cache U2NET_HOME=${WORK}/hf_cache/u2net
python ${WORK}/limbus_lora/sd_ipa.py
echo IPA_DONE
