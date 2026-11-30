"""Tileable noise textures, generated once and sampled with wrap-around (like a texture on a mesh)."""
import functools
import numpy as np
import cv2

__all__ = ["fbm", "cells", "rings", "sample"]


@functools.lru_cache(maxsize=32)
def fbm(size=256, beta=2.0, seed=0, lo=1, hi=None):
    """Periodic fractal noise in 0..1 (spectral synthesis: amplitude ~ 1/f^(beta/2), band lo..hi cycles)."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(size) * size
    fx, fy = np.meshgrid(f, f)
    r = np.hypot(fx, fy); r[0, 0] = 1
    amp = r ** (-beta / 2.0)
    amp[(r < lo)] = 0
    if hi: amp[r > hi] = 0
    amp[0, 0] = 0
    ph = rng.uniform(0, 2 * np.pi, (size, size))
    n = np.fft.ifft2(amp * np.exp(1j * ph)).real
    lo_, hi_ = np.percentile(n, [1, 99])
    return np.clip((n - lo_) / (hi_ - lo_), 0, 1).astype(np.float32)


@functools.lru_cache(maxsize=16)
def cells(size=256, n=24, seed=0, edge=True):
    """Periodic cellular (Worley) texture in 0..1.  edge=True -> bright cell borders (the 'bubble / caustic'
    pattern inside slash trails); edge=False -> distance to the nearest point."""
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0, size, (n, 2)).astype(np.float32)
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
    d1 = np.full((size, size), 1e9, np.float32); d2 = d1.copy()
    for p in pts:
        dx = np.abs(xs - p[0]); dx = np.minimum(dx, size - dx)
        dy = np.abs(ys - p[1]); dy = np.minimum(dy, size - dy)
        d = np.hypot(dx, dy)
        d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    if edge:
        out = 1.0 - np.clip((d2 - d1) / (0.35 * size / np.sqrt(n)), 0, 1)
    else:
        out = np.clip(d1 / (0.9 * size / np.sqrt(n)), 0, 1)
    return out.astype(np.float32)


def rings(size=256, n=14, seed=0, radius=0.62, thick=0.10):
    """Periodic 'bubble' texture: a soft ring outline around every feature point (0..1)."""
    d = cells(size, n, seed, False)
    return np.exp(-np.square((d - radius) / thick)).astype(np.float32)


def sample(tex, u, v):
    """Bilinear, wrapping sample; u, v in texture-repeat units (1.0 = one full tile)."""
    s = tex.shape[0]
    mx = np.mod(u * s, s).astype(np.float32); my = np.mod(v * s, s).astype(np.float32)
    return cv2.remap(tex, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
