#!/usr/bin/env python3
"""Batch S: per-arena stands / crowd / boards / flags / ambient -> assets/stadium/arenas/<arena>/

    python3 stands.py [arena ...]

Each arena folder mirrors assets/stadium: a stadium.json with the SAME slot table and the same 'files' entries
(crowd_{home,away}_{idle,cheer}[_night].png 4 x 128x68 tileable strips, ad_boards[_night].png 12 x 96x17,
corner_flag.png 4 x 14x26), so the renderer can point loadStadium() at assets/stadium/arenas/<arena>/ instead of
assets/stadium/. Files the arena doesn't redraw (dugout, floodlight, light_glow, track_* for 'stadium') are copied
unchanged so every folder is self-contained. Slot pixels (home/home2/away/away2/seat/board/board2) recolour exactly
like the originals; everything else is final colour. Deterministic.
"""
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ST = os.path.join(GAME, "assets", "stadium")
OUT = os.path.join(ST, "arenas")
META = json.load(open(os.path.join(ST, "stadium.json")))
SLOT = {k: tuple(v["rgb"]) for k, v in META["slots"].items()}
TONES = ["hi", "mid", "shade", "deep"]
FW, FH, NF = 128, 68, 4
OUTC = (24, 20, 34)

SKINS = [(255, 214, 170), (224, 172, 128), (198, 140, 96), (158, 112, 76), (112, 68, 40), (86, 48, 28)]
HAIRS = [(20, 16, 18), (68, 38, 22), (112, 68, 40), (214, 176, 98), (176, 64, 26), (200, 200, 200)]


def S(base, tone):
    return SLOT[f"{base}_{tone}"]


def darker(c, k=0.5, blue=14):
    return (int(c[0] * k), int(c[1] * k), min(255, int(c[2] * k + blue)))


# ---------------------------------------------------------------- crowd strip painter
class Strip:
    def __init__(self):
        self.a = np.zeros((FH, FW, 4), np.uint8)

    def px(self, x, y, c, a=255):
        if 0 <= y < FH:
            self.a[y, x % FW] = tuple(c[:3]) + (a,)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, c)


def fan(s, x, ys, side, rng, mood, f, style, seed):
    """one supporter seated with the seat top at row ys (x = left edge, 4 px wide)"""
    r = np.random.default_rng(seed)
    skin = SKINS[r.integers(len(SKINS))]
    hair = HAIRS[r.integers(len(HAIRS))]
    team = r.random() < style.get("team_share", 0.8)
    sec = r.random() < 0.25
    base = side + ("2" if sec else "")
    stand = 0
    arms = False
    if mood == "cheer":
        ph = (f + seed) % 4
        stand = 1 if ph in (1, 2) else 0
        arms = ph != 3 or r.random() < 0.5
    else:
        stand = 1 if ((seed + f) % 17 == 0) else 0
        arms = (seed + f) % 23 == 0
    y = ys - stand
    # shirt / coat
    if style.get("coats"):
        coat = [(40, 44, 58), (70, 50, 40), (30, 60, 70), (90, 30, 34), (52, 52, 52)][seed % 5]
        shirt = (coat, darker(coat, 0.75, 0))
    elif team:
        shirt = (S(base, "mid"), S(base, "shade"))
    else:
        light = style.get("light_clothes")
        pal = [(236, 236, 228), (226, 214, 180), (180, 210, 230), (240, 200, 150)] if light else \
              [(230, 230, 226), (70, 90, 140), (60, 60, 74), (150, 120, 80)]
        c = pal[seed % len(pal)]
        shirt = (c, darker(c, 0.8, 0))
    for yy in range(y - 3, y):
        for xx in range(4):
            s.px(x + xx, yy, shirt[1] if xx == 3 else shirt[0])
    if style.get("coats") and team:                      # team scarf across the neck
        for xx in range(4):
            s.px(x + xx, y - 3, S(base, "hi" if xx < 3 else "mid"))
    # head
    for yy in range(y - 6, y - 3):
        for xx in range(1, 4):
            s.px(x + xx, yy, skin if xx < 3 else darker(skin, 0.85, 0))
    hat = style.get("hats")
    if hat == "beanie" and r.random() < 0.7:
        hc = S(base, "hi") if team else (60, 60, 74)
        for xx in range(1, 4):
            s.px(x + xx, y - 6, hc)
            s.px(x + xx, y - 7, hc if xx == 2 else (0, 0, 0), 255 if xx == 2 else 0)
    elif hat == "sun" and r.random() < 0.55:
        for xx in range(0, 5):
            s.px(x + xx, y - 6, (214, 190, 120))
        for xx in range(1, 4):
            s.px(x + xx, y - 7, (230, 206, 136))
    else:
        for xx in range(1, 4):
            s.px(x + xx, y - 6, hair)
    if arms:
        for k in (1, 2):
            s.px(x - 1, y - 3 - k, skin)
            s.px(x + 4, y - 3 - k, skin)
        if mood == "cheer" and team and seed % 5 == 0:   # scarf held up between the hands
            for xx in range(-1, 5):
                s.px(x + xx, y - 6, S(base, "hi") if (xx + f) % 2 else S(base, "mid"))


