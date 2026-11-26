"""Ending: uptie (三破) Wan2.2 clip with the original face pasted back, slowed down, then the official logo.

Wan drifts the face (mean face-box diff rising to ~23), so the face is composited back from the source still
through a feathered ellipse. The uptie art has half-closed chanting eyes, so no blink is expected.
"""
import os
import subprocess

from PIL import Image, ImageDraw, ImageFilter

from .media import FF, probe


def face_paste(frames_dir, ref_png, out_dir, centre=(748, 178), radius=(66, 64), feather=14):
    ref = Image.open(ref_png).convert("RGB")
    m = Image.new("L", ref.size, 0)
    cx, cy = centre; rx, ry = radius
    ImageDraw.Draw(m).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(feather))
    os.makedirs(out_dir, exist_ok=True)
    for i, f in enumerate(sorted(os.listdir(frames_dir))):
        im = Image.open(os.path.join(frames_dir, f)).convert("RGB")
        Image.composite(ref, im, m).save(os.path.join(out_dir, f"f_{i:03d}.png"))


def frames_to_clip(frames_dir, out, src_fps=16.0, slow=1.2, white_in=0.25):
    """16 fps Wan frames -> 1080p30 (blend-interpolated), optionally slowed (1.2 -> 5.93 s in the PV)."""
    subprocess.run([FF, "-y", "-loglevel", "error", "-framerate", f"{src_fps / slow:.4f}", "-i", os.path.join(frames_dir, "f_%03d.png"),
                    "-vf", f"scale=1920:1080:flags=lanczos,minterpolate=fps=30:mi_mode=blend,fade=in:st=0:d={white_in}:color=white,format=yuv420p",
                    "-c:v", "libx264", "-crf", "16", out], check=True)
    return probe(out)


def logo_clip(official_pv, out, ss=69.20, to=73.55, mask_top=0.085, mask_bottom=0.14):
    """Official eclipse -> PROJECT MOON logo from the user's PV recording, player UI bars masked black."""
    subprocess.run([FF, "-y", "-loglevel", "error", "-ss", str(ss), "-i", official_pv, "-t", f"{to - ss:.2f}",
                    "-vf", f"drawbox=x=0:y=0:w=iw:h=ih*{mask_top}:color=black:t=fill,"
                           f"drawbox=x=0:y=ih*{1 - mask_bottom}:w=iw:h=ih*{mask_bottom}:color=black:t=fill,"
                           "scale=1920:1080:flags=lanczos,fps=30,format=yuv420p",
                    "-c:v", "libx264", "-crf", "16", "-an", out], check=True)
    return probe(out)
