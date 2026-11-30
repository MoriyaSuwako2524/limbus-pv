"""Tracks on a common clock.

    z = Track([(0, 1.0), (0.3, 1.8, "out"), (1.5, 3.4, "step")])   # (time, value[, ease INTO this key])
    z(0.2)
    d = Dense(samples, fps)          # per-frame measured data (e.g. tracked from footage), linear in between
    env(t, t0, attack, hold, release)  # 0..1 envelope
"""
import bisect
import numpy as np

__all__ = ["Track", "Dense", "env", "seg", "EASE"]

EASE = {
    "linear": lambda u: u,
    "in": lambda u: u * u,
    "out": lambda u: 1 - (1 - u) ** 2,
    "out3": lambda u: 1 - (1 - u) ** 3,
    "out5": lambda u: 1 - (1 - u) ** 5,
    "inout": lambda u: u * u * (3 - 2 * u),
    "step": lambda u: 0.0 if u < 1 else 1.0,       # hold previous value until this key
}


def seg(t, a, b):
    return min(max((t - a) / (b - a), 0.0), 1.0) if b > a else float(t >= b)


def env(t, t0, attack, hold, release):
    """0 before t0, rises over `attack`, stays 1 for `hold`, falls over `release`."""
    if t < t0: return 0.0
    d = t - t0
    if d < attack: return d / attack if attack > 0 else 1.0
    d -= attack
    if d < hold: return 1.0
    d -= hold
    return max(0.0, 1.0 - d / release) if release > 0 else 0.0


class Track:
    def __init__(self, keys, ease="linear"):
        ks = []
        for k in keys:
            t, v = k[0], k[1]
            ks.append((float(t), np.asarray(v, np.float32), k[2] if len(k) > 2 else ease))
        self.keys = sorted(ks, key=lambda k: k[0]); self.ts = [k[0] for k in self.keys]

    def __call__(self, t):
        ks = self.keys
        if t <= ks[0][0]: return self._out(ks[0][1])
        if t >= ks[-1][0]: return self._out(ks[-1][1])
        i = bisect.bisect_right(self.ts, t)
        (t0, v0, _), (t1, v1, e) = ks[i - 1], ks[i]
        u = EASE[e]((t - t0) / (t1 - t0))
        return self._out(v0 + (v1 - v0) * u)

    @staticmethod
    def _out(v):
        return float(v) if v.ndim == 0 else v


class Dense:
    """Per-frame samples (frame k at time k/fps)."""
    def __init__(self, samples, fps):
        self.v = np.asarray(samples, np.float32); self.fps = float(fps)

    def __call__(self, t):
        x = min(max(t * self.fps, 0.0), len(self.v) - 1.0)
        i = int(x); j = min(i + 1, len(self.v) - 1); u = x - i
        v = self.v[i] * (1 - u) + self.v[j] * u
        return float(v) if np.ndim(v) == 0 else v
