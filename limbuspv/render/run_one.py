"""Run ONE shot script in-process. Used as a subprocess by limbuspv.render.shots.

  python -m limbuspv.render.run_one video  shots/shot07_s21.py
  python -m limbuspv.render.run_one stem   shots/shot07_s21.py stem.wav
  python -m limbuspv.render.run_one stills shots/shot07_s21.py 0.5,1.2,2.0 sheet.jpg [--crop x0,y0,x1,y1]
  python -m limbuspv.render.run_one seq    shots/shot07_s21.py 0.5,1.2 0.0 x0,y0,x1,y1 out_prefix

`stem` replaces the Passion Red BGM read with digital silence and captures the mixed audio instead of
encoding video, giving the shot's SFX-only stem (what the edit mixes over one continuous BGM).
`seq` steps every frame from t0 so stateful effects (pixel particles, afterimage history) are correct.
"""
import os, sys, runpy, subprocess, wave
import numpy as np
import limbuspv.battle as LB


def _patch_no_render():
    LB.render = lambda *a, **k: {}
    LB.sheet = lambda *a, **k: None
    os.environ["RENDER"] = "0"


def main(argv):
    mode, script = argv[0], argv[1]
    if mode == "video":
        os.environ.setdefault("RENDER", "1")
        runpy.run_path(script, run_name="__main__")
    elif mode == "stem":
        out = argv[2]
        orig = subprocess.run

        def run(args, *a, **k):
            if isinstance(args, (list, tuple)) and any("bgm_passion_red" in str(x) for x in args):
                args = list(args)
                i = [j for j, x in enumerate(args) if "bgm_passion_red" in str(x)][0]
                args[i - 1:i + 1] = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            return orig(args, *a, **k)
        subprocess.run = run

        def render(frame_fn, T, o, audio=None, keys=()):
            x = np.clip(np.asarray(audio, dtype=np.float32), -1, 1)
            with wave.open(out, "wb") as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
                w.writeframes((x * 32767).astype(np.int16).tobytes())
            print("STEM", out, len(x) / 48000)
            return {}
        LB.render = render
        LB.sheet = lambda *a, **k: None
        os.environ["RENDER"] = "1"
        runpy.run_path(script, run_name="__main__")
    elif mode == "stills":
        _patch_no_render()
        from PIL import Image, ImageDraw
        g = runpy.run_path(script)
        ts = [float(x) for x in argv[2].split(",")]
        crop = None
        if "--crop" in argv:
            crop = [int(v) for v in argv[argv.index("--crop") + 1].split(",")]
        ims = []
        for t in ts:
            im = g["frame"](t).convert("RGB")
            if crop: im = im.crop(crop)
            ims.append(im.resize((640, 360)))
        sh = Image.new("RGB", (640 * 4, 360 * ((len(ts) + 3) // 4)))
        for i, (t, im) in enumerate(zip(ts, ims)):
            sh.paste(im, ((i % 4) * 640, (i // 4) * 360))
            ImageDraw.Draw(sh).text(((i % 4) * 640 + 5, (i // 4) * 360 + 5), f"{t:.2f}", fill=(255, 255, 0))
        sh.save(argv[3])
    elif mode == "seq":
        _patch_no_render()
        g = runpy.run_path(script)
        ts = [float(x) for x in argv[2].split(",")]; t0 = float(argv[3])
        crop = [int(v) for v in argv[4].split(",")]; out = argv[5]
        k = 0; t = t0; done = []
        while t <= max(ts) + 1e-6:
            hit = [tt for tt in ts if abs(t - tt) < 1 / 60 and tt not in done]
            fr = g["frame"](t)
            if hit:
                fr.convert("RGB").crop(crop).save(f"{out}_{ts.index(hit[0])}.png"); done.append(hit[0])
            k += 1; t = t0 + k / 30
    else:
        raise SystemExit("mode must be video|stem|stills|seq")


if __name__ == "__main__":
    main(sys.argv[1:])
