"""Opening: warning card -> extraction banner -> identity-art close-ups -> full art.

Two procedural animations used on the identity art (Wan i2v was rejected for these):
  * skirt lift  - moving-least-squares RIGID puppet warp of the hand close-up (AE puppet-pin style)
  * breathing   - upper body above an anchor line stretched +-1 % on a 3 s period, feathered into the lower body
"""
import math
import subprocess

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import map_coordinates, zoom as ndzoom

from .media import FF, probe, load_frames, encoder


# ---------------------------------------------------------------- MLS rigid puppet warp
def mls_rigid(p, q, v, alpha=1.0):
    """p: (K,2) pins in OUTPUT space, q: (K,2) the same pins in SOURCE space, v: (N,2) output points -> source coords."""
    d2 = ((v[:, None, :] - p[None, :, :]) ** 2).sum(-1) + 1e-6; w = 1 / d2 ** alpha
    ws = w.sum(1, keepdims=True)
    ps = (w[..., None] * p[None]).sum(1) / ws; qs = (w[..., None] * q[None]).sum(1) / ws
    ph = p[None] - ps[:, None]; qh = q[None] - qs[:, None]
    vp = v - ps
    ph_perp = np.stack([-ph[..., 1], ph[..., 0]], -1)
    a = (w * (qh * ph).sum(-1)).sum(1); b = (w * (qh * ph_perp).sum(-1)).sum(1)
    mu = np.sqrt(a ** 2 + b ** 2) + 1e-9
    c, s = a / mu, b / mu
    fx = c * vp[:, 0] - s * vp[:, 1]; fy = s * vp[:, 0] + c * vp[:, 1]
    return np.stack([fx, fy], -1) + qs


def puppet_warp(img, pins_out, pins_src, step=16):
    """img: float32 (H,W,3). Dense map from a coarse MLS grid (cubic-upsampled), bilinear sampling."""
    Hs, Ws = img.shape[:2]
    gy, gx = np.mgrid[0:Hs + step:step, 0:Ws + step:step].astype(np.float32)
    v = np.stack([gx.ravel(), gy.ravel()], -1)
    s = mls_rigid(np.array(pins_out, np.float32), np.array(pins_src, np.float32), v).reshape(gy.shape + (2,))
    fx = ndzoom(s[..., 0], step, order=3)[:Hs, :Ws]; fy = ndzoom(s[..., 1], step, order=3)[:Hs, :Ws]
    return np.stack([map_coordinates(img[..., c], [fy, fx], order=1, mode="nearest") for c in range(3)], -1)


# skirt-lift rig for pv_opening/closeups/closeup_a_hand.png (1536x1024):
# (src_x, src_y, dx_peak, dy_peak, lag_s, group)
SKIRT_PINS = [
    (213, 387, -6, -120, 0.00, "hand"), (150, 330, -6, -120, 0.00, "hand"), (400, 300, -2, -95, 0.00, "hand"), (440, 240, 0, -75, 0.00, "hand"),
    (700, 220, 0, -38, 0.02, "arm"), (950, 300, 0, -14, 0.04, "arm"),
    (230, 470, 6, -112, 0.03, "skirt"), (330, 560, 10, -80, 0.06, "skirt"), (560, 560, 6, -42, 0.09, "skirt"), (120, 640, 4, -90, 0.08, "skirt"),
    (180, 820, 4, -66, 0.14, "ruffle"), (420, 760, 4, -46, 0.14, "ruffle"), (700, 720, 0, -22, 0.16, "ruffle"), (360, 960, 0, -30, 0.20, "ruffle"), (80, 930, 0, -45, 0.18, "ruffle"),
    (1150, 0, 0, 0, 0, "fix"), (1530, 0, 0, 0, 0, "fix"), (1300, 420, 0, 0, 0, "fix"), (1250, 700, 0, 0, 0, "fix"), (1500, 1000, 0, 0, 0, "fix"), (1050, 1020, 0, 0, 0, "fix"),
    (650, 1022, 0, 0, 0, "fix"), (0, 1022, 0, -8, 0.2, "fix"), (950, 560, 0, -6, 0.1, "fix"), (0, 0, 0, 0, 0, "fix"), (500, 0, 0, -10, 0, "fix"),
]


