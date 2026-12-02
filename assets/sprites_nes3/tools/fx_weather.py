#!/usr/bin/env python3
"""Batch R2: NES-style weather FX -> ../fx_weather/*.png + fx_weather.json (final colours, RGBA).

    python3 fx_weather.py

Tileable layers repeat seamlessly in x and y (draw them over the pitch + players in screen space, scrolling as noted);
small sprites are frame strips. All sizes are 1x sprite pixels (the game draws at 2x like the players).
"""
import json
import math
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "fx_weather")
RNG = np.random.default_rng(7)
META = {}


def save(name, frames, **meta):
    w, h = frames[0].shape[1], frames[0].shape[0]
    sheet = np.zeros((h, w * len(frames), 4), np.uint8)
    for i, f in enumerate(frames):
        sheet[:, i * w:(i + 1) * w] = f
    Image.fromarray(sheet).save(os.path.join(OUT, name + ".png"))
    META[name] = dict(file=name + ".png", frame_w=w, frame_h=h, frames=len(frames), **meta)
    print(name, sheet.shape[1], "x", sheet.shape[0])


def put(im, x, y, c):
    H, W = im.shape[:2]
    im[y % H, x % W] = c


# ---------------------------------------------------------------- rain: slanted streaks, tileable, 4 frames
def rain():
    S, N = 128, 8
    drops = [(RNG.integers(0, S), RNG.integers(0, S), RNG.integers(5, 9), RNG.random()) for _ in range(70)]
    frames = []
    for f in range(N):
        im = np.zeros((S, S, 4), np.uint8)
        for (x, y, ln, b) in drops:
            yy = y + f * (S // N)                       # falls S/N px per frame -> seamless loop after N frames
            xx = x
            for t in range(ln):
                c = (200, 220, 255, 170 if t < ln - 2 else 110) if b > 0.3 else (240, 248, 255, 200)
                put(im, int(xx - t / 4), int(yy - t), c)
        frames.append(im)
    save("rain", frames, durations=[40] * N, loop=True, tile=True,
         draw="screen-space overlay over everything; tile it, frames already contain the fall (no scrolling needed); "
              "use two copies offset by (37, 61) px for heavy rain")


def splash():
    N = 6
    frames = []
    for f in range(N):
        im = np.zeros((10, 16, 4), np.uint8)
        r = f + 1
        for k in range(10):
            a = math.pi * k / 9
            x = int(round(8 + math.cos(a) * r * 1.1))
            y = int(round(7 - math.sin(a) * (r * 0.8 if f < 3 else (6 - f) * 0.9)))
            if 0 <= y < 10 and 0 <= x < 16 and f < 5:
                im[y, x] = (220, 236, 255, 230 - f * 35)
        for dx in range(-r, r + 1):
            if 0 <= 8 + dx < 16:
                im[8, 8 + dx] = (180, 200, 230, max(0, 160 - f * 28))
        frames.append(im)
    save("splash", frames, durations=[50] * N, loop=False, anchor=[8, 8],
         draw="one-shot at random ground points in rain (a few per frame), and at a player's feet each footstep on wet / "
              "puddles; anchor = ground point")


# ---------------------------------------------------------------- snowfall: tileable, 8 frames (drift)
def snowfall():
    S, N = 128, 16
    flakes = [(RNG.integers(0, S), RNG.integers(0, S), RNG.integers(1, 3), RNG.random() * 6.28) for _ in range(60)]
    frames = []
    for f in range(N):
        im = np.zeros((S, S, 4), np.uint8)
        for (x, y, sz, ph) in flakes:
            yy = y + f * (S // N) * sz                    # small 8 px, big 16 px per frame: seamless after N frames
            xx = x + int(round(2 * math.sin(ph + f * 2 * math.pi / N)))      # sway (periodic over N)
            put(im, xx, yy, (255, 255, 255, 240))
            if sz == 2:
                for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    put(im, xx + dx, yy + dy, (230, 238, 255, 180))
        frames.append(im)
    save("snowfall", frames, durations=[110] * N, loop=True, tile=True,
         draw="screen-space overlay; tile; two layers at different scroll offsets give depth")


# ---------------------------------------------------------------- heat shimmer: tileable wavy bands
def heat_shimmer():
    W, H, N = 128, 64, 6
    frames = []
    for f in range(N):
        im = np.zeros((H, W, 4), np.uint8)
        for y in range(0, H, 4):
            for x in range(W):
                v = math.sin(x * 2 * math.pi / W * 3 + f * 2 * math.pi / N + y * 0.4)
                if v > 0.86:
                    im[y + (1 if v > 0.95 else 0), x] = (255, 244, 210, 46)
        frames.append(im)
    save("heat_shimmer", frames, durations=[100] * N, loop=True, tile=True,
         draw="screen-space overlay, very faint warm ripples; for a real shimmer the engine can also offset rows of the "
              "pitch by sin(y) 1 px using frame index; pairs with arenas/desert_heat")


# ---------------------------------------------------------------- fog / mist band
def fog():
    W, H, N = 256, 64, 4
    frames = []
    yy, xx = np.mgrid[0:H, 0:W]
    for f in range(N):
        v = np.zeros((H, W))
        for k in range(1, 5):
            v += np.sin(xx * 2 * math.pi * k / W + f * 2 * math.pi / N * (1 if k % 2 else -1) + k) / k
        band = np.exp(-((yy - H / 2) / (H / 3)) ** 2)
        a = np.clip((v * 0.25 + 0.55) * band, 0, 1)
        q = (np.round(a * 4) / 4) * 120                      # 4 alpha steps: NES banding
        im = np.zeros((H, W, 4), np.uint8)
        im[:, :, :3] = (226, 232, 238)
        im[:, :, 3] = q.astype(np.uint8)
        frames.append(im)
    save("fog_band", frames, durations=[200] * N, loop=True, tile_x=True,
         draw="horizontal band, tiles in x; lay 2-3 bands across the pitch at different heights and scroll them "
              "slowly sideways (~4 px/s) for mist")


# ---------------------------------------------------------------- decals: puddles
def puddles():
    frames = []
    for v in range(4):
        im = np.zeros((14, 32, 4), np.uint8)
        rx, ry = 12 + v * 1.2, 4.5 + (v % 2)
        for y in range(14):
            for x in range(32):
                d = ((x - 16) / rx) ** 2 + ((y - 7) / ry) ** 2 + 0.15 * math.sin(x * 0.9 + v) * math.cos(y * 1.3)
                if d < 1:
                    im[y, x] = (92, 118, 140, 170) if d < 0.75 else (70, 96, 112, 200)
                    if 0.2 < d < 0.32 and x < 16 and y < 7:
                        im[y, x] = (210, 226, 240, 200)
        frames.append(im)
    save("puddles", frames, variants=True, anchor=[16, 7],
         draw="static ground decals, 4 variants (frame = variant); draw on the pitch layer under players on wet pitches")


def slush():
    N = 6
    frames = []
    for f in range(N):
        im = np.zeros((12, 16, 4), np.uint8)
        for i in range(7):
            a = math.pi * (0.1 + 0.8 * i / 6)
            r = 1 + f * 1.3
            x = int(round(8 + math.cos(a) * r * (1.4 if i % 2 else 1.0)))
            y = int(round(10 - math.sin(a) * r * 0.7 + max(0, f - 3) * 0.8))
            if 0 <= x < 16 and 0 <= y < 12 and f < 5:
                im[y, x] = (236, 242, 252, 240 - f * 40) if i % 3 else (180, 196, 216, 220 - f * 36)
        frames.append(im)
    save("slush_spray", frames, durations=[45] * N, loop=False, anchor=[8, 10],
         draw="one-shot kicked up behind a foot on snow (white) - tint brown for mud / blue-grey for water spray")


def breath():
    N = 6
    frames = []
    for f in range(N):
        im = np.zeros((10, 12, 4), np.uint8)
        cx, cy, r = 3 + f * 1.2, 6 - f * 0.6, 1 + f * 0.6
        for y in range(10):
            for x in range(12):
                d = ((x - cx) / r) ** 2 + ((y - cy) / (r * 0.8)) ** 2
                if d < 1 and f < 5:
                    a = int((1 - f / 5) * (200 if d < 0.5 else 130))
                    im[y, x] = (240, 244, 250, a)
        frames.append(im)
    save("breath", frames, durations=[80] * N, loop=False, anchor=[2, 6],
         draw="cold-weather breath puff from the mouth: anchor at the head (head point from hitboxes.json) offset 2 px "
              "towards the facing; flip for W-facing rows; every ~1.2 s per player in snow")


# ---------------------------------------------------------------- batch T: footstep kick-ups
def _kickup(name, cols, clod, seed, note):
    N = 6
    r = np.random.default_rng(seed)
    parts = [(r.uniform(-0.9, 0.9), r.uniform(1.2, 2.6), int(r.integers(len(cols))), r.random() < clod) for _ in range(9)]
    frames = []
    for f in range(N):
        im = np.zeros((14, 18, 4), np.uint8)
        t = f + 1
        for (vx, vy, c, big) in parts:
            x = int(round(9 + vx * t * 1.6))
            y = int(round(12 - vy * t + 0.35 * t * t))
            if 0 <= x < 18 and 0 <= y < 14 and f < 5:
                im[y, x] = cols[c] + (255,)
                if big and x + 1 < 18:
                    im[y, x + 1] = cols[min(len(cols) - 1, c + 1)] + (255,)
        frames.append(im)
    save(name, frames, durations=[45] * N, loop=False, anchor=[9, 12], draw=note)


def kickups():
    _kickup("mud_splash", [(120, 88, 56), (96, 68, 42), (70, 50, 32)], 0.5, 71,
            "brown mud flicked up behind a planted/pushing foot on worn or wet pitches; anchor = ground point at the heel")
    _kickup("grass_divot", [(80, 150, 56), (60, 120, 44), (110, 84, 52)], 0.35, 72,
            "grass + soil divot kicked up by a hard plant, slide or shot; anchor = ground point at the foot")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (rain, splash, snowfall, heat_shimmer, fog, puddles, slush, breath, kickups):
        fn()
    json.dump({"note": "NES3 weather FX (final colours). Sizes in 1x sprite px; draw at 2x.", "fx": META},
              open(os.path.join(OUT, "fx_weather.json"), "w"), indent=1)


