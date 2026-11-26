"""Render the PV's battle shots from a YAML shot list (replaces the old run_wrap.py / batch_run.py).

  python -m limbuspv.render.shots configs/ishmael_claude/shots.yaml                 # all shots, video
  python -m limbuspv.render.shots configs/ishmael_claude/shots.yaml --only 13 07 -j 4
  python -m limbuspv.render.shots configs/ishmael_claude/shots.yaml --mode stem     # SFX-only stems

Each shot runs in its own process and working directory (<out>/<key>/) because the scripts write
intermediate files (_v.mp4, _a.wav, bgm_seg.wav) next to themselves and read their options from env vars.
"""
import argparse, json, os, subprocess, sys, time
import yaml
from ..paths import REPO_ROOT

# env vars a shot may read; cleared before each run so nothing leaks between shots
SHOT_ENV = ("DEBUFF_CARRY", "DEBUFF_INIT", "DEBUFF_OUT", "ROSTER", "ENTER", "TIER3", "RET0", "T_OVR", "SIN", "PFX",
            "PAGEDMG", "PFX_DENS", "EXT13", "POSE2", "POSE3", "POSE3D", "TR_FROM", "TR_TO", "PRE_PATH", "OPEN_PATH",
            "PD_DIR", "OP_ASSETS", "RENDER")


def load(cfg_path):
    with open(cfg_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def job_env(shot):
    env = dict(os.environ)
    for k in SHOT_ENV:
        env.pop(k, None)
    for k, v in (shot.get("env") or {}).items():
        env[k] = json.dumps(v) if isinstance(v, (dict, list)) else str(v)
    env["PYTHONPATH"] = REPO_ROOT + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def launch(key, shot, out_root, mode):
    d = os.path.abspath(os.path.join(out_root, key)); os.makedirs(d, exist_ok=True)
    script = os.path.join(REPO_ROOT, "shots", shot["script"])
    args = [sys.executable, "-m", "limbuspv.render.run_one", mode, script]
    if mode == "stem":
        args.append(os.path.join(d, f"{key}_stem.wav"))
    return subprocess.Popen(args, cwd=d, env=job_env(shot),
                            stdout=open(os.path.join(d, "o.txt"), "w"), stderr=open(os.path.join(d, "e.txt"), "w"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("config"); ap.add_argument("--only", nargs="*"); ap.add_argument("-j", type=int, default=3)
    ap.add_argument("--out", default="renders"); ap.add_argument("--mode", default="video", choices=["video", "stem"])
    a = ap.parse_args(argv)
    cfg = load(a.config); shots = cfg["shots"]
    keys = a.only or list(shots)
    run = {}
    t0 = time.time()
    for k in keys:
        while sum(p.poll() is None for p in run.values()) >= a.j:
            time.sleep(2)
        run[k] = launch(k, shots[k], a.out, a.mode); print("start", k, flush=True)
    rc = {k: p.wait() for k, p in run.items()}
    print("done in %.0f s" % (time.time() - t0), rc)
    bad = [k for k, v in rc.items() if v]
    if bad:
        print("FAILED:", bad, "- see <out>/<key>/e.txt"); sys.exit(1)


if __name__ == "__main__":
    main()
