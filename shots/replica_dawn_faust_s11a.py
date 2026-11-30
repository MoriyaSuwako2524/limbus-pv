"""Replica of an official skill animation: Dawn Office Fixer Faust, Skill 1-1a (318 frames @ 59.94 fps).

Purpose: calibrate the toolkit against ground truth.  Camera, stage level and character poses/positions come
from tracks measured on the official clip (configs/replica/dawn_faust_s11a/tracks.json); every effect layer
is generated here with limbuspv.fx.  Character sprites are keyed from the official footage / wiki and live
under the asset root (replica/dawn_faust_s11a), never in git.

  python -m limbuspv.render.replica shots/replica_dawn_faust_s11a.py out.mp4 [--compare official.mp4]

Frame numbers below are frames of the official clip.  Layer order per frame:
  stage colour -> ground light -> shadows -> ghosts -> enemy -> back VFX -> Faust -> front VFX -> bloom
"""
import json, os
import numpy as np
from limbuspv import fx
from limbuspv.fx.timeline import Track, env
from limbuspv.paths import asset, config

ASSETS = os.environ.get("REPLICA_ASSETS") or asset("replica", "dawn_faust_s11a")
TR = json.load(open(config("replica", "dawn_faust_s11a", "tracks.json")))
FPS, N = TR["fps"], TR["n"]; W, H = TR["size"]; DT = 1.0 / FPS
LAYERS = set(os.environ.get("LAYERS", "chars,ghosts,fx,post").split(","))
F, E = TR["faust"], TR["enemy"]
GROUND = 566.0                                   # world y of the floor line under the characters

SPR = {}
for name, k in TR["sprite_world_scale"].items():
    fn = "f_slash" if name == "f_thrust" else name          # thrust pose is hidden by VFX in the source: stand-in
    SPR[name] = fx.Sprite.load(os.path.join(ASSETS, fn + ".png"), scale=k, name=name)

ORANGE = fx.bgr(255, 120, 34); GOLD = fx.bgr(255, 196, 96); WHITE = np.ones(3, np.float32)
PALE = dict(core=fx.bgr(255, 252, 236), mid=fx.bgr(255, 236, 180), rim=fx.bgr(255, 190, 96), dying=fx.bgr(220, 96, 30))
BURN = dict(core=fx.bgr(255, 196, 70), mid=fx.bgr(255, 122, 30), rim=fx.bgr(226, 54, 16), dying=fx.bgr(120, 24, 10))

# Flame textures: drawn flipbook sheets (4x4 frames on black: puff, tongue, mass) under the asset root replace
# the procedural FlameBook when all three exist.  FLAMES=procedural forces the procedural ones.
FLAME_DIR = os.environ.get("FLAME_SHEETS") or asset("vfx", "flames")
PUFF, TONGUE, MASS = 0, 1, 2                      # shape index = sheet


def drawn_flames():
    paths = [os.path.join(FLAME_DIR, n + ".png") for n in ("puff", "tongue", "mass")]
    if os.environ.get("FLAMES") == "procedural" or not all(os.path.exists(p) for p in paths):
        return None
    return fx.FlameBook.from_sheets(paths, 4, 4)


# pose changes that are cross-fades in the source (frame ranges); everything else is a hard cut
XFADE_F = [(8, 16, "f_idle", "f_move"), (244, 262, "f_thrust", "f_idle")]
XFADE_E = [(8, 16, "e_idle0", "e_run"), (48, 55, "e_run", "e_ready"), (247, 266, "e_hurt", "e_idle")]

# ---- effect objects (world space) -------------------------------------------------------------------------
# burst 1 (f89-128): spinning swing drawn as a ring seen in perspective + impact on the enemy
RING1 = fx.Arc(830, 432, r=190, a0=200, a1=200 + 400, width=36, squash=0.185, tilt=8, taper=(0.45, 0.35), style=fx.RING, seed=5)
RING1B = fx.Arc(830, 434, r=143, a0=120, a1=120 + 380, width=17, squash=0.185, tilt=8, taper=(0.45, 0.35), style=fx.RING, seed=6)
IMPACT1 = (1028.0, 512.0)
HOOP1 = fx.Arc(IMPACT1[0] + 4, IMPACT1[1] + 10, r=58, a0=-60, a1=300, width=9, squash=1.0, tilt=0, taper=(0.2, 0.2), style=fx.OUTLINE, seed=7)
# burst 2 (f191-219): the big crescent
ARC2 = fx.Arc(962, 485, r=155, a0=160, a1=430, width=98, taper=(1.93, 0.8), style=fx.HOT, seed=3)
CUT2 = ((1082.0, 250.0), (1131.0, 700.0))        # white cut blade in front of the enemy
# burst 3 (f220-246): white fan, then a horizontal lance through the enemy
LANCE_Y = 484.0

