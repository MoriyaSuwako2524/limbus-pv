"""Burn subtitle cards into a video with an ffmpeg overlay chain (0.12 s alpha fades, enable windows)."""
import subprocess

from .media import FF


def overlay_chain(wins, first_card_input=2, fade=0.12):
    fc = []; cur = "0:v"
    for i, (a, b, _) in enumerate(wins):
        fc.append(f"[{i + first_card_input}:v]format=rgba,fade=t=in:st={a}:d={fade}:alpha=1,"
                  f"fade=t=out:st={max(a, round(b - fade, 3))}:d={fade}:alpha=1[s{i}]")
        fc.append(f"[{cur}][s{i}]overlay=0:0:enable='between(t,{a},{b})':shortest=1[o{i}]"); cur = f"o{i}"
    return fc, cur


def burn(video, audio, wins, out, total, crf=17, abitrate="256k", extra_v=(), ff=FF):
    """video: picture edit; audio: final mix wav; wins: [(t_on, t_off, card_png)]"""
    inp = ["-i", video, "-i", audio]
    for (_, _, p) in wins:
        inp += ["-loop", "1", "-framerate", "30", "-i", p]
    fc, cur = overlay_chain(wins)
    cmd = [ff, "-y", "-loglevel", "error"] + inp + ["-filter_complex", ";".join(fc), "-map", f"[{cur}]", "-map", "1:a",
                                                    "-c:v", "libx264", "-crf", str(crf), *extra_v, "-pix_fmt", "yuv420p",
                                                    "-c:a", "aac", "-b:a", abitrate, "-t", str(total), out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-400:]
    return out
