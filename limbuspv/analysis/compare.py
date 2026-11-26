"""Measure battle-shot 'feel' and compare with official footage (requires opencv-python-headless).

  python -m limbuspv.analysis.compare camera  official_pv.mp4 --t0 8.5 --t1 51.5 --mask 40,430
  python -m limbuspv.analysis.compare camera  renders/07/pv_shot07_1080p.mp4
  python -m limbuspv.analysis.compare hits    ishmael_wiki_media/*/animations/*Skill*.mp4

Findings on the official PV (1.mp4, 8.5-51 s): impact punch-zoom in ONE frame, median x1.6 (1.15-2.45),
recovering in 4-6 frames (big hits settle over ~1 s); ~41 brightness pops / min; impact VFX ~13 % of screen;
pre-hit audio ~24 dB under the hit; ~23 % hit energy below 150 Hz. Camera estimates need a textured stage
background: on the grey wiki skill previews ORB tracks the characters and the numbers are meaningless.
"""
import argparse, glob, subprocess, sys

import numpy as np

from ..edit.media import FF


def read_frames(path, w=960, h=540, ss=None, to=None):
    a = [FF, "-loglevel", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-to", str(to)] if to is not None else [])
    p = subprocess.run(a + ["-i", path, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(-1, h, w, 3)


def fps_of(path):
    import re
    e = subprocess.run([FF, "-i", path], capture_output=True, text=True, errors="ignore").stderr
    return float(re.search(r"([\d.]+) fps", e).group(1))


def camera(frames, mask_rows=None, min_inliers=25):
    """Per-frame background similarity transform (ORB + RANSAC). -> dict(z=log scale/frame, ok, L=mean luma)"""
    import cv2
    G = [cv2.cvtColor(f, cv2.COLOR_RGB2GRAY) for f in frames]; n = len(G); h, w = G[0].shape
    mk = np.zeros((h, w), np.uint8)
    a, b = mask_rows or (0, h); mk[a:b] = 255
    orb = cv2.ORB_create(2000); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    kd = [orb.detectAndCompute(g, mk) for g in G]
    z = np.zeros(n); ok = np.zeros(n, bool)
    for i in range(1, n):
        (k0, d0), (k1, d1) = kd[i - 1], kd[i]
        if d0 is None or d1 is None:
            continue
        m = bf.match(d0, d1)
        if len(m) < 20:
            continue
        p0 = np.float32([k0[x.queryIdx].pt for x in m]); p1 = np.float32([k1[x.trainIdx].pt for x in m])
        M, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=2.0)
        if M is None or inl.sum() < min_inliers:
            continue
        ok[i] = True; z[i] = np.log(np.clip(np.hypot(M[0, 0], M[1, 0]), 0.4, 2.5))
    L = np.array([g[a:b].mean() for g in G])
    return dict(z=z, ok=ok, L=L)


def punch_events(z, fps, thr=1.12, cont=1.02):
    """Sudden zoom-ins: frames with per-frame scale > thr, merged while > cont."""
    ev = []; i = 1; n = len(z)
    while i < n - 1:
        if z[i] > np.log(thr):
            a = i
            while i < n and z[i] > np.log(cont):
                i += 1
            ev.append(dict(t=round(a / fps, 2), in_frames=i - a, zoom_in=round(float(np.exp(z[a:i].sum())), 2)))
        i += 1
    return ev


def flash_stats(L, fps, jump=15):
    """Brightness pops per minute and their median size."""
    up = np.where(np.diff(L) > jump)[0]; ev = []; last = -10
    for i in up:
        if i - last > 3:
            ev.append(i)
        last = i
    mags = [L[i + 1:i + 4].max() - L[max(0, i - 2):i + 1].mean() for i in ev]
    return dict(per_min=len(ev) / (len(L) / fps) * 60, median_jump=float(np.median(mags)) if mags else 0.0)


def vfx_coverage(frame):
    """Fraction of saturated-bright or near-white pixels (a proxy for how much screen the hit VFX fills)."""
    import cv2
    hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
    return float((((hsv[..., 1] > 110) & (hsv[..., 2] > 120)) | (hsv[..., 2] > 225)).mean())


def hit_features(a, sr, topn=6, min_gap=0.25):
    """Envelope features of the loudest onsets in a mono signal: attack, decay, pre-hit level, low-band share, centroid."""
    from scipy.signal import find_peaks
    hop = int(sr * 0.005); nf = len(a) // hop
    env = np.sqrt((a[:nf * hop].reshape(nf, hop) ** 2).mean(1) + 1e-12); db = 20 * np.log10(env + 1e-9)
    rise = np.r_[np.zeros(4), db[4:] - db[:-4]]
    pk, _ = find_peaks(rise, height=12, distance=int(min_gap / 0.005))
    pk = sorted(pk, key=lambda i: -env[i:i + 20].max())[:topn]; out = []
    for i in pk:
        j = i + np.argmax(env[i:i + 40]); peak = env[j]
        if peak < 0.02:
            continue
        k = j
        while k > 0 and env[k] > 0.1 * peak: k -= 1
        m = j
        while m < nf - 1 and env[m] > 0.1 * peak: m += 1
        seg = a[j * hop:j * hop + int(0.15 * sr)]
        if len(seg) < 1024:
            continue
        S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2; fr = np.fft.rfftfreq(len(seg), 1 / sr)
        out.append(dict(attack_ms=(j - k) * 5, decay_ms=(m - j) * 5,
                        pre_db=float(20 * np.log10(env[max(0, i - 40):i - 2].mean() / peak + 1e-9)),
                        low150=float(S[fr < 150].sum() / S.sum()), centroid=float((S * fr).sum() / S.sum())))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["camera", "hits"]); ap.add_argument("files", nargs="+")
    ap.add_argument("--t0", type=float); ap.add_argument("--t1", type=float); ap.add_argument("--mask")
    a = ap.parse_args(argv)
    files = [f for g in a.files for f in glob.glob(g)]
    if a.what == "camera":
        for f in files:
            F = read_frames(f, ss=a.t0, to=a.t1); fps = fps_of(f)
            R = camera(F, tuple(int(v) for v in a.mask.split(",")) if a.mask else None)
            print(f, "punches:", punch_events(R["z"], fps), "flashes:", flash_stats(R["L"], fps))
    else:
        from ..edit.media import read_audio
        feats = []
        for f in files:
            x = read_audio(f, sr=44100).mean(1); feats += hit_features(x, 44100)
        if feats:
            keys = feats[0].keys()
            print({k: round(float(np.median([d[k] for d in feats])), 3) for k in keys}, "n =", len(feats))


if __name__ == "__main__":
    main(sys.argv[1:])