def crowd(style, side, mood, night=False):
    sheet = np.zeros((FH, FW * NF, 4), np.uint8)
    for f in range(NF):
        s = Strip()
        style["backdrop"](s, f)
        tiers = style["tiers"]
        for ti, ys in enumerate(tiers):
            style["tier"](s, ys, ti)
            dens = style["density"]
            x = 1
            k = 0
            while x < FW:
                seed = ti * 101 + k * 7 + (0 if side == "home" else 5000)
                rng = np.random.default_rng(seed)
                if rng.random() < dens:
                    fan(s, x, ys, side, rng, mood, f, style, seed)
                x += style.get("spacing", 6)
                k += 1
        if style.get("front"):
            style["front"](s, f)
        a = s.a
        if night:
            a = night_ify(a, f, mood, style)
        sheet[:, f * FW:(f + 1) * FW] = a
    return sheet


def night_ify(a, f, mood, style):
    a = a.copy()
    slot_rgb = {v: k for k, v in SLOT.items()}
    H, W = a.shape[:2]
    for y in range(H):
        for x in range(W):
            if a[y, x, 3] == 0:
                continue
            c = tuple(int(v) for v in a[y, x, :3])
            if c in slot_rgb:
                b, t = slot_rgb[c].rsplit("_", 1)
                a[y, x, :3] = S(b, TONES[min(3, TONES.index(t) + 1)])
            else:
                a[y, x, :3] = darker(c, 0.42, 18)
    rng = np.random.default_rng(99 + f)
    n = 26 if mood == "cheer" else 8
    for _ in range(n):
        x, y = rng.integers(0, W), rng.integers(4, H - 4)
        if a[y, x, 3]:
            a[y, x, :3] = (255, 255, 230) if rng.random() < 0.7 else (255, 255, 255)
            if mood == "cheer" and rng.random() < 0.25:            # camera flash cross
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= x + dx < W and 0 <= y + dy < H:
                        a[y + dy, x + dx, :3] = (255, 255, 255)
    return a


# ---------------------------------------------------------------- arena styles
def tiers_std(n, top=10, pitch=10):
    return [top + pitch * i for i in range(n)]


