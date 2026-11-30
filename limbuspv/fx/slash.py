"""Slash trails as textured 'meshes': a crescent / ring defined in world space whose inside is a scrolling
noise texture, with a hot outer rim, a wipe-in head and a dissolve that eats it from the tail.

This is the layer the official effects are built on: ONE persistent shape whose interior keeps moving for
0.3-0.4 s, instead of a few redrawn flipbook frames.

    arc = Arc(cx, cy, r=260, a0=-200, a1=70, width=150, style=HOT)
    rgb_pm, alpha, roi = arc.render(cam, head=1.0, scroll=t * 1.5, dissolve=0.3, heat=0.8)
    arc.draw(img, cam, ...)                         # composites (premultiplied over + additive rim)
"""
import numpy as np
import cv2
from .core import ramp, smoothstep
from .noise import fbm, cells, rings, sample

__all__ = ["Arc", "streak", "rays", "FIRE_RAMP", "HOT", "RING", "OUTLINE", "WHITE"]

# heat 0..1 -> colour (dark char -> deep orange -> orange -> pale gold -> white-hot)
FIRE_RAMP = ramp([(0.0, (38, 10, 4)), (0.22, (150, 44, 10)), (0.45, (238, 112, 30)), (0.66, (255, 168, 66)),
                  (0.84, (255, 222, 150)), (1.0, (255, 252, 240))])

# style presets: how the interior is built.
#   body / vfall : base heat at the rim and how much it cools toward the inner edge
#   cell, cell_lo/hi : weight and threshold of the bright cell-border lines; tile = world length of one texture tile
#   streak : weight of the along-the-arc streak noise;  rim : hot rim thickness (world units)
#   ragged : how far the inner edge is eaten by noise (0 = clean)
HOT = dict(body=0.66, vfall=0.16, cell=0.38, cell_lo=0.30, cell_hi=0.80, tile=175.0, streak=0.18, rim=6.0, rim_gain=1.0,
           alpha=0.62, ragged=0.30, pattern="rings")
RING = dict(body=0.66, vfall=0.05, cell=0.0, cell_lo=0.5, cell_hi=0.8, tile=90.0, streak=0.50, rim=3.6, rim_gain=1.0,
            alpha=0.88, ragged=0.45, inner_line=0.78)
OUTLINE = dict(body=0.50, vfall=0.0, cell=0.0, cell_lo=0.5, cell_hi=0.8, tile=80.0, streak=0.30, rim=2.5, rim_gain=0.35,
               alpha=0.95, ragged=0.12)
WHITE = dict(body=1.05, vfall=0.25, cell=0.0, cell_lo=0.5, cell_hi=0.8, tile=80.0, streak=0.3, rim=6.0, rim_gain=1.0,
             alpha=1.0, ragged=0.55)


