"""Track a known sprite through footage: per-frame screen position and scale by masked template matching.

    best = match_sprite(gray_frame, sprite_rgba, scales, search=None)   # -> (score, x, y, scale)
    rows = track(frames, sprite_rgba, s0, ...)                            # follows scale frame to frame

Used to turn an official clip into camera / character tracks (see docs/replica_workflow.md).
"""
import numpy as np
import cv2


def _prep(sprite, s):
    g = cv2.cvtColor(sprite[..., :3], cv2.COLOR_BGR2GRAY)
    a = sprite[..., 3]
    interp = cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR
    g = cv2.resize(g, None, fx=s, fy=s, interpolation=interp)
    a = cv2.resize(a, None, fx=s, fy=s, interpolation=interp)
    return g, (a > 128).astype(np.uint8) * 255


def match_sprite(gray, sprite, scales, search=None):
    """Best masked NCC match of an RGBA sprite in a grey frame. (x, y) = top-left of the scaled sprite."""
    ox = oy = 0
    if search is not None:
        x0, y0, x1, y1 = [int(v) for v in search]
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, gray.shape[1]), min(y1, gray.shape[0])
        gray = gray[y0:y1, x0:x1]; ox, oy = x0, y0
    best = (-1.0, 0, 0, 1.0)
    for s in scales:
        g, m = _prep(sprite, s)
        if g.shape[0] >= gray.shape[0] or g.shape[1] >= gray.shape[1] or min(g.shape) < 8:
            continue
        r = cv2.matchTemplate(gray, g, cv2.TM_CCOEFF_NORMED, mask=m)
        r[~np.isfinite(r)] = -1
        _, mx, _, loc = cv2.minMaxLoc(r)
        if mx > best[0]:
            best = (float(mx), loc[0] + ox, loc[1] + oy, float(s))
    return best


def track(frames, sprite, s0, idx, span=0.10, steps=9, margin=80, wide=None, relock=0.6):
    """Follow a sprite over frame indices `idx` (ascending). s0 = scale guess for the first frame.
    wide: scale list for the (global) first search.  -> {i: (score, x, y, scale)}"""
    out = {}; prev = None
    for i in idx:
        g = frames[i] if frames[i].ndim == 2 else cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
        sc = wide if wide is not None else np.linspace(s0 * 0.6, s0 * 1.6, 25)
        if prev is None or prev[0] < relock:
            b = match_sprite(g, sprite, sc)
        else:
            _, x, y, s = prev
            w, h = sprite.shape[1] * s, sprite.shape[0] * s
            loc = np.clip(np.linspace(s * (1 - span), s * (1 + span), steps), min(sc), max(sc))
            b = match_sprite(g, sprite, loc,
                             search=(x - margin, y - margin, x + w + margin, y + h + margin))
            if b[0] < relock:                       # lost (pose cut, VFX, punch zoom): search the whole frame again
                b2 = match_sprite(g, sprite, sc)
                if b2[0] > b[0]: b = b2
        out[i] = b; prev = b
    return out
