"""Battle-shot trimming and the picture edit (crossfades / hard cuts), action-to-action like the official PV.

Each shot is cut from (first action - 0.12 s) to (script TEND + 0.40 s idle); `extend` adds an extra hold
(shot 13: +2.6 s showing the counter effect). Adjacent shots crossfade 0.17 s; the cut into the battle,
into the uptie and into the logo is hard.
"""
import os
import subprocess

from .media import FF, probe


def trim_shots(shots, render_dir, out_dir, lead=0.12, tail=0.40, crf=16):
    """shots: {key: {output, first, tend, extend}} -> {key: (cut0, path)}"""
    os.makedirs(out_dir, exist_ok=True); res = {}
    for k, s in shots.items():
        src = os.path.join(render_dir, k, s["output"])
        a = round(max(0, s["first"] - lead), 2)
        b = probe(src) if s.get("tend") is None else min(probe(src), s["tend"] + s.get("extend", 0.0) + tail)
        out = os.path.join(out_dir, f"{k}.mp4")
        subprocess.run([FF, "-y", "-loglevel", "error", "-ss", f"{a}", "-i", src, "-t", f"{b - a:.3f}", "-an", "-r", "30",
                        "-c:v", "libx264", "-crf", str(crf), "-pix_fmt", "yuv420p", out], check=True)
        res[k] = (a, out)
    return res


def assemble(seq, clips, xfade, hard, out, crf=16):
    """seq: ordered keys; clips: {key: path}; hard: keys entered with a hard cut.
    Returns {key: start time on the PV timeline} and writes `out` (video only)."""
    xf = {s: (0.0 if s in hard else xfade) for s in seq[1:]}
    cd = {s: probe(clips[s]) for s in seq}
    start = {}; t = 0.0
    for i, s in enumerate(seq):
        if i:
            t -= xf[s]
        start[s] = round(t, 3); t += cd[s]
    inp = sum([["-i", clips[s]] for s in seq], [])
    parts = [f"[{i}:v]fps=30,scale=1920:1080,setsar=1,format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[v{i}]" for i in range(len(seq))]
    cur = "v0"; curlen = cd[seq[0]]
    for i, s in enumerate(seq[1:], 1):
        d = xf[s]
        parts.append(f"[{cur}][v{i}]xfade=transition=fade:duration={d}:offset={curlen - d:.3f}[c{i}]" if d > 0
                     else f"[{cur}][v{i}]concat=n=2:v=1:a=0[c{i}]")
        cur = f"c{i}"; curlen += cd[s] - d
    r = subprocess.run([FF, "-y", "-loglevel", "error"] + inp + ["-filter_complex", ";".join(parts), "-map", f"[{cur}]",
                        "-c:v", "libx264", "-crf", str(crf), "-pix_fmt", "yuv420p", out], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-400:]
    return start
