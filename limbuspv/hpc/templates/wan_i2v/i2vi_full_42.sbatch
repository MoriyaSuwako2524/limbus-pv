#!/bin/bash
#SBATCH --job-name=wan2_full42
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p batch
#SBATCH --gres=gpu:h100:1
#SBATCH -c 16
#SBATCH --mem=160G
#SBATCH -t 03:00:00
#SBATCH -o ${WORK}/limbus_lora/logs/wan2_full_42_%j.log
module load miniforge/latest
${WORK}/software/envs/lora/bin/python ${WORK}/limbus_lora/i2vi/gen2.py full 42
