#!/usr/bin/env python3
"""Compose + recolour an NES3 player look (numpy + Pillow).

    python3 recolor3.py powershot out.png --look '{"jersey":"#d8312c","pattern":"hoops","jersey2":"#ffffff",
        "skin":"dark","hair_shape":"afro","hair":"black","headband":"#ffd23c","sleeves":"long"}'

Order: body -> hair_<shape> -> headband_<shape> -> patterns/<p>_<hair> (only over jersey/jersey_s) -> recolour.
(fx.png and ball.png are literal colours and are drawn by the caller, see atlas.json.)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SLOTS = {k: tuple(v) for k, v in json.load(open(os.path.join(ROOT, "slots.json")))["slots"].items()}

SKINS = {
    "pale": ((255, 214, 178), (222, 150, 120)),
    "light": ((246, 190, 140), (206, 128, 92)),
    "tan": ((214, 150, 96), (168, 100, 60)),
    "brown": ((160, 98, 58), (118, 64, 38)),
    "dark": ((112, 66, 40), (76, 42, 28)),
}
HAIRS = {
    "black": ((52, 44, 52), (28, 22, 32)),
    "dark": ((92, 56, 32), (56, 32, 22)),
    "brown": ((150, 92, 44), (100, 56, 30)),
    "blonde": ((246, 206, 96), (200, 146, 56)),
    "ginger": ((222, 110, 44), (160, 64, 30)),
    "grey": ((196, 196, 204), (136, 136, 152)),
    "white": ((240, 240, 236), (180, 180, 196)),
}
DEFAULT = {"jersey": "#2a6ee0", "jersey2": "#ffffff", "pattern": "plain", "sleeves": "short", "sleeve": None,
           "shorts": "#ffffff", "socks": "#2a6ee0", "boots": "#26242e", "skin": "light", "hair_shape": "short",
           "hair": "dark", "headband": None, "gloves": "#f0e040", "card": "#ffd800", "flag": "#ffd800",
           "flag2": "#e02020"}


def hexrgb(c):
    if isinstance(c, (list, tuple)):
        return tuple(int(v) for v in c)
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def shade(rgb):
    r, g, b = rgb
    if 0.3 * r + 0.59 * g + 0.11 * b > 200:
        return (int(r * 0.74), int(g * 0.76), int(min(255, b * 0.82 + 14)))
    return (int(r * 0.62), int(g * 0.62), int(min(255, b * 0.68 + 18)))


def pair(v, presets=None):
    if presets and isinstance(v, str) and v in presets:
        return presets[v]
    c = hexrgb(v)
    return c, shade(c)


def palette(look):
    lk = dict(DEFAULT, **look)
    pal = {}

    def put(slot, pr):
        pal[SLOTS[slot]] = pr[0]
        pal[SLOTS[slot + "_s"]] = pr[1]
    skin = pair(lk["skin"], SKINS)
    sleeve = pair(lk["sleeve"] or lk["jersey"])
    put("skin", skin)
    put("hair", pair(lk["hair"], HAIRS))
    put("jersey", pair(lk["jersey"]))
    put("jersey2", pair(lk["jersey2"]))
    put("sleeve", sleeve)
    put("forearm", sleeve if lk["sleeves"] == "long" else skin)
    put("shorts", pair(lk["shorts"]))
    put("socks", pair(lk["socks"]))
    put("boots", pair(lk["boots"]))
    put("headband", pair(lk["headband"] or "#ffffff"))
    if "gloves" in SLOTS:
        put("gloves", pair(lk["gloves"] or "#f0e040"))
    if "card" in SLOTS:  # yellow / red card: set look["card"]
        c = hexrgb(lk["card"])
        put("card", (c, shade(c)))
    if "flag" in SLOTS:  # assistant's flag: two check colours
        put("flag", (hexrgb(lk["flag"]), hexrgb(lk["flag2"])))
    return pal, lk


def load(anim, name):
    p = os.path.join(ROOT, anim, name + ".png")
    return np.array(Image.open(p).convert("RGBA")) if os.path.exists(p) else None


def over(dst, src):
    m = src[:, :, 3] > 0
    dst[m] = src[m]


def make(anim, look):
    pal, lk = palette(look)
    img = load(anim, "body").copy()
    if lk["hair_shape"] != "bald":
        over(img, load(anim, "hair_" + lk["hair_shape"]))
    if lk["headband"]:
        over(img, load(anim, "headband_" + lk["hair_shape"]))
    if lk["pattern"] != "plain":
        pat = load(anim, "patterns/" + lk["pattern"] + "_" + lk["hair_shape"])
        jer = np.zeros(img.shape[:2], bool)
        for k in ("jersey", "jersey_s"):
            jer |= np.all(img[:, :, :3] == SLOTS[k], axis=2) & (img[:, :, 3] == 255)
        m = jer & (pat[:, :, 3] > 0)
        img[m] = pat[m]
    out = img.copy()
    for src, dst in pal.items():
        m = np.all(img[:, :, :3] == src, axis=2) & (img[:, :, 3] == 255)
        out[m, :3] = dst
    return Image.fromarray(out)


def atlas(anim):
    return json.load(open(os.path.join(ROOT, anim, "atlas.json")))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    look = {}
    if "--look" in sys.argv:
        v = sys.argv[sys.argv.index("--look") + 1]
        look = json.load(open(v)) if os.path.exists(v) else json.loads(v)
    make(sys.argv[1], look).save(sys.argv[2])
    print("wrote", sys.argv[2])
