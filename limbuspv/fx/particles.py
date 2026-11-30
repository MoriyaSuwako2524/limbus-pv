"""Particles: flame puffs (procedural flipbook, like a texture-sheet animation), embers, smoke, shards.

    book = FlameBook()                       # generated once: shapes x frames of toon-banded flame textures
    ps = Particles(book)
    ps.emit("flame", x, y, vx=0, vy=-40, life=0.35, size=70)
    ps.step(dt); ps.draw(img, cam)

Positions / velocities / sizes are in world units, so everything follows the camera.
"""
import numpy as np
import cv2
from .core import bgr, smoothstep
from .noise import fbm, sample
from .slash import streak

__all__ = ["FlameBook", "Particles", "splat", "TOON_FIRE", "SMOKE"]

TOON_FIRE = dict(core=bgr(255, 240, 180), mid=bgr(255, 200, 96), rim=bgr(255, 140, 44), dying=bgr(160, 50, 14))
SMOKE = dict(core=bgr(96, 96, 98), mid=bgr(74, 74, 76), rim=bgr(52, 52, 54), dying=bgr(40, 40, 42))


class FlameBook:
    """shapes x frames RGBA (premultiplied float32) textures of a flame puff eroding over its life."""
    def __init__(self, size=128, shapes=6, frames=14, seed=0, colours=TOON_FIRE, rough=1.1, soft=False):
        """soft=False: flat toon bands with an outline; soft=True: continuous gradient core->rim with a soft,
        translucent edge (what the game's flame sprites look like under bloom)."""
        self.size, self.shapes, self.frames = size, shapes, frames
        n1 = fbm(256, 3.0, seed + 11, lo=1, hi=7); n2 = fbm(256, 3.0, seed + 12, lo=2, hi=9)   # band-limited: smooth tongues
        rng = np.random.default_rng(seed)
        y, x = np.mgrid[-1:1:size * 1j, -1:1:size * 1j].astype(np.float32)
        self.tex = []
        for s in range(shapes):
            ox, oy = rng.uniform(0, 1, 2); sx = rng.uniform(0.5, 0.7); lean = rng.uniform(-0.3, 0.3)
            row = []
            for f in range(frames):
                age = f / (frames - 1)
                yc = -0.20 * age                                      # the puff rises as it burns out
                # domain warp: sideways wobble that grows toward the top gives licking tongues
                wob = (sample(n2, x * 0.35 + ox, y * 0.35 + oy + age * 0.6) - 0.5) * (0.55 - 0.35 * y)
                xx = (x - lean * (y - yc) + wob) / sx; yy = (y - yc) / (0.80 + 0.2 * age)
                r = np.sqrt(xx * xx + yy * yy)
                a = sample(n1, x * 0.40 + ox, y * 0.40 + oy + age * 0.45)
                field = 1.0 - r + rough * (a - 0.5)
                heat = field - (0.10 + 0.92 * age ** 1.2)
                if soft:
                    alpha = smoothstep(0.0, 0.26, heat) * 0.92
                    mid = smoothstep(0.04, 0.34, heat); core = smoothstep(0.26, 0.62, heat)
                else:
                    alpha = smoothstep(0.0, 0.07, heat)
                    mid = smoothstep(0.10, 0.19, heat); core = smoothstep(0.30, 0.42, heat)
                rimc = colours["rim"] * (1 - age ** 2) + colours["dying"] * age ** 2
                col = rimc[None, None, :] * (1 - mid)[..., None] + colours["mid"][None, None, :] * (mid - core)[..., None] \
                    + colours["core"][None, None, :] * core[..., None]
                edge = np.minimum(np.minimum(x + 1, 1 - x), np.minimum(y + 1, 1 - y))
                alpha = alpha * smoothstep(0.0, 0.08, edge)            # never touch the texture border
                row.append(np.dstack([col * alpha[..., None], alpha]).astype(np.float32))
            self.tex.append(row)

    @classmethod
    def from_sheets(cls, paths, cols, rows, size=128, gain=1.15, floor=0.04, margin=0.03, fit=True):
        """Flipbook from DRAWN sprite sheets instead of the procedural shapes: one sheet per shape, each a
        cols x rows grid of frames (row-major, birth -> burn-out) on pure black, or RGBA with transparency.
        On black the picture already is premultiplied colour; alpha = brightest channel * gain.
        floor: alpha below this is cut (compression noise); margin: fraction trimmed off every cell edge
        (stray grid lines, neighbours bleeding in); fit: crop all cells of a sheet to the one square box that holds
        the flame in every frame, so the drawing fills the texture but keeps its motion inside the cell."""
        self = cls.__new__(cls)
        self.size, self.shapes, self.frames, self.tex = size, len(paths), cols * rows, []
        for path in paths:
            im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
            if im is None: raise FileNotFoundError(path)
            h, w = im.shape[:2]; ch, cw = h / rows, w / cols
            cells = []
            for k in range(cols * rows):
                r, c = divmod(k, cols)
                y0, y1 = int((r + margin) * ch), int((r + 1 - margin) * ch)
                x0, x1 = int((c + margin) * cw), int((c + 1 - margin) * cw)
                cell = im[y0:y1, x0:x1].astype(np.float32) / 255.0
                if cell.shape[2] == 4:
                    a = cell[..., 3]; rgb = cell[..., :3] * a[..., None]
                else:
                    rgb = cell[..., :3]; a = np.clip(rgb.max(2) * gain, 0, 1)
                a = np.where(a < floor, 0.0, a); rgb = rgb * (a > 0)[..., None]
                cells.append(np.dstack([rgb, a]))
            hh, ww = cells[0].shape[:2]
            if fit:
                cover = np.max([cl[..., 3] for cl in cells], 0) > 0.12
                ys, xs = np.nonzero(cover)
                if len(xs):
                    cx_, cy_ = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
                    side = min(max(xs.max() - xs.min(), ys.max() - ys.min()) * 1.12 + 8, min(hh, ww))
                    bx = int(np.clip(cx_ - side / 2, 0, ww - side)); by = int(np.clip(cy_ - side / 2, 0, hh - side)); side = int(side)
                    cells = [cl[by:by + side, bx:bx + side] for cl in cells]
            yy, xx = np.mgrid[-1:1:size * 1j, -1:1:size * 1j].astype(np.float32)
            edge = smoothstep(0.0, 0.10, np.minimum(np.minimum(xx + 1, 1 - xx), np.minimum(yy + 1, 1 - yy)))
            row = [(cv2.resize(cl, (size, size), interpolation=cv2.INTER_AREA) * edge[..., None]).astype(np.float32) for cl in cells]
            self.tex.append(row)
        return self

    def recolour(self, gain=(1.0, 1.0, 1.0), whiten=0.0):
        """Copy with every texture recoloured: BGR gain, then blended toward white-hot by `whiten` (0..1).
        Lets one drawn flipbook serve as ordinary fire, pale lance fire and deep-red burn fire."""
        out = FlameBook.__new__(FlameBook)
        out.size, out.shapes, out.frames = self.size, self.shapes, self.frames
        g = np.asarray(gain, np.float32)[None, None, :]
        out.tex = []
        for row in self.tex:
            new = []
            for t in row:
                rgb = t[..., :3] * g; a = t[..., 3:4]
                rgb = rgb + (a - rgb) * whiten
                new.append(np.dstack([np.minimum(rgb, a), a]).astype(np.float32))
            out.tex.append(new)
        return out

    def get(self, shape, u):
        return self.tex[shape % self.shapes][min(int(u * self.frames), self.frames - 1)]


