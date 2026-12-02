#!/usr/bin/env python3
"""Batch R2: arena pitch bases -> assets/pitch/arenas/<name>/ (pitch_base.png, pitch.png, pitch.json, goals).

    python3 arenas.py [name ...]

Every base is derived from assets/pitch/pitch_base.png (1820x956, 70 px margin, 16 x 12 px per metre) so the line
geometry, goal positions and json keys are IDENTICAL; only the turf is redrawn. pitch.png = base + both goal overlays
(as the original). Goals and the net slot are unchanged (copied). Deterministic (seeded noise).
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
PITCH = os.path.join(GAME, "assets", "pitch")
OUT = os.path.join(PITCH, "arenas")


def load():
    src = np.array(Image.open(os.path.join(PITCH, "pitch_base.png")).convert("RGB")).astype(float)
    meta = json.load(open(os.path.join(PITCH, "pitch.json")))
    H, W = src.shape[:2]
    line = (src[:, :, 0] > 170) & (src[:, :, 1] > 170) & (src[:, :, 2] > 150)
    g = src[:, :, 1]
    # stripe / margin tone 0..1 from the original green channel (dark margin ~124 .. light stripe ~169)
    tone = np.clip((g - 118) / (172 - 118), 0, 1)
    m = meta["margin"]
    fx0, fy0 = m, m
    fx1, fy1 = m + meta["field_px"][0], m + meta["field_px"][1]
    yy, xx = np.mgrid[0:H, 0:W]
    field = (xx >= fx0) & (xx < fx1) & (yy >= fy0) & (yy < fy1)
    # stripe class per COLUMN (the original's stripes are vertical bands), so its soft wear smudges don't leak in
    col = np.array([np.median(tone[fy0:fy1, x]) for x in range(W)])
    thr = (np.percentile(col[fx0:fx1], 25) + np.percentile(col[fx0:fx1], 75)) / 2
    light = np.broadcast_to(col > thr, (H, W)).copy()
    return src, meta, line, tone, field, light, xx, yy


def noise(H, W, scale, seed, octaves=3):
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(2, int(scale / (2 ** o)))
        g = rng.random((H // s + 2, W // s + 2))
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((W + 2 * s, H + 2 * s), Image.BILINEAR)
        out += amp * (np.array(img)[s:s + H, s:s + W] / 255.0)
        tot += amp
        amp *= 0.5
    return out / tot


def speckle(H, W, p, seed):
    return np.random.default_rng(seed).random((H, W)) < p


def paint(base, mask, col, alpha=1.0):
    c = np.array(col, float)
    base[mask] = base[mask] * (1 - alpha) + c * alpha


def lines_on(base, line, col=(232, 238, 222), alpha=1.0):
    paint(base, line, col, alpha)


def dilate(m, n):
    for _ in range(n):
        p = np.pad(m, 1)
        m = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def grass(tone, field, light, dark_col, light_col, margin_col, H, W, seed, grain=10):
    base = np.zeros((H, W, 3))
    t = np.where(light, 1.0, 0.0)
    for i in range(3):
        base[:, :, i] = dark_col[i] + (light_col[i] - dark_col[i]) * t
    mg = ~field
    for i in range(3):
        base[:, :, i] = np.where(mg, margin_col[i] + (base[:, :, i] - dark_col[i]) * 0.25, base[:, :, i])
    n = noise(H, W, 6, seed, 2)
    base += (n[:, :, None] - 0.5) * grain
    return base


def goal_shadows(base, src, meta):
    """keep the original's soft goal-mouth shadows (net shadow) by re-applying the original darkening ratio there"""
    for side in ("left", "right"):
        gl = meta["goals"][side]
        x0, y0 = gl["x"], gl["y"]
        x1, y1 = x0 + gl["w"], y0 + gl["h"]
        reg = src[y0:y1, x0:x1]
        ref = np.median(src[y0 - 20:y0 - 4, x0:x1].reshape(-1, 3), axis=0) + 1e-3
        ratio = np.clip(reg / ref, 0.55, 1.0)
        base[y0:y1, x0:x1] *= ratio


