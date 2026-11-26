"""Final audio mix (same recipe as rough cut v10/v11).

  * one continuous Passion Red BGM (gain 0.4) entering `bgm_after_warning` s after the silent warning card,
    0.3 s fade-in, 2 s fade-out into the official logo; ducked 50 % under voice
  * death-save muffle: inside shot 16 between `muffle` times the BGM is low-passed and dropped 75 %
  * per-shot BGM-free SFX stems at 0.68 x, ducked 30 % under voice
  * opening 'Limbus Company' card-slam voice clip, official logo audio, the voice lines
  * tanh soft limit above 0.8
"""
import numpy as np
from scipy import ndimage as ndi

from .media import SR, read_audio, read_wav16, soft_limit


def mix(total, start, cut0, sched, voices, cfg, stems):
    """total: PV length (s); start/cut0: from the edit; sched: [(key,t0)]; voices: {key: mono}; stems: {shot: wav}."""
    N = int(total * SR)
    vt = np.zeros(N, np.float32); act = np.zeros(N, np.float32)
    for k, t0 in sched:
        a = voices[k]; i0 = int(t0 * SR); m = min(len(a), N - i0); vt[i0:i0 + m] += a[:m]; act[i0:i0 + m] = 1
    duck = ndi.uniform_filter1d(ndi.maximum_filter1d(act, int(0.25 * SR)), int(0.3 * SR))
    out = np.zeros((N, 2), np.float32)

    b = cfg["bgm"]; WD = cfg["warning_dur"]; B0 = WD + b["after_warning"]; LOG0 = start["logo"]
    y = read_audio(b["path"])
    bgl = y[:N - int(B0 * SR)].copy(); n = len(bgl); tt = np.arange(n) / SR + B0
    vol = b["gain"] * np.clip((tt - B0) / b["fade_in"], 0, 1) * np.clip((LOG0 - tt) / b["fade_out"], 0, 1)
    mu = cfg.get("muffle")
    if mu:
        s = start[mu["shot"]] - cut0[mu["shot"]]
        kd = ndi.uniform_filter1d(((tt >= s + mu["t0"]) & (tt < s + mu["t1"])).astype(float), int(0.15 * SR))
    else:
        kd = np.zeros(n)
    lp = np.stack([np.convolve(bgl[:, c], np.ones(64) / 64, "same") for c in range(2)], 1)
    dk = duck[int(B0 * SR):int(B0 * SR) + n]
    out[int(B0 * SR):int(B0 * SR) + n] += (bgl * (1 - kd)[:, None] + lp * kd[:, None]) * \
        (vol * (1 - 0.75 * kd) * (1 - b["voice_duck"] * dk))[:, None]

    ov = cfg["open_voice"]
    v0 = read_audio(ov["path"], ov["ss"], ov["to"]); fd = int(ov["fade_out"] * SR)
    v0[-fd:] *= np.linspace(1, 0, fd)[:, None]; v0 *= ov["peak"] / np.abs(v0).max()
    i0 = int((WD + ov["offset_from_warning_end"]) * SR); out[i0:i0 + len(v0)] += v0

    sfx = np.zeros((N, 2), np.float32); g = cfg["sfx_gain"]
    for k, path in stems.items():
        x, _ = read_wav16(path)
        x = x[int(cut0[k] * SR):] * g; i0 = int(round(start[k] * SR)); m = min(len(x), N - i0); sfx[i0:i0 + m] += x[:m]
    out += sfx * (1 - cfg["sfx_voice_duck"] * duck)[:, None]

    lg = cfg["logo_audio"]
    la = read_audio(lg["path"], lg["ss"], lg["to"]); la *= lg["peak"] / max(1e-6, np.abs(la).max())
    i0 = int(LOG0 * SR); m = min(len(la), N - i0); out[i0:i0 + m] += la[:m]
    out += vt[:, None]
    return soft_limit(out)
