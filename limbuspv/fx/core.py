"""Frame buffer helpers.  Colour order is BGR (OpenCV), float32, 0..1."""
import numpy as np
import cv2

__all__ = ["new_frame", "over", "add", "to_u8", "bgr", "ramp", "smoothstep", "clamp01", "lerp"]


def bgr(r, g, b):
    """Colour given as 0-255 RGB -> float BGR triple."""
    return np.array([b, g, r], np.float32) / 255.0


def new_frame(w, h, colour=(0, 0, 0)):
    f = np.empty((h, w, 3), np.float32); f[:] = np.asarray(colour, np.float32); return f


def over(dst, rgb_pm, a, roi=None):
    """Premultiplied 'over': dst = dst*(1-a) + rgb_pm.  roi=(x0,y0) places a smaller layer."""
    if roi is None:
        dst *= (1.0 - a)[..., None] if a.ndim == 2 else (1.0 - a)
        dst += rgb_pm
    else:
        x0, y0 = roi; h, w = rgb_pm.shape[:2]
        d = dst[y0:y0 + h, x0:x0 + w]
        d *= (1.0 - a)[..., None]
        d += rgb_pm
    return dst


def add(dst, rgb, gain=1.0):
    dst += rgb if gain == 1.0 else rgb * gain
    return dst


def to_u8(f):
    return np.clip(f * 255.0 + 0.5, 0, 255).astype(np.uint8)


def clamp01(x):
    return np.clip(x, 0.0, 1.0)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ramp(stops):
    """Colour ramp LUT from [(pos 0..1, (r,g,b) 0-255), ...] -> function heat(array 0..1) -> BGR float."""
    pos = np.array([p for p, _ in stops], np.float32)
    col = np.array([bgr(*c) for _, c in stops], np.float32)
    lut = np.stack([np.interp(np.linspace(0, 1, 1024), pos, col[:, k]) for k in range(3)], -1).astype(np.float32)

    def f(h):
        idx = np.clip(h * 1023.0, 0, 1023).astype(np.int32)
        return lut[idx]
    f.lut = lut
    return f
