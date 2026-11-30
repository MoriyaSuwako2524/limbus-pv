"""Stage level, ground light pool, contact shadows, flashes, bloom."""
import numpy as np
import cv2
from .core import smoothstep

__all__ = ["ground_glow", "shadow", "bloom", "flash"]


def ground_glow(dst, cam, x, y, rx, ry, colour, gain=1.0):
    """Additive elliptical light pool centred at world (x, y); radii in world units."""
    roi = cam.roi_of(x - 2.6 * rx, y - 2.6 * ry, x + 2.6 * rx, y + 2.6 * ry)
    if roi is None or gain <= 0: return dst
    X, Y = cam.world_grid(roi)
    g = np.exp(-(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2) * 0.9)
    x0, y0, x1, y1 = roi
    dst[y0:y1, x0:x1] += g[..., None] * (np.asarray(colour, np.float32) * gain)
    return dst


def shadow(dst, cam, x, y, rx, ry=None, strength=0.46):
    """Soft contact shadow (multiplies what is already drawn); world radii."""
    ry = rx * 0.22 if ry is None else ry
    roi = cam.roi_of(x - 1.6 * rx, y - 1.9 * ry, x + 1.6 * rx, y + 1.9 * ry)
    if roi is None: return dst
    X, Y = cam.world_grid(roi)
    d = np.sqrt(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2)
    m = 1.0 - strength * (1.0 - smoothstep(0.35, 1.25, d))
    x0, y0, x1, y1 = roi
    dst[y0:y1, x0:x1] *= m[..., None]
    return dst


def flash(dst, amount, colour=(1.0, 1.0, 1.0)):
    """Blend the whole frame toward a colour."""
    if amount <= 0: return dst
    dst *= (1.0 - amount); dst += np.asarray(colour, np.float32) * amount
    return dst


def bloom(dst, thr=0.8, sigma=18.0, gain=0.6, down=4):
    """Glow only from pixels brighter than thr (keeps edges crisp instead of washing the whole frame)."""
    small = cv2.resize(dst, None, fx=1.0 / down, fy=1.0 / down, interpolation=cv2.INTER_AREA)
    hot = np.maximum(small - thr, 0.0)
    if hot.max() <= 0: return dst
    b = cv2.GaussianBlur(hot, (0, 0), sigma / down)
    b += 0.5 * cv2.GaussianBlur(hot, (0, 0), sigma * 2.5 / down)
    dst += cv2.resize(b, (dst.shape[1], dst.shape[0]), interpolation=cv2.INTER_LINEAR) * gain
    return dst
