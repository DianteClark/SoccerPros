#!/usr/bin/env python3
"""Batch P FX: SSS aura layers, the fire-trail ball FX, and the EGO! / AWAKENING! / SSS title cards.

    python3 fx_sss.py        -> ../fx_sss/*.png + ../fx_sss/fx_sss.json

Formats match the existing assets so they can be dropped in:
  * aura_sss_back.png / aura_sss_front.png: 72x88 cells, 8 frames, origin [36,76], like assets/fx aura_*  (fx.json
    'auras'). Flames use the fx.json slot-A ramp (recolourable to any type ramp); the prismatic sparkles are final
    colours. aura_sss_*_gold.png = pre-baked white-gold.
  * card_ego.png / card_awakening.png: title cards like assets/ui card_*.png (goal_card.json 'cards'): 8 frames,
    pop-in 0-4, shine 5-7, team / team2 slot colours.
  * card_tier_sss.png: tier stamp like card_tier_s.png (fixed colours), three shields.
  * ball_fire.png: 8 rows (E,SE,S,SW,W,NW,N,NE = the ball's direction of travel) x 6 frames, 56x40 cells, the ball
    centre at [28,20]; final colours. Loop it on the engine's ball after the sss_field_shot release.
"""
import colorsys
import json
import math
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "fx_sss")
GAME = os.path.dirname(os.path.dirname(ROOT))           # repo root (read-only use: existing card / fx metadata)

FXJ = json.load(open(os.path.join(GAME, "assets", "fx", "fx.json")))
CARDJ = json.load(open(os.path.join(GAME, "assets", "ui", "goal_card.json")))
SA = {k: tuple(v) for k, v in FXJ["slots"]["A"].items()}           # hi / mid / shade / deep
GOLD = {"hi": (255, 252, 226), "mid": (255, 220, 96), "shade": (232, 156, 40), "deep": (150, 84, 22)}
OUTC = (16, 12, 24)
DIRS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]


def prism(i, f, light=0.62):
    r, g, b = colorsys.hls_to_rgb(((i * 0.17 + f / 8.0) % 1.0), light, 1.0)
    return int(r * 255), int(g * 255), int(b * 255)