def ease_lift(u):
    """0..1 with a gentle overshoot then settle."""
    u = min(max(u, 0), 1.6)
    if u <= 1:
        return (1 - math.cos(math.pi * u)) / 2 * 1.06 if u < 1 else 1.06
    return 1 + 0.06 * math.cos((u - 1) / 0.6 * math.pi / 2 * 2) * math.exp(-(u - 1) * 3)


def skirt_pose(t, pins=SKIRT_PINS, t0=0.12, tl=0.70):
    po, ps = [], []
    for (x, y, dx, dy, lag, g) in pins:
        u = (t - t0 - lag) / tl; k = ease_lift(u) if u > 0 else 0.0
        sway = 0.0
        if g in ("ruffle", "skirt") and u > 0.6:
            tt = t - t0 - lag - 0.6 * tl
            sway = (7 if g == "ruffle" else 3) * math.sin(tt * 2 * math.pi * 1.6) * math.exp(-tt * 1.8)
        po.append((x + dx * k + sway, y + dy * k)); ps.append((x, y))
    return po, ps


def render_skirt_lift(src_png, out, dur=2.2, crop=(0, 80, 1536, 944)):
    src = np.asarray(Image.open(src_png).convert("RGB")).astype(np.float32)
    p = encoder(out)
    for j in range(int(dur * 30)):
        po, ps = skirt_pose(j / 30)
        fr = Image.fromarray(puppet_warp(src, po, ps).clip(0, 255).astype(np.uint8)).crop(crop).resize((1920, 1080), Image.LANCZOS)
        p.stdin.write(np.asarray(fr).tobytes())
    p.stdin.close(); p.wait(); return probe(out)


# ---------------------------------------------------------------- breathing warp on the full identity art
def breathing(src_video, out, anchor=700, feather=60, amp=0.010, period=3.0):
    Fr = load_frames(src_video)
    p = encoder(out)
    w_ = np.clip((np.arange(1080) - (anchor - feather)) / feather, 0, 1)[:, None, None]
    for j, f in enumerate(Fr):
        s = 1 + amp * math.sin(2 * math.pi * (j / 30) / period - math.pi / 2)
        nh = int(round(anchor * s))
        st = np.asarray(Image.fromarray(f[:anchor]).resize((1920, nh), Image.BICUBIC))
        warped = f.copy().astype(np.float32)
        if nh >= anchor:
            warped[:anchor] = st[nh - anchor:]
        else:
            warped[anchor - nh:anchor] = st; warped[:anchor - nh] = st[0]
        o = warped * (1 - w_) + f.astype(np.float32) * w_
        p.stdin.write(o.clip(0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait(); return probe(out)


# ---------------------------------------------------------------- assembly
def build_body(banner_video, banner_frames, clips, out):
    """banner frames [a,b) from the opening preview, then each close-up clip (path, start_s, dur_s, rack_focus)
    with a 0.07 s white flash on the cut and an optional 0.35 s rack-focus blur-in."""
    banner = load_frames(banner_video)[banner_frames[0]:banner_frames[1]]
    p = encoder(out)
    for f in banner:
        p.stdin.write(f.tobytes())
    for (cp, ts, du, bl) in clips:
        Fr = load_frames(cp); n = int(round(du * 30)); i0 = int(round(ts * 30))
        for j in range(n):
            im = Image.fromarray(Fr[min(i0 + j, len(Fr) - 1)]); tt = j / 30
            if bl and tt < 0.35:
                im = im.filter(ImageFilter.GaussianBlur(14 * (1 - tt / 0.35) ** 2))
            if tt < 0.07:
                im = Image.blend(im, Image.new("RGB", im.size, (255, 255, 255)), 0.85 * (1 - tt / 0.07))
            p.stdin.write(np.asarray(im).tobytes())
    p.stdin.close(); p.wait(); return probe(out)


def prepend_warning(warning_png, warning_dur, body, out):
    """Silent warning card (0.3 s fade-in) followed by the body."""
    subprocess.run([FF, "-y", "-loglevel", "error", "-loop", "1", "-t", str(warning_dur), "-i", warning_png, "-i", body,
                    "-filter_complex", "[0:v]fps=30,format=yuv420p,fade=in:st=0:d=0.3,settb=AVTB[w];"
                    "[1:v]fps=30,format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[o];[w][o]concat=n=2:v=1:a=0[v]",
                    "-map", "[v]", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True)
    return probe(out)
