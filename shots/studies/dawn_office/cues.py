"""Event times in seconds, placed at the first motion frame of each contact."""
import os
from pathlib import Path

def asset_root():
    if 'LIMBUS_ROOT' in os.environ:
        return Path(os.environ['LIMBUS_ROOT']).expanduser()
    nearby=Path(__file__).resolve().parents[2]
    if (nearby/'sd_chibi').is_dir():
        return nearby
    try:
        from limbuspv.paths import ASSET_ROOT
        return Path(ASSET_ROOT)
    except ImportError:
        return Path('C:/Users/suwak/Pictures/limbus')

SHOTS = {
    'Idle_Animation': [],
    'Skill_1-1a': [(1.48,'sweep'),(3.17,'down'),(3.72,'thrust')],
    'Skill_1-1b': [(1.56,'rise'),(3.22,'down'),(3.78,'thrust')],
    'Skill_1-1c': [(1.52,'guard'),(3.19,'down'),(3.76,'thrust'),(4.38,'sweep'),(4.62,'cross')],
    'Skill_1-2a': [(.94,'down'),(1.18,'rise'),(1.94,'thrust')],
    'Skill_1-2b': [(.76,'down'),(.99,'rise'),(1.74,'thrust')],
    'Skill_1-2c': [(.77,'down'),(1.02,'rise'),(1.83,'thrust')],
    'Skill_2a': [(1.52,'rise'),(3.18,'thrust'),(3.93,'down')],
    'Skill_2b': [(1.53,'rise'),(3.20,'thrust'),(3.84,'rise'),(4.11,'down'),(4.61,'sweep'),(5.01,'cross')],
    'Skill_2c': [(1.57,'sweep'),(3.27,'thrust'),(3.97,'down'),(4.28,'rise'),(4.72,'sweep'),(5.07,'cross'),(5.67,'storm')],
    'Skill_3-1a': [(1.97,'down'),(2.80,'thrust'),(4.31,'blades'),(4.91,'down'),(5.56,'thrust'),(5.94,'thrust')],
    'Skill_3-1b': [(1.98,'down'),(2.80,'thrust'),(4.42,'blades'),(5.00,'down'),(5.66,'thrust'),(6.00,'thrust'),(6.67,'cross')],
    'Skill_3-1c': [(1.97,'down'),(2.80,'thrust'),(4.40,'blades'),(4.99,'down'),(5.67,'thrust'),(6.00,'thrust'),(6.60,'cross'),(7.36,'sweep'),(7.69,'storm'),(8.08,'thrust')],
    'Skill_3-2': [(1.99,'down'),(2.80,'thrust'),(4.39,'blades'),(5.10,'down'),(5.90,'thrust'),(6.21,'thrust'),(6.88,'storm'),(8.05,'thrust')],
    'Defense_1a': [(1.48,'guard'),(2.93,'down'),(3.38,'rise')],
    'Defense_1b': [(1.56,'sweep'),(2.84,'down'),(3.37,'rise')],
    'Defense_1c': [(1.16,'guard'),(1.59,'rise'),(3.06,'down'),(3.53,'rise')],
    'Defense_2': [(2.04,'guard'),(2.86,'rise'),(4.52,'blades'),(5.46,'thrust'),(6.18,'sweep'),(6.67,'sweep'),(6.98,'storm'),(8.04,'thrust'),(8.85,'cross')],
}

def source(folder, shot):
    ext = '.gif' if shot == 'Idle_Animation' else '.mp4'
    return folder / ('Dawn Office Fixer Faust ' + shot.replace('_',' ') + ext)
