"""Build the whole PV from a pv.yaml: trim shots -> picture edit -> voices -> mix -> subtitle cards -> burn.

  python -m limbuspv.render.shots configs/ishmael_claude/shots.yaml --out renders              # shots (video)
  python -m limbuspv.render.shots configs/ishmael_claude/shots.yaml --out renders --mode stem  # SFX stems
  python -m limbuspv.edit.build_pv configs/ishmael_claude/pv.yaml --renders renders --out build

Outputs in --out: rc/<shot>.mp4 (trimmed), picture.mp4, mix.wav, subs/ (+ subs4k/ with --cards4k),
timeline.json (shot starts, voice schedule, subtitle windows) and pv_1080p.mp4.
The 4K master is made on the GPU cluster from picture.mp4 (see limbuspv/hpc/templates/esrgan_video).
"""
import argparse, json, os

import yaml

from ..paths import asset
from .media import SR, probe, write_wav16
from . import timeline, voices as V, mix as MX, subtitles as SB, burn as BU, opening as OP


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("config"); ap.add_argument("--renders", default="renders"); ap.add_argument("--out", default="build")
    ap.add_argument("--rebuild-opening", action="store_true"); ap.add_argument("--cards4k", action="store_true")
    a = ap.parse_args(argv)
    cfg_dir = os.path.dirname(os.path.abspath(a.config))
    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    shots_cfg = yaml.safe_load(open(os.path.join(cfg_dir, cfg["battle"]["shots_config"]), encoding="utf-8"))["shots"]
    out = a.out; os.makedirs(out, exist_ok=True)

    # opening
    op = cfg["opening"]; open_clip = asset(op["clip"])
    if a.rebuild_opening:
        body = os.path.join(out, "open_body.mp4")
        OP.build_body(asset(op["banner"]["video"]), op["banner"]["frames"],
                      [(asset(c[0]), c[1], c[2], c[3]) for c in op["closeups"]], body)
        open_clip = os.path.join(out, "open.mp4")
        OP.prepend_warning(asset(op["warning"]["image"]), op["warning"]["dur"], body, open_clip)

    # battle shots
    cuts = cfg["battle"]["cuts"]; chain = list(cuts)
    spec = {k: dict(cuts[k], output=shots_cfg[k]["output"]) for k in chain}
    trimmed = timeline.trim_shots(spec, a.renders, os.path.join(out, "rc"))
    cut0 = {k: v[0] for k, v in trimmed.items()}
    en = cfg["ending"]
    clips = {"open": open_clip, **{k: v[1] for k, v in trimmed.items()}, "up": asset(en["uptie"]), "logo": asset(en["logo"])}
    seq = ["open"] + chain + ["up", "logo"]
    picture = os.path.join(out, "picture.mp4")
    start = timeline.assemble(seq, clips, cfg["battle"]["xfade"], set(en["hard_cuts"]), picture)
    total = probe(picture)

    # voices + mix
    vc = cfg["voices"]
    vo = V.load_all(asset(vc["dir"]), vc["files"])
    lengths = {k: len(x) / SR for k, x in vo.items()}
    sched = V.schedule(vc["schedule"], start, lengths)
    mx = dict(cfg["mix"])
    for k in ("bgm", "open_voice", "logo_audio"):
        mx[k] = dict(mx[k], path=asset(mx[k]["path"]))
    stems = {k: os.path.join(a.renders, k, f"{k}_stem.wav") for k in chain}
    missing = [k for k, p in stems.items() if not os.path.exists(p)]
    assert not missing, f"missing SFX stems {missing}: run limbuspv.render.shots --mode stem"
    audio = MX.mix(total, start, cut0, sched, vo, mx, stems)
    mixwav = os.path.join(out, "mix.wav"); write_wav16(mixwav, audio)

    # subtitles
    st = cfg["subtitles"]
    SB.render_all(st["lines"], os.path.join(out, "subs"), scale=1, style=st.get("style"))
    if a.cards4k:
        SB.render_all(st["lines"], os.path.join(out, "subs4k"), scale=2, style=st.get("style"))
    wins = SB.windows(sched, lengths, st["lines"], total, os.path.join(out, "subs"))
    json.dump({"start": start, "cut0": cut0, "sched": sched, "wins": wins, "total": total},
              open(os.path.join(out, "timeline.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    final = BU.burn(picture, mixwav, wins, os.path.join(out, "pv_1080p.mp4"), total)
    for k, t0 in sched:
        print(f"{k:6s} {t0:6.2f}-{t0 + lengths[k]:6.2f}")
    print("PV", final, total, "s")


if __name__ == "__main__":
    main()