K = lambda f: f / FPS                             # frame -> seconds
T_RING_HEAD = Track([(K(88), 0.0), (K(89), 0.55), (K(90), 1.0)])
T_RING_HEAT = Track([(K(89), 1.0), (K(97), 1.0), (K(106), 0.45)])
T_RING_DIS = Track([(K(97), 0.0), (K(108), 1.0)])
T_HOOP = Track([(K(90), 0.0), (K(91), 1.0), (K(98), 0.8), (K(105), 0.0)])
T_ARC_HEAD = Track([(K(190), 0.0), (K(191), 0.8), (K(192), 1.0)])
T_ARC_HEAT = Track([(K(191), 1.05), (K(200), 1.0), (K(203), 0.82), (K(205), 0.70), (K(210), 0.64), (K(217), 0.5)])
T_ARC_W = Track([(K(191), 1.0), (K(201), 1.0), (K(206), 0.62), (K(212), 0.45), (K(218), 0.34)])
T_ARC_DIS = Track([(K(201), 0.0), (K(206), 0.14), (K(212), 0.28), (K(216), 0.55), (K(220), 1.0)])
T_ARC_TAIL = Track([(K(200), 0.0), (K(206), 0.22), (K(212), 0.42), (K(218), 0.60)])
T_CUT = Track([(K(193), 0.0), (K(194), 1.0), (K(205), 1.0), (K(208), 0.45), (K(215), 0.0)])
T_CUT_W = Track([(K(194), 20.0), (K(204), 17.0), (K(208), 6.0), (K(215), 2.0)])
T_GLARE = Track([(K(190), 0.0), (K(191), 1.0), (K(196), 1.0), (K(199), 0.0)])
T_THREAD = Track([(K(197), 0.0), (K(199), 0.8), (K(210), 0.7), (K(214), 0.0)])
T_ERED = Track([(K(196), 0.0), (K(198), 1.0), (K(205), 1.0), (K(209), 0.0)])
T_FAN = Track([(K(219), 0.0), (K(220), 1.0), (K(222), 1.0), (K(225), 0.0)])
T_LANCE_TIP = Track([(K(221), 60.0), (K(224), 170.0, "out"), (K(228), 280.0, "out"), (K(240), 292.0)])
T_LANCE_W = Track([(K(221), 0.0), (K(223), 17.0), (K(233), 15.0), (K(238), 8.0), (K(246), 0.0)])
T_FVIOLET = Track([(K(128), 0.0), (K(131), 0.75), (K(135), 0.35), (K(139), 0.0)])
T_EWHITE = Track([(K(130), 0.0), (K(133), 0.5), (K(137), 0.3), (K(140), 0.0)])
T_EBURN = Track([(K(246), 0.0), (K(248), 1.0), (K(258), 1.0), (K(268), 0.0)])


def glow_env(t, f0, attack, hold, release):
    return env(t, K(f0), attack * DT, hold * DT, release * DT)