def finish(name, base, meta, desc, extra_meta=None):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    img.save(os.path.join(d, "pitch_base.png"))
    full = img.convert("RGBA")
    for side in ("left", "right"):
        gl = meta["goals"][side]
        for k in ("file", "team_file"):
            shutil.copyfile(os.path.join(PITCH, gl[k]), os.path.join(d, gl[k]))
        full.alpha_composite(Image.open(os.path.join(PITCH, gl["file"])).convert("RGBA"), (gl["x"], gl["y"]))
    full.convert("RGB").save(os.path.join(d, "pitch.png"))
    m = json.loads(json.dumps(meta))
    m["base_variants"] = {}
    m["arena"] = name
    m["arena_note"] = desc
    if extra_meta:
        m.update(extra_meta)
    json.dump(m, open(os.path.join(d, "pitch.json"), "w"), indent=1)
    print(name, img.size)


# ---------------------------------------------------------------- arenas
def lush_stripes(ctx):
    src, meta, line, tone, field, light, xx, yy = ctx
    H, W = src.shape[:2]
    base = grass(tone, field, light, (52, 138, 44), (78, 176, 60), (40, 112, 36), H, W, 11, grain=8)
    # cross-mown diamonds: a second, fainter stripe set across
    cross = ((yy - 70) // 68) % 2 == 0
    base[cross & field] += 6
    lines_on(base, line, (240, 246, 232))
    goal_shadows(base, src, meta)
    finish("lush_stripes", base, meta, "premium stadium turf: deep two-tone mowing stripes plus a faint cross-cut, crisp lines")


def worn_park(ctx):
    src, meta, line, tone, field, light, xx, yy = ctx
    H, W = src.shape[:2]
    base = grass(tone, field, light, (92, 134, 64), (104, 146, 70), (84, 120, 60), H, W, 21, grain=14)
    n = noise(H, W, 40, 22, 4)
    gm = np.zeros((H, W))
    for gx in (70, 1750):                                   # goalmouths + centre spot get the most wear
        gm = np.maximum(gm, np.exp(-(((xx - gx) / 170.0) ** 2 + ((yy - 478) / 130.0) ** 2)))
    gm = np.maximum(gm, 0.6 * np.exp(-(((xx - 910) / 120.0) ** 2 + ((yy - 478) / 90.0) ** 2)))
    bare = (n * 0.55 + gm * 0.75) > 0.62
    mud = (n * 0.4 + gm * 0.9) > 0.78
    paint(base, bare & ~mud, (138, 126, 82), 0.75)
    paint(base, mud, (104, 80, 54), 0.9)
    paint(base, mud & speckle(H, W, 0.08, 23), (82, 62, 42), 1.0)
    paint(base, speckle(H, W, 0.004, 24) & field, (60, 96, 44), 1.0)          # clumps
    lines_on(base, line & ~mud, (214, 218, 196), 0.85)
    lines_on(base, line & mud, (176, 166, 140), 0.6)
    goal_shadows(base, src, meta)
    finish("worn_park", base, meta, "council park pitch: patchy dull grass, bald patches and mud in both goalmouths and "
                                    "the centre circle, faded lines")


def artificial_turf(ctx):
    src, meta, line, tone, field, light, xx, yy = ctx
    H, W = src.shape[:2]
    base = grass(tone, field, light, (52, 158, 74), (58, 168, 80), (46, 120, 62), H, W, 31, grain=4)
    sheen = (np.sin((xx + yy * 1.6) / 60.0) + 1) / 2
    base += (sheen[:, :, None] * 10)
    paint(base, speckle(H, W, 0.014, 32) & field, (40, 44, 40), 0.7)          # rubber crumb
    paint(base, speckle(H, W, 0.006, 33) & field, (150, 220, 160), 0.7)        # fibre glints
    lines_on(base, line, (246, 250, 246))
    goal_shadows(base, src, meta)
    finish("artificial_turf", base, meta, "4G artificial turf: uniform bright green, barely-there stripes, black rubber "
                                          "crumb speckle and a long diagonal sheen")


def snow(ctx):
    src, meta, line, tone, field, light, xx, yy = ctx
    H, W = src.shape[:2]
    base = grass(tone, field, light, (232, 238, 246), (244, 248, 252), (214, 222, 236), H, W, 41, grain=6)
    n = noise(H, W, 46, 42, 4)
    through = n > 0.70                                                      # grass showing through
    paint(base, through, (118, 156, 112), 0.55)
    paint(base, (n > 0.77), (84, 132, 70), 0.6)
    # the lines are swept: a green border keeps them readable on white
    lines_border = dilate(line, 2) & ~line
    paint(base, lines_border, (70, 126, 58), 1.0)
    lines_on(base, line, (255, 255, 255))
    # drifts along the touchlines / margins
    drift = (~field) & (noise(H, W, 10, 43, 2) > 0.45)
    paint(base, drift, (250, 252, 255), 1.0)
    paint(base, speckle(H, W, 0.01, 44), (200, 212, 232), 0.8)
    goal_shadows(base, src, meta)
    finish("snow", base, meta, "snow-dusted pitch: white with grass showing through in patches, swept lines with a "
                               "green border so they stay readable, drifts in the margins")


def desert_heat(ctx):
    src, meta, line, tone, field, light, xx, yy = ctx
    H, W = src.shape[:2]
    base = grass(tone, field, light, (168, 152, 82), (186, 170, 96), (150, 128, 76), H, W, 51, grain=12)
    n = noise(H, W, 30, 52, 4)
    paint(base, n > 0.62, (196, 166, 104), 0.7)                            # bleached
    paint(base, n < 0.32, (132, 146, 72), 0.6)                             # surviving green
    cracks = speckle(H, W, 0.002, 53)
    for k in range(3):
        cracks = cracks | np.roll(cracks, 1, axis=(k % 2))
    paint(base, cracks & (n > 0.55) & field, (126, 100, 66), 0.8)
    lines_on(base, line, (246, 240, 222))
    goal_shadows(base, src, meta)
    finish("desert_heat", base, meta, "sun-baked desert pitch: yellowed, bleached and cracked turf with a few green "
                                      "patches; pair with fx_weather/heat_shimmer", {"weather_hint": "heat"})


def dome(ctx):
    src, meta, line, tone, field, light, xx, yy = ctx
    H, W = src.shape[:2]
    base = grass(tone, field, light, (62, 146, 54), (80, 170, 64), (56, 70, 60), H, W, 61, grain=5)
    # roof structure shadows: wide soft diagonal beams + light pools from the gantry lamps
    beams = np.zeros((H, W))
    for k in range(-3, 9):
        c = k * 260
        d = np.abs((xx - 0.45 * yy) - c)
        beams = np.maximum(beams, np.clip(1 - d / 26.0, 0, 1))
    base *= (1 - 0.16 * beams)[:, :, None]
    pools = np.zeros((H, W))
    for px_ in (300, 910, 1520):
        for py_ in (230, 726):
            pools = np.maximum(pools, np.exp(-(((xx - px_) / 230.0) ** 2 + ((yy - py_) / 150.0) ** 2)))
    base *= (1 + 0.14 * pools)[:, :, None]
    # concrete surround instead of grass margin
    mg = ~field
    concrete = 0.5 + 0.5 * noise(H, W, 4, 62, 1)
    for i, c in enumerate((86, 88, 94)):
        base[:, :, i] = np.where(mg & ~dilate(field, 8), c + concrete[:, :] * 14, base[:, :, i])
    lines_on(base, line, (244, 248, 240))
    goal_shadows(base, src, meta)
    finish("dome", base, meta, "indoor dome: immaculate grass, soft diagonal roof-beam shadows and pools of light from the "
                               "lamp gantries, concrete surround (no sky; pair with no weather)", {"indoor": True})


ARENAS = {"lush_stripes": lush_stripes, "worn_park": worn_park, "artificial_turf": artificial_turf, "snow": snow,
          "desert_heat": desert_heat, "dome": dome}

if __name__ == "__main__":
    ctx = load()
    os.makedirs(OUT, exist_ok=True)
    for nm in (sys.argv[1:] or ARENAS):
        ARENAS[nm](ctx)
    idx = {n: {"dir": n, "json": f"{n}/pitch.json"} for n in sorted(os.listdir(OUT)) if os.path.isdir(os.path.join(OUT, n))}
    json.dump({"note": "Arena pitch bases; each folder mirrors assets/pitch (same pitch.json keys and geometry).",
               "arenas": idx}, open(os.path.join(OUT, "arenas.json"), "w"), indent=1)
