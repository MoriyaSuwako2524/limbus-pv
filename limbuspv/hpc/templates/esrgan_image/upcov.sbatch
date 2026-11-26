#!/bin/bash
#SBATCH --job-name=lcb_4k
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=32G
#SBATCH -t 00:30:00
#SBATCH -o ${WORK}/limbus_lora/logs/upcov_%j.log
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
python ${WORK}/limbus_lora/upcov.py
echo UP_DONE
