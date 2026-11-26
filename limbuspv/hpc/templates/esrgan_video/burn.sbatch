#!/bin/bash
#SBATCH --job-name=pv4kburn
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH -c 32
#SBATCH --mem=64G
#SBATCH -t 01:55:00
#SBATCH -o ${WORK}/limbus_lora/logs/pv4kburn_%j.log
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
python ${WORK}/limbus_lora/burn4k/burn.py
cd ${WORK}/limbus_lora/burn4k && rm -f part_* && split -b 200M -d pv_final_4k.mp4 part_ && sha256sum pv_final_4k.mp4 && ls -la
echo BURN_DONE
