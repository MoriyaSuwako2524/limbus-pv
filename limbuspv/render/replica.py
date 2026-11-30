"""Render a replica shot and compare it with the official clip it reproduces.

  python -m limbuspv.render.replica shots/replica_dawn_faust_s11a.py out.mp4 \
         --compare "Dawn Office Fixer Faust Skill 1-1a.mp4" --sbs side_by_side.mp4 --metrics metrics.csv

A replica shot script exposes N, FPS, W, H and frame(k) -> float32 BGR image (see docs/replica_workflow.md).
The side-by-side is official | replica at half size; the metrics are per frame, on 480x270 copies:
  luma_*   mean grey level                      hot_*  share of saturated orange pixels (H<35, S>70, V>170)
  mad      mean absolute grey difference official vs replica (0-255)
"""
import argparse, csv, runpy
import numpy as np
import cv2
from .video import VideoWriter


def hot_share(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    return float(((hsv[..., 2] > 170) & (hsv[..., 1] > 70) & (hsv[..., 0] < 35)).mean())


def render(script, out, compare=None, sbs=None, metrics=None, progress=None):
    g = runpy.run_path(script)
    n, fps, w, h = g["N"], g["FPS"], g["W"], g["H"]
    rate = (60000, 1001) if abs(fps - 59.94) < 0.01 else fps
    vw = VideoWriter(out, w, h, rate)
    cap = cv2.VideoCapture(compare) if compare else None
    sw = VideoWriter(sbs, w, h // 2, rate) if (sbs and cap) else None
    rows = []
    for k in range(n):
        im = np.clip(g["frame"](k) * 255.0 + 0.5, 0, 255).astype(np.uint8)
        vw.write(im)
        if cap is not None:
            ok, ref = cap.read()
            if not ok: ref = np.zeros_like(im)
            a = cv2.resize(ref, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
            b = cv2.resize(im, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
            if sw is not None:
                a2, b2 = a.copy(), b.copy()
                for img_, txt in ((a2, "official"), (b2, "replica")):
                    cv2.putText(img_, f"{txt}  f{k}", (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4)
                    cv2.putText(img_, f"{txt}  f{k}", (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                sw.write(np.hstack([a2, b2]))
            sa = cv2.resize(a, (480, 270), interpolation=cv2.INTER_AREA); sb = cv2.resize(b, (480, 270), interpolation=cv2.INTER_AREA)
            ga = cv2.cvtColor(sa, cv2.COLOR_BGR2GRAY).astype(np.float32); gb = cv2.cvtColor(sb, cv2.COLOR_BGR2GRAY).astype(np.float32)
            rows.append(dict(frame=k, luma_official=round(float(ga.mean()), 2), luma_replica=round(float(gb.mean()), 2),
                             hot_official=round(hot_share(sa), 5), hot_replica=round(hot_share(sb), 5),
                             mad=round(float(np.abs(ga - gb).mean()), 3)))
        if progress and k % 40 == 0: progress(k, n)
    vw.close()
    if sw is not None: sw.close()
    if cap is not None: cap.release()
    if metrics and rows:
        with open(metrics, "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("out")
    ap.add_argument("--compare"); ap.add_argument("--sbs"); ap.add_argument("--metrics")
    a = ap.parse_args(argv)
    render(a.script, a.out, a.compare, a.sbs, a.metrics, progress=lambda k, n: print(f"{k}/{n}", flush=True))


if __name__ == "__main__":
    main()
