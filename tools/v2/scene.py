"""v2 scene renderer: actors (each a separate slot-colour layer) + one FX layer.

Move format (same as v1 'turnmoves'): fn(d) -> [(parts, ms), ...] with parts keys
  body  [(pose, turn, x, z[, role])]   role: None main, 'r' opponent, 'B' teammate,
                                        'P' opposing keeper, 'P*' keeper who is the main actor
  ghost [(pose, turn, x, z)]          afterimages
  ball  (x, h, z, spin)
  fx / pre  effect tuples (v1 names; positions in world units)
"""
import math
import numpy as np
from v2 import (S, SCENE_TILT, DIRS, Cam, Layer, render_actor, BALL, FXMAP, LIGHT, outline)

CW, CH, CX, CY = 400, 400, 200, 260
BR = 3.0          # ball radius in world units (so ball centre sits BR above the grass)

ROLE = {None: 'main', 'r': 'opp', 'B': 'mate', 'P': 'keeper', 'P*': 'main_keeper'}


def cam0(d):
    return Cam(d, tilt=SCENE_TILT)


def P(c, x, h, z):
    (X, Y), D = c.proj(np.array([x, h, z], float), CX, CY + 0.5)
    return X, Y, D


def fxc(col):
    return FXMAP.get(col, col)


class Frame:
    def __init__(self):
        self.actors = []      # dicts: id, layer, anchor, depth
        self.fx = Layer(CW, CH)
        self.occupied = np.zeros((CH, CW), bool)


def _free(fr, x, y):
    return 0 <= x < CW and 0 <= y < CH and not fr.occupied[y, x] and fr.fx.c[y, x] == '.'


def _put(fr, x, y, ch, over=False):
    x, y = int(x), int(y)
    if 0 <= x < CW and 0 <= y < CH and (over or (not fr.occupied[y, x] and fr.fx.c[y, x] == '.')):
        fr.fx.c[y, x] = ch


# ---------------------------------------------------------------- effects (scaled)
def burst(fr, cx, cy, r, col='W', col2='Y'):
    col, col2 = fxc(col), fxc(col2)
    cx, cy = int(cx), int(cy)
    R = int(r * S)
    for dd in range(2, R + 1):
        c = col if dd < R - 2 else col2
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            _put(fr, cx + dx * dd, cy + dy * dd, c, True)
        if dd <= R - 3:
            for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                _put(fr, cx + dx * int(dd * 0.75), cy + dy * int(dd * 0.75), col2, True)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            _put(fr, cx + dx, cy + dy, fxc('W'), True)


def trail(fr, x0, y0, x1, y1, cols=('Y', 'O', 'R'), width=5):
    cols = [fxc(c) for c in cols]
    L = max(1, math.hypot(x1 - x0, y1 - y0))
    n = int(L * 2)
    wpx = width * S
    for i in range(n):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        r = (1 - t) * wpx / 2
        col = cols[min(len(cols) - 1, int(t * len(cols)))]
        for yy in range(int(y - r), int(y + r) + 1):
            for xx in range(int(x - r), int(x + r) + 1):
                if (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 <= r * r + 0.3:
                    if 0 <= xx < CW and 0 <= yy < CH and (fr.fx.c[yy, xx] in '.123456' and (not fr.occupied[yy, xx] or col == cols[0])):
                        fr.fx.c[yy, xx] = col


def dust(fr, X, Y, size=1):
    pts = [(-4, 0), (-3, 0), (-4, -1), (3, 0), (4, 0), (4, -1)]
    if size > 1:
        pts += [(-6, -1), (-6, -2), (-5, -2), (6, -1), (6, -2), (5, -2)]
    for dx, dy in pts:
        for ex in (0, 1):
            for ey in (0, 1):
                _put(fr, X + dx * S + ex, Y + dy * S + ey, '6')


def shadow(fr, X, Y, wpx):
    for y in (int(Y), int(Y) + 1):
        for x in range(int(X - wpx / 2), int(X + wpx / 2)):
            if (x + y) % 2 == 0:
                _put(fr, x, y, 'k')


def dotted(fr, pts, col, step=2):
    col = fxc(col)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for k in range(n):
            if k % step == 0:
                _put(fr, round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n), col)


