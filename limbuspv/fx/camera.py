"""World-space camera and sprite drawing.

World units are screen pixels at zoom 1.  screen = (W/2, H/2) + (world - (cx, cy)) * z.
Sprites are resampled straight to screen resolution (with mip levels for minification), so a x3.5 punch-in
stays as sharp as the source art instead of magnifying an already rasterised 1080p canvas.
"""
import numpy as np
import cv2

__all__ = ["Camera", "Sprite", "draw_sprite"]


class Camera:
    def __init__(self, w=1920, h=1080):
        self.W, self.H = w, h; self.z, self.cx, self.cy = 1.0, w / 2, h / 2
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        self._xs, self._ys = xs, ys

    def set(self, z, cx, cy, shake=(0.0, 0.0)):
        self.z, self.cx, self.cy = float(z), float(cx) + shake[0] / z, float(cy) + shake[1] / z
        return self

    def w2s(self, x, y):
        return self.W / 2 + (x - self.cx) * self.z, self.H / 2 + (y - self.cy) * self.z

    def s2w(self, sx, sy):
        return self.cx + (sx - self.W / 2) / self.z, self.cy + (sy - self.H / 2) / self.z

    def world_grid(self, roi=None):
        """World coordinates of every screen pixel (optionally of a screen ROI x0,y0,x1,y1)."""
        if roi is None:
            xs, ys = self._xs, self._ys
        else:
            x0, y0, x1, y1 = roi; xs, ys = self._xs[y0:y1, x0:x1], self._ys[y0:y1, x0:x1]
        return self.cx + (xs - self.W / 2) / self.z, self.cy + (ys - self.H / 2) / self.z

    def roi_of(self, x0, y0, x1, y1, pad=2):
        """Screen ROI (clipped ints) covering a world box, or None if off-screen."""
        ax, ay = self.w2s(x0, y0); bx, by = self.w2s(x1, y1)
        a = max(int(np.floor(min(ax, bx))) - pad, 0); b = max(int(np.floor(min(ay, by))) - pad, 0)
        c = min(int(np.ceil(max(ax, bx))) + pad, self.W); d = min(int(np.ceil(max(ay, by))) + pad, self.H)
        return (a, b, c, d) if c > a and d > b else None


class Sprite:
    """RGBA sprite, premultiplied float32, with mip levels.
    anchor: (ax, ay) in sprite px that sits on the world position; scale: world units per sprite px."""
    def __init__(self, rgba_u8, anchor=None, scale=1.0, name=""):
        a = rgba_u8[..., 3:4].astype(np.float32) / 255.0
        pm = np.dstack([rgba_u8[..., :3].astype(np.float32) / 255.0 * a, a])
        self.mips = [pm]
        while min(self.mips[-1].shape[:2]) > 32 and len(self.mips) < 5:
            self.mips.append(cv2.resize(self.mips[-1], None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))
        h, w = pm.shape[:2]
        self.w, self.h = w, h
        self.anchor = (w / 2, h) if anchor is None else anchor
        self.scale = float(scale); self.name = name

    @classmethod
    def load(cls, path, **kw):
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if im is None: raise FileNotFoundError(path)
        if im.shape[2] == 3: im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
        return cls(im, **kw)


def draw_sprite(dst, spr, cam, x, y, alpha=1.0, scale=1.0, flip=False, tint=None, tint_amt=0.0, flash=0.0,
                glow=None, mode="over", gain=1.0):
    """Draw at world (x, y).  tint: BGR colour blended into the sprite (keeping its luma shape) by tint_amt;
    flash: 0..1 blend to white; glow: BGR added on the sprite's own alpha; mode 'over' or 'add'."""
    s = spr.scale * scale * cam.z                     # screen px per sprite px
    if s <= 0 or alpha <= 0: return dst
    lvl = 0
    while s < 0.5 and lvl < len(spr.mips) - 1: s *= 2; lvl += 1
    src = spr.mips[lvl]; f = 1.0 / (2 ** lvl)
    ax, ay = spr.anchor[0] * f, spr.anchor[1] * f
    sx, sy = cam.w2s(x, y)
    sh, sw = src.shape[:2]
    if flip:
        src = src[:, ::-1]; ax = sw - ax
    x0 = sx - ax * s
    y0 = sy - ay * s
    X0, Y0 = int(np.floor(x0)) - 1, int(np.floor(y0)) - 1
    X1, Y1 = int(np.ceil(x0 + sw * s)) + 1, int(np.ceil(y0 + sh * s)) + 1
    cx0, cy0, cx1, cy1 = max(X0, 0), max(Y0, 0), min(X1, cam.W), min(Y1, cam.H)
    if cx1 <= cx0 or cy1 <= cy0: return dst
    M = np.float32([[s, 0, x0 - cx0], [0, s, y0 - cy0]])
    lay = cv2.warpAffine(src, M, (cx1 - cx0, cy1 - cy0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                         borderValue=0)
    a = lay[..., 3]; rgb = lay[..., :3]
    if tint is not None and tint_amt > 0:
        lum = (rgb[..., 0] * 0.11 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.3)
        t = (np.asarray(tint, np.float32)[None, None, :] * (0.55 * a + 0.75 * lum)[..., None])
        rgb = rgb * (1 - tint_amt) + t * tint_amt
    if flash > 0:
        rgb = rgb * (1 - flash) + a[..., None] * flash
    if glow is not None:
        rgb = rgb + a[..., None] * np.asarray(glow, np.float32)[None, None, :]
    d = dst[cy0:cy1, cx0:cx1]
    if mode == "add":
        d += rgb * (alpha * gain)
    else:
        if alpha != 1.0: rgb = rgb * alpha; a = a * alpha
        d *= (1.0 - a)[..., None]
        d += rgb
    return dst
