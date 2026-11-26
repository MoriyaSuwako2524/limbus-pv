#!/bin/bash
#SBATCH --job-name=lcb_orn2
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:00:00
#SBATCH -o ${WORK}/limbus_lora/logs/orn2_%j.log
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
export HF_HOME=${WORK}/hf_cache
python ${WORK}/limbus_lora/orn2.py
echo ORN_DONE