# ---------------------------------------------------------------- aura layers
def aura():
    W, H, OX, OY, N = 72, 88, 36, 76, 8
    back = Image.new("RGBA", (W * N, H))
    front = Image.new("RGBA", (W * N, H))
    for f in range(N):
        b = np.zeros((H, W, 4), np.uint8)
        fr_ = np.zeros((H, W, 4), np.uint8)
        # flame tongues behind the body: a tall rounded column that flickers, banded by height
        for x in range(OX - 16, OX + 17):
            u = (x - OX) / 16.0
            base = 34 * max(0.0, 1 - u * u) ** 0.6
            tongue = 7 * math.sin(x * 0.85 + f * 2 * math.pi / N) + 4 * math.sin(x * 0.37 - f * 2 * math.pi / N * 2)
            h = int(max(0, base + tongue))
            for k in range(h):
                y = OY - 1 - k
                frac = k / max(1, h)
                tone = "deep" if frac < 0.25 else "shade" if frac < 0.55 else "mid" if frac < 0.85 else "hi"
                # hollow core (the player covers it anyway) and a ragged edge
                if abs(u) < 0.55 and 4 < k < h - 5:
                    continue
                if (x + k + f) % 7 == 0 and frac > 0.6:
                    continue
                b[y, x] = SA[tone] + (255,)
        # 1 px outline round the flames for the NES look
        m = b[:, :, 3] > 0
        p = np.pad(m, 1)
        ring = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~m
        b[ring] = OUTC + (255,)
        # prismatic sparkles drifting up (final colours)
        for i in range(7):
            ph = ((f / N) + i / 7.0) % 1.0
            x = OX - 15 + (i * 11) % 31
            y = int(OY - 6 - ph * 50)
            c = prism(i, f)
            for dx, dy in ((0, 0), (0, 1)):
                if 0 <= y + dy < H:
                    b[y + dy, x + dx] = c + (255,)
        # front: lower half of a ground ring + rising motes + two 4-point stars
        for k in range(64):
            t = math.pi * k / 63
            x = int(round(OX + math.cos(t) * 15))
            y = int(round(OY + math.sin(t) * 4))
            fr_[y, x] = (SA["hi"] if k % 4 else SA["mid"]) + (255,)
        for i in range(5):
            ph = ((f / N) * 1.3 + i / 5.0) % 1.0
            x = OX - 12 + (i * 7) % 25
            y = int(OY - 2 - ph * 40)
            fr_[y, x] = prism(i + 3, f, 0.75) + (255,)
        for i, (sx_, sy_) in enumerate(((OX - 13, OY - 36), (OX + 12, OY - 24))):
            if (f + i * 3) % 4 < 2:
                c = (255, 255, 255)
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    fr_[sy_ + dy, sx_ + dx] = c + (255,)
                for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                    fr_[sy_ + dy, sx_ + dx] = prism(i, f, 0.7) + (255,)
        back.paste(Image.fromarray(b), (f * W, 0))
        front.paste(Image.fromarray(fr_), (f * W, 0))
    back.save(os.path.join(OUT, "aura_sss_back.png"))
    front.save(os.path.join(OUT, "aura_sss_front.png"))
    for nm, im in (("back", back), ("front", front)):     # pre-baked white-gold
        a = np.array(im)
        for t in SA:
            msk = np.all(a[:, :, :3] == SA[t], axis=2)
            a[msk, :3] = GOLD[t]
        Image.fromarray(a).save(os.path.join(OUT, f"aura_sss_{nm}_gold.png"))
    return {"back": "aura_sss_back.png", "front": "aura_sss_front.png", "prebaked_gold": ["aura_sss_back_gold.png",
            "aura_sss_front_gold.png"], "frame_w": W, "frame_h": H, "frames": N, "durations": [70] * N, "loop": True,
            "origin": [OX, OY], "recolour": "fx.json slot A ramp (hi/mid/shade/deep); sparkles are final colours",
            "draw": "back layer before the player sprite, front layer after it (same as aura_s)"}


# ---------------------------------------------------------------- fire-trail ball FX
def ball_fire():
    W, H, CX, CY, N = 56, 40, 28, 20, 6
    pal = [(255, 255, 240), (255, 240, 120), (255, 180, 40), (240, 96, 24), (170, 40, 20), (90, 20, 20)]
    sheet = Image.new("RGBA", (W * N, H * 8))
    for r, d in enumerate(DIRS):
        a = math.radians(r * 45)
        vx, vy = math.cos(a), math.sin(a) * 0.75
        n_ = math.hypot(vx, vy)
        vx, vy = vx / n_, vy / n_
        px_, py_ = -vy, vx
        for f in range(N):
            im = np.zeros((H, W, 4), np.uint8)
            for t in range(2, 26):
                wid = max(0.0, 5.6 * (1 - t / 26.0)) + 1.0
                wob = math.sin(t * 0.9 - f * 2 * math.pi / N) * (t / 26.0) * 2.2
                for sgn in np.arange(-wid, wid + 0.01, 0.5):
                    x = int(round(CX - vx * t + px_ * (sgn + wob)))
                    y = int(round(CY - vy * t + py_ * (sgn + wob)))
                    if 0 <= x < W and 0 <= y < H:
                        core = abs(sgn) / (wid + 0.01)
                        k = min(5, int((t / 26.0) * 4 + core * 2))
                        if (t + f + int(sgn * 2)) % 9 == 0 and t > 12:
                            continue
                        cur = tuple(int(v) for v in im[y, x, :3])
                        if im[y, x, 3] == 0 or (cur in pal and k < pal.index(cur)):   # brighter wins
                            im[y, x] = pal[k] + (255,)
            # embers
            for i in range(4):
                t = 8 + ((f * 5 + i * 7) % 20)
                x = int(round(CX - vx * t + px_ * ((i % 2) * 2 - 1) * (3 + i)))
                y = int(round(CY - vy * t + py_ * ((i % 2) * 2 - 1) * (3 + i)))
                if 0 <= x < W and 0 <= y < H:
                    im[y, x] = (255, 200, 60, 255)
            m = im[:, :, 3] > 0
            p = np.pad(m, 1)
            ring = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~m
            im[ring] = OUTC + (200,)
            # keep the ball's own spot clear (the engine draws the ball there)
            im[CY - 3:CY + 4, CX - 3:CX + 4] = 0
            sheet.paste(Image.fromarray(im), (f * W, r * H))
    sheet.save(os.path.join(OUT, "ball_fire.png"))
    return {"file": "ball_fire.png", "frame_w": W, "frame_h": H, "frames": N, "durations": [50] * N, "loop": True,
            "rows": DIRS, "anchor": [CX, CY],
            "draw": "row = the ball's direction of travel; centre [28,20] on the ball, draw UNDER the ball; final "
                    "colours. Attach after sss_field_shot release (or any SSS shot) until the ball stops / is caught."}


