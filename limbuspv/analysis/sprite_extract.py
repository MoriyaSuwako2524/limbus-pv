"""Key character sprites out of flat-background footage (the grey wiki skill previews).

The background of those clips is one flat colour per frame (bright ~122 or dimmed ~52) plus a soft ground
shadow that is at most ~30 levels darker.  Limbus sprites carry a black outline, so a flood fill that starts at
the ROI border and only walks through "background-like" pixels (neutral, within [lo, hi] of the background
luma) stops at the outline and removes background and shadow together.

    rgba = key_sprite(frame_bgr, roi=(x0, y0, x1, y1))
    rgba = temporal_min([frames...], roi, ref=0)      # removes additive VFX that moves over a held pose

Extracted sprites of official characters are reference material: keep them under the asset root, never in git.
"""
import numpy as np
import cv2


def frame_bg(frame):
    """Flat background colour of a frame (per-channel median)."""
    return np.median(frame.reshape(-1, 3)[::7], 0).astype(np.float32)


def key_sprite(frame, roi, lo=-34, hi=10, chroma=30, warm=7, gap=3, min_area=150, holes=(), keep=None, bg=None,
               feather=0.6):
    """-> RGBA uint8 crop (BGR order + alpha).  roi=(x0,y0,x1,y1).
    Background-like = luma within [lo, hi] of the background, channel spread <= chroma and not warmer than the
    background by more than `warm` (R-B); the cool side stays open so the violet afterimage ghosts key out too.
    gap:   the flood cannot pass openings narrower than this many px (broken / anti-aliased outlines).
    holes: (x, y) points (frame coords) inside enclosed background pockets (between limbs) to punch out.
    keep:  optional (x, y) points; only foreground components containing one of them are kept."""
    x0, y0, x1, y1 = roi
    crop = frame[y0:y1, x0:x1].astype(np.float32)
    bg = frame_bg(frame) if bg is None else np.asarray(bg, np.float32)
    lum = crop.mean(2) - bg.mean()
    spread = crop.max(2) - crop.min(2)
    rb = (crop[..., 2] - crop[..., 0]) - (bg[2] - bg[0])
    bglike = ((lum >= lo) & (lum <= hi) & (spread <= chroma) & (rb <= warm)).astype(np.uint8)
    walk = cv2.erode(bglike, np.ones((gap, gap), np.uint8)) if gap > 1 else bglike
    n, lab = cv2.connectedComponents(walk, connectivity=4)
    border = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    ids = set(int(v) for v in border if v != 0)
    for (hx, hy) in holes:
        v = int(lab[int(hy - y0), int(hx - x0)])
        if v: ids.add(v)
    bgreg = np.isin(lab, list(ids)).astype(np.uint8)
    if gap > 1:
        bgreg = cv2.dilate(bgreg, np.ones((gap + 2, gap + 2), np.uint8)) & bglike
    fg = (1 - bgreg).astype(np.uint8)
    n, lab2, st, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    ok = np.zeros(n, bool)
    for k in range(1, n):
        ok[k] = st[k, cv2.CC_STAT_AREA] >= min_area
    if keep:
        sel = np.zeros(n, bool)
        for (kx, ky) in keep:
            v = int(lab2[int(ky - y0), int(kx - x0)])
            if v: sel[v] = True
        ok &= sel
    a = ok[lab2].astype(np.float32)
    if feather:
        soft = cv2.GaussianBlur(a, (0, 0), feather)
        a = np.clip((soft - 0.25) / 0.6, 0, 1)
    aa = np.maximum(a, 0.5)[..., None]
    col = np.clip((crop - (1 - aa) * bg) / aa, 0, 255)       # un-mix the background from edge pixels
    return np.dstack([col, a * 255]).astype(np.uint8)


def tight(rgba, pad=2):
    """Crop to the alpha bounding box; -> (rgba, (dx, dy)) offset of the crop inside the input."""
    ys, xs = np.where(rgba[..., 3] > 8)
    x0, x1, y0, y1 = max(xs.min() - pad, 0), xs.max() + 1 + pad, max(ys.min() - pad, 0), ys.max() + 1 + pad
    return rgba[y0:y1, x0:x1].copy(), (int(x0), int(y0))


def align_to(ref, img, mask=None, iters=80):
    """Affine ECC alignment of img onto ref (both BGR uint8, same size) -> warped img, 2x3 matrix."""
    g0 = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    g1 = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    M = np.eye(2, 3, dtype=np.float32)
    try:
        _, M = cv2.findTransformECC(g0, g1, M, cv2.MOTION_AFFINE,
                                    (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, iters, 1e-5), mask, 5)
    except cv2.error:
        pass
    w = cv2.warpAffine(img, M, (ref.shape[1], ref.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                       borderMode=cv2.BORDER_REPLICATE)
    return w, M


def temporal_min(frames, roi, ref=0, rank=0, mask=None):
    """Per-pixel low-rank statistic over frames aligned on the ROI: additive VFX (flames, glow) that moves
    across a held pose is removed because every pixel is clean in at least one frame.
    rank=0 -> darkest sample, 1 -> second darkest (more robust to compression noise)."""
    x0, y0, x1, y1 = roi
    crops = [f[y0:y1, x0:x1] for f in frames]
    base = crops[ref]
    al = [base if i == ref else align_to(base, c, mask)[0] for i, c in enumerate(crops)]
    st = np.stack(al).astype(np.float32)
    lum = st.mean(3)
    order = np.argsort(lum, 0)
    idx = order[min(rank, len(al) - 1)]
    out = np.take_along_axis(st, idx[None, ..., None], 0)[0]
    return out.astype(np.uint8)
