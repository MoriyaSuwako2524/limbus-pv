"""Small ffmpeg helpers shared by the edit tools (probe, frame/audio read, wav write)."""
import re
import subprocess
import wave

import numpy as np
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
SR = 48000


def probe(path):
    """Duration in seconds (2 decimals), from ffmpeg's banner."""
    e = subprocess.run([FF, "-i", path], capture_output=True, text=True, errors="ignore").stderr
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e)
    return round(int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)), 2)


def load_frames(path, w=1920, h=1080):
    r = subprocess.run([FF, "-v", "error", "-i", path, "-vf", f"scale={w}:{h}:flags=lanczos",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w, 3)


def read_audio(path, ss=None, to=None, sr=SR):
    """Stereo float32 (N,2) at `sr`, optionally cut [ss,to] seconds."""
    a = [FF, "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-to", str(to)] if to is not None else [])
    a += ["-i", path, "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(a, capture_output=True).stdout, np.float32).reshape(-1, 2).copy()


def read_wav16(path):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()) / 32767
        return (np.repeat(x, 2, 1) if x.shape[1] == 1 else x[:, :2]).astype(np.float32), w.getframerate()


def write_wav16(path, x, sr=SR):
    x = np.asarray(x, np.float32)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def encoder(out, w=1920, h=1080, fps=30, crf=16):
    """Popen that accepts raw rgb24 frames on stdin."""
    return subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                             "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", str(crf), "-pix_fmt", "yuv420p", out],
                            stdin=subprocess.PIPE)


def soft_limit(mix, knee=0.8, span=0.18):
    """tanh soft limiter above `knee` (used on the final mix)."""
    a = np.abs(mix)
    return np.where(a > knee, np.sign(mix) * (knee + span * np.tanh((a - knee) / span)), mix)
