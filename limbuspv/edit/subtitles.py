"""Trilingual subtitle cards (full-frame transparent PNGs) and their on-screen windows.

Style (user decisions): text colour = Ishmael's hair orange #F6811B; thin fonts; line order CN / KR / EN
(as in the official PV reference); soft dark drop shadow + a blurred translucent dark band so the text
reads on the light 3-1 parchment page. Literary quotes show the ORIGINAL-language line in italics instead
of an English translation (entry flag `italic: true`).

`scale` renders the same layout at a multiple of 1920x1080 (2 -> native 4K cards, no upscaling).
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

DEFAULT_STYLE = {
    "colour": [246, 129, 27],
    "fonts": {"cn": ["C:/Windows/Fonts/msyh.ttc", 40], "kr": ["C:/Windows/Fonts/malgun.ttf", 38],
              "en": ["C:/Windows/Fonts/arial.ttf", 36], "en_italic": ["C:/Windows/Fonts/ariali.ttf", 36]},
    "y": {"cn": 896, "kr": 946, "en": 996},
    "band": {"top": 862, "bottom": 1030, "pad": 60, "radius": 40, "alpha": 120, "blur": 22},
    "shadow": {"alpha": 240, "stroke": 3, "blur": 2.5},
}


def _font(spec, scale):
    path, size = spec
    return ImageFont.truetype(path, int(size * scale))


def render_card(kr, cn, en, path, italic=False, scale=1, style=None):
    st = dict(DEFAULT_STYLE, **(style or {}))
    S = scale; W, H = 1920 * S, 1080 * S; cx = 960 * S
    f = {k: _font(v, S) for k, v in st["fonts"].items()}
    fe = f["en_italic"] if italic else f["en"]
    col = tuple(st["colour"])
    b = st["band"]; y = st["y"]; sh_ = st["shadow"]
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(band)
    wmax = max(bd.textlength(tx, font=ft) for tx, ft in ((cn, f["cn"]), (kr, f["kr"]), (en, fe)))
    bd.rounded_rectangle([cx - wmax / 2 - b["pad"] * S, b["top"] * S, cx + wmax / 2 + b["pad"] * S, b["bottom"] * S],
                         radius=b["radius"] * S, fill=(0, 0, 0, b["alpha"]))
    band = band.filter(ImageFilter.GaussianBlur(b["blur"] * S))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay); ds = ImageDraw.Draw(sh)
    for txt, ft, yy in ((cn, f["cn"], y["cn"]), (kr, f["kr"], y["kr"]), (en, fe, y["en"])):
        ds.text((cx + 1 * S, (yy + 2) * S), txt, font=ft, fill=(0, 0, 0, sh_["alpha"]), anchor="mm",
                stroke_width=sh_["stroke"] * S, stroke_fill=(0, 0, 0, 200))
        d.text((cx, yy * S), txt, font=ft, fill=col + (255,), anchor="mm")
    sh = sh.filter(ImageFilter.GaussianBlur(sh_["blur"] * S))
    band.alpha_composite(sh); band.alpha_composite(lay); band.save(path)
    return path


def render_all(subs, out_dir, scale=1, style=None):
    """subs: {key: {splits: [...], italic: bool, cards: [[KR, CN, EN], ...]}} -> {key: [png paths]}"""
    os.makedirs(out_dir, exist_ok=True); out = {}
    for k, e in subs.items():
        assert len(e.get("splits", [])) == len(e["cards"]) - 1, k
        out[k] = [render_card(*c, os.path.join(out_dir, f"{k}_{i}.png"), italic=e.get("italic", False),
                              scale=scale, style=style) for i, c in enumerate(e["cards"])]
    return out


def windows(sched, lengths, subs, total, card_dir, lead=0.05, tail=0.35, gap=0.05):
    """Subtitle on/off times: each voice line's cards split at `splits` (s from voice start); the last card
    stays `tail` s after the voice ends but never past the next line. -> [(t_on, t_off, png), ...]"""
    wins = []
    for i, (k, t0) in enumerate(sched):
        e = subs[k]; v0 = t0 + lead; vend = t0 + lengths[k]
        nxt = sched[i + 1][1] if i + 1 < len(sched) else total
        bounds = [v0] + [v0 + s for s in e.get("splits", [])] + [min(vend + tail, nxt - gap)]
        for j in range(len(e["cards"])):
            wins.append((round(bounds[j], 2), round(bounds[j + 1], 2), os.path.join(card_dir, f"{k}_{j}.png")))
    return wins
