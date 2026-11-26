#!/bin/bash
#SBATCH --job-name=matte
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH -c 8
#SBATCH --mem=16G
#SBATCH -t 00:30:00
#SBATCH -o ${WORK}/limbus_lora/logs/matte2_%j.log
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
export U2NET_HOME=${WORK}/hf_cache/u2net
pip install -q rembg 2>&1 | tail -1
python ${WORK}/limbus_lora/matte2.py
