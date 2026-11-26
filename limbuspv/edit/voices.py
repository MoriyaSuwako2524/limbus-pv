"""Voice lines: load the user's own recordings, trim to speech, normalise loudness, and place them on the
timeline with simple anchor rules.

Placement rule per line (pv.yaml `voices.schedule`):
  key:        voice id (file stem prefix, e.g. Q2c for Q2c_S1_s42.wav)
  at:         absolute time (s), or
  anchor:     a timeline item (shot key, 'up', 'logo') + `offset`; `align: end` places the line's END there
  after_prev: minimum gap after the previous line ends (the later of the two wins)
"""
import os
import wave

import numpy as np
from scipy.signal import resample_poly

from .media import SR


def load_voice(path, target_rms=0.11, gate=0.05, floor=0.003, pre=0.05, post=0.12):
    """Mono float32 at 48 kHz, trimmed to the active-speech span (+pre/post) and scaled so the RMS of the
    speech samples (|x|>0.01) is `target_rms`. Same procedure as the final PV (speech RMS 0.11)."""
    with wave.open(path) as w:
        sr = w.getframerate(); ch = w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    if ch > 1:
        a = a.reshape(-1, ch).mean(1)
    a = resample_poly(a, SR, sr).astype(np.float32)
    hop = int(SR * 0.02)
    e = np.sqrt((a[:len(a) // hop * hop].reshape(-1, hop) ** 2).mean(1))
    act = e > max(e.max() * gate, floor)
    on = np.nonzero(act)[0]; s0, s1 = on[0], on[-1] + 1
    a = a[max(0, s0 * hop - int(pre * SR)):min(len(a), s1 * hop + int(post * SR))]
    sp = a[np.abs(a) > 0.01]; rms = np.sqrt((sp ** 2).mean())
    return np.clip(a * (target_rms / rms), -0.95, 0.95)


def load_all(voice_dir, files):
    """files: {key: filename}"""
    return {k: load_voice(os.path.join(voice_dir, f)) for k, f in files.items()}


def schedule(rules, start, lengths):
    """-> [(key, t0), ...] following the anchor rules (see module doc)."""
    sched = []; prev_end = None
    for r in rules:
        k = r["key"]; L = lengths[k]
        if "at" in r:
            t0 = float(r["at"])
        else:
            t0 = start[r["anchor"]] + float(r.get("offset", 0.0))
            if r.get("align") == "end":
                t0 -= L
        if r.get("after_prev") is not None and prev_end is not None:
            t0 = max(t0, prev_end + float(r["after_prev"]))
        sched.append((k, round(t0, 2))); prev_end = t0 + L
        lim = r.get("must_end_before")
        if lim is not None:
            a, off = lim
            assert prev_end < start[a] + off, (k, "overruns", prev_end, a)
    return sched
