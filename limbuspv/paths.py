r"""Where things live.

Nothing under the asset root is committed to git (official art, sprites, BGM, SFX, recordings).
Resolution order for the asset root:
  1. env LIMBUS_ROOT
  2. `asset_root:` in limbuspv.local.yaml at the repo root (git-ignored)
  3. the original author's default, C:\Users\suwak\Pictures\limbus
"""
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.path.join(REPO_ROOT, "configs")
SHOTS_DIR = os.path.join(REPO_ROOT, "shots")
_DEFAULT_ROOT = r"C:\Users\suwak\Pictures\limbus"


def _local_cfg():
    p = os.path.join(REPO_ROOT, "limbuspv.local.yaml")
    if not os.path.exists(p):
        return {}
    try:
        import yaml
        with open(p, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


LOCAL = _local_cfg()
ASSET_ROOT = os.environ.get("LIMBUS_ROOT") or LOCAL.get("asset_root") or _DEFAULT_ROOT
# files that used to live only in the agent workspace (pose overrides, edited SFX); kept under the asset root
EXTRAS = os.environ.get("LIMBUS_EXTRAS") or LOCAL.get("extras") or os.path.join(ASSET_ROOT, "pv_battle", "extras")


def asset(*parts):
    return os.path.join(ASSET_ROOT, *parts)


def extra(*parts):
    return os.path.join(EXTRAS, *parts)


def config(*parts):
    return os.path.join(CONFIG_DIR, *parts)
