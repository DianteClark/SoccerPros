#!/usr/bin/env python3
"""Recolour + compose the NES-remaster slot sheets for one player look.

    python3 recolor.py run out.png --look '{"jersey":"#d62828","jersey2":"#ffffff","pattern":"stripes",
        "sleeves":"short","shorts":"#ffffff","socks":"#d62828","boots":"#202028","skin":"tan",
        "hair_shape":"afro","hair":"black","headband":"#ffd400"}'

Compose order (all in slot space, then one recolour pass):
    body -> hair_<shape> (none for bald) -> headband_<shape> (if a headband colour is given)
         -> pattern_<p> (only where the composited pixel is jersey / jersey_s) -> recolour.
Only Pillow (+ stdlib) is needed.
"""
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STYLE = json.load(open(os.path.join(ROOT, "style_test.json")))
SLOTS = {k: tuple(v) for k, v in STYLE["slots"].items()}

# ------------------------------------------------------------------ presets (light, shade)
SKINS = {
    "pale":   ((255, 214, 178), (222, 150, 120)),
    "light":  ((246, 190, 140), (206, 128, 92)),
    "tan":    ((214, 150, 96), (168, 100, 60)),
    "brown":  ((160, 98, 58), (118, 64, 38)),
    "dark":   ((112, 66, 40), (76, 42, 28)),
}
HAIRS = {
    "black":  ((52, 44, 52), (28, 22, 32)),
    "dark":   ((92, 56, 32), (56, 32, 22)),
    "brown":  ((150, 92, 44), (100, 56, 30)),
    "blonde": ((246, 206, 96), (200, 146, 56)),
    "ginger": ((222, 110, 44), (160, 64, 30)),
    "grey":   ((196, 196, 204), (136, 136, 152)),
    "white":  ((240, 240, 236), (180, 180, 196)),
    "blue":   ((70, 130, 230), (40, 76, 160)),
    "pink":   ((246, 120, 190), (180, 70, 140)),
}


def hexrgb(c):
    if isinstance(c, (list, tuple)):
        return tuple(int(v) for v in c)
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def shade(rgb):
    """default shade tone for a main colour: darker, slightly cooler (NES-ish two-tone ramp)."""
    r, g, b = rgb
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    if lum > 200:  # whites / very light colours: cool grey-blue shade
        return (int(r * 0.74), int(g * 0.76), int(min(255, b * 0.82 + 14)))
    return (int(r * 0.62), int(g * 0.62), int(min(255, b * 0.68 + 18)))


def pair(v, presets=None):
    """v: preset name | '#rrggbb' | [r,g,b] | [[r,g,b],[r,g,b]] -> (light, shade)"""
    if presets and isinstance(v, str) and v in presets:
        return presets[v]
    if isinstance(v, (list, tuple)) and len(v) == 2 and isinstance(v[0], (list, tuple)):
        return hexrgb(v[0]), hexrgb(v[1])
    c = hexrgb(v)
    return c, shade(c)


DEFAULT_LOOK = {
    "jersey": "#2a6ee0", "jersey2": "#ffffff", "pattern": "plain", "sleeves": "short", "sleeve": None,
    "shorts": "#ffffff", "socks": "#2a6ee0", "boots": "#26242e", "skin": "light", "hair_shape": "short",
    "hair": "dark", "headband": None, "outline": None,
}


def palette(look):
    lk = dict(DEFAULT_LOOK, **look)
    pal = {}

    def put(slot, pr):
        pal[SLOTS[slot]] = pr[0]
        pal[SLOTS[slot + "_s"]] = pr[1]
    skin = pair(lk["skin"], SKINS)
    jersey = pair(lk["jersey"])
    sleeve = pair(lk["sleeve"] or lk["jersey"])
    put("skin", skin)
    put("hair", pair(lk["hair"], HAIRS))
    put("jersey", jersey)
    put("jersey2", pair(lk["jersey2"]))
    put("sleeve", sleeve)
    put("forearm", sleeve if lk["sleeves"] == "long" else skin)
    put("shorts", pair(lk["shorts"]))
    put("socks", pair(lk["socks"]))
    put("boots", pair(lk["boots"]))
    put("headband", pair(lk["headband"] or "#ffffff"))
    pal[SLOTS["outline"]] = hexrgb(lk["outline"]) if lk["outline"] else SLOTS["outline"]
    return pal, lk


def load(anim, name):
    p = os.path.join(ROOT, anim, name + ".png")
    return Image.open(p).convert("RGBA") if os.path.exists(p) else None


def compose_slots(anim, lk):
    """returns RGBA image still in slot colours"""
    img = load(anim, "body").copy()
    if lk["hair_shape"] != "bald":
        img.alpha_composite(load(anim, "hair_" + lk["hair_shape"]))
    if lk["headband"]:
        img.alpha_composite(load(anim, "headband_" + lk["hair_shape"]))
    if lk["pattern"] != "plain":
        pat = load(anim, "pattern_" + lk["pattern"])
        jer = {SLOTS["jersey"], SLOTS["jersey_s"]}
        px, pp = img.load(), pat.load()
        for y in range(img.height):
            for x in range(img.width):
                q = pp[x, y]
                if q[3] and px[x, y][:3] in jer and px[x, y][3] == 255:
                    px[x, y] = q
    return img


def recolour(img, pal):
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a == 255 and (r, g, b) in pal:
                px[x, y] = pal[(r, g, b)] + (255,)
    return out


def make(anim, look):
    pal, lk = palette(look)
    return recolour(compose_slots(anim, lk), pal)


def atlas(anim):
    return json.load(open(os.path.join(ROOT, anim, "atlas.json")))


def frame(sheet, at, d, f):
    fw, fh = at["frame_w"], at["frame_h"]
    r = at["dirs"].index(d)
    return sheet.crop((f * fw, r * fh, (f + 1) * fw, (r + 1) * fh))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    anim, out = sys.argv[1], sys.argv[2]
    look = {}
    if "--look" in sys.argv:
        v = sys.argv[sys.argv.index("--look") + 1]
        look = json.load(open(v)) if os.path.exists(v) else json.loads(v)
    make(anim, look).save(out)
    print("wrote", out)
