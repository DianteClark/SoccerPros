#!/usr/bin/env python3
"""Build NES3 sheets + atlas.json from the keyframe files in ../moves/*.json.

    python3 build3.py [move ...]

Per move folder (assets/sprites_nes3/<move>/):
  body.png, hair_<short|long|afro|spiky>.png, headband_<shape>.png (incl. bald),
  patterns/<pattern>_<hair>.png (one per hair shape), fx.png (literal colours, under the body; tackle dust),
  atlas.json
Shared: ../shadow.png (engine draws it), ../ball.png (2 roll frames, 5x5), ../slots.json
Hand fixes: ../overrides/<move>/<dir>_<frame>.png (slot colours, frame-sized, origin as in atlas) replace the
generated body frame (hair/pattern overlays are still applied on top).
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
import rig3 as R  # noqa: E402

CW, CH, GX, GY = 84, 84, 42, 48
DUST = (238, 230, 206)
DUST_S = (200, 186, 150)
DUST_RIM = (150, 136, 104)
PX_PER_M = (16.0, 12.0)


def load_move(name):
    return json.load(open(os.path.join(ROOT, "moves", name + ".json")))


def L2W(p, facing):
    a = math.radians(facing)
    x, y, z = p
    return np.array([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z])


def dust_layer(pose, facing):
    im = np.zeros((CH, CW, 4), np.uint8)
    yy, xx = np.mgrid[0:CH, 0:CW] + 0.5
    n_sp = int(round(pose.get("speed", 0) or 0))
    if n_sp:
        a = math.radians(facing)
        fx_, fy_ = -math.cos(a), -math.sin(a) * 0.75
        nrm = math.hypot(fx_, fy_)
        fx_, fy_ = fx_ / nrm, fy_ / nrm
        if abs(math.sin(a)) > 0.85:
            # N/S rows: short streaks beside the hips / legs on both sides (never above the head)
            for side in (-1, 1):
                for i, (h, ln) in enumerate(((4, 4), (8, 5), (12, 3))[:n_sp]):
                    for t in range(ln):
                        x = GX + side * (7 + (i % 2))
                        y = int(round(GY - h + (t if fy_ > 0 else -t)))
                        if 0 <= x < CW and 0 <= y < CH:
                            im[y, x] = (255, 255, 240, 200 - t * 30)
        else:
            for i, (h, ln, st) in enumerate(((5, 7, 6), (11, 9, 5), (16, 6, 7))[:n_sp]):
                for t in range(ln):
                    x = int(round(GX + fx_ * (st + t) + (i - 1) * 2 * -fy_))
                    y = int(round(GY - h + fy_ * (st + t)))
                    if 0 <= x < CW and 0 <= y < CH:
                        im[y, x] = (255, 255, 240, 200 - t * 18)
    for (x, y, r) in pose.get("dust", ()):
        w = L2W((x, y, 0), facing)
        cx, cy = round(GX + w[0]) + 0.5, round(GY + w[1] * 0.75 - r * 0.6) + 0.5
        d2 = ((xx - cx) / r) ** 2 + ((yy - cy) / (r * 0.8)) ** 2
        inside = d2 <= 1.0
        shade = inside & ((xx - cx) * 0.6 + (yy - cy) * 0.8 > r * 0.25)
        rim = inside & (d2 > 0.5) & ((xx - cx) + (yy - cy) > 0)
        im[inside] = DUST + (255,)
        im[shade] = DUST_S + (255,)
        im[rim] = DUST_RIM + (255,)
    return im


STAR = (255, 226, 70)
STAR_S = (220, 150, 30)
OUTC = (20, 16, 36)


GLINT = (255, 255, 255)
GLINT_S = (120, 220, 255)


def glint_layer(im, pose, facing, sk):
    """'vision' glint: a 4-point sparkle beside the head in the look direction (facing + head_yaw);
    pose["glint"] = size 1 (small) or 2 (big). Literal colours, drawn OVER the body."""
    a = math.radians(facing + pose.get("head_yaw", 0))
    hx, hy = R.proj(sk["head"], GX, GY)
    x = int(round(hx + math.cos(a) * 6))
    y = int(round(hy - 2 + math.sin(a) * 6 * 0.75))
    n = int(pose["glint"])
    pts = {(0, 0)} | {(d * i, 0) for d in (-1, 1) for i in range(1, n + 1)} | {(0, d * i) for d in (-1, 1) for i in range(1, n + 1)}
    if n >= 2:
        pts |= {(1, 1), (-1, -1), (1, -1), (-1, 1)}
    ring = {(px + dx, py + dy) for px, py in pts for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - pts
    for (dx, dy) in ring:
        if 0 <= y + dy < CH and 0 <= x + dx < CW:
            im[y + dy, x + dx] = OUTC + (255,)
    for (dx, dy) in pts:
        if 0 <= y + dy < CH and 0 <= x + dx < CW:
            im[y + dy, x + dx] = (GLINT if (dx, dy) == (0, 0) or abs(dx) + abs(dy) == 1 else GLINT_S) + (255,)
    return im


BURST = (255, 226, 70)
BURST_C = (255, 255, 240)


def burst_layer(im, pose, facing):
    """impact starburst: pose["burst"] = [x, y, z, r] (body-local px, r = ray length). Literal colours, OVER."""
    x, y, z, r = pose["burst"]
    w = L2W((x, y, 0), facing)
    cx, cy = int(round(GX + w[0])), int(round(GY + w[1] * 0.75 - z))
    pts = {}
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        ln = r if k % 2 == 0 else max(2, r * 0.55)
        for t in range(1, int(round(ln)) + 1):
            pts[(int(round(cx + math.cos(a) * t)), int(round(cy + math.sin(a) * t * 0.8)))] = BURST
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        pts[(cx + dx, cy + dy)] = BURST_C
    ring = {(px + dx, py + dy) for (px, py) in pts for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(pts)
    for (px, py) in ring:
        if 0 <= py < CH and 0 <= px < CW:
            im[py, px] = OUTC + (255,)
    for (px, py), c in pts.items():
        if 0 <= py < CH and 0 <= px < CW:
            im[py, px] = c + (255,)
    return im


TRAIL = [(150, 222, 255, 170), (100, 160, 255, 105), (80, 120, 240, 60)]


def trail_layer(mv, frames_d, f, face0, move_deg):
    """afterimages: silhouettes of the previous pose["trail"] frames at their (root-motion) places, literal
    translucent colours, drawn UNDER the body (in fx.png)."""
    im = np.zeros((CH, CW, 4), np.uint8)
    n = int(frames_d[f].get("trail", 0))
    nf = len(frames_d)
    if "root_local_px" in mv:
        rl = mv["root_local_px"]
    elif "root_m" in mv:
        rl = [[m * PX_PER_M[0], 0.0] for m in mv["root_m"]]
    else:
        rl = [[0.0, 0.0]] * nf
    a = math.radians(move_deg)
    for i in range(min(n, f), 0, -1):
        g = frames_d[f - i]
        lx = -sum(rl[j][0] for j in range(f - i + 1, f + 1))
        ly = -sum(rl[j][1] for j in range(f - i + 1, f + 1))
        dx = lx * math.cos(a) - ly * math.sin(a)
        dy = (lx * math.sin(a) + ly * math.cos(a)) * 0.75
        s, _ = R.draw(g, face0 + g.get("yaw", 0), CW, CH, GX + round(dx), GY + round(dy))
        col = TRAIL[min(i - 1, len(TRAIL) - 1)]
        im[(s >= 0) & (im[:, :, 3] == 0)] = col
    return im


# ---------------------------------------------------------------- tint layers (batch P): white + alpha, the engine
# tints them with any colour (aura / ego / tier colour), e.g. canvas 'source-atop' fill. fx_tint.png = UNDER the body,
# fx_tint_over.png = OVER it. Drawn untinted they read as a white glow.
TINT_A = (255, 245, 210)


def _sil(pose, face):
    s, sk = R.draw(pose, face, CW, CH, GX, GY)
    return s >= 0, sk


def _dilate(m, n=1):
    for _ in range(n):
        p = np.pad(m, 1)
        m = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def tint_under(mv, frames_d, f, face0, move_deg, pose, face):
    im = np.zeros((CH, CW, 4), np.uint8)
    if pose.get("aura_trail"):
        tr = trail_layer(dict(mv), [dict(p, trail=0) for p in frames_d[:f]] + [dict(pose, trail=pose["aura_trail"])] +
                         [dict(p) for p in frames_d[f + 1:]], f, face0, move_deg)
        k = tr[:, :, 3] > 0
        im[k] = TINT_A + (0,)
        im[k, 3] = np.where(tr[k, 3] >= 150, 165, np.where(tr[k, 3] >= 100, 105, 55))
    if pose.get("aura_flare"):
        body, _ = _sil(pose, face)
        w = int(pose["aura_flare"])
        r1 = _dilate(body, 1) & ~body
        r2 = _dilate(body, 1 + w) & ~_dilate(body, 1)
        # flicker: drop every other pixel of the outer ring, phase by frame
        yy, xx = np.mgrid[0:CH, 0:CW]
        r2 &= ((xx + yy + f) % 2 == 0)
        # flames lick upward: extend the outer ring 1-3 px above the top of the silhouette on alternate columns
        top = np.argmax(body, axis=0)
        for x in np.nonzero(body.any(axis=0))[0]:
            ln = 1 + (x * 7 + f * 3) % (2 + w)
            y0 = top[x]
            for t in range(1, ln + 1):
                if 0 <= y0 - 1 - t < CH:
                    r2[y0 - 1 - t, x] = True
        for m_, a_ in ((r2, 90), (r1, 175)):
            im[m_ & (im[:, :, 3] < a_)] = TINT_A + (a_,)
    return im


def tint_over(pose, face, sk, f):
    im = np.zeros((CH, CW, 4), np.uint8)
    a = math.radians(face)
    if pose.get("eyes") and math.sin(a) > -0.35:
        hx, hy = R.proj(sk["head"], GX, GY)
        cx, cy = hx + int(round(math.cos(a) * 2.6)), hy
        lat = int(round(-math.sin(a) * 1.6))
        pts = {(cx + lat, cy), (cx - lat, cy)}
        if pose["eyes"] >= 2:  # glow streaks trailing away from the face
            back = -1 if math.cos(a) >= 0 else 1
            pts |= {(x + back * k, y) for (x, y) in list(pts) for k in (1, 2)}
        for (x, y) in pts:
            if 0 <= y < CH and 0 <= x < CW:
                im[y, x] = (255, 255, 255, 255)
    if pose.get("crackle"):
        body, _ = _sil(pose, face)
        edge = _dilate(body, 2) & ~_dilate(body, 1)
        ys, xs = np.nonzero(edge)
        if len(ys):
            n = int(pose["crackle"])
            for i in range(n):
                j = (i * 977 + f * 131 + 7) % len(ys)
                x, y = xs[j], ys[j]
                dx = 1 if (i + f) % 2 else -1
                for t, (ox, oy) in enumerate(((0, 0), (dx, -1), (0, -2), (dx, -3))):
                    X, Y = x + ox, y + oy
                    if 0 <= Y < CH and 0 <= X < CW:
                        im[Y, X] = (255, 255, 255, 255 - 40 * t)
    if pose.get("ring"):
        x, y, r = pose["ring"]
        w = L2W((x, y, 0), face)
        cx, cy = GX + w[0], GY + w[1] * 0.75
        for k in range(48):
            t = 2 * math.pi * k / 48
            X, Y = int(round(cx + math.cos(t) * r)), int(round(cy + math.sin(t) * r * 0.55))
            if 0 <= Y < CH and 0 <= X < CW:
                im[Y, X] = (255, 255, 255, 230)
    return im


def over_layer(pose, facing, sk):
    """stars circling above the head (stunned) and/or a vision glint, literal colours, drawn OVER the body"""
    im = np.zeros((CH, CW, 4), np.uint8)
    if pose.get("glint"):
        glint_layer(im, pose, facing, sk)
    if pose.get("burst"):
        burst_layer(im, pose, facing)
    if pose.get("stars") is None:
        return im
    hx, hy = R.proj(sk["head"], GX, GY)
    ph = pose["stars"]
    for i in range(3):
        a = ph * 0.9 + i * 2 * math.pi / 3
        x = int(round(hx + math.cos(a) * 6))
        y = int(round(hy - 6 + math.sin(a) * 2))
        pts = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]
        ring = {(px + dx, py + dy) for px, py in pts for dx, dy in pts} - set(pts)
        for (dx, dy) in ring:
            if 0 <= y + dy < CH and 0 <= x + dx < CW:
                im[y + dy, x + dx] = OUTC + (255,)
        for (dx, dy) in pts:
            if 0 <= y + dy < CH and 0 <= x + dx < CW:
                im[y + dy, x + dx] = (STAR if (dx, dy) != (1, 0) and (dx, dy) != (0, 1) else STAR_S) + (255,)
    return im


def to_rgba(slot):
    H, W = slot.shape
    im = np.zeros((H, W, 4), np.uint8)
    for i, n in enumerate(R.NAMES):
        im[slot == i] = tuple(R.SLOTS[n]) + (255,)
    return im


def from_rgba(arr):
    s = np.full(arr.shape[:2], -1, int)
    for i, n in enumerate(R.NAMES):
        s[np.all(arr[:, :, :3] == R.SLOTS[n], axis=2) & (arr[:, :, 3] == 255)] = i
    return s


def ball_hidden_run(frames_d, face):
    """longest run of frames in which the ball (drawn at true depth) is fully covered by the body"""
    run = best = 0
    for pose in frames_d:
        hidden = False
        if pose.get("ball") is not None:
            fc = face + pose.get("yaw", 0)
            s, sk = R.draw(pose, fc, CW, CH, GX, GY)
            w = L2W(pose["ball"], fc)
            if not (w[1] > sk["pel"][1]):
                cx, cy = int(round(GX + w[0])), int(round(GY + w[1] * 0.75 - pose["ball"][2] - 2))
                cov = sum(1 for yy in range(cy - 2, cy + 3) for xx in range(cx - 2, cx + 3)
                          if 0 <= yy < CH and 0 <= xx < CW and s[yy, xx] >= 0)
                hidden = cov >= 24
        run = run + 1 if hidden else 0
        best = max(best, run)
    return best


def solve_row(mv, d, frames):
    """ball choreography solver: pick the smallest body-facing offset (and/or mirrored version) that keeps the
    ball from being hidden for more than one frame in a row on this row."""
    from keys import mirror
    base = R.body_facing(R.DIR_ANGLE[d], mv.get("cheat", False))
    mirrored = [mirror(p) for p in frames]
    best = None
    mdir = R.DIR_ANGLE[d]
    for off in (0, -15, 15, -30, 30, -40, 40, -50, 50):
        rel = (base + off - mdir + 180) % 360 - 180
        if abs(rel) > 50:  # never turn the body more than 50 deg away from the move direction
            continue
        for mir, fr in (((False, frames),) if mv.get("solver_no_mirror") else ((False, frames), (True, mirrored))):
            h = ball_hidden_run(fr, base + off)
            score = (max(0, h - 1), abs(off) + (10 if mir else 0))
            if best is None or score < best[0]:
                best = (score, off, mir, fr)
            if h <= 1:
                return base + off, mir, fr
    return base + best[1], best[2], best[3]


def render(mv):
    out = {}
    solved = {}
    for d in R.DIRS:
        move_deg = R.DIR_ANGLE[d]
        face = R.body_facing(move_deg, mv.get("cheat", False))
        if mv.get("ball_solve"):
            face, mir, fr_solved = solve_row(mv, d, mv["frames"])
            solved[d] = (face, mir)
        frs = []
        face0 = face
        frames_d = mv["frames"]
        if mv.get("ball_solve"):
            frames_d = fr_solved
        elif d in mv.get("mirror_rows", ()):  # choreography: use the mirrored (left-side) version on this row
            from keys import mirror
            frames_d = [mirror(p) for p in frames_d]
        rm = mv.get("row_mods", {}).get(d)
        if rm:  # per-row readability boost (e.g. stronger tilt on rows where the motion is in depth)
            import copy
            frames_d = [copy.deepcopy(p) for p in frames_d]
            for p in frames_d:
                p["roll"] = p.get("roll", 0) * rm.get("roll_k", 1) + rm.get("roll_add", 0)
                p["lean"] = p.get("lean", 0) * rm.get("lean_k", 1) + rm.get("lean_add", 0)
                p["twist"] = p.get("twist", 0) * rm.get("twist_k", 1)
            if "yaw_to" in rm:  # per-row body turn ramped in over the move (matches the next move's row facing)
                nfr = max(1, len(frames_d) - 1)
                for i, p in enumerate(frames_d):
                    p["yaw"] = p.get("yaw", 0) + rm["yaw_to"] * i / nfr
        for f, pose in enumerate(frames_d):
            face = face0 + pose.get("yaw", 0)
            base, sk = R.draw(pose, face, CW, CH, GX, GY)
            vanish = bool(pose.get("vanish"))
            pats = {}
            for p in R.PATTERNS:
                for h in R.HAIRS + ["bald"]:  # per hair shape: hair outlines change which shirt pixels show
                    s, _ = R.draw(pose, face, CW, CH, GX, GY, hair=h, pattern=p)
                    pats[f"{p}_{h}"] = np.where(np.isin(s, [R.ID["jersey2"], R.ID["jersey2_s"]]), s, -1)
            hairs, bands, withh = {}, {}, {"bald": base}
            for h in R.HAIRS:
                s, _ = R.draw(pose, face, CW, CH, GX, GY, hair=h)
                hairs[h] = np.where((s != base) & (s >= 0), s, -1)
                withh[h] = s
            for h in R.HAIRS + ["bald"]:
                s, _ = R.draw(pose, face, CW, CH, GX, GY, hair=h, band=True)
                bands[h] = np.where((s != withh[h]) & (s >= 0), s, -1)
            fx = dust_layer(pose, face) if (pose.get("dust") or pose.get("speed")) else None
            if pose.get("trail"):  # afterimages sit under the dust / speed lines
                tr = trail_layer(mv, frames_d, f, face0, move_deg)
                if fx is not None:
                    keep = fx[:, :, 3] > 0
                    tr[keep] = fx[keep]
                fx = tr
            fxo = over_layer(pose, face, sk) if (pose.get("stars") is not None or pose.get("glint") or pose.get("burst")) else None
            tint = tint_under(mv, frames_d, f, face0, move_deg, pose, face) if (pose.get("aura_trail") or pose.get("aura_flare")) else None
            tinto = tint_over(pose, face, sk, f) if (pose.get("eyes") or pose.get("crackle") or pose.get("ring")) else None
            if vanish:  # near-teleport frames: the body is gone, only the fx remain
                base = np.full_like(base, -1)
                pats = {k: np.full_like(v, -1) for k, v in pats.items()}
                hairs = {k: np.full_like(v, -1) for k, v in hairs.items()}
                bands = {k: np.full_like(v, -1) for k, v in bands.items()}
            ball = None
            if pose.get("ball") is not None:
                w = L2W(pose["ball"], face)
                front = bool(mv.get("ball_on_top")) or w[1] > sk["pel"][1]  # readability cheat: ball never hidden
                ball = [int(round(w[0])), int(round(w[1] * 0.75)), int(round(pose["ball"][2])), bool(front)]  # + hidden
            # shadow hint: centre between pelvis and feet on the ground, width from the foot spread
            gpts = [sk["pel"], sk["legR"]["ank"], sk["legL"]["ank"]]
            xs = [p[0] for p in gpts]
            ys = [p[1] * 0.75 for p in gpts]
            shadow = [int(round(sum(xs) / 3)), int(round(sum(ys) / 3)),
                      int(max(9, round(max(xs) - min(xs) + 6)))]
            # toe positions for QA (ball contact)
            toes = {k: R.proj(sk[k]["toe"], GX, GY) for k in ("legR", "legL")}
            toes["head"] = R.proj(sk["head"], GX, GY)
            toes["wrR"] = R.proj(sk["armR"]["wr"], GX, GY)
            toes["wrL"] = R.proj(sk["armL"]["wr"], GX, GY)
            if ball is not None and not ball[3]:
                cx, cy = GX + ball[0], GY + ball[1] - ball[2] - 2
                cov = sum(1 for yy in range(cy - 2, cy + 3) for xx in range(cx - 2, cx + 3)
                          if 0 <= yy < CH and 0 <= xx < CW and base[yy, xx] >= 0)
                ball.append(bool(cov >= 24))
            elif ball is not None:
                ball.append(False)
            frs.append(dict(base=base, pat=pats, hair=hairs, band=bands, fx=fx, fxo=fxo, tint=tint, tinto=tinto, ball=ball, shadow=shadow,
                            toes=toes, face=face0))
        out[d] = frs
    if solved:
        out["_solved"] = solved
    return out


def build(name):
    mv = load_move(name)
    data = render(mv)
    solved = data.pop("_solved", None)
    frames = len(mv["frames"])
    acc = np.zeros((CH, CW), bool)
    for d in R.DIRS:
        for fr in data[d]:
            acc |= fr["base"] >= 0
            for k in ("pat", "hair", "band"):
                for ov in fr[k].values():
                    acc |= ov >= 0
            if fr["fx"] is not None:
                acc |= fr["fx"][:, :, 3] > 0
            if fr["fxo"] is not None:
                acc |= fr["fxo"][:, :, 3] > 0
            for k_ in ("tint", "tinto"):
                if fr.get(k_) is not None:
                    acc |= fr[k_][:, :, 3] > 0
    ys, xs = np.nonzero(acc)
    if ys.min() == 0 or xs.min() == 0 or ys.max() == CH - 1 or xs.max() == CW - 1:
        raise SystemExit(f"{name}: content touches the work canvas edge - enlarge CW/CH")
    half = max(GX - xs.min(), xs.max() + 1 - GX) + 1
    x0, x1 = GX - half, GX + half
    y0, y1 = ys.min() - 1, ys.max() + 2
    fw, fh = int(x1 - x0), int(y1 - y0)
    odir = os.path.join(ROOT, name)
    os.makedirs(odir, exist_ok=True)
    # overrides
    ovdir = os.path.join(ROOT, "overrides", name)
    n_over = 0
    for r, d in enumerate(R.DIRS):
        for c, fr in enumerate(data[d]):
            p = os.path.join(ovdir, f"{d}_{c}.png")
            if os.path.exists(p):
                arr = np.array(Image.open(p).convert("RGBA"))
                full = np.full((CH, CW), -1, int)
                full[y0:y1, x0:x1] = from_rgba(arr)
                fr["base"] = full
                n_over += 1

    def sheet(get, rgba=False):
        im = np.zeros((fh * 8, fw * frames, 4), np.uint8)
        for r, d in enumerate(R.DIRS):
            for c, fr in enumerate(data[d]):
                g = get(fr)
                if g is None:
                    continue
                g = g[y0:y1, x0:x1]
                im[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw] = g if rgba else to_rgba(g)
        return Image.fromarray(im)
    sheets = {"body": "body.png"}
    sheet(lambda fr: fr["base"]).save(os.path.join(odir, "body.png"))
    os.makedirs(os.path.join(odir, "patterns"), exist_ok=True)
    for p in R.PATTERNS:
        for h in R.HAIRS + ["bald"]:
            sheet(lambda fr, k=f"{p}_{h}": fr["pat"][k]).save(os.path.join(odir, "patterns", f"{p}_{h}.png"))
            sheets[f"pattern_{p}_{h}"] = f"patterns/{p}_{h}.png"
    for h in R.HAIRS:
        sheet(lambda fr, h=h: fr["hair"][h]).save(os.path.join(odir, f"hair_{h}.png"))
        sheets[f"hair_{h}"] = f"hair_{h}.png"
    for h in R.HAIRS + ["bald"]:
        sheet(lambda fr, h=h: fr["band"][h]).save(os.path.join(odir, f"headband_{h}.png"))
        sheets[f"headband_{h}"] = f"headband_{h}.png"
    origin = [int(GX - x0), int(GY - y0)]
    atlas = {
        "name": name, "category": "nes3", "frame_w": fw, "frame_h": fh, "frames": frames,
        "durations": mv["durations"], "dirs": R.DIRS, "origin": {d: origin for d in R.DIRS},
        "scale": 1, "draw_scale": 2, "loop": mv.get("loop", False),
        "layout": "rows = dirs (E,SE,S,SW,W,NW,N,NE), cols = frames", "sheets": sheets,
        "ball_in_sheet": False, "footedness": "right (mirror horizontally + swap E<->W, SE<->SW, NE<->NW for left)",
        "events": mv.get("events", {}),
        "compose": "fx (under) -> body -> hair_<h> -> headband_<h> -> patterns/<p>_<h> (same hair shape; only over jersey/jersey_s) -> recolour",
        "shadow": {d: [fr["shadow"] for fr in data[d]] for d in R.DIRS},
        "shadow_note": "shadow[dir][f] = [dx, dy, width_px] relative to origin; draw ../shadow.png scaled to width",
        "body_facing_deg": {d: data[d][0]["face"] for d in R.DIRS},
    }
    if mv.get("cycle") == "distance":
        tr = mv["body_travel_px_per_frame"]
        atlas["cycle"] = "distance"
        atlas["stride_m"] = round(frames * tr / PX_PER_M[0], 3)
        atlas["stride_note"] = "frame = floor(dist / stride_m * frames) % frames (same metres in every direction)"
    if "root_m" in mv:
        atlas["root_m"] = mv["root_m"]
        atlas["root_px"] = {d: [[round(m * PX_PER_M[0] * math.cos(math.radians(R.DIR_ANGLE[d])), 2),
                                 round(m * PX_PER_M[1] * math.sin(math.radians(R.DIR_ANGLE[d])), 2)]
                                for m in mv["root_m"]] for d in R.DIRS}
        atlas["root_note"] = "root_m[f] = metres to move the player along the row's direction when frame f starts; root_px per row"
    if "root_local_px" in mv:
        rl = mv["root_local_px"]
        atlas["root_local_m"] = [[round(x / PX_PER_M[0], 4), round(y / PX_PER_M[0], 4)] for x, y in rl]
        atlas["root_px"] = {}
        for d in R.DIRS:
            a_ = math.radians(R.DIR_ANGLE[d])
            atlas["root_px"][d] = [[round(x * math.cos(a_) - y * math.sin(a_), 2),
                                    round((x * math.sin(a_) + y * math.cos(a_)) * 0.75, 2)] for x, y in rl]
        atlas["root_note"] = ("root_local_m[f] = [forward, right] metres to move the player when frame f starts "
                              "(relative to the row's facing); root_px = the same in screen px per row")
    if data["E"][0]["ball"] is not None or any(fr["ball"] for fr in data["E"]):
        atlas["ball"] = {d: [fr["ball"][:4] if fr["ball"] else None for fr in data[d]] for d in R.DIRS}
        atlas["ball_hidden"] = {d: [bool(fr["ball"][4]) if fr["ball"] else False for fr in data[d]] for d in R.DIRS}
        atlas["ball_hidden_note"] = ("true when the ball (drawn behind the body) is fully covered on that frame: draw its "
                                     "dark outline over the body ('x-ray')")
        atlas["ball_note"] = ("ball[dir][f] = [dx, dy, h, front] or null: ball ground point relative to origin (px), "
                              "h = height px, front = draw after the body. Draw ../ball.png (5x5, roll frame f%2) "
                              "centred at (dx, dy - h - 2). null = engine owns the ball.")
    if "launch" in mv:
        atlas["launch"] = mv["launch"]
    if any(fr["fx"] is not None for d in R.DIRS for fr in data[d]):
        sheet(lambda fr: fr["fx"], rgba=True).save(os.path.join(odir, "fx.png"))
        atlas["fx"] = "fx.png"
    if any(fr["fxo"] is not None for d in R.DIRS for fr in data[d]):
        sheet(lambda fr: fr["fxo"], rgba=True).save(os.path.join(odir, "fx_over.png"))
        atlas["fx_over"] = "fx_over.png"
        atlas["fx_over_note"] = "literal colours (stars etc.); draw OVER the body"
    for k_, fn_, where in (("tint", "fx_tint.png", "UNDER"), ("tinto", "fx_tint_over.png", "OVER")):
        if any(fr.get(k_) is not None for d in R.DIRS for fr in data[d]):
            sheet(lambda fr, k_=k_: fr.get(k_), rgba=True).save(os.path.join(odir, fn_))
            atlas["fx_tint" if k_ == "tint" else "fx_tint_over"] = fn_
            atlas["fx_tint_note"] = ("tint layers: near-white + alpha; fill them with the aura / ego colour (canvas "
                                     "'source-atop') and draw fx_tint UNDER the body (after fx.png), fx_tint_over "
                                     "OVER it (eyes, crackle, rings). Untinted they read as a white glow.")
    if "fx" in atlas:
        atlas["fx_note"] = "literal colours (dust, speed lines); draw UNDER the body"
    if solved:
        atlas["mirrored_rows"] = [d for d in R.DIRS if solved[d][1]]
        atlas["solver_note"] = ("ball choreography solver: per row, the body facing was turned by the smallest "
                                "offset (and/or the move mirrored to the left foot) that keeps the ball visible")
    atlas.update(mv.get("atlas", {}))
    with open(os.path.join(odir, "atlas.json"), "w") as f:
        json.dump(atlas, f, indent=1)
    # QA sidecar (not for the game)
    qa = {"bbox": [int(x0), int(y0), fw, fh],
          "toes": {d: [[list(map(int, fr["toes"]["legR"])), list(map(int, fr["toes"]["legL"])),
                        list(map(int, fr["toes"]["head"])), list(map(int, fr["toes"]["wrR"])),
                        list(map(int, fr["toes"]["wrL"]))] for fr in data[d]]
                   for d in R.DIRS}}
    with open(os.path.join(odir, ".qa_meta.json"), "w") as f:
        json.dump(qa, f)
    print(f"{name}: {fw}x{fh} origin {origin} overrides {n_over}")


def shared():
    # shadow sprite (engine scales it to width): 13x5
    sh = Image.new("RGBA", (13, 5))
    for y in range(5):
        for x in range(13):
            if ((x + 0.5 - 6.5) / 6.5) ** 2 + ((y + 0.5 - 2.5) / 2.5) ** 2 <= 1:
                sh.putpixel((x, y), (0, 0, 0, 80))
    sh.save(os.path.join(ROOT, "shadow.png"))
    B = [[".XXX.", "XwwsX", "XwKsX", "XssSX", ".XXX."], [".XXX.", "XwKsX", "XwwsX", "XKsSX", ".XXX."]]
    C = {"X": (20, 16, 36, 255), "w": (250, 250, 246, 255), "s": (176, 182, 200, 255), "S": (120, 126, 150, 255),
         "K": (40, 40, 52, 255)}
    ball = Image.new("RGBA", (10, 5))
    for i, pat in enumerate(B):
        for y, row in enumerate(pat):
            for x, c in enumerate(row):
                if c in C:
                    ball.putpixel((i * 5 + x, y), C[c])
    ball.save(os.path.join(ROOT, "ball.png"))
    json.dump({"slots": {k: list(v) for k, v in R.SLOTS.items()},
               "shade_note": "*_s = shade tone; recolor3.shade() derives one from any main colour",
               "sleeves": "short: forearm := skin tones; long: forearm := sleeve tones",
               "hair_shapes": R.HAIRS + ["bald"], "patterns": ["plain"] + R.PATTERNS,
               "literal": {"ball.png": "final colours", "shadow.png": "black alpha 80", "fx.png": "dust, final colours"}},
              open(os.path.join(ROOT, "slots.json"), "w"), indent=1)


if __name__ == "__main__":
    shared()
    names = sys.argv[1:] or [n[:-5] for n in sorted(os.listdir(os.path.join(ROOT, "moves"))) if n.endswith(".json")]
    from multiprocessing import Pool
    with Pool(2) as pool:
        pool.map(build, names)
