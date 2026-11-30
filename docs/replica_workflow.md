# Replicating an official skill animation

Goal: rebuild one official clip with our own renderer and compare it frame by frame, so that the toolkit is
calibrated against ground truth instead of against taste. First target: Dawn Office Fixer Faust, Skill 1-1a
(1920x1080, 59.94 fps, 318 frames) -> `shots/replica_dawn_faust_s11a.py`.

## What the official clip is made of (measured)

| Layer | Observation |
|---|---|
| Characters | a few held key poses, hard cuts (some cross-fades), violet afterimages |
| Camera | zoom 1.0 -> ~1.85 (run-in) -> ~3.9 (hit 1) -> ~2.1 -> 3.1-3.55 (wind-up) -> 4.0-4.3 (crescent) -> 2.4 -> ~3.85 (thrust) -> 1.6 |
| Stage | background level 123 -> 53 while the skill plays, a bright flash between coins |
| VFX | 3 bursts of 0.37-0.62 s, each one a persistent shape (ring / crescent / lance) plus flame sprites, embers, ground light, cut line |
| Rate | effects update at the full 60 fps |

## Workflow

1. **Sprites** - `limbuspv.analysis.sprite_extract`
   - `key_sprite(frame, roi)`: flood from the ROI border through background-like pixels; the black outline stops it.
   - Poses covered by VFX: track the head patch, align the frames, take a low-rank temporal statistic
     (`temporal_min`), then matte with a rough polygon + GrabCut.
   - Keep extracted sprites under the asset root (`replica/<name>/`), never in git.
2. **Tracks** - `limbuspv.analysis.track`
   - `track(frames, sprite, s0, idx)`: masked template matching -> per-frame position and scale of each pose.
   - Zoom = sprite scale / sprite world scale. Calibrate the world scale of each pose by continuity at pose cuts
     and cross-check with the other character: head size is NOT constant across poses (the slash pose is drawn
     ~25 % larger), so do not calibrate on head size alone.
   - Result: `configs/replica/<name>/tracks.json` (z, cx, cy, stage colour, pose + world position per frame).
3. **Shot script** - `shots/replica_<name>.py`
   - exposes `N, FPS, W, H, frame(k)`; state (particles, ghosts) advances frame by frame, so stills are exact.
   - layer order: stage -> ground light -> shadows -> ghosts -> enemy -> back VFX -> hero -> front VFX -> bloom.
4. **Render + compare** - `python -m limbuspv.render.replica shot.py out.mp4 --compare official.mp4 --sbs sbs.mp4 --metrics m.csv`

## `limbuspv.fx` at a glance

| Module | What it gives |
|---|---|
| `timeline` | `Track` (keyframes with easing), `Dense` (measured per-frame data), `env` |
| `camera` | world-space `Camera`, `Sprite` with mips, `draw_sprite` (tint, flash, glow); sprites are resampled at screen resolution |
| `noise` | tileable `fbm`, `cells`, `rings`, wrap-around `sample` |
| `slash` | `Arc` (crescent / ring: scrolling texture, hot rim, wipe-in head, tail cut, dissolve, thinning), `streak`, `rays` |
| `particles` | `FlameBook` (procedural flame flipbook, toon or soft), `Particles` (flame, smoke, ember, shard), `splat` |
| `light` | `ground_glow`, `shadow`, `flash`, thresholded `bloom` |
| `ghosts` | world-space tinted afterimages |

`limbuspv.render.video.VideoWriter` encodes at any frame rate (the battle kit's `render()` is fixed at 30 fps).

## Known gaps of the first replica

- The thrust pose is hidden by VFX in the source; the slash pose stands in for it.
- Flames: `FlameBook.from_sheets()` loads drawn flipbook sheets (4x4 frames on black; `puff`, `tongue`, `mass`
  under `<asset root>/vfx/flames/`), which give authored tongue silhouettes; without them the shot falls back to
  the procedural flipbook (`FLAMES=procedural` forces it). The drawn flames cover less area than the official
  ones (more gaps, fewer merged masses), so the coverage metrics are slightly lower than with procedural puffs.
- No audio, no camera-shake model of our own (shake is whatever the tracks contain).
- Enemy positions under heavy VFX are interpolated or come from head-patch tracking.
