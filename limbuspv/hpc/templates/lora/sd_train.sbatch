#!/bin/bash
#SBATCH --job-name=lcbsd_lora
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p batch
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 12
#SBATCH --mem=64G
#SBATCH -t 05:00:00
#SBATCH -o ${WORK}/limbus_lora/logs/sdtrain_%j.log
set -e
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
export HF_HOME=${WORK}/hf_cache OMP_NUM_THREADS=12
export LD_LIBRARY_PATH=$(python -c "import nvidia,os;b=os.path.dirname(nvidia.__path__[0]+'/x');print(':'.join(os.path.join(b,d,'lib') for d in os.listdir(b) if os.path.isdir(os.path.join(b,d,'lib'))))"):$LD_LIBRARY_PATH
R=${WORK}/limbus_lora; D=$R/datasets/sd_dataset; cd $R/sd-scripts
for f in $D/*.txt; do mv "$f" "${f%.txt}.cap"; done
python finetune/tag_images_by_wd14_tagger.py --onnx --repo_id SmilingWolf/wd-eva02-large-tagger-v3 \
  --batch_size 16 --thresh 0.35 --caption_extension .txt --remove_underscore \
  --undesired_tags "watermark,signature,text,english text,artist name" $D
python $R/sd_capfix.py
accelerate launch --num_cpu_threads_per_process 8 --mixed_precision bf16 sdxl_train_network.py \
  --pretrained_model_name_or_path $R/models/NoobAI-XL-v1.1.safetensors \
  --dataset_config $R/sd_dataset.toml --output_dir $R/outputs/lcbsd_v1 --output_name lcbsd_v1 \
  --network_module networks.lora --network_dim 32 --network_alpha 16 --network_train_unet_only \
  --optimizer_type AdamW8bit --learning_rate 1e-4 --lr_scheduler cosine --lr_warmup_steps 100 \
  --max_train_epochs 8 --save_every_n_epochs 2 --save_model_as safetensors --save_precision bf16 \
  --mixed_precision bf16 --gradient_checkpointing --sdpa --cache_latents --cache_latents_to_disk \
  --noise_offset 0.0357 --min_snr_gamma 5 --seed 42 --max_data_loader_n_workers 4 \
  --sample_prompts $R/sd_samples.txt --sample_every_n_epochs 2 --sample_sampler euler_a
ls -la $R/outputs/lcbsd_v1
echo TRAIN_DONE
