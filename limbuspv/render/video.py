"""Encode frames to mp4 at any frame rate (the battle kit's render() is fixed at 30 fps).

    with VideoWriter("out.mp4", 1920, 1080, fps=(60000, 1001)) as vw:
        for k in range(n): vw.write(frame_bgr_u8)
"""
import subprocess
import numpy as np
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()


class VideoWriter:
    def __init__(self, out, w, h, fps=60, crf=16):
        r = f"{fps[0]}/{fps[1]}" if isinstance(fps, (tuple, list)) else str(fps)
        cmd = [FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", r,
               "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf), "-preset", "medium", out]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE); self.n = 0

    def write(self, frame_u8):
        self.p.stdin.write(np.ascontiguousarray(frame_u8).tobytes()); self.n += 1

    def close(self):
        self.p.stdin.close(); self.p.wait()

    def __enter__(self): return self
    def __exit__(self, *a): self.close()


def read_frames(path, w=None, h=None):
    """Decode a whole clip to a uint8 array (n, h, w, 3) BGR; optional resize."""
    import cv2
    c = cv2.VideoCapture(path); out = []
    while True:
        ok, f = c.read()
        if not ok: break
        if w: f = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
        out.append(f)
    c.release()
    return np.stack(out)