class State:
    """Everything that carries over between frames (particles, ghosts)."""
    def __init__(self):
        self.k = -1
        self.rng = np.random.default_rng(20261129)
        drawn = drawn_flames()                                        # GPT-drawn flipbook sheets, if present
        self.drawn = drawn is not None
        self.book = drawn.recolour(whiten=0.28) if drawn else fx.FlameBook(seed=1, soft=True)   # official fire is paler than the sheets
        self.smoke = fx.FlameBook(seed=5, colours=fx.SMOKE, rough=1.0)
        self.back = fx.Particles(self.book, self.smoke, seed=3)       # drawn behind Faust
        self.front = fx.Particles(self.book, self.smoke, seed=4)      # drawn in front of everything
        burn = drawn.recolour(gain=(0.35, 0.62, 1.0)) if drawn else fx.FlameBook(seed=9, colours=BURN, soft=True)
        pale = drawn.recolour(whiten=0.62) if drawn else fx.FlameBook(seed=13, colours=PALE, soft=True)
        self.burn = fx.Particles(burn, None, seed=8)
        self.pale = fx.Particles(pale, None, seed=12)                 # white-hot fire of the lance
        self.ghost_f = fx.Ghosts(fx.bgr(118, 104, 236), life=0.70, alpha=0.16, min_dist=18, every=0.12, cut_life=0.8)
        self.ghost_e = fx.Ghosts(fx.bgr(150, 150, 150), life=0.45, alpha=0.16, min_dist=18, every=0.10, cut_life=0.9)

    # ---- per-frame emission ---------------------------------------------------------------------------
    def flame_on(self, ps, arc, u, v, size, life, speed=60.0, stretch=0.5, **kw):
        """A flame puff riding an arc: it follows the swing and its tongue trails behind it."""
        x, y = arc.point(u, v); tx, ty = arc.tangent(u)
        ps.emit("flame", x, y, tx * speed, ty * speed - 12.0, life=life, size=size, rot=np.arctan2(-tx, ty), stretch=stretch, **kw)

    def emit(self, k):
        r = self.rng; fxw, fyw, exw, eyw = F["x"][k], F["y"][k], E["x"][k], E["y"][k]
        U = r.uniform
        # ---- burst 1: fire riding the ring, impact fire, embers, lingering smoke ----
        if 89 <= k <= 96:
            if k % 2 == 1:
                self.flame_on(self.front, RING1, U(0.15, 0.9), 0.5, U(110, 150), U(0.22, 0.32), speed=90, stretch=0.35, grow=0.2, shape=MASS)
            for _ in range(2):
                self.flame_on(self.front, RING1, U(0.1, 0.95), 0.5, U(40, 75), U(0.14, 0.24), speed=120, stretch=0.6, shape=TONGUE)
        if k == 90:
            for _ in range(3):
                self.front.emit("flame", IMPACT1[0] + U(-14, 18), IMPACT1[1] + U(-28, 18), U(-20, 60), U(-70, 10),
                                life=U(0.16, 0.24), size=U(45, 70), rot=U(-0.8, 0.8), grow=0.8)
            self.front.burst("ember", IMPACT1[0], IMPACT1[1], 46, speed=(90, 460), life=(0.3, 0.8), size=(1.4, 2.8), grav=260, drag=2.2)
        if 92 <= k <= 96:
            self.front.emit("flame", IMPACT1[0] + U(20, 55), IMPACT1[1] + U(-30, 12), U(160, 260), U(-30, 10),
                            life=U(0.18, 0.26), size=U(70, 100), rot=-np.pi / 2 + U(-0.3, 0.3), stretch=0.4, grow=0.15)
        if 96 <= k <= 106:
            for _ in range(4):
                x, y = RING1.point(U(0.05, 0.95), 0.5)
                self.front.emit("ember", x, y, U(-120, 120), U(-150, 40), life=U(0.3, 0.7), size=U(1.2, 2.4), grav=180, drag=1.5)
        if 100 <= k <= 108 and k % 2 == 0:
            for _ in range(2):
                self.back.emit("smoke", U(930, 1050), U(470, 545), U(-12, 12), U(-28, -8), life=U(0.7, 1.0), size=U(70, 105),
                               rot=U(-0.5, 0.5), grow=0.3, alpha=0.5)
        # ---- burst 2: fire shed by the crescent and by the claws, embers as it burns out ----
        if 191 <= k <= 199:
            if k % 2 == 1:                       # a few big masses on the tail / top of the swing
                self.flame_on(self.back, ARC2, U(0.12, 0.62), U(-0.15, 0.35), U(105, 155), U(0.24, 0.34), speed=70, stretch=0.45, grow=0.15, shape=MASS)
            for _ in range(2):                   # small wisps
                self.flame_on(self.back, ARC2, U(0.08, 0.70), U(-0.2, 0.6), U(45, 85), U(0.16, 0.26), speed=110, stretch=0.7, shape=TONGUE)
            self.front.emit("flame", fxw + U(50, 110), fyw - U(0, 55), U(-30, 60), U(-60, -10), life=U(0.18, 0.28), size=U(55, 95),
                            rot=U(-0.5, 0.5), grow=0.2, stretch=0.3)
        if 197 <= k <= 216:
            for _ in range(4):
                x, y = ARC2.point(U(0.15, 0.98), U(0.0, 0.6))
                a = np.arctan2(y - ARC2.cy, x - ARC2.cx) + U(-0.6, 0.6); sp = U(20, 190)
                self.front.emit("ember", x, y, np.cos(a) * sp, np.sin(a) * sp - 30, life=U(0.3, 0.75), size=U(1.2, 2.6), grav=150, drag=1.6)
        if 201 <= k <= 206:
            for _ in range(5):
                self.front.emit("ember", fxw + U(50, 120), fyw - U(0, 55), U(-40, 160), U(-140, 20), life=U(0.25, 0.6), size=U(1.3, 2.6),
                                grav=160, drag=1.4)
        # ---- burst 3: lance fire, shards, debris, embers ----
        if 224 <= k <= 238:
            tip = fxw + T_LANCE_TIP(K(k))
            if k % 3 == 0:
                self.pale.emit("flame", U(fxw - 120, tip - 40), LANCE_Y + U(-10, 8), U(120, 260), U(-20, 10), life=U(0.16, 0.24),
                               size=U(70, 105), rot=-np.pi / 2 + U(-0.15, 0.15), stretch=0.8, grow=0.1)
            self.front.emit("flame", U(fxw - 170, tip - 20), LANCE_Y + U(-26, 22), U(60, 200), U(-50, 10), life=U(0.14, 0.24),
                            size=U(40, 75), rot=-np.pi / 2 + U(-0.4, 0.4), stretch=0.8)
            for _ in range(2):
                self.front.emit("flame", U(fxw - 170, tip - 10), LANCE_Y + U(-30, 26), U(40, 180), U(-60, 10), life=U(0.16, 0.26),
                                size=U(50, 90), rot=-np.pi / 2 + U(-0.5, 0.5), stretch=0.6)
            for _ in range(5):
                ang = np.radians(U(-16, 16)) + (np.pi if U(0, 1) < 0.25 else 0.0)
                self.front.emit("shard", U(fxw - 150, tip), LANCE_Y + U(-32, 28), U(150, 500) * np.cos(ang), U(-40, 40), life=U(0.10, 0.22),
                                size=U(3, 9), rot=ang, length=U(140, 360), colour=tuple(WHITE * 0.98 if U(0, 1) < 0.5 else fx.bgr(255, 222, 180)))
            for _ in range(4):
                self.front.emit("ember", U(fxw - 220, tip), LANCE_Y + U(-40, 40), U(-260, 320), U(-220, 120), life=U(0.3, 0.8),
                                size=U(1.4, 3.0), grav=220, drag=1.8)
        if 226 <= k <= 231 and k % 2 == 0:
            self.front.emit("shard", fxw + U(-50, 30), LANCE_Y - U(40, 100), U(-240, -90), U(-280, -130), life=U(0.22, 0.32), size=U(7, 11),
                            rot=U(0, 3.14), spin=U(-9, 9), length=U(35, 65), colour=tuple(fx.bgr(244, 214, 208)), alpha=0.75)
        if k == 220:
            for i in range(16):
                a = np.radians(-74 + 148 * (i + U(0, 1)) / 16.0)
                cx_, cy_ = fxw + 30, LANCE_Y - 4
                self.front.emit("shard", cx_ + np.cos(a) * 38, cy_ + np.sin(a) * 52, np.cos(a) * 100 + 240, np.sin(a) * 100, life=U(0.07, 0.11),
                                size=U(7, 13), rot=a, length=U(38, 72), colour=tuple(WHITE))
        # ---- burn status on the enemy ----
        if 247 <= k <= 257:
            for _ in range(2):
                self.burn.emit("flame", exw + U(-24, 24), eyw - U(10, 90), U(-10, 10), U(-70, -30), life=U(0.26, 0.4), size=U(85, 125),
                               rot=U(-0.3, 0.3), grow=0.25, stretch=0.25)
            if k % 2 == 0:
                self.front.emit("ember", exw + U(-25, 25), eyw - U(20, 90), U(-40, 40), U(-160, -40), life=U(0.3, 0.6), size=U(1.2, 2.2), grav=60)

    def advance(self, k):
        """Bring the simulation to frame k (emit + step for every frame up to k).  Rendering stills out of
        order therefore still shows the right particles and ghosts."""
        if k <= self.k: self.__init__()
        while self.k < k:
            self.k += 1; j = self.k
            self.ghost_e.feed(K(j), SPR[E["pose"][j]], E["x"][j], E["y"][j])
            self.ghost_f.feed(K(j), SPR[F["pose"][j]], F["x"][j], F["y"][j])
            for ps in (self.back, self.front, self.burn, self.pale): ps.step(DT)
            self.emit(j)


