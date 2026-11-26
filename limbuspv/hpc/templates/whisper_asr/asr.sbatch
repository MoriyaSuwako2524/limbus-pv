#!/bin/bash
#SBATCH --job-name=asr
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p batch
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=32G
#SBATCH -t 00:40:00
#SBATCH -o ${WORK}/limbus_lora/logs/asr_%j.log
module load miniforge/latest
${WORK}/software/envs/lora/bin/python ${WORK}/limbus_lora/asr/asr.py