def st_stadium():
    wall, step, rail = (70, 72, 88), (108, 110, 124), (132, 134, 146)

    def backdrop(s, f):
        s.rect(0, 0, FW, FH, wall)
        s.rect(0, 0, FW, 2, (40, 42, 54))

    def tier(s, ys, ti):
        s.rect(0, ys - 8, FW, 1, step)
        s.rect(0, ys - 7, FW, 1, (84, 86, 100))
        for x in range(1, FW, 6):
            s.rect(x, ys, 4, 1, S("seat", "hi"))
            s.rect(x, ys + 1, 4, 1, S("seat", "shade"))
        s.rect(0, ys + 1, FW, 1, rail) if ti == 0 else None

    def front(s, f):
        s.rect(0, FH - 3, FW, 1, rail)
        s.rect(0, FH - 2, FW, 2, (40, 42, 54))
        for x in range(0, FW, 32):                       # premium: glass VIP box fronts on the top tier
            s.rect(x + 4, 1, 20, 1, (150, 200, 230))
    return dict(backdrop=backdrop, tier=tier, front=front, tiers=tiers_std(6, 12, 10), density=0.92, team_share=0.85)


def st_park():
    sky, wood, wood_s, plank = (120, 180, 230), (140, 96, 56), (112, 68, 40), (170, 124, 78)

    def backdrop(s, f):
        s.rect(0, 0, FW, FH, (78, 150, 60))                # grass bank
        s.rect(0, 0, FW, 22, sky)
        for i, (cx, r) in enumerate(((12, 9), (36, 12), (64, 8), (88, 13), (114, 10))):   # trees, swaying
            sway = (1 if (f + i) % 4 in (1, 2) else 0)
            for y in range(0, 22):
                for x in range(-r, r + 1):
                    if (x / r) ** 2 + ((y - 12) / 11.0) ** 2 < 1:
                        c = (46, 110, 46) if (x + y + i) % 5 else (70, 140, 60)
                        if x > r * 0.4:
                            c = (36, 90, 40)
                        s.px(cx + x + (sway if y < 8 else 0), y, c)
            s.rect(cx - 1, 18, 2, 5, (90, 60, 36))
        s.rect(0, 22, FW, 30, (78, 150, 60))
        s.rect(20, 26, 88, 26, wood)                       # the small wooden stand
        s.rect(18, 24, 92, 2, (60, 40, 24))                # roof edge
        for x in range(20, 108, 22):
            s.rect(x, 26, 1, 26, wood_s)

    def tier(s, ys, ti):
        s.rect(20, ys, 88, 1, plank)
        s.rect(20, ys + 1, 88, 1, wood_s)

    def front(s, f):
        for x in range(0, FW, 4):                          # white picket fence
            s.rect(x, 56, 2, 9, (236, 236, 228))
            s.px(x, 55, (236, 236, 228))
            s.rect(x + 2, 56, 2, 9, (0, 0, 0)) if False else None
        s.rect(0, 59, FW, 1, (200, 200, 196))
        s.rect(0, 65, FW, 3, (64, 130, 52))
    style = dict(backdrop=backdrop, tier=tier, front=front, tiers=[34, 42, 50], density=0.42, team_share=0.7, spacing=7)
    orig = fan

    def lim(s, x, ys, *a, **k):                            # only inside the stand
        if 20 <= x <= 103:
            orig(s, x, ys, *a, **k)
    style["fan_fn"] = lim
    return style


def st_turf():
    wall = (44, 48, 56)

    def backdrop(s, f):
        s.rect(0, 0, FW, FH, wall)
        s.rect(0, 0, FW, 6, (28, 30, 36))
        for x in range(0, FW, 16):                         # floodlight posts
            s.rect(x + 7, 0, 1, 6, (120, 124, 132))

    def tier(s, ys, ti):
        s.rect(0, ys - 7, FW, 1, (150, 156, 166))           # aluminium bleachers
        s.rect(0, ys, FW, 1, (186, 192, 200))
        s.rect(0, ys + 1, FW, 1, (120, 126, 136))

    def front(s, f):
        for y in range(FH):                                 # chain-link cage across the whole front
            for x in range(FW):
                if (x + y) % 6 == 0 or (x - y) % 6 == 0:
                    if s.a[y, x, 3] == 0 or (x + y) % 2 == 0:
                        s.px(x, y, (150, 156, 160), 230)
        for x in range(0, FW, 32):
            s.rect(x, 0, 2, FH, (96, 100, 108))
        s.rect(0, FH - 3, FW, 3, (34, 120, 60))
    return dict(backdrop=backdrop, tier=tier, front=front, tiers=[22, 32, 42, 52], density=0.4, team_share=0.75)


