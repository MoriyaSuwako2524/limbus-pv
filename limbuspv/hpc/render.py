"""Fill ${WORK} / ${SLURM_ACCOUNT} / ${EMAIL} placeholders in the job templates.

#SBATCH header lines are not shell-expanded, so templates are rendered before submission.
Values (highest priority first): CLI/kwargs, env LIMBUS_HPC_WORK / LIMBUS_HPC_ACCOUNT /
LIMBUS_HPC_EMAIL, the ``hpc:`` section of limbuspv.local.yaml.

  python -m limbuspv.hpc.render --list
  python -m limbuspv.hpc.render esrgan_video/upv.sbatch -o upv.sbatch
  python -m limbuspv.hpc.render --all -o build/hpc
"""
import argparse
import os
import re
from pathlib import Path

from ..paths import LOCAL

TEMPLATES = Path(__file__).with_name("templates")
KEYS = {"WORK": "LIMBUS_HPC_WORK", "SLURM_ACCOUNT": "LIMBUS_HPC_ACCOUNT", "EMAIL": "LIMBUS_HPC_EMAIL"}
_PAT = re.compile(r"\$\{(WORK|SLURM_ACCOUNT|EMAIL)\}")


def _values(**kw):
    cfg = LOCAL.get("hpc", {}) or {}
    vals = {}
    for k, env in KEYS.items():
        v = kw.get(k.lower()) or os.environ.get(env) or cfg.get(k.lower())
        if v:
            vals[k] = str(v)
    return vals


def list_templates():
    return sorted(p.relative_to(TEMPLATES).as_posix() for p in TEMPLATES.rglob("*") if p.is_file())


def render_template(name, **kw):
    vals = _values(**kw)
    out = _PAT.sub(lambda m: vals.get(m.group(1), m.group(0)), (TEMPLATES / name).read_text(encoding="utf-8"))
    return out, sorted(set(_PAT.findall(out)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("template", nargs="?")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("-o", "--out")
    ap.add_argument("--work")
    ap.add_argument("--account")
    ap.add_argument("--email")
    a = ap.parse_args(argv)
    if a.list:
        print("\n".join(list_templates()))
        return
    kw = dict(work=a.work, slurm_account=a.account, email=a.email)
    for n in (list_templates() if a.all else [a.template]):
        txt, missing = render_template(n, **kw)
        if missing:
            print(f"[warn] {n}: unresolved {missing}")
        if a.out:
            dst = Path(a.out) / n if a.all else Path(a.out)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(txt, encoding="utf-8", newline="\n")
        else:
            print(txt)


if __name__ == "__main__":
    main()
