# Slurm 作业模板 / HPC job templates

These are the jobs used for the Ishmael·Claude PV. They are kept close to how they actually ran. Several scripts hard-code frame counts and file names from that run (e.g. `NF=2723` in `upv.py`), so treat them as starting points.

## 用法 / Usage

```bash
python -m limbuspv.hpc.render --list
python -m limbuspv.hpc.render --all -o build/hpc --work /scratch/<user> --account <acct>
```

The rendered files then go to the deploy path given in the table below. Some scripts depend on others:

- `upv.py` and `upcov.py` `exec()` the model-loading part of `up4k.py`, so `up4k.py` must also be deployed.
- `.py` and `.sbatch` files in the same group sit next to each other.

Conda env: `${WORK}/software/envs/lora` (torch + diffusers + sd-scripts deps + basicsr/realesrgan + imageio-ffmpeg).

## 经验 / Notes

- Cluster ffmpeg is v9: use `-fps_mode passthrough` (it has no `-vsync`).
- When relaying files through a login node, keep each transfer under ~256 MB and split larger outputs into parts.
- Wan2.2-I2V-A14B fits on one H100 / L40S without CPU offload. Enabling offload made it far slower.
- Real-ESRGAN `x4plus_anime_6B` + tiled fp16 inference (tile 544, pad 16) runs at ~0.8 s per 1080p frame on an L40S. Then downscale 4K×4 → 3840×2160 with antialiasing.
- `codex/`: GPT-image batches through the Codex CLI (`codex_batch.sh <job>`). Set `CODEX_HOME` inside `$WORK` and run at most 3 in parallel. Each prompt must name its output file, and an image is retried once if it is missing.

## 部署位置 / Deploy map

| template | original path |
|---|---|
| `lora/cast.sbatch` | `${WORK}/limbus_lora/cast.sbatch` |
| `lora/gen.sbatch` | `${WORK}/limbus_lora/gen.sbatch` |
| `lora/gen5.sbatch` | `${WORK}/limbus_lora/gen5.sbatch` |
| `lora/gen6.sbatch` | `${WORK}/limbus_lora/gen6.sbatch` |
| `lora/sd_train.sbatch` | `${WORK}/limbus_lora/sd_train.sbatch` |
| `lora/setup.sbatch` | `${WORK}/limbus_lora/setup.sbatch` |
| `lora/test.sbatch` | `${WORK}/limbus_lora/test.sbatch` |
| `lora/train.sbatch` | `${WORK}/limbus_lora/train.sbatch` |
| `lora/sd_capfix.py` | `${WORK}/limbus_lora/sd_capfix.py` |
| `lora/sd_ipa.py` | `${WORK}/limbus_lora/sd_ipa.py` |
| `lora/sd_ipa.sbatch` | `${WORK}/limbus_lora/sd_ipa.sbatch` |
| `lora/capfix.py` | `${WORK}/limbus_lora/capfix.py` |
| `lora/fgen.sbatch` | `${WORK}/limbus_lora/fgen/fgen.sbatch` |
| `lora/faust.sbatch` | `${WORK}/limbus_lora/faust/faust.sbatch` |
| `lora/i2i.py` | `${WORK}/limbus_lora/faust/i2i.py` |
| `image_edit/inpaint.py` | `${WORK}/limbus_lora/inpaint.py` |
| `image_edit/inpaint.sbatch` | `${WORK}/limbus_lora/inpaint.sbatch` |
| `image_edit/matte.py` | `${WORK}/limbus_lora/matte.py` |
| `image_edit/matte.sbatch` | `${WORK}/limbus_lora/matte.sbatch` |
| `image_edit/matte2.py` | `${WORK}/limbus_lora/matte2.py` |
| `image_edit/matte2.sbatch` | `${WORK}/limbus_lora/matte2.sbatch` |
| `image_edit/orn.py` | `${WORK}/limbus_lora/orn.py` |
| `image_edit/orn.sbatch` | `${WORK}/limbus_lora/orn.sbatch` |
| `image_edit/orn2.py` | `${WORK}/limbus_lora/orn2.py` |
| `image_edit/orn2.sbatch` | `${WORK}/limbus_lora/orn2.sbatch` |
| `image_edit/hair.py` | `${WORK}/limbus_lora/hair.py` |
| `image_edit/hair.sbatch` | `${WORK}/limbus_lora/hair.sbatch` |
| `rerender/rr.py` | `${WORK}/limbus_lora/rr.py` |
| `rerender/rr.sbatch` | `${WORK}/limbus_lora/rr.sbatch` |
| `rerender/chibi_rr.py` | `${WORK}/limbus_lora/chibi_rr.py` |
| `rerender/chibi_rr.sbatch` | `${WORK}/limbus_lora/chibi_rr.sbatch` |
| `rerender/rr4.py` | `${WORK}/limbus_lora/rr4/rr4.py` |
| `rerender/rr4.sbatch` | `${WORK}/limbus_lora/rr4/rr4.sbatch` |
| `rerender/rrf.py` | `${WORK}/limbus_lora/rrf/rrf.py` |
| `esrgan_image/up4k.py` | `${WORK}/limbus_lora/up4k.py` |
| `esrgan_image/up4k.sbatch` | `${WORK}/limbus_lora/up4k.sbatch` |
| `esrgan_image/upcov.py` | `${WORK}/limbus_lora/upcov.py` |
| `esrgan_image/upcov.sbatch` | `${WORK}/limbus_lora/upcov.sbatch` |
| `esrgan_video/upv.py` | `${WORK}/limbus_lora/upv/upv.py` |
| `esrgan_video/upv.sbatch` | `${WORK}/limbus_lora/upv/upv.sbatch` |
| `esrgan_video/burn.py` | `${WORK}/limbus_lora/burn4k/burn.py` |
| `esrgan_video/burn.sbatch` | `${WORK}/limbus_lora/burn4k/burn.sbatch` |
| `wan_i2v/i2v_dl.py` | `${WORK}/limbus_lora/i2v/dl.py` |
| `wan_i2v/i2v_dl.sbatch` | `${WORK}/limbus_lora/i2v/dl.sbatch` |
| `wan_i2v/i2v_gen.py` | `${WORK}/limbus_lora/i2v/gen.py` |
| `wan_i2v/i2vi_full_42.sbatch` | `${WORK}/limbus_lora/i2vi/full_42.sbatch` |
| `wan_i2v/i2vi_gen.py` | `${WORK}/limbus_lora/i2vi/gen.py` |
| `wan_i2v/i2vi_gen2.py` | `${WORK}/limbus_lora/i2vi/gen2.py` |
| `wan_i2v/i2vu_gen.py` | `${WORK}/limbus_lora/i2vu/gen.py` |
| `wan_i2v/i2vu_gen.sbatch` | `${WORK}/limbus_lora/i2vu/gen.sbatch` |
| `whisper_asr/asr.py` | `${WORK}/limbus_lora/asr/asr.py` |
| `whisper_asr/asr.sbatch` | `${WORK}/limbus_lora/asr/asr.sbatch` |
