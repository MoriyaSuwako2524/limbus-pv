#!/bin/bash
#SBATCH --job-name=wan_dl
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH -c 8
#SBATCH --mem=16G
#SBATCH -t 02:00:00
#SBATCH -o ${WORK}/limbus_lora/logs/wandl_%j.log
module load miniforge/latest
${WORK}/software/envs/lora/bin/python ${WORK}/limbus_lora/i2v/dl.py
