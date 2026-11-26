#!/bin/bash
#SBATCH --job-name=wan_up
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p batch
#SBATCH --gres=gpu:h100:1
#SBATCH -c 16
#SBATCH --mem=160G
#SBATCH -t 04:00:00
#SBATCH -o ${WORK}/limbus_lora/logs/wanup_%j.log
module load miniforge/latest
${WORK}/software/envs/lora/bin/python ${WORK}/limbus_lora/i2vu/gen.py 42 7