def splat(dst, tex_pm, cam, x, y, size, rot=0.0, alpha=1.0, mode="over", gain=1.0, aspect=1.0):
    """Draw a square premultiplied texture centred at world (x, y); size = world width; rot in radians;
    aspect stretches it along its own vertical axis (the direction a flame licks)."""
    s = size * cam.z / tex_pm.shape[1]
    if s <= 0 or alpha <= 0: return dst
    sx, sy = cam.w2s(x, y)
    half = 0.75 * size * cam.z * max(aspect, 1.0)
    X0, Y0, X1, Y1 = int(sx - half) - 1, int(sy - half) - 1, int(sx + half) + 2, int(sy + half) + 2
    cx0, cy0, cx1, cy1 = max(X0, 0), max(Y0, 0), min(X1, cam.W), min(Y1, cam.H)
    if cx1 <= cx0 or cy1 <= cy0: return dst
    c, sn = np.cos(rot) * s, np.sin(rot) * s
    h = tex_pm.shape[0] / 2.0
    M = np.float32([[c, -sn * aspect, sx - cx0 - (c * h - sn * aspect * h)], [sn, c * aspect, sy - cy0 - (sn * h + c * aspect * h)]])
    lay = cv2.warpAffine(tex_pm, M, (cx1 - cx0, cy1 - cy0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    d = dst[cy0:cy1, cx0:cx1]
    if mode == "add":
        d += lay[..., :3] * (alpha * gain)
    else:
        a = lay[..., 3] * alpha
        d *= (1.0 - a)[..., None]; d += lay[..., :3] * (alpha * gain)
    return dst


_EMBER = np.array([bgr(255, 250, 215), bgr(255, 214, 110), bgr(255, 150, 44), bgr(214, 70, 16), bgr(110, 26, 8)], np.float32)


class Particles:
    """kinds: 'flame' / 'smoke' (flipbook puffs), 'ember' (glowing motion-stretched dots), 'shard' (tapered
    white-hot blades).  All state is per particle; call step(dt) once per frame, then draw()."""
    def __init__(self, book=None, smoke_book=None, seed=0):
        self.book = book; self.smoke = smoke_book; self.rng = np.random.default_rng(seed); self.p = []

    def emit(self, kind, x, y, vx=0.0, vy=0.0, life=0.4, size=40.0, rot=0.0, spin=0.0, grav=0.0, drag=0.0,
             delay=0.0, grow=0.0, shape=None, alpha=1.0, colour=None, length=None, stretch=0.0):
        self.p.append(dict(kind=kind, x=float(x), y=float(y), vx=float(vx), vy=float(vy), life=float(life), size=float(size),
                           rot=float(rot), spin=float(spin), grav=float(grav), drag=float(drag), age=-float(delay),
                           grow=float(grow), shape=int(self.rng.integers(0, 64)) if shape is None else shape,
                           alpha=float(alpha), colour=colour, length=length, stretch=float(stretch)))

    def burst(self, kind, x, y, n, speed=(40, 160), angle=(0, 360), life=(0.2, 0.5), size=(3, 6), spread=6.0, **kw):
        """n particles from around a point with random direction/speed/life/size ranges."""
        r = self.rng
        for _ in range(n):
            a = np.radians(r.uniform(*angle)); sp = r.uniform(*speed)
            self.emit(kind, x + r.normal(0, spread), y + r.normal(0, spread), np.cos(a) * sp, np.sin(a) * sp,
                      life=r.uniform(*life), size=r.uniform(*size), rot=r.uniform(0, 6.28), **kw)

    def step(self, dt):
        keep = []
        for q in self.p:
            q["age"] += dt
            if q["age"] >= q["life"]: continue
            if q["age"] > 0:
                if q["drag"]:
                    k = np.exp(-q["drag"] * dt); q["vx"] *= k; q["vy"] *= k
                q["vy"] += q["grav"] * dt
                q["x"] += q["vx"] * dt; q["y"] += q["vy"] * dt; q["rot"] += q["spin"] * dt
            keep.append(q)
        self.p = keep

    def draw(self, dst, cam, kinds=None):
        lay = None
        for q in self.p:
            if q["age"] < 0 or (kinds and q["kind"] not in kinds): continue
            u = q["age"] / q["life"]; k = q["kind"]
            if k in ("flame", "smoke"):
                book = self.book if k == "flame" else self.smoke
                splat(dst, book.get(q["shape"], u), cam, q["x"], q["y"], q["size"] * (1 + q["grow"] * u), q["rot"],
                      alpha=q["alpha"] * (1.0 if k == "flame" else (1 - u) ** 0.7), aspect=1.0 + q["stretch"])
            elif k == "ember":
                if lay is None: lay = np.zeros(dst.shape, np.uint8)
                sx, sy = cam.w2s(q["x"], q["y"])
                ln = q["length"] if q["length"] is not None else 0.035
                tx, ty = sx - q["vx"] * ln * cam.z, sy - q["vy"] * ln * cam.z
                ci = min(u * (len(_EMBER) - 1), len(_EMBER) - 1.001); i = int(ci); c = _EMBER[i] * (1 - (ci - i)) + _EMBER[i + 1] * (ci - i)
                c = c * (q["alpha"] * (1.0 if u < 0.7 else (1 - u) / 0.3))
                th = max(1, int(round(q["size"] * cam.z * (1 - 0.5 * u))))
                cv2.line(lay, (int(sx * 16), int(sy * 16)), (int(tx * 16), int(ty * 16)),
                         tuple(int(v * 255) for v in np.clip(c, 0, 1)), th, cv2.LINE_AA, 4)
            elif k == "shard":
                L = q["length"] if q["length"] is not None else q["size"] * 8
                c, s_ = np.cos(q["rot"]), np.sin(q["rot"])
                col = q["colour"] if q["colour"] is not None else (1.0, 1.0, 1.0)
                streak(dst, cam, q["x"] - c * L * 0.5, q["y"] - s_ * L * 0.5, q["x"] + c * L * 0.5, q["y"] + s_ * L * 0.5,
                       q["size"], col, gain=q["alpha"] * (1 - u ** 2), bias=0.7)
        if lay is not None:
            dst += lay.astype(np.float32) / 255.0
        return dst