def ellipse_ring(fr, d, x, h, z, rx, phase, col='W', ground=False):
    c = cam0(d)
    col = fxc(col)
    for k in range(64):
        t = k / 64 * 2 * math.pi + phase
        if (k // 3) % 2:
            continue
        X, Y, _ = P(c, x + rx * math.cos(t), h, z + rx * math.sin(t))
        _put(fr, X, Y, col)


def aura(fr, lay, cols=('Y', 'O')):
    m = lay.c != '.'
    cur = m.copy()
    for i, col in enumerate(cols):
        dd = cur.copy()
        dd[1:, :] |= cur[:-1, :]; dd[:-1, :] |= cur[1:, :]; dd[:, 1:] |= cur[:, :-1]; dd[:, :-1] |= cur[:, 1:]
        ring = dd & ~cur
        ys, xs = np.nonzero(ring)
        for y, x in zip(ys, xs):
            if i == 0 or (x + y) % 2 == 0:
                _put(fr, x, y, fxc(col))
        cur = dd


def lines_behind(fr, d, x, z, dirx, dirz, n=4, length=9, col='W', phase=0):
    c = cam0(d)
    for k in range(n):
        h = 4 + k * 3.2
        off = ((k * 5 + phase * 3) % 5) - 2
        for s in np.arange(2.5 + off * 0.5, 2.5 + length - (k % 2) * 2, 0.25):
            X, Y, _ = P(c, x - dirx * s, h, z - dirz * s)
            _put(fr, X, Y, fxc(col))


def ghost(fr, lay, col='L'):
    ys, xs = np.nonzero(lay.c != '.')
    for y, x in zip(ys, xs):
        if (x + y) % 2 == 0:
            _put(fr, x, y, fxc(col))


def draw_ball(fr, d, x, h, z, spin, occluders):
    X, Y, D = P(cam0(d), x, h + BR, z)
    if h > 2.5:
        Xs, Ys, _ = P(cam0(d), x, 0, z)
        shadow(fr, Xs, Ys, 10)
    src = BALL[spin % len(BALL)]
    n = src.shape[0]
    x0, y0 = int(round(X - n / 2)), int(round(Y - n / 2))
    nearer = [m for (Dp, m) in occluders if Dp > D + 1.0]
    for j in range(n):
        for i in range(n):
            ch = src[j, i]
            if ch == '.':
                continue
            yy, xx = y0 + j, x0 + i
            if 0 <= yy < CH and 0 <= xx < CW and not any(m[yy, xx] for m in nearer):
                fr.fx.c[yy, xx] = ch
    return X, Y


# ---------------------------------------------------------------- one frame
def render_parts(parts, d):
    fr = Frame()
    c0 = cam0(d)
    role_count = {}
    drawn = []
    main_lay = None
    for b in parts.get('body', []):
        pose, turn, x, z = b[:4]
        role = ROLE[b[4] if len(b) > 4 else None]
        k = role_count.get(role, 0); role_count[role] = k + 1
        aid = role if role in ('main', 'main_keeper') else f'{role}{k + 1}'
        X, Y, D = P(c0, x, 0, z)
        lay, anchor, held, _ = render_actor(pose, d, CW, CH, X, Y, turn)
        drawn.append(dict(id=aid, layer=lay, anchor=anchor, depth=D, held=held, pose=pose, turn=turn, x=x, z=z))
        fr.occupied |= lay.c != '.'
        if role in ('main', 'main_keeper'):
            main_lay = lay
    drawn.sort(key=lambda a: round(a['depth'], 1))
    fr.actors = drawn
    for a in drawn:      # soft ground shadow under every actor (semi-transparent 'k')
        p = a['pose']
        cb = Cam(DIRS[(DIRS.index(d) + a['turn']) % 8])
        Xa, Ya, _ = P(c0, a['x'], 0, a['z'])
        (Xs, Ys), _ = cb.proj(np.array([0.0, 0.0, p.get('dz', 0.0)]), Xa, Ya)
        lying = 'ground' in p and abs(p.get('torso', 0)) > 45
        rx, ry = (11.0, 3.2) if lying else (7.5, 2.6)
        for yy in range(int(Ys - ry - 1), int(Ys + ry + 2)):
            for xx in range(int(Xs - rx - 1), int(Xs + rx + 2)):
                if ((xx + 0.5 - Xs) / rx) ** 2 + ((yy + 0.5 - Ys - 0.5) / ry) ** 2 < 1:
                    _put(fr, xx, yy, 'k')
    for g in parts.get('ghost', []):
        pose, turn, x, z = g[:4]
        X, Y, _ = P(c0, x, 0, z)
        lay, _, _, _ = render_actor(pose, d, CW, CH, X, Y, turn)
        ghost(fr, lay)

    def apply(fxlist):
        for f in fxlist:
            k = f[0]
            if k == 'smear':
                ellipse_ring(fr, d, f[1], f[2], f[3], f[4], f[5])
            elif k == 'lines':
                dx_, dz_ = (f[4], f[5]) if len(f) > 5 else (-1, 0)
                lines_behind(fr, d, f[1], f[2], dx_, dz_, phase=f[3])
            elif k == 'dust':
                X, Y, _ = P(c0, f[1], 0, f[2]); dust(fr, X, Y, 2)
            elif k == 'swoosh':
                dotted(fr, [P(c0, x, 1.0, z)[:2] for x, z in f[1]], 'W')
            elif k == 'trail':
                X0, Y0, _ = P(c0, f[1], BR, f[2]); X1, Y1, _ = P(c0, f[3], BR, f[4])
                trail(fr, X0, Y0, X1, Y1, ('W', 'G'), 3)
            elif k == 'aura':
                cols = f[1] if len(f) > 1 else ('Y', 'O')
                if main_lay is not None:
                    aura(fr, main_lay, cols)
            elif k == 'ring':
                ellipse_ring(fr, d, f[1], 0.3, f[2], f[3], 0.0, f[4] if len(f) > 4 else 'W')
            elif k == 'burst3':
                X, Y, _ = P(c0, f[1], f[2], f[3])
                burst(fr, X, Y, f[4], f[5] if len(f) > 5 else 'W', f[6] if len(f) > 6 else 'Y')
            elif k == 'trail3':
                X0, Y0, _ = P(c0, f[1], f[2] + BR, f[3]); X1, Y1, _ = P(c0, f[4], f[5] + BR, f[6])
                trail(fr, X0, Y0, X1, Y1, f[7] if len(f) > 7 else ('Y', 'O', 'R'), f[8] if len(f) > 8 else 6)
            elif k == 'vortex':
                ellipse_ring(fr, d, f[1], f[2] + BR, f[3], f[4], f[5], f[6] if len(f) > 6 else 'L')
                ellipse_ring(fr, d, f[1], f[2] + BR, f[3], f[4] * 0.6, f[5] + 1.0, 'W')
            elif k == 'arc3':
                dotted(fr, [P(c0, x, h + BR, z)[:2] for x, h, z in f[1]], f[2] if len(f) > 2 else 'W')
    apply(parts.get('pre', []))
    apply(parts.get('fx', []))
    occl = [(a['depth'], a['layer'].c != '.') for a in drawn]
    ballpos = None
    if 'ball' in parts:
        bx, bh, bz, sp = parts['ball']
        ballpos = draw_ball(fr, d, bx, bh, bz, sp, occl)
    for a in drawn:   # balls held in hands (base anims)
        if a['held'] is not None:
            hx, hh, hz = a['held']
            Xa, Ya, Da = P(c0, a['x'], 0, a['z'])
            # held position is in the actor's own (turned) frame - project with the body camera
            cb = Cam(DIRS[(DIRS.index(d) + a['turn']) % 8])
            (Xh, Yh), Dh = cb.proj(a['held'], Xa, Ya)
            n = BALL[0].shape[0]
            for j in range(n):
                for i in range(n):
                    ch = BALL[0][j, i]
                    if ch != '.':
                        yy, xx = int(Yh - n / 2) + j, int(Xh - n / 2) + i
                        if 0 <= yy < CH and 0 <= xx < CW:
                            if Dh < -0.6 and a['layer'].c[yy, xx] != '.':
                                continue
                            fr.fx.c[yy, xx] = ch
            ballpos = (Xh, Yh)
    fr.ballpos = ballpos
    return fr


def render_move(fn, d):
    return [(render_parts(parts, d), ms) for parts, ms in fn(d)]
