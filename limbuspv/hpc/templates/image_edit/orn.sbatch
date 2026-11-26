#!/bin/bash
#SBATCH --job-name=lcb_orn
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p short
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:00:00
#SBATCH -o ${WORK}/limbus_lora/logs/orn_%j.log
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
export HF_HOME=${WORK}/hf_cache
python -c "import peft" 2>/dev/null || pip install -q peft
python ${WORK}/limbus_lora/orn.py
echo ORN_DONE