ST = State()
cam = fx.Camera(W, H)
BX = 800.0
BLOOD = [(-108, 6, 9, 3), (-88, 10, 6, 2), (-64, 5, 11, 3), (-30, 9, 8, 2.5)]


def _xfade(k, table, pose):
    for a, b, p0, p1 in table:
        if a <= k <= b:
            u = (k - a) / (b - a)
            return [(p0, 1 - u), (p1, u)]
    return [(pose, 1.0)]


def frame(k):
    """Render frame k (0-based) -> float32 BGR image."""
    t = k / FPS
    ST.advance(k)
    cam.set(TR["z"][k], TR["cx"][k], TR["cy"][k])
    img = fx.new_frame(W, H, np.array(TR["bg"][k], np.float32) / 255.0)
    fxw, fyw, exw, eyw = F["x"][k], F["y"][k], E["x"][k], E["y"][k]
    fpose, epose = F["pose"][k], E["pose"][k]
    do_fx = "fx" in LAYERS

    # ---- floor: light pools, blood, shadows -----------------------------------------------------------
    if do_fx:
        g1 = glow_env(t, 89, 2, 10, 26)
        fx.ground_glow(img, cam, (fxw + exw) / 2, GROUND + 4, 420, 32, ORANGE, 0.60 * g1)
        g2 = glow_env(t, 191, 1, 14, 22)
        fx.ground_glow(img, cam, fxw + 60, GROUND + 6, 520, 36, fx.bgr(255, 160, 40), 0.62 * g2)
        g3 = glow_env(t, 224, 2, 14, 14)
        fx.ground_glow(img, cam, 1010, GROUND + 4, 420, 30, ORANGE, 0.58 * g3)
        if k >= 203:
            a = min(1.0, (k - 203) / 4.0)
            for dx, dy, rx, ry in BLOOD:
                roi = cam.roi_of(BX + dx - rx, GROUND + dy - ry, BX + dx + rx, GROUND + dy + ry)
                if roi is None: continue
                X, Y = cam.world_grid(roi)
                m = fx.smoothstep(1.0, 0.75, ((X - BX - dx) / rx) ** 2 + ((Y - GROUND - dy) / ry) ** 2) * 0.8 * a
                x0, y0, x1, y1 = roi
                img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m[..., None]) + fx.bgr(150, 26, 20) * m[..., None]
    fx.shadow(img, cam, exw, eyw + 2, 46, 12)
    fx.shadow(img, cam, fxw, GROUND, 52, 13)
    if "ghosts" in LAYERS:
        ST.ghost_e.draw(img, cam, t); ST.ghost_f.draw(img, cam, t)

    # ---- enemy ------------------------------------------------------------------------------------------
    if "chars" in LAYERS:
        ered = T_ERED(t) if do_fx else 0.0; eburn = T_EBURN(t) if do_fx else 0.0
        glow = None
        if ered > 0 or eburn > 0:
            glow = fx.bgr(255, 40, 10) * (0.04 * ered) + fx.bgr(255, 90, 20) * (0.22 * eburn)
        hit1 = env(t, K(90), 0, DT, 3 * DT) * 0.55 if do_fx else 0.0
        for p, a in _xfade(k, XFADE_E, epose):
            fx.draw_sprite(img, SPR[p], cam, exw, eyw, alpha=a, flash=max(T_EWHITE(t), hit1), glow=glow)
    if do_fx:
        ST.burn.draw(img, cam)

    # ---- VFX behind Faust -------------------------------------------------------------------------------
    if do_fx:
        ST.back.draw(img, cam)
        if 89 <= k <= 108:
            kw = dict(head=T_RING_HEAD(t), scroll=t * 2.2, dissolve=T_RING_DIS(t), heat=T_RING_HEAT(t))
            RING1B.draw(img, cam, gain=0.7, **kw); RING1.draw(img, cam, **kw)
            fx.ground_glow(img, cam, RING1.cx, RING1.cy, 210, 60, fx.bgr(255, 170, 80), 0.22 * glow_env(t, 89, 1, 8, 8))
        if 190 <= k <= 219:
            fx.ground_glow(img, cam, ARC2.cx + 40, ARC2.cy, 200, 185, fx.bgr(255, 150, 60), 0.20 * glow_env(t, 191, 1, 9, 8))
            ARC2.draw(img, cam, head=T_ARC_HEAD(t), tail=T_ARC_TAIL(t), scroll=t * 0.9, dissolve=T_ARC_DIS(t), heat=T_ARC_HEAT(t), wscale=T_ARC_W(t))

    # ---- Faust ------------------------------------------------------------------------------------------
    if "chars" in LAYERS:
        fv = T_FVIOLET(t)
        for p, a in _xfade(k, XFADE_F, fpose):
            fx.draw_sprite(img, SPR[p], cam, fxw, fyw, alpha=a, tint=fx.bgr(150, 120, 255), tint_amt=fv)

    # ---- VFX in front -----------------------------------------------------------------------------------
    if do_fx:
        # burst 1 impact
        if k in (90, 91):
            fx.rays(img, cam, IMPACT1[0], IMPACT1[1], 16, 110, 340, fx.bgr(255, 170, 90), gain=0.9 if k == 90 else 0.55, seed=4, width=2.0)
        imp = env(t, K(90), 0, 2 * DT, 8 * DT)
        fx.ground_glow(img, cam, IMPACT1[0], IMPACT1[1], 80, 80, fx.bgr(255, 190, 110), 0.45 * imp)
        hp = T_HOOP(t)
        if hp > 0:
            HOOP1.r = 46 + 18 * min(1.0, (k - 90) / 10.0)
            HOOP1.draw(img, cam, scroll=t * 3.0, heat=0.9, gain=hp, dissolve=max(0.0, (k - 99) / 8.0))
        # burst 2: eye glare, cut blade
        gl = T_GLARE(t)
        if gl > 0:
            fx.streak(img, cam, fxw + 18, fyw - 85, fxw + 132, fyw - 75, 5.0, fx.bgr(255, 96, 28), gain=gl, mode="add", bias=0.25)
        th = T_THREAD(t)
        if th > 0:
            fx.streak(img, cam, fxw + 24, fyw - 84, exw - 40, fyw - 78, 1.1, (0.02, 0.02, 0.02), gain=th, bias=0.3)
        c = T_CUT(t)
        if c > 0:
            (x0, y0), (x1, y1) = CUT2; w = T_CUT_W(t)
            fx.streak(img, cam, x0 - 3, y0, x1 - 3, y1, w * 2.2, fx.bgr(255, 200, 150), gain=0.35 * c, mode="add", soft=1.5)
            fx.streak(img, cam, x0, y0, x1, y1, w, WHITE, gain=c, bias=0.55, power=1.3)
        # burst 3: fan, lance
        fn = T_FAN(t)
        if fn > 0:
            fan = fx.Arc(fxw + 4 + 24 * (k - 220), LANCE_Y - 6, r=62, a0=-78, a1=78, width=40, taper=(0.55, 0.55), style=fx.WHITE, seed=11)
            fan.draw(img, cam, scroll=t * 4, heat=1.2, gain=0.35 * fn, dissolve=0.3 + max(0.0, (k - 221) / 4.0))
        lw = T_LANCE_W(t)
        if lw > 0:
            x0 = fxw - 30; x1 = fxw + T_LANCE_TIP(t)
            fx.streak(img, cam, x0 - 170, LANCE_Y + 2, x0 + 60, LANCE_Y + 2, lw * 0.6, fx.bgr(255, 214, 170), gain=0.7, bias=0.85, mode="add")
            fx.streak(img, cam, x0, LANCE_Y, x1 + 20, LANCE_Y, lw * 2.1, fx.bgr(255, 150, 60), gain=0.55, bias=0.3, mode="add", soft=2.0)
            fx.streak(img, cam, x0, LANCE_Y, x1, LANCE_Y, lw, WHITE, gain=1.0, bias=0.3, power=1.4)
        if 240 <= k <= 264:
            a = 1.0 - (k - 240) / 24.0
            for i, (dy, xa, xb, ww) in enumerate([(-8, 700, 1160, 3.2), (2, 680, 1100, 4.0), (8, 740, 1190, 2.4), (-3, 660, 1000, 2.0)]):
                fx.streak(img, cam, xa, LANCE_Y + dy, xb, LANCE_Y + dy, ww, fx.bgr(255, 196, 140), gain=0.8 * a, bias=0.4, mode="add")
        ST.pale.draw(img, cam)
        ST.front.draw(img, cam)
    if "post" in LAYERS:
        fx.bloom(img, thr=0.74, sigma=16.0, gain=0.75)
    return img