# ---------------------------------------------------------------- title cards
GLYPHS = {
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01111"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "I": ["111", "010", "010", "010", "010", "010", "111"],
    "!": ["1", "1", "1", "1", "1", "0", "1"],
}


def word_mask(word, cell=7, gap=7):
    cols = sum(len(GLYPHS[c][0]) for c in word) * cell + gap * (len(word) - 1)
    m = np.zeros((7 * cell, cols), bool)
    x = 0
    for c in word:
        g = GLYPHS[c]
        for r, row in enumerate(g):
            for k, ch in enumerate(row):
                if ch == "1":
                    m[r * cell:(r + 1) * cell, x + k * cell:x + (k + 1) * cell] = True
        x += len(g[0]) * cell + gap
    return m


def shift(m, dx, dy):
    o = np.zeros_like(m)
    H, W = m.shape
    o[dy:, dx:] = m[:H - dy, :W - dx]
    return o


def card_image(word):
    S = CARDJ["slots"]
    m = word_mask(word)
    H0, W0 = m.shape
    pad = 8
    M = np.zeros((H0 + 2 * pad, W0 + 2 * pad), bool)
    M[pad:pad + H0, pad:pad + W0] = m
    up = shift(M, 0, 1)
    left = shift(M, 1, 0)
    down = np.zeros_like(M)
    down[:-1] = M[1:]
    right = np.zeros_like(M)
    right[:, :-1] = M[:, 1:]
    e1 = (shift(M, 1, 1) | shift(M, 2, 2)) & ~M
    e2 = (shift(M, 3, 3) | shift(M, 4, 4)) & ~M & ~e1
    allm = M | e1 | e2
    p = np.pad(allm, 1)
    ring = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:] | p[:-2, :-2] | p[2:, 2:]) & ~allm
    img = np.zeros(M.shape + (4,), np.uint8)
    img[M] = tuple(S["team"]["mid"]) + (255,)
    img[M & (~down | ~right)] = tuple(S["team"]["shade"]) + (255,)
    img[M & (~up | ~left)] = tuple(S["team"]["hi"]) + (255,)
    img[e1] = tuple(S["team2"]["shade"]) + (255,)
    img[e2] = tuple(S["team2"]["deep"]) + (255,)
    img[ring] = OUTC + (255,)
    return img, M