class Arc:
    def __init__(self, cx, cy, r, a0, a1, width, squash=1.0, tilt=0.0, taper=(0.9, 0.55), style=HOT, seed=0,
                 colour=FIRE_RAMP):
        """Centre (cx, cy) and radius r in world units; the arc runs from angle a0 to a1 (degrees, screen
        convention: 0 = +x, 90 = down), the swing direction being a0 -> a1 (the head is at a1).
        width: maximum radial thickness (inwards from the outer rim).
        squash: y scale of the circle (<1 = a ring seen in perspective); tilt: rotation of that ellipse (deg).
        taper: (tail exponent, head exponent) of the width profile; smaller = blunter end."""
        self.cx, self.cy, self.r, self.width = cx, cy, r, width
        self.a0, self.a1 = np.radians(a0), np.radians(a1)
        self.squash, self.tilt, self.taper, self.style, self.colour = squash, np.radians(tilt), taper, dict(style), colour
        self.t_cell = rings(256, 9, seed, radius=0.36, thick=0.075) if self.style.get('pattern', 'rings') == 'rings' else cells(256, 26, seed, True); self.t_fbm = fbm(256, 2.2, seed + 1); self.t_dis = fbm(256, 1.6, seed + 2, lo=3)

    def bounds(self):
        m = self.r * 1.08
        return self.cx - m, self.cy - m, self.cx + m, self.cy + m

    def point(self, u, v=0.5):
        """World position of arc coordinate (u along, v across 0 = outer rim) - for spawning particles on it."""
        th = self.a0 + u * (self.a1 - self.a0)
        w = self.width * np.sin(np.pi * np.clip(u, 0, 1) ** (self.taper[0] / self.taper[1])) ** self.taper[1]
        r = self.r - v * w
        dx, dy = r * np.cos(th), r * np.sin(th) * self.squash
        if self.tilt:
            c, s_ = np.cos(self.tilt), np.sin(self.tilt); dx, dy = dx * c - dy * s_, dx * s_ + dy * c
        return self.cx + dx, self.cy + dy

    def tangent(self, u):
        """Unit direction of the swing (tail -> head) at arc coordinate u, in world space."""
        th = self.a0 + u * (self.a1 - self.a0); sg = 1.0 if self.a1 >= self.a0 else -1.0
        dx, dy = -np.sin(th) * sg, np.cos(th) * sg * self.squash
        if self.tilt:
            c, s_ = np.cos(self.tilt), np.sin(self.tilt); dx, dy = dx * c - dy * s_, dx * s_ + dy * c
        n = np.hypot(dx, dy) + 1e-9
        return dx / n, dy / n

    def uv(self, X, Y, wscale=1.0):
        """World grid -> (u along the arc 0..1 tail->head, v across 0 at the outer rim .. 1 inner edge, w, r)."""
        dx, dy = X - self.cx, Y - self.cy
        if self.tilt:
            c, s = np.cos(-self.tilt), np.sin(-self.tilt); dx, dy = dx * c - dy * s, dx * s + dy * c
        dy = dy / self.squash
        r = np.hypot(dx, dy); th = np.arctan2(dy, dx)
        span = self.a1 - self.a0; sgn = 1.0 if span >= 0 else -1.0
        d = np.mod((th - self.a0) * sgn, 2 * np.pi)
        u = d / abs(span)
        if abs(span) > 2 * np.pi:                      # more than one turn: keep the lap nearest the head
            u2 = (d + 2 * np.pi) / abs(span); u = np.where(u2 <= 1.0, u2, u)
        uu = np.clip(u, 0, 1)
        w = wscale * self.width * np.power(np.clip(np.sin(np.pi * np.power(uu, self.taper[0] / self.taper[1])), 0, 1), self.taper[1])
        v = (self.r - r) / np.maximum(w, 1e-3)
        return u, v, w, r

    def render(self, cam, head=1.0, tail=0.0, scroll=0.0, dissolve=0.0, heat=1.0, gain=1.0, wscale=1.0):
        """-> (rgb premultiplied, alpha, extra additive rgb, roi) for the visible part, or None.
        head: 0..1 wipe-in (how far the swing has got); tail: 0..1 cut from the tail end;
        scroll: texture offset along the arc (tiles); dissolve: 0..1 erosion (tail and inner edge first);
        heat: overall temperature (1 = fresh, lower = cooling to deep orange / char)."""
        roi = cam.roi_of(*self.bounds())
        if roi is None or gain <= 0 or head <= 0: return None
        X, Y = cam.world_grid(roi)
        u, v, w, r = self.uv(X, Y, wscale)
        st = self.style
        span = abs(self.a1 - self.a0)
        su = u * span * self.r / st["tile"]; sv = v * w / st["tile"]          # texture coords in world length
        aa = 1.5 / (cam.z * np.maximum(w, 1.0))                               # ~1.5 screen px in v units
        nrag = sample(self.t_fbm, su * 0.9 - scroll * 0.5, sv * 0.3 + 0.11)
        v_in = 1.0 - st["ragged"] * nrag
        inside = smoothstep(0.0, aa, v) * (1.0 - smoothstep(v_in - 0.10, v_in, v))
        inside = inside * (smoothstep(tail - 0.02, tail + 0.06, u + 0.06 * (nrag - 0.5)) if tail > 0 else 1.0) * (1.0 - smoothstep(head - 0.012, head, u)) * (u <= 1.0)
        if inside.max() <= 0: return None
        cel = sample(self.t_cell, su - scroll, sv + 0.37)
        stk = sample(self.t_fbm, su * 0.35 - scroll * 0.7, sv * 2.2)
        if dissolve > 0:
            n = sample(self.t_dis, su * 0.6 - scroll * 0.25, sv * 0.8)
            keep = n * 0.55 + np.clip(u, 0, 1) * 0.33 + (1 - np.clip(v, 0, 1)) * 0.30
            thr = dissolve * 1.24
            inside = inside * smoothstep(thr - 0.05, thr + 0.03, keep)
        rim = np.exp(-np.square(v * w / st["rim"]))
        lead = np.exp(-np.square((head - u) / 0.03)) * (head < 0.999)
        cellw = st["cell"] * float(np.clip((heat - 0.70) / 0.25, 0, 1))      # the cell pattern only shows while hot
        h = (st["body"] - st["vfall"] * np.clip(v, 0, 1) + cellw * smoothstep(st["cell_lo"], st["cell_hi"], cel)
             + st["streak"] * (stk - 0.5) * (1.0 + 1.2 * (1.0 - min(heat, 1.0))))
        if "inner_line" in st:
            h = h + 0.5 * np.exp(-np.square((v - st["inner_line"]) / 0.10))
        hot = float(np.clip((heat - 0.55) / 0.35, 0, 1))                    # rim / tip glow only while hot
        h = np.clip(h * heat + (rim * st["rim_gain"] + lead) * hot, 0, 1)
        col = self.colour(h)
        a = np.clip(inside * st["alpha"] * np.clip(0.45 + 0.8 * h, 0, 1) * gain, 0, 1)
        extra = col * (inside * (rim * 0.5 + lead * 0.6) * hot * gain)[..., None]
        return col * a[..., None], a, extra, roi

    def draw(self, dst, cam, **kw):
        out = self.render(cam, **kw)
        if out is None: return dst
        rgb, a, extra, (x0, y0, x1, y1) = out
        d = dst[y0:y1, x0:x1]
        d *= (1.0 - a)[..., None]; d += rgb; d += extra
        return dst


