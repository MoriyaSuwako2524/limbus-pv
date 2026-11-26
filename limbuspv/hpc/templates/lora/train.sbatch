#!/bin/bash
#SBATCH --job-name=lcb_lora
#SBATCH --account=${SLURM_ACCOUNT}
#SBATCH -p batch
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 12
#SBATCH --mem=64G
#SBATCH -t 05:00:00
#SBATCH -o ${WORK}/limbus_lora/logs/train_%j.log
set -e
module load miniforge/latest
source activate ${WORK}/software/envs/lora || conda activate ${WORK}/software/envs/lora
export HF_HOME=${WORK}/hf_cache
R=${WORK}/limbus_lora; cd $R/sd-scripts
nvidia-smi -L
export LD_LIBRARY_PATH=$(python -c "import nvidia,os;b=os.path.dirname(nvidia.__path__[0]+'/x');print(':'.join(os.path.join(b,d,'lib') for d in os.listdir(b) if os.path.isdir(os.path.join(b,d,'lib'))))"):$LD_LIBRARY_PATH
export OMP_NUM_THREADS=12
python finetune/tag_images_by_wd14_tagger.py --onnx --repo_id SmilingWolf/wd-eva02-large-tagger-v3 \
  --batch_size 8 --thresh 0.35 --caption_extension .txt --remove_underscore \
  --undesired_tags "watermark,signature,text,english text,web address,artist name" $R/datasets/dataset_raw
python $R/capfix.py
accelerate launch --num_cpu_threads_per_process 8 --mixed_precision bf16 sdxl_train_network.py \
  --pretrained_model_name_or_path $R/models/NoobAI-XL-v1.1.safetensors \
  --dataset_config $R/dataset.toml --output_dir $R/outputs/lora_v1 --output_name lcbstyle_v1 \
  --network_module networks.lora --network_dim 32 --network_alpha 16 --network_train_unet_only \
  --optimizer_type AdamW8bit --learning_rate 1e-4 --lr_scheduler cosine --lr_warmup_steps 50 \
  --max_train_epochs 10 --save_every_n_epochs 2 --save_model_as safetensors --save_precision bf16 \
  --mixed_precision bf16 --gradient_checkpointing --sdpa --cache_latents --cache_latents_to_disk \
  --noise_offset 0.0357 --min_snr_gamma 5 --seed 42 --max_data_loader_n_workers 4 \
  --sample_prompts $R/train_samples.txt --sample_every_n_epochs 2 --sample_sampler euler_a \
  --logging_dir $R/logs/tb
ls -la $R/outputs/lora_v1
echo TRAIN_DONE
