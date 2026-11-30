"""Real-time-style VFX toolkit (numpy / OpenCV, any frame rate).

Where `limbuspv.battle` composites PIL layers on a fixed 1920x1080 canvas at 30 fps, this package follows
the structure of the game's own skill animations (see docs/replica_workflow.md):

  timeline   keyframe / dense tracks on a common clock
  camera     world-space camera (zoom + pan + shake); sprites are resampled at screen resolution
  noise      tileable noise textures (fbm, cells) sampled with wrap-around
  slash      crescent / ring "mesh" with scrolling texture, hot rim and dissolve
  particles  flame puffs (procedural flipbook), embers, spikes
  light      stage dimming, ground light pool, bloom, flashes, shadows
  ghosts     tinted afterimages in world space

All images are float32 BGR in 0..1 (values above 1 are allowed until `to_u8`).
"""
from .core import *
from .timeline import *
from .camera import *
from .noise import *
from .slash import *
from .particles import *
from .light import *
from .ghosts import *