def streak(dst, cam, x0, y0, x1, y1, width, colour=(1.0, 1.0, 1.0), gain=1.0, power=1.6, bias=0.5, soft=0.0, mode="over"):
    """Tapered blade between two world points (white cut lines, spikes, speed lines).
    width: max thickness (world units) at fraction `bias` of its length; power: how sharply the ends taper."""
    pad = width
    roi = cam.roi_of(min(x0, x1) - pad, min(y0, y1) - pad, max(x0, x1) + pad, max(y0, y1) + pad)
    if roi is None or gain <= 0: return dst
    X, Y = cam.world_grid(roi)
    dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
    if L2 < 1e-6: return dst
    s = ((X - x0) * dx + (Y - y0) * dy) / L2
    dist = np.abs((X - x0) * dy - (Y - y0) * dx) / np.sqrt(L2)
    sc = np.clip(s, 0, 1)
    prof = np.where(sc < bias, sc / max(bias, 1e-3), (1 - sc) / max(1 - bias, 1e-3))
    w = 0.5 * width * np.power(np.clip(prof, 0, 1), 1.0 / power)
    aa = 1.0 / cam.z + soft
    a = (1.0 - smoothstep(w - aa, w + aa, dist)) * (s > 0) * (s < 1) * gain
    a = np.clip(a, 0, 1)
    X0, Y0, X1, Y1 = roi
    d = dst[Y0:Y1, X0:X1]
    c = np.asarray(colour, np.float32)
    if mode == "add":
        d += a[..., None] * c
    else:
        d *= (1.0 - a)[..., None]; d += a[..., None] * c
    return dst


def rays(dst, cam, x, y, n, r0, r1, colour, gain=1.0, seed=0, width=1.6, spread=(0, 360)):
    """Thin radial impact lines from a world point (lengths r0..r1 world units), additive."""
    rng = np.random.default_rng(seed)
    lay = np.zeros(dst.shape, np.uint8)
    sx, sy = cam.w2s(x, y)
    for _ in range(n):
        a = np.radians(rng.uniform(*spread)); l0 = rng.uniform(0.05, 0.3) * r0; l1 = rng.uniform(r0, r1)
        p0 = (int((sx + np.cos(a) * l0 * cam.z) * 16), int((sy + np.sin(a) * l0 * cam.z) * 16))
        p1 = (int((sx + np.cos(a) * l1 * cam.z) * 16), int((sy + np.sin(a) * l1 * cam.z) * 16))
        cv2.line(lay, p0, p1, (255, 255, 255), max(1, int(round(width * rng.uniform(0.6, 1.4)))), cv2.LINE_AA, 4)
    dst += lay.astype(np.float32) / 255.0 * (np.asarray(colour, np.float32) * gain)
    return dst