def st_desert():
    conc, conc_s = (222, 204, 168), (196, 176, 138)

    def backdrop(s, f):
        s.rect(0, 0, FW, FH, conc)
        for x in range(0, FW, 32):                          # white shade sails with their shadow below
            for k in range(14):
                s.rect(x + k, k // 2, 32 - 2 * k if 32 - 2 * k > 0 else 0, 1, (250, 250, 244) if k < 6 else (236, 232, 222))
            s.rect(x, 8, 32, 10, (186, 166, 128))
            s.rect(x + 15, 0, 2, 20, (160, 150, 130))

    def tier(s, ys, ti):
        s.rect(0, ys - 8, FW, 1, (240, 228, 200))
        s.rect(0, ys - 7, FW, 1, conc_s)
        for x in range(1, FW, 6):
            s.rect(x, ys, 4, 1, S("seat", "hi"))
            s.rect(x, ys + 1, 4, 1, S("seat", "shade"))

    def front(s, f):
        s.rect(0, FH - 2, FW, 2, (170, 150, 114))
    return dict(backdrop=backdrop, tier=tier, front=front, tiers=tiers_std(5, 22, 10), density=0.75, team_share=0.55,
                light_clothes=True, hats="sun")


def st_alpine():
    def backdrop(s, f):
        s.rect(0, 0, FW, FH, (90, 96, 110))
        s.rect(0, 0, FW, 16, (170, 200, 232))
        for x in range(FW):                                 # mountains (tileable profile)
            h = int(7 + 5 * math.sin(x * 2 * math.pi / 64) + 3 * math.sin(x * 2 * math.pi / 32 + 1))
            for y in range(16 - h, 16):
                s.px(x, y, (250, 252, 255) if y < 16 - h + 3 else (120, 136, 160))
        for i, cx in enumerate(range(4, FW, 12)):           # pines
            for y in range(10):
                w = y // 2
                for x in range(-w, w + 1):
                    s.px(cx + x, 8 + y, (30, 70, 50) if x <= 0 else (22, 54, 40))
            s.px(cx, 8, (250, 252, 255))
        s.rect(0, 18, FW, 1, (250, 252, 255))

    def tier(s, ys, ti):
        s.rect(0, ys - 8, FW, 1, (250, 252, 255))           # snow on the terrace step
        s.rect(0, ys - 7, FW, 1, (220, 228, 240))
        s.rect(0, ys, FW, 1, (150, 156, 170))
        s.rect(0, ys + 1, FW, 1, (110, 116, 130))
        for x in range(3, FW, 11):
            s.px(x, ys - 8, (200, 210, 226))

    def front(s, f):
        s.rect(0, FH - 3, FW, 1, (250, 252, 255))
        s.rect(0, FH - 2, FW, 2, (60, 64, 76))
    return dict(backdrop=backdrop, tier=tier, front=front, tiers=tiers_std(4, 30, 10), density=0.85, team_share=0.8,
                coats=True, hats="beanie", spacing=5)


def st_dome():
    def backdrop(s, f):
        s.rect(0, 0, FW, FH, (46, 48, 60))
        s.rect(0, 0, FW, 8, (24, 24, 32))                    # roof trusses with lamps
        for x in range(0, FW, 8):
            s.px(x, 3 + (x // 8) % 2, (90, 94, 110))
            s.px(x + 4, 4, (90, 94, 110))
        for x in range(6, FW, 32):
            s.rect(x, 6, 4, 2, (255, 250, 220))
        # LED ribbon board between the tiers (scrolls per frame)
        s.rect(0, 30, FW, 4, (14, 14, 20))
        for x in range(FW):
            if ((x + f * 8) // 4) % 3 == 0:
                s.px(x, 31, S("board", "hi"))
                s.px(x, 32, S("board", "mid"))
            elif ((x + f * 8) // 4) % 3 == 1:
                s.px(x, 31, S("board2", "hi"))
                s.px(x, 32, S("board2", "mid"))

    def tier(s, ys, ti):
        s.rect(0, ys - 8, FW, 1, (78, 82, 100))
        for x in range(1, FW, 6):
            s.rect(x, ys, 4, 1, S("seat", "hi"))
            s.rect(x, ys + 1, 4, 1, S("seat", "shade"))

    def front(s, f):
        s.rect(0, FH - 2, FW, 2, (14, 14, 20))
        for x in range(FW):
            if ((x - f * 8) // 4) % 2 == 0:
                s.px(x, FH - 2, S("board", "hi"))
    return dict(backdrop=backdrop, tier=tier, front=front, tiers=[18, 26, 44, 52, 60], density=0.9, team_share=0.85)


STYLES = {"stadium": st_stadium, "park": st_park, "turf": st_turf, "desert": st_desert, "alpine": st_alpine,
          "dome": st_dome}


# ---------------------------------------------------------------- ad boards
FONT = {
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110", "E": "111100110100111",
    "F": "111100110100100", "G": "011100101101011", "H": "101101111101101", "I": "111010010010111", "J": "001001001101010",
    "K": "101101110101101", "L": "100100100100111", "M": "101111111101101", "N": "110101101101101", "O": "010101101101010",
    "P": "110101110100100", "Q": "010101101111011", "R": "110101110101101", "S": "011100010001110", "T": "111010010010010",
    "U": "101101101101111", "V": "101101101101010", "W": "101101111111101", "X": "101101010101101", "Y": "101101010010010",
    "Z": "111001010100111", "'": "010010000000000", " ": "000000000000000", "0": "111101101101111", "1": "010110010010111",
    "2": "110001010100111", "3": "110001010001110", "4": "101101111001001", "5": "111100110001110", "6": "011100111101111",
    "7": "111001010010010", "8": "111101111101111", "9": "111101111001110", "-": "000000111000000", "&": "010101010101011"}

WORDS = {
    "stadium": ["GOLAZO", "PIXEL COLA", "KICKS", "NET BANK", "TURBO", "STRIKER", "VOLT", "SUPERSUB", "OFFSIDE AIR",
                "NUTMEG", "TOP BINS", "CLEAN SHEET"],
    "park": ["JOE'S PIES", "TOWN FC", "BOB & SONS", "BAKERY", "THE PLOUGH", "TAXIS", "ROSE GARAGE", "HARDWARE",
             "FISH & CHIPS", "MILK BAR", "VETS", "COUNCIL"],
    "turf": ["5-A-SIDE", "CAGE FC", "GRIP SOX", "ENERGY", "BOOK NOW", "4G ARENA", "SHIN PADS", "PIXEL COLA", "SKILLZ",
             "NIGHTS", "LEAGUE", "TURF CO"],
    "desert": ["OASIS", "SUN COLA", "DUNE AIR", "MIRAGE", "CAMEL", "SOLAR", "SANDSTORM", "PIXEL COLA", "GOLAZO",
               "HEATWAVE", "PALMS", "SPF 50"],
    "alpine": ["SKI PASS", "COCOA", "PEAK BANK", "GLACIER", "FONDUE", "SNOWCAT", "WOOL CO", "PIXEL COLA", "SUMMIT",
               "AVALANCHE", "CHALET", "ICE TEA"],
    "dome": ["GOLAZO", "PIXEL COLA", "NET BANK", "VOLT", "TURBO", "DOME TV", "STRIKER", "TOP BINS", "SUPERSUB",
             "HYPER", "NUTMEG", "CLEAN SHEET"]}


def text(a, word, x0, y0, col, shade):
    x = x0
    pts = []
    for ch in word:
        g = FONT.get(ch, FONT[" "])
        for r in range(5):
            for c in range(3):
                if g[r * 3 + c] == "1":
                    pts.append((x + c, y0 + r))
        x += 4
    on = set(pts)
    for (px_, py_) in pts:                              # drop shadow first, letters on top
        q = (px_ + 1, py_ + 1)
        if q not in on and q[1] < a.shape[0] and q[0] < a.shape[1]:
            a[q[1], q[0]] = shade + (255,)
    for (px_, py_) in pts:
        a[py_, px_] = col + (255,)


def boards(arena, night=False):
    BW, BH = 96, 17
    words = WORDS[arena]
    out = np.zeros((BH * 12, BW, 4), np.uint8)
    for i, w in enumerate(words):
        a = np.zeros((BH, BW, 4), np.uint8)
        if arena == "park":
            bg, fr_ = ((236, 230, 210) if i % 2 else (S("board", "mid"))), (112, 68, 40)
            a[:, :] = bg + (255,)
            a[0, :] = a[-1, :] = a[:, 0] = a[:, -1] = fr_ + (255,)
            for y in range(1, BH - 1, 4):
                a[y, 1:-1, :3] = [min(255, int(v * 0.94)) for v in bg]
            fg = S("board2", "mid") if i % 2 == 0 else (60, 40, 30)
            sh = (90, 60, 40)
        else:
            a[:, :] = S("board", "mid") + (255,)
            a[:2, :] = S("board", "hi") + (255,)
            a[-3:, :] = S("board", "shade") + (255,)
            a[-1, :] = S("board", "deep") + (255,)
            fg, sh = S("board2", "hi"), S("board2", "deep")
            if arena == "desert":                       # sun-faded: lighter, a pale bleach band
                a[2:5, :, :3] = np.minimum(255, a[2:5, :, :3].astype(int) + 0).astype(np.uint8)
                a[:, ::7, :3] = S("board", "hi")
            if arena == "alpine":                       # snow along the top
                a[0, :] = (250, 252, 255, 255)
                for x in range(0, BW, 5):
                    a[1, x:x + 2] = (250, 252, 255, 255)
            if arena == "turf":                         # padded banner: stitched edges
                a[1, ::3] = (250, 250, 250, 255)
                a[-2, ::3] = (250, 250, 250, 255)
        tw = len(w) * 4 - 1
        text(a, w, max(1, (BW - tw) // 2), 6, fg, sh)
        if night:
            if arena == "park":                         # unlit wooden boards: just darker
                a[:, :, :3] = (a[:, :, :3] * 0.45).astype(np.uint8)
            else:                                       # LED: dark background, glowing text
                bgm = np.all(a[:, :, :3] == S("board", "mid"), axis=2)
                a[bgm] = (14, 14, 22, 255)
        out[i * BH:(i + 1) * BH] = a
    return out


def corner_flag(arena):
    W, H = 14, 26
    sheet = np.zeros((H, W * 4, 4), np.uint8)
    for f in range(4):
        a = np.zeros((H, W, 4), np.uint8)
        pole = {"park": (220, 200, 140), "turf": (250, 220, 40), "desert": (240, 240, 236), "alpine": (250, 250, 250),
                "dome": (240, 240, 240), "stadium": (240, 240, 240)}[arena]
        bend = 1 if (arena == "turf" and f in (1, 2)) else 0
        for y in range(4, 25):
            x = 3 + (bend if y < 10 else 0)
            a[y, x] = (pole if (y // 3) % 2 or arena in ("park",) else (40, 40, 48)) + (255,)
        a[24, 2:5] = (60, 60, 60, 255)
        wave = [0, 1, 2, 1][f]
        for y in range(4, 10):
            for x in range(4, 11 - abs(y - 7) // 2):
                xx = x + bend
                yy = y + (1 if (x + wave) % 4 == 0 else 0)
                if yy < H and xx < W:
                    a[yy, xx] = S("home", "mid" if x < 9 else "shade") + (255,)
        if arena == "alpine":
            a[3, 2:5] = (250, 252, 255, 255)
        sheet[:, f * W:(f + 1) * W] = a
    return sheet


# ---------------------------------------------------------------- ambient props
def ambient(arena, d):
    files = {}
    if arena == "park":                                  # falling leaves, tileable 128x128, 8 frames
        S_, N = 128, 8
        rng = np.random.default_rng(5)
        leaves = [(rng.integers(0, S_), rng.integers(0, S_), rng.integers(3), rng.random() * 6.28) for _ in range(14)]
        sheet = np.zeros((S_, S_ * N, 4), np.uint8)
        cols = [((204, 120, 40), (150, 80, 30)), ((220, 180, 60), (170, 130, 40)), ((150, 60, 30), (100, 40, 20))]
        for f in range(N):
            for (x, y, c, ph) in leaves:
                yy = (y + f * (S_ // N)) % S_
                xx = (x + int(round(3 * math.sin(ph + f * 2 * math.pi / N)))) % S_
                flip = (f + int(ph)) % 2
                for dx, dy in ((0, 0), (1, 0), (0, 1)) if flip else ((0, 0), (1, 0), (1, 1)):
                    sheet[(yy + dy) % S_, f * S_ + (xx + dx) % S_] = cols[c][dy] + (255,)
        Image.fromarray(sheet).save(os.path.join(d, "ambient_leaves.png"))
        files["ambient_leaves.png"] = {"kind": "ambient_overlay", "frames": N, "frame_w": S_, "frame_h": S_, "ms": 120,
                                       "tileable": True, "note": "falling leaves over the pitch (screen space, final colours); "
                                       "loop seamlessly without scrolling"}
    if arena == "dome":
        W, H, N = 96, 96, 6                              # roof light beam (draw with 'lighter' from the roof lamps)
        sheet = np.zeros((H, W * N, 4), np.uint8)
        for f in range(N):
            flick = 1.0 - 0.12 * ((f * 37) % 5) / 4
            for y in range(H):
                half = 6 + y * 0.35
                for x in range(W):
                    dx = abs(x - W / 2)
                    if dx < half:
                        a_ = int(46 * flick * (1 - y / H) * (1 - dx / half))
                        if (x + y + f) % 2 == 0 or dx < half * 0.5:
                            sheet[y, f * W + x] = (255, 250, 220, a_)
        Image.fromarray(sheet).save(os.path.join(d, "ambient_beam.png"))
        files["ambient_beam.png"] = {"kind": "ambient_light", "frames": N, "frame_w": W, "frame_h": H, "ms": 140,
                                     "anchor": [48, 0], "note": "soft cone of light from a roof lamp down onto the pitch; "
                                     "draw with globalCompositeOperation 'lighter', a few along each touchline"}
        W, H, N = 16, 24, 8                              # steam vent puffs (pitch-side heating vents)
        sheet = np.zeros((H, W * N, 4), np.uint8)
        for f in range(N):
            for i in range(3):
                t = (f + i * 3) % N
                cy, cx, r = H - 3 - t * 2.4, 8 + math.sin(t + i) * 2, 1.5 + t * 0.45
                for y in range(H):
                    for x in range(W):
                        if ((x - cx) / r) ** 2 + ((y - cy) / r) ** 2 < 1:
                            a_ = int(170 * (1 - t / N))
                            if a_ > sheet[y, f * W + x, 3]:
                                sheet[y, f * W + x] = (236, 240, 246, a_)
        Image.fromarray(sheet).save(os.path.join(d, "ambient_steam.png"))
        files["ambient_steam.png"] = {"kind": "ambient_sprite", "frames": N, "frame_w": W, "frame_h": H, "ms": 110,
                                      "anchor": [8, 23], "note": "steam from a pitch-side vent (loop); place a few along the "
                                      "track edge"}
    return files


# ---------------------------------------------------------------- build
def build(arena):
    d = os.path.join(OUT, arena)
    os.makedirs(d, exist_ok=True)
    style = STYLES[arena]()
    if "fan_fn" in style:
        global fan
        keep = fan
        fan = style["fan_fn"]
    files = {}
    nights = arena != "dome"
    for side in ("home", "away"):
        for mood in ("idle", "cheer"):
            for night in ((False, True) if nights else (False,)):
                nm = f"crowd_{side}_{mood}{'_night' if night else ''}.png"
                Image.fromarray(crowd(style, side, mood, night)).save(os.path.join(d, nm))
                files[nm] = json.loads(json.dumps(META["files"][nm]))
    if "fan_fn" in style:
        fan = keep
    Image.fromarray(boards(arena)).save(os.path.join(d, "ad_boards.png"))
    files["ad_boards.png"] = dict(META["files"]["ad_boards.png"], words=WORDS[arena])
    if nights:
        Image.fromarray(boards(arena, True)).save(os.path.join(d, "ad_boards_night.png"))
        files["ad_boards_night.png"] = dict(META["files"]["ad_boards_night.png"])
    Image.fromarray(corner_flag(arena)).save(os.path.join(d, "corner_flag.png"))
    files["corner_flag.png"] = dict(META["files"]["corner_flag.png"])
    keep_files = ["dugout.png", "floodlight.png", "light_glow.png"] + (["track_h.png", "track_v.png", "track_corner.png"]
                                                                      if arena == "stadium" else [])
    for k in keep_files:
        shutil.copyfile(os.path.join(ST, k), os.path.join(d, k))
        files[k] = META["files"][k]
    files.update(ambient(arena, d))
    meta = {"slots": META["slots"], "note": META["note"], "files": files, "defaults": META["defaults"],
            "arena": arena, "night_variants": nights,
            "arena_note": {"stadium": "premium bowl: six full tiers, VIP glass boxes, running track",
                           "park": "small-town ground: trees, one low wooden stand with a sparse crowd, picket fence, "
                                   "hand-painted boards, no track",
                           "turf": "compact 4G venue: aluminium bleachers behind a chain-link cage, small crowd, padded "
                                   "banners, no track",
                           "desert": "sun-bleached concrete bowl under white shade sails, crowd in light clothes and sun "
                                     "hats, faded boards",
                           "alpine": "snowy terraces under mountains and pines, crowd in coats with team scarves and "
                                     "beanies, snow-capped boards and flags",
                           "dome": "indoor: tiered seating under a lit roof truss, scrolling LED ribbon board (board "
                                   "slots), no sky, no night variant"}[arena]}
    json.dump(meta, open(os.path.join(d, "stadium.json"), "w"), indent=1)
    print(arena, len(files), "files")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for a in (sys.argv[1:] or STYLES):
        build(a)
    json.dump({"note": "Per-arena stands; each folder is a drop-in replacement for assets/stadium (same stadium.json "
                       "format). Pair with assets/pitch/arenas: stadium->lush_stripes, park->worn_park, "
                       "turf->artificial_turf, desert->desert_heat, alpine->snow, dome->dome.",
               "arenas": sorted(n for n in os.listdir(OUT) if os.path.isdir(os.path.join(OUT, n))),
               "pitch_pairs": {"stadium": "lush_stripes", "park": "worn_park", "turf": "artificial_turf",
                               "desert": "desert_heat", "alpine": "snow", "dome": "dome"}},
              open(os.path.join(OUT, "arenas.json"), "w"), indent=1)
