"""Tinted afterimages kept in world space (the violet ghosts the game leaves behind a moving or pose-cut
character).  They stay where the character WAS, so camera moves slide them correctly."""
import numpy as np
from .camera import draw_sprite

__all__ = ["Ghosts"]


class Ghosts:
    def __init__(self, tint, life=0.35, alpha=0.5, min_dist=14.0, every=0.03, cut_life=1.6):
        self.tint, self.life, self.alpha = np.asarray(tint, np.float32), life, alpha
        self.min_dist, self.every, self.cut_life = min_dist, every, cut_life
        self.items = []; self.last = None; self.last_drop = -1e9

    def feed(self, t, spr, x, y, flip=False):
        """Call once per frame with the character's current sprite and world position.  A ghost of the
        PREVIOUS state is dropped on a pose cut, or while moving (at most one per `every` seconds)."""
        L = self.last
        if L is not None:
            cut = L["spr"] is not spr
            moved = abs(x - L["x"]) + abs(y - L["y"]) > self.min_dist
            if cut or (moved and t - self.last_drop >= self.every):
                g = dict(L); g["cut"] = cut; self.items.append(g); self.last_drop = t
        self.last = dict(t=t, spr=spr, x=x, y=y, flip=flip)
        self.items = [g for g in self.items if t - g["t"] < self.life * (self.cut_life if g["cut"] else 1.0)]

    def draw(self, dst, cam, t):
        for g in self.items:
            life = self.life * (self.cut_life if g["cut"] else 1.0)
            u = (t - g["t"]) / life
            if u < 0 or u >= 1: continue
            draw_sprite(dst, g["spr"], cam, g["x"], g["y"], alpha=self.alpha * (1 - u) ** 1.3, flip=g["flip"],
                        tint=self.tint, tint_amt=0.92, scale=1 + 0.04 * u)
        return dst