def card_frames(word, fw, fh):
    img, M = card_image(word)
    h, w = img.shape[:2]
    base = Image.fromarray(img)
    frames = []
    for f, sc in enumerate((0.35, 0.7, 1.18, 1.06, 1.0, 1.0, 1.0, 1.0)):
        c = Image.new("RGBA", (fw, fh))
        im = base.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.NEAREST) if sc != 1.0 else base.copy()
        if f >= 5:  # shine: a diagonal white band sweeping across the letters + sparkles
            a = np.array(im)
            yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
            pos = (f - 5) / 2.0 * (a.shape[1] + a.shape[0]) * 0.9 + 10
            band = (np.abs((xx + yy) - pos) < 4) & M[:a.shape[0], :a.shape[1]]
            a[band, :3] = (255, 255, 255)
            for i in range(3):
                sx_ = int((i * 0.37 + f * 0.21) % 1.0 * (a.shape[1] - 6)) + 3
                sy_ = 2 + (i * 5 + f * 3) % 6
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= sy_ + dy < a.shape[0] and 0 <= sx_ + dx < a.shape[1] and a[sy_ + dy, sx_ + dx, 3] == 0:
                        a[sy_ + dy, sx_ + dx] = (255, 255, 255, 255) if (dx, dy) == (0, 0) else (255, 240, 160, 255)
            im = Image.fromarray(a)
        c.alpha_composite(im, ((fw - im.width) // 2, (fh - im.height) // 2))
        frames.append(c)
    return frames


def cards():
    out = {}
    for key, word in (("ego", "EGO!"), ("awakening", "AWAKENING!")):
        img, _ = card_image(word)
        fw = int(img.shape[1] * 1.2) + 4
        fh = 72
        fr = card_frames(word, fw, fh)
        sheet = Image.new("RGBA", (fw * 8, fh))
        for i, c in enumerate(fr):
            sheet.paste(c, (i * fw, 0))
        sheet.save(os.path.join(OUT, f"card_{key}.png"))
        out[key] = {"word": word, "file": f"card_{key}.png", "frame_w": fw, "frame_h": fh, "frames": 8,
                    "durations": [50, 50, 60, 60, 120, 70, 70, 300], "loop_from": 4}
    # SSS stamp: three tier-S shields, the outer two hue-shifted to cyan / magenta, centre one on top
    s = Image.open(os.path.join(GAME, "assets", "ui", "card_tier_s.png")).convert("RGBA")
    meta = CARDJ["cards"]["tier_s"]
    fw0, fh0 = meta["frame_w"], meta["frame_h"]
    fw, fh = fw0 + 44, fh0
    sheet = Image.new("RGBA", (fw * 8, fh))

    def hue(img, dh):
        a = np.array(img).astype(float)
        out_ = a.copy()
        for y in range(a.shape[0]):
            for x in range(a.shape[1]):
                r, g, b, al = a[y, x]
                if al == 0 or (r + g + b) < 120 or (r > 240 and g > 240 and b > 240):
                    continue
                h, l, s_ = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
                rr, gg, bb = colorsys.hls_to_rgb((h + dh) % 1.0, l, s_)
                out_[y, x, :3] = (rr * 255, gg * 255, bb * 255)
        return Image.fromarray(out_.astype(np.uint8))
    for f in range(8):
        cell = s.crop((f * fw0, 0, (f + 1) * fw0, fh0))
        c = Image.new("RGBA", (fw, fh))
        c.alpha_composite(hue(cell, 0.42), (0, 0))
        c.alpha_composite(hue(cell, 0.78), (44, 0))
        c.alpha_composite(cell, (22, 0))
        sheet.paste(c, (f * fw, 0))
    sheet.save(os.path.join(OUT, "card_tier_sss.png"))
    out["tier_sss"] = {"word": "SSS", "file": "card_tier_sss.png", "frame_w": fw, "frame_h": fh, "frames": 8,
                       "durations": meta["durations"], "loop_from": meta["loop_from"], "fixed_colours": True,
                       "note": "SSS tier stamp: three S shields (cyan, gold, magenta); final colours."}
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    meta = {"version": 1, "note": "Batch P SSS / ego FX. Merge 'aura' into assets/fx/fx.json auras as 'SSS', the cards "
                                  "into assets/ui/goal_card.json cards (copy the PNGs next to the existing ones).",
            "aura": aura(), "ball_fire": ball_fire(), "cards": cards()}
    json.dump(meta, open(os.path.join(OUT, "fx_sss.json"), "w"), indent=1)
    print("fx_sss written:", sorted(os.listdir(OUT)))
