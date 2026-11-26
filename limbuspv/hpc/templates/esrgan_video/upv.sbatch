#!/bin/bash
#SBATCH --job-name=pv4k
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:55:00
#SBATCH --array=0-7
#SBATCH -o ${WORK}/limbus_lora/logs/pv4k_%A_%a.log
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
mkdir -p ${WORK}/limbus_lora/upv/out
python ${WORK}/limbus_lora/upv/upv.py
