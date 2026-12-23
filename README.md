# limbus-pv

用 Python 程序化制作《边狱公司 / Limbus Company》同人人格 PV 的工具包：战斗镜头渲染（Q 版立绘 + 技能/特效/拼点/伤害数字）、剪辑合成（开场、配音排程、混音、字幕卡）、参考素材下载、与官方 PV 的量化对比，以及 GPU 集群上的超分 / LoRA / 图生视频作业模板。

第一个作品：**以实玛利 高级定制::Anthropic Claude 以实玛利**（`configs/ishmael_claude/`）。制作过程见 [docs/pv_making_of.md](docs/pv_making_of.md)。

这个人格也做成了 Lethe 里的可玩人格。数据格式、Modular / Lua 接口、Motions 动作和插件挂接点见 [docs/lethe_modding_guide.md](docs/lethe_modding_guide.md)（只有文档，mod 本体不在本仓库）。

> 非官方同人项目，与 Project Moon 无关。仓库**只含代码和配置**，不含任何官方美术、立绘、BGM、音效、语音或生成的素材。这些放在本地的 `ASSET_ROOT` 下，自行准备。

A toolkit for procedurally producing Limbus Company fan-identity PVs: battle-shot rendering, editing/mixing/subtitles, wiki reference download, quantitative comparison with official footage, and Slurm templates for upscaling / LoRA / image-to-video. Code and configs only; no official or generated assets are included.

## 安装 / Install

```bash
pip install -e .            # numpy scipy pillow imageio-ffmpeg pyyaml requests
pip install -e .[analysis]  # + opencv-python-headless（analysis.compare 需要）
cp limbuspv.local.yaml.example limbuspv.local.yaml   # 填 asset_root（以及 HPC 的 work / slurm_account）
```

素材根目录的查找顺序：环境变量 `LIMBUS_ROOT` → `limbuspv.local.yaml` 里的 `asset_root` → 作者本机默认路径。

## 目录结构 / Layout

| 路径 | 内容 |
|---|---|
| `limbuspv/paths.py` | `ASSET_ROOT` / `asset()` / `config()` 路径解析 |
| `limbuspv/battle/` | 战斗镜头库（原 `battle_lib.py` 拆分）：`base` 画布/相机/字体，`stage` 舞台与站位，`tier` Sonnet/Opus/Fable 三档特效与减益，`continuity` 跨镜头状态，`afterimage` 残影，`particles` 像素粒子，`impact` 冲击包（实验性，本 PV 未采用） |
| `shots/` | 13 个镜头脚本（05-06 思考、07 S1、08 闪避、09 上下文压缩、10 S3、11/14 型号切换、13 反击、16 濒死…）|
| `limbuspv/render/` | `shots.py`：按 YAML 并行渲染镜头（每个镜头独立进程/目录、环境变量隔离）；`run_one.py`：单镜头 video / stem / stills / seq |
| `limbuspv/edit/` | 剪辑：`timeline` 裁切与转场，`voices` 配音归一化与锚点排程，`mix` 混音，`subtitles` 三语字幕卡（支持斜体原文引文），`burn` 压字幕，`opening` 开场（MLS 裙摆变形、呼吸、警告页），`ending` 结尾贴脸与官方 logo，`build_pv` 总入口 |
| `limbuspv/wiki/` | 从 limbuscompany.wiki.gg 下载某罪人的人格立绘/小人/动画/语音（仅作个人参考）|
| `limbuspv/analysis/` | 与官方 PV 对比：相机冲击缩放、闪光频率、特效覆盖率、命中音频特征 |
| `limbuspv/hpc/` | Slurm 模板（`templates/`）+ `render.py` 填入 `${WORK}` / `${SLURM_ACCOUNT}` |
| `scripts/fx/` | 特效素材生成器（魔法阵、符文粒子、悬浮文字环、硬币与型号切换转场），从原交互会话整理的旧脚本 |
| `configs/ishmael_claude/` | `shots.yaml`（每个镜头的最终参数）、`pv.yaml`（整片剪辑、配音、混音、字幕）|
| `configs/sprite_scale.json` | 各立绘的缩放/脚底锚点 |
| `docs/` | 制作记录、分镜 v3、人格设定、素材清单、Q 版提示词、Lethe mod 制作手册 |

## 用法 / Quick start

```bash
# 1. 渲染战斗镜头（1080p，每个镜头一个 mp4）
python -m limbuspv.render.shots configs/ishmael_claude/shots.yaml --out renders -j 4
python -m limbuspv.render.shots configs/ishmael_claude/shots.yaml --out renders --only 13 07

# 2. 渲染纯音效 stem（BGM 换成静音，整片再统一铺一条连续 BGM）
python -m limbuspv.render.shots configs/ishmael_claude/shots.yaml --out renders --mode stem -j 4

# 3. 剪辑成片：裁切 → 转场 → 配音 → 混音 → 字幕卡 → 压制
python -m limbuspv.edit.build_pv configs/ishmael_claude/pv.yaml --renders renders --out build

# 单镜头调试
python -m limbuspv.render.run_one stills shots/shot07_s21.py 0.5,1.2,2.0 sheet.jpg

# 4K：把 build/picture.mp4 传到 GPU 集群
python -m limbuspv.hpc.render esrgan_video/upv.sbatch   -o upv.sbatch
python -m limbuspv.hpc.render esrgan_video/burn.sbatch  -o burn.sbatch
```

镜头脚本都用了固定随机种子，渲染是确定性的：重构后 13 个镜头与原始渲染逐帧比对，平均像素差 0.0。

## ASSET_ROOT 布局 / Expected asset layout

```
<ASSET_ROOT>/
  battle_assets/      舞台背景、bgm_passion_red.mp3、sfx/、sfx_recorded/、敌人立绘
  chibi/ …            Q 版立绘与姿势（sprite_scale.json 中的名字）
  vfx/                魔法阵、符文图集、转场序列（scripts/fx 生成）
  pv_opening/         开场/结尾片段、警告页、logo
  video/              配音 wav、官方参考视频
```

缺文件时脚本会报出完整路径。

## HPC 模板 / HPC templates

`limbuspv/hpc/templates/`：

- `esrgan_image/`, `esrgan_video/`：Real-ESRGAN 图片/视频 4K 超分 + 4K 原生字幕压制（8×L40S 阵列约 0.8 s/帧）。
- `wan_i2v/`：Wan2.2-I2V-A14B 图生视频（下载、生成；不要开 CPU offload）。
- `lora/`：sd-scripts LoRA 训练、出图、IP-Adapter、img2img。
- `image_edit/`：局部重绘、抠图（u2net）、装饰/发型修补。
- `rerender/`：高分辨率重绘小人。
- `whisper_asr/`：配音校对用 ASR。

经验：

- 集群的 ffmpeg 较新，用 `-fps_mode passthrough` 代替 `-vsync`。
- 单次下载上限约 256 MB，大文件要分片。
- `#SBATCH` 行不展开环境变量，提交前先用 `python -m limbuspv.hpc.render` 填好占位符。

## 许可与声明 / Notice

Limbus Company 及其角色、美术、音乐版权属于 Project Moon。本仓库为非商业同人创作工具，仅包含原创代码。发布作品前请先阅读 Project Moon 的二次创作指南。
