#!/usr/bin/env python3
"""Build the NES2 source sheets + atlas.json files.

    python3 build2.py [anim ...]       (anims: run tackle crossover powershot)

Per anim folder (assets/sprites_nes2/<anim>/):
  body.png              base body, bald, plain shirt, blob shadow   (rows = dirs E..NE, cols = frames)
  hair_<shape>.png      short / long / afro / spiky overlays        (bald = none)
  headband_<shape>.png  headband for each hair shape incl. bald
  pattern_<p>.png       stripes / hoops / halves / sash (jersey2 slots; apply over jersey pixels only)
  fx.png                literal-colour effects drawn UNDER the body (tackle dust)        [tackle]
  ball.png              ball layer: one 40x40 cell per dir/frame, ground anchor (20,26)  [crossover, powershot]
  atlas.json
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import puppet as Pp  # noqa: E402
import anims2 as A  # noqa: E402

CW, CH, GX, GY = 64, 56, 32, 40
SHADOW = -2
BALL_CELL, BALL_ANCHOR = (40, 40), (20, 26)
DUST = (238, 230, 206)
DUST_S = (200, 186, 150)
DUST_RIM = (150, 136, 104)

BALL = [".XXX.", "XwwsX", "XwKsX", "XssSX", ".XXX."]
BALL2 = [".XXX.", "XwKsX", "XwwsX", "XKsSX", ".XXX."]  # rolled a quarter turn
BALL_C = {"X": (20, 16, 36, 255), "w": (250, 250, 246, 255), "s": (176, 182, 200, 255),
          "S": (120, 126, 150, 255), "K": (40, 40, 52, 255)}


def L2W(p, facing):
    a = math.radians(facing)
    x, y, z = p
    return np.array([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z])


def to_px(w):
    """world (K applied) -> (dx, dy, h) screen px relative to the ground anchor"""
    return w[0] * Pp.SCALE, w[1] * 0.75 * Pp.SCALE, w[2] * Pp.SCALE


def shadow_mask(sk):
    pts = [sk["pel"], sk["pel"], sk["legR"]["ank"], sk["legL"]["ank"]]
    q = [Pp.proj(np.array([p[0], p[1], 0.0]), GX, GY) for p in pts]
    xs = [v[0] for v in q]
    ys = [v[1] for v in q]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys) + 0.4
    rx = max(4.0, (max(xs) - min(xs)) / 2 + 2.0)
    ry = max(1.7, (max(ys) - min(ys)) / 2 + 0.9)
    yy, xx = np.mgrid[0:CH, 0:CW] + 0.5
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0


def dust_layer(pose, facing):
    im = np.zeros((CH, CW, 4), np.uint8)
    yy, xx = np.mgrid[0:CH, 0:CW] + 0.5
    for (x, y, r) in pose.get("_dust", ()):
        w = L2W((x * Pp.K, y * Pp.K, 0), facing)
        dx, dy, _ = to_px(w)
        cx, cy = GX + dx, GY + dy - r * 0.6
        d2 = ((xx - cx) / r) ** 2 + ((yy - cy) / (r * 0.85)) ** 2
        inside = d2 <= 1.0
        rim = (d2 <= 1.0) & (d2 > 0.55) & (((xx - cx) + (yy - cy)) > 0)
        shade = inside & ((xx - cx) * 0.6 + (yy - cy) * 0.8 > r * 0.2)
        im[inside] = DUST + (255,)
        im[shade] = DUST_S + (255,)
        im[rim] = DUST_RIM + (255,)
    return im


def draw_ball_cell(h, streak_px, facing, roll):
    W, H = BALL_CELL
    ax, ay = BALL_ANCHOR
    im = Image.new("RGBA", (W, H))
    px = im.load()
    # shadow
    for y in range(H):
        for x in range(W):
            if ((x + 0.5 - ax) / 3.0) ** 2 + ((y + 0.5 - ay) / 1.3) ** 2 <= 1.0:
                px[x, y] = (0, 0, 0, 80)
    cx, cy = ax, ay - h - 2.5
    if streak_px > 0:
        a = math.radians(facing)
        dx, dy = math.cos(a), math.sin(a) * 0.75
        n = math.hypot(dx, dy)
        dx, dy = dx / n, dy / n
        steps = int(streak_px * 3)
        for i in range(steps):
            t = i / 3.0
            x, y = cx - dx * (t + 2), cy - dy * (t + 2)
            fade = 1 - t / streak_px
            width = 2.6 if t < streak_px * 0.5 else 1.4
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    qx, qy = x + ox * 0.5, y + oy * 0.5
                    if (ox * ox + oy * oy) ** 0.5 * 0.5 > width / 2:
                        continue
                    X, Y = int(qx), int(qy)
                    if 0 <= X < W and 0 <= Y < H:
                        al = int(230 * fade) if t < streak_px * 0.5 else int(150 * fade)
                        if px[X, Y][3] < al:
                            px[X, Y] = (255, 255, 240, al)
    pat = BALL2 if roll % 2 else BALL
    x0, y0 = int(round(cx - 2.5)), int(round(cy - 2.5))
    for y, row in enumerate(pat):
        for x, c in enumerate(row):
            if c in BALL_C:
                px[x0 + x, y0 + y] = BALL_C[c]
    return im


def render_job(anim):
    poses = A.ANIMS[anim][0]()
    res = {}
    for d in Pp.DIRS:
        fr = []
        for f, pose in enumerate(poses):
            base, sk = Pp.draw(pose, d, CW, CH, GX, GY)
            base_full = base.copy()
            base_full[shadow_mask(sk) & (base < 0)] = SHADOW
            pats = {}
            for p in Pp.PATTERNS:
                s, _ = Pp.draw(pose, d, CW, CH, GX, GY, pattern=p)
                pats[p] = np.where(np.isin(s, [Pp.ID["jersey2"], Pp.ID["jersey2_s"]]), s, -1)
            hairs, bands = {}, {}
            withh = {"bald": base}
            for h in Pp.HAIRS:
                s, _ = Pp.draw(pose, d, CW, CH, GX, GY, hair=h)
                hairs[h] = np.where((s != base) & (s >= 0), s, -1)
                withh[h] = s
            for h in Pp.HAIRS + ["bald"]:
                s, _ = Pp.draw(pose, d, CW, CH, GX, GY, hair=h, band=True)
                bands[h] = np.where((s != withh[h]) & (s >= 0), s, -1)
            fx = dust_layer(pose, Pp.DIR_ANGLE[d]) if "_dust" in pose else None
            ball = None
            if "_ball" in pose:
                bx, by, bz = pose["_ball"]
                w = L2W((bx * Pp.K, by * Pp.K, 0.0), Pp.DIR_ANGLE[d])
                dx, dy, _ = to_px(w)
                hpx = (bz - A.BALL_R) * Pp.K * Pp.SCALE
                front = (w[1] * 0.8) > (sk["pel"][1] * 0.8)
                ball = [round(dx, 1), round(dy, 1), round(hpx, 1), bool(front), pose.get("_streak", 0) * Pp.K * Pp.SCALE]
            fr.append(dict(base=base_full, pat=pats, hair=hairs, band=bands, fx=fx, ball=ball))
        res[d] = fr
    return res


def to_rgba(slot):
    H, W = slot.shape
    im = np.zeros((H, W, 4), np.uint8)
    for i, n in enumerate(Pp.NAMES):
        im[slot == i] = tuple(Pp.SLOTS[n]) + (255,)
    im[slot == SHADOW] = Pp.SHADOW_RGBA
    return im


def build(anim):
    data = render_job(anim)
    poses = A.ANIMS[anim][0]()
    frames = len(poses)
    acc = np.zeros((CH, CW), bool)
    for d in Pp.DIRS:
        for fr in data[d]:
            acc |= fr["base"] != -1
            for k in ("pat", "hair", "band"):
                for ov in fr[k].values():
                    acc |= ov >= 0
            if fr["fx"] is not None:
                acc |= fr["fx"][:, :, 3] > 0
    ys, xs = np.nonzero(acc)
    half = max(GX - xs.min(), xs.max() + 1 - GX)
    x0, x1 = GX - half, GX + half
    y0, y1 = ys.min(), ys.max() + 1
    fw, fh = int(x1 - x0), int(y1 - y0)
    odir = os.path.join(ROOT, anim)
    os.makedirs(odir, exist_ok=True)

    def sheet(get, rgba=False):
        im = np.zeros((fh * 8, fw * frames, 4), np.uint8)
        for r, d in enumerate(Pp.DIRS):
            for c, fr in enumerate(data[d]):
                g = get(fr)
                if g is None:
                    continue
                g = g[y0:y1, x0:x1]
                im[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw] = g if rgba else to_rgba(g)
        return Image.fromarray(im)
    sheets = {"body": "body.png"}
    sheet(lambda fr: fr["base"]).save(os.path.join(odir, "body.png"))
    for p in Pp.PATTERNS:
        sheet(lambda fr, p=p: fr["pat"][p]).save(os.path.join(odir, f"pattern_{p}.png"))
        sheets[f"pattern_{p}"] = f"pattern_{p}.png"
    for h in Pp.HAIRS:
        sheet(lambda fr, h=h: fr["hair"][h]).save(os.path.join(odir, f"hair_{h}.png"))
        sheets[f"hair_{h}"] = f"hair_{h}.png"
    for h in Pp.HAIRS + ["bald"]:
        sheet(lambda fr, h=h: fr["band"][h]).save(os.path.join(odir, f"headband_{h}.png"))
        sheets[f"headband_{h}"] = f"headband_{h}.png"
    origin = [int(GX - x0), int(GY - y0)]
    atlas = {
        "name": anim, "category": "nes2", "frame_w": fw, "frame_h": fh, "frames": frames,
        "durations": A.ANIMS[anim][1], "dirs": Pp.DIRS, "origin": {d: origin for d in Pp.DIRS},
        "scale": 1, "draw_scale": 2, "layout": "rows = dirs (E,SE,S,SW,W,NW,N,NE), cols = frames",
        "sheets": sheets, "ball_in_sheet": False,
        "compose": "fx (under) -> body -> hair_<shape> -> headband_<shape> -> pattern_<p> over jersey/jersey_s only "
                   "-> recolour slots; ball layer drawn before the body when ball[dir][f][3] is false, after it when true",
    }
    if any(fr["fx"] is not None for fr in data["E"]):
        sheet(lambda fr: fr["fx"], rgba=True).save(os.path.join(odir, "fx.png"))
        atlas["fx"] = "fx.png"
        atlas["fx_note"] = "literal colours (dust); draw under the body"
    if data["E"][0]["ball"] is not None:
        bw, bh = BALL_CELL
        bim = Image.new("RGBA", (bw * frames, bh * 8))
        ball = {}
        for r, d in enumerate(Pp.DIRS):
            ball[d] = []
            for c, fr in enumerate(data[d]):
                dx, dy, h, front, streak = fr["ball"]
                bim.alpha_composite(draw_ball_cell(h, streak, Pp.DIR_ANGLE[d], c), (c * bw, r * bh))
                ball[d].append([dx, dy, h, front])
        bim.save(os.path.join(odir, "ball.png"))
        atlas["ball_sheet"] = "ball.png"
        atlas["ball_cell"] = list(BALL_CELL)
        atlas["ball_anchor"] = list(BALL_ANCHOR)
        atlas["ball"] = ball
        atlas["ball_note"] = ("ball[dir][f] = [dx, dy, h, front]: ball ground point = player origin + (dx, dy) px; "
                              "h = height of the ball's bottom in px (already drawn into the cell); front = draw the "
                              "ball after the body. Blit the ball cell so its anchor sits on that ground point. "
                              "The cell already contains the ball's shadow and any speed streak.")
    if anim == "run":
        atlas["stride_m"] = round(8 * A.RUN_D * Pp.K * Pp.SCALE / 16.0, 3)
        atlas["cycle"] = "distance"
    if anim == "crossover":
        atlas["stride_m"] = round(8 * A.XO_D * Pp.K * Pp.SCALE / 16.0, 3)
        atlas["cycle"] = "distance"
        atlas["note"] = "right foot pushes the ball across on f0, left foot receives f3 / pushes back f4, right receives f7"
    if anim == "tackle":
        atlas["smear_frame"] = 3
        atlas["move_m"] = A.TACKLE_MOVE_M
        atlas["note"] = "body stays on the origin; move the player move_m[f] metres per frame. Ball contact around f4."
    if anim == "powershot":
        atlas["contact_frame"] = A.SHOT_CONTACT
        atlas["smear_frame"] = 4
        atlas["note"] = "plant f1, wind-up f2-3, smear f4, contact f5 (ball leaves; launch it from the engine here)"
    with open(os.path.join(odir, "atlas.json"), "w") as f:
        json.dump(atlas, f, indent=1)
    print(anim, fw, "x", fh, "origin", origin)


if __name__ == "__main__":
    for a in sys.argv[1:] or list(A.ANIMS):
        build(a)
    with open(os.path.join(ROOT, "slots.json"), "w") as f:
        json.dump({"slots": {k: list(v) for k, v in Pp.SLOTS.items()},
                   "shadow_rgba": list(Pp.SHADOW_RGBA),
                   "shade_note": "*_s = shade tone; recolor2.shade() derives one from any main colour",
                   "sleeves": "short: forearm := skin tones; long: forearm := sleeve tones",
                   "hair_shapes": Pp.HAIRS + ["bald"], "patterns": ["plain"] + Pp.PATTERNS}, f, indent=1)
