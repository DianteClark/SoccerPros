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
from v2 import (S, SCENE_TILT, DIRS, Cam, Layer, render_actor, BALL, FXMAP, LIGHT, outline, FXRAMP, FXDIGIT)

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


# ---------------------------------------------------------------- effects (scaled, v3)
def ramp(col):
    """v1 letter / v2 digit -> 4 fx chars light->dark"""
    col = FXDIGIT.get(col, col)
    return FXRAMP.get(col, FXRAMP['W'])


def _free_px(fr, x, y):
    return 0 <= x < CW and 0 <= y < CH and not fr.occupied[y, x]


def burst(fr, cx, cy, r, col='W', col2='Y'):
    """impact flash: hot core disc, 8 tapered spikes (long/short), outer sparks"""
    R = r * S
    a, b = ramp(col), ramp(col2)
    pts = {}
    for yy in range(int(cy - R - 2), int(cy + R + 3)):
        for xx in range(int(cx - R - 2), int(cx + R + 3)):
            dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
            d = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            k = (ang / (math.pi / 4)) % 1.0
            k = min(k, 1 - k) * 2                       # 0 at a spike axis, 1 between spikes
            long_ = int(round(ang / (math.pi / 4))) % 2 == 0
            lim = R * (1.0 if long_ else 0.62)
            core = R * 0.32
            if d < core:
                pts[(xx, yy)] = a[0] if d < core * 0.6 else b[0]
            elif d < lim and k < 0.34 * (1 - d / lim) + 0.04:
                t = d / lim
                pts[(xx, yy)] = b[0] if (k < 0.12 * (1 - t) and t < 0.6) else (b[1] if t < 0.75 else b[2])
    # rim: darkest tone around everything
    for (x, y), ch in list(pts.items()):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in pts and math.hypot(q[0] + 0.5 - cx, q[1] + 0.5 - cy) > R * 0.3:
                pts.setdefault(('rim',) + q, b[3])
    for k, ch in pts.items():
        if k[0] == 'rim':
            _put(fr, k[1], k[2], ch)
        else:
            _put(fr, k[0], k[1], ch, True)
    # shockwave ring (flattened ellipse, broken into dashes)
    rr = R * 1.45
    for k in range(72):
        ang = k / 72 * 2 * math.pi
        if (k // 3) % 3 == 2:
            continue
        _put(fr, cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 0.55, b[1] if math.sin(ang) < 0 else a[1])
    # sparks
    for i in range(6):
        ang = i * 1.047 + 0.5
        d = R * 1.25
        _put(fr, cx + math.cos(ang) * d, cy + math.sin(ang) * d, a[0])


def trail(fr, x0, y0, x1, y1, cols=('Y', 'O', 'R'), width=5):
    """comet streak: widest at (x0, y0) (the ball), tapering to (x1, y1).
    Layers: white-hot core, colour body, rim in the darkest tone; the tail breaks up."""
    cols = list(cols)
    rmp = ramp(cols[0] if cols[0] not in ('W',) or len(cols) == 1 else cols[1])
    hot = ramp(cols[0])[0]
    L = max(1, math.hypot(x1 - x0, y1 - y0))
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    R0 = width * S / 2
    xs0, xs1 = int(min(x0, x1) - R0 - 2), int(max(x0, x1) + R0 + 3)
    ys0, ys1 = int(min(y0, y1) - R0 - 2), int(max(y0, y1) + R0 + 3)
    body = {}
    for yy in range(ys0, ys1):
        for xx in range(xs0, xs1):
            px, py = xx + 0.5 - x0, yy + 0.5 - y0
            along = px * ux + py * uy
            if along < -R0 * 0.6 or along > L:
                continue
            across = abs(-px * uy + py * ux)
            t = max(0.0, along) / L
            r = R0 * (1 - t) ** 0.8 if along >= 0 else math.sqrt(max(0, R0 ** 2 - along ** 2))
            if across >= r:
                continue
            q = across / max(r, 0.01)
            if t > 0.72 and ((xx * 3 + yy * 5) % 4 == 0):
                continue                                  # tail breaks up
            if q < 0.38 and t < 0.6:
                ch = hot
            elif q < 0.72:
                ch = rmp[1] if t < 0.55 else rmp[2]
            else:
                ch = rmp[2] if t < 0.45 else rmp[3]
            body[(xx, yy)] = ch
    for (xx, yy), ch in body.items():
        if 0 <= xx < CW and 0 <= yy < CH and (not fr.occupied[yy, xx] or ch == hot):
            if fr.fx.c[yy, xx] == '.' or ch in (hot, rmp[1]):
                fr.fx.c[yy, xx] = ch


def dust(fr, X, Y, size=1):
    """two puffy clouds kicked out sideways"""
    g = ramp('G')
    for side in (-1, 1):
        for k, (ox, oy, r) in enumerate(((5.0, -1.0, 2.6), (8.5, -2.5, 1.9), (3.0, -3.2, 1.6))[:2 + (size > 1)]):
            cx, cy = X + side * ox * S * 0.8, Y + oy
            for yy in range(int(cy - r - 1), int(cy + r + 2)):
                for xx in range(int(cx - r - 1), int(cx + r + 2)):
                    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
                    d = math.hypot(dx, dy * 1.2)
                    if d < r:
                        lit = (-dx * 0.6 - dy * 0.8) / r
                        ch = g[0] if lit > 0.45 else (g[1] if lit > -0.25 else g[2])
                        _put(fr, xx, yy, ch)
                    elif d < r + 1:
                        _put(fr, xx, yy, g[3])


def shadow(fr, X, Y, wpx):
    rx, ry = wpx / 2, max(1.5, wpx / 5)
    for yy in range(int(Y - ry - 1), int(Y + ry + 2)):
        for xx in range(int(X - rx - 1), int(X + rx + 2)):
            if ((xx + 0.5 - X) / rx) ** 2 + ((yy + 0.5 - Y) / ry) ** 2 < 1:
                _put(fr, xx, yy, 'k')


def dotted(fr, pts, col, step=2):
    """swoosh / arc: a 2px ribbon fading along its length (light at the newest end)"""
    rm = ramp(fxc(col))
    seg = list(zip(pts, pts[1:]))
    tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in seg) or 1
    acc = 0
    for (x0, y0), (x1, y1) in seg:
        L = math.hypot(x1 - x0, y1 - y0)
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for k in range(n):
            t = (acc + L * k / n) / tot
            x, y = round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)
            ch = rm[2] if t < 0.3 else (rm[1] if t < 0.7 else rm[0])
            if t < 0.3 and k % 2:
                continue
            _put(fr, x, y, ch)
            if t > 0.45:
                _put(fr, x, y + 1, rm[2] if t < 0.8 else rm[1])
        acc += L


def ellipse_ring(fr, d, x, h, z, rx, phase, col='W', ground=False):
    """solid smear arc (3/4 of a ring) brightening toward its head; for ground rings a full ring"""
    c = cam0(d)
    rm = ramp(fxc(col))
    n = 96
    span = 1.0 if ground else 0.72
    for k in range(n):
        u = k / n
        if u > span:
            break
        t = u * 2 * math.pi + phase
        X, Y, _ = P(c, x + rx * math.cos(t), h, z + rx * math.sin(t))
        w = u / span if not ground else 1.0
        ch = rm[0] if w > 0.75 else (rm[1] if w > 0.35 else rm[2])
        _put(fr, X, Y, ch)
        if w > 0.4:
            _put(fr, X, Y + 1, rm[2] if w < 0.8 else rm[1])


def aura(fr, lay, cols=('Y', 'O')):
    m = lay.c != '.'
    cur = m.copy()
    r0, r1 = ramp(cols[0]), ramp(cols[-1])
    for i in range(3):
        dd = cur.copy()
        dd[1:, :] |= cur[:-1, :]; dd[:-1, :] |= cur[1:, :]; dd[:, 1:] |= cur[:, :-1]; dd[:, :-1] |= cur[:, 1:]
        ring = dd & ~cur
        ys, xs = np.nonzero(ring)
        for y, x in zip(ys, xs):
            if i == 0:
                _put(fr, x, y, r0[0])
            elif i == 1:
                _put(fr, x, y, r0[1])
            elif (x + y) % 2 == 0:
                _put(fr, x, y, r1[2])
        cur = dd
    # rising flame licks above the head
    ys, xs = np.nonzero(m)
    if len(ys):
        top = ys.min()
        for k, x in enumerate(range(xs.min(), xs.max() + 1, 3)):
            col = np.nonzero(m[:, x])[0]
            if not len(col):
                continue
            y0 = col[0] - 3
            hgt = 2 + (k * 7) % 4
            for j in range(hgt):
                _put(fr, x, y0 - j, r0[1] if j < hgt - 1 else r1[2])


def lines_behind(fr, d, x, z, dirx, dirz, n=4, length=9, col='W', phase=0):
    """tapered speed lines: thick bright head near the player, thin dim tail"""
    c = cam0(d)
    rm = ramp(fxc(col))
    for k in range(n + 1):
        h = 3 + k * 2.9
        off = ((k * 5 + phase * 3) % 5) - 2
        Lk = length - (k % 2) * 2.5
        s0 = 2.5 + off * 0.5
        for s in np.arange(s0, s0 + Lk, 0.25):
            t = (s - s0) / Lk
            X, Y, _ = P(c, x - dirx * s, h, z - dirz * s)
            _put(fr, X, Y, rm[0] if t < 0.35 else (rm[1] if t < 0.7 else rm[2]))
            if t < 0.3:
                _put(fr, X, Y + 1, rm[1])


def ghost(fr, lay, col='L'):
    """afterimage: dithered fill + solid rim"""
    rm = ramp(fxc(col))
    m = lay.c != '.'
    inner = m.copy()
    inner[1:, :] &= m[:-1, :]; inner[:-1, :] &= m[1:, :]; inner[:, 1:] &= m[:, :-1]; inner[:, :-1] &= m[:, 1:]
    for y, x in zip(*np.nonzero(m)):
        if not inner[y, x]:
            _put(fr, x, y, rm[2])
        elif (x + y) % 2 == 0:
            _put(fr, x, y, rm[1])


def draw_prop(fr, kind, X, Y, dx, dy, occl=None):
    """small hand props in FX colours: card_y / card_r (raised card), flag (linesman), whistle"""
    def put(x, y, ch):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < CW and 0 <= y < CH and not (occl is not None and occl.c[y, x] != '.'):
            fr.fx.c[y, x] = ch
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    if kind in ('card_y', 'card_r'):
        rm = ramp('Y' if kind == 'card_y' else 'R')
        cx, cy = X + ux * 2.5, Y + uy * 2.5
        for j in range(-3, 3):
            for i in range(-2, 2):
                ch = rm[1]
                if i == -2 or j == -3:
                    ch = rm[0]
                if i == 1 or j == 2:
                    ch = rm[2]
                put(cx + i, cy + j, ch)
        for j in range(-4, 4):
            for i in (-3, 2):
                put(cx + i, cy + j, 'k' if False else ramp('W')[3])
        for i in range(-3, 3):
            put(cx + i, cy - 4, ramp('W')[3]); put(cx + i, cy + 3, ramp('W')[3])
    elif kind == 'flag':
        st = ramp('G')
        tipx, tipy = X + ux * 14, Y + uy * 14
        for k in range(15):
            put(X + ux * k, Y + uy * k, st[1] if k % 4 else st[2])
        # flag cloth: 6x5 quartered red/yellow, hanging off the tip on the far side of the stick
        side = 1 if ux <= 0 else -1
        for j in range(5):
            for i in range(6):
                q = (i < 3) != (j < 2)
                ch = ramp('R')[1] if q else ramp('Y')[1]
                if j == 4:
                    ch = ramp('R')[2] if q else ramp('Y')[2]
                put(tipx + side * i - (0 if side > 0 else 0), tipy + j - ux * 0, ch)
        for i in range(-1, 7):
            put(tipx + side * i, tipy - 1, ramp('W')[3])
    elif kind == 'whistle':
        put(X, Y - 1, ramp('W')[1]); put(X + 1, Y - 1, ramp('W')[2])


def draw_ball(fr, d, x, h, z, spin, occluders, dx=0.0):
    X, Y, D = P(cam0(d), x, h + BR, z)
    X += dx
    if h > 2.5:
        Xs, Ys, _ = P(cam0(d), x, 0, z)
        Xs += dx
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
def _ids(parts):
    role_count = {}
    out = []
    for b in parts.get('body', []):
        role = ROLE[b[4] if len(b) > 4 else None]
        k = role_count.get(role, 0); role_count[role] = k + 1
        out.append((role if role in ('main', 'main_keeper') else f'{role}{k + 1}', b))
    return out


def declutter(seq, d, gap=10.0):
    """per-actor sideways screen shift (px) for actors that sit right behind/in front of the main
    actor in this view (S/N crowding). Constant over the move so nothing jitters."""
    c0 = cam0(d)
    stats = {}
    for parts, _ in seq:
        ids = _ids(parts)
        main = [b for i, b in ids if i in ('main', 'main_keeper')]
        if not main:
            continue
        MX, MY, _ = P(c0, main[0][2], 0, main[0][3])
        for i, b in ids:
            if i in ('main', 'main_keeper'):
                continue
            X, Y, _ = P(c0, b[2], 0, b[3])
            st = stats.setdefault(i, [])
            st.append((X - MX, Y - MY))
    shifts = {}
    alt = 1
    for i, st in sorted(stats.items()):
        over = [dx for dx, dy in st if abs(dx) < gap and 2 < abs(dy) < 40]
        if len(over) >= max(1, 0.4 * len(st)):
            med = sorted(over)[len(over) // 2]
            sgn = (1 if med > 0 else -1) if abs(med) > 1 else alt
            alt = -alt
            shifts[i] = sgn * (gap - abs(med))
    return shifts


def render_parts(parts, d, shifts=None):
    shifts = shifts or {}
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
        X += shifts.get(aid, 0.0)
        lay, anchor, held, _ = render_actor(pose, d, CW, CH, X, Y, turn)
        drawn.append(dict(id=aid, layer=lay, anchor=anchor, depth=D, held=held, pose=pose, turn=turn, x=x, z=z, sx=shifts.get(aid, 0.0)))
        fr.occupied |= lay.c != '.'
        if role in ('main', 'main_keeper'):
            main_lay = lay
    drawn.sort(key=lambda a: round(a['depth'], 1))
    fr.actors = drawn
    for a in drawn:      # soft ground shadow under every actor (semi-transparent 'k')
        p = a['pose']
        cb = Cam(DIRS[(DIRS.index(d) + a['turn']) % 8])
        Xa, Ya, _ = P(c0, a['x'], 0, a['z'])
        Xa += a['sx']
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
                ellipse_ring(fr, d, f[1], 0.3, f[2], f[3], 0.0, f[4] if len(f) > 4 else 'W', ground=True)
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
        # a ball at a shifted actor's feet follows that actor (blend by distance)
        bdx = 0.0
        best = None
        for a in drawn:
            if a['sx']:
                dist = math.hypot(a['x'] - bx, a['z'] - bz)
                if dist < 8 and (best is None or dist < best[0]):
                    best = (dist, a['sx'] * max(0.0, 1 - max(0.0, dist - 3) / 5))
        if best:
            bdx = best[1]
        ballpos = draw_ball(fr, d, bx, bh, bz, sp, occl, bdx)
    for a in drawn:   # balls held in hands (base anims)
        if a['held'] is not None and a['held'][0] == 'prop':
            _, kind, hand, elbow = a['held']
            Xa, Ya, Da = P(c0, a['x'], 0, a['z'])
            Xa += a['sx']
            cb = Cam(DIRS[(DIRS.index(d) + a['turn']) % 8])
            (Xh, Yh), Dh = cb.proj(hand, Xa, Ya)
            (Xe, Ye), _ = cb.proj(elbow, Xa, Ya)
            draw_prop(fr, kind, Xh, Yh, Xh - Xe, Yh - Ye, a['layer'] if Dh < -0.6 else None)
            continue
        if a['held'] is not None:
            hx, hh, hz = a['held']
            Xa, Ya, Da = P(c0, a['x'], 0, a['z'])
            Xa += a['sx']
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
    fr.nosmear = bool(parts.get('nosmear'))
    return fr


NUMKEYS = ('torso', 'head', 'fa', 'fe', 'ba', 'be', 'fl', 'fk', 'bl', 'bk', 'ffoot', 'bfoot', 'aspread', 'lspread',
           'air', 'lift', 'dz', 'ground')
DEFAULTS = dict(torso=0, head=0, fa=175, fe=170, ba=185, be=190, fl=178, fk=182, bl=182, bk=178, aspread=14, lspread=4,
                air=0.0, lift=0.0, dz=0.0)


def _lerp_pose(a, b, t):
    if ('ground' in a) != ('ground' in b):
        return None
    out = dict(a)
    for k in NUMKEYS:
        if k in ('ffoot', 'bfoot'):
            if k in a and k in b:
                out[k] = a[k] + (b[k] - a[k]) * t
            continue
        va, vb = a.get(k, DEFAULTS.get(k)), b.get(k, DEFAULTS.get(k))
        if va is None or vb is None:
            continue
        out[k] = va + (vb - va) * t
    return out


def _pose_delta(a, b):
    return max(abs(a.get(k, DEFAULTS.get(k, 0)) - b.get(k, DEFAULTS.get(k, 0))) for k in ('torso', 'fa', 'ba', 'fl', 'bl', 'fk', 'bk'))


def inbetween(seq, min_ms=130, min_delta=28):
    """Smooth choppy key poses: split long frames whose next pose is far away into
    key (60%) + eased in-between (40%). Only when actors/turns match and no flips."""
    out = []
    for i, (parts, ms) in enumerate(seq):
        nxt = seq[i + 1][0] if i + 1 < len(seq) else None
        if nxt is None or ms < min_ms or 'body' not in parts or 'body' not in nxt:
            out.append((parts, ms)); continue
        A, B = parts['body'], nxt['body']
        if len(A) != len(B) or any(len(a) != len(b) or a[1] != b[1] or (a[4:] != b[4:]) for a, b in zip(A, B)):
            out.append((parts, ms)); continue
        if max(_pose_delta(a[0], b[0]) for a, b in zip(A, B)) < min_delta:
            out.append((parts, ms)); continue
        if max(abs(a[2] - b[2]) + abs(a[3] - b[3]) for a, b in zip(A, B)) > 9:
            out.append((parts, ms)); continue           # big jumps (dashes) stay snappy
        t = 0.45
        body = []
        ok = True
        for a, b in zip(A, B):
            p = _lerp_pose(a[0], b[0], t)
            if p is None:
                ok = False; break
            # keep held-ball flags of the key pose
            body.append((p, a[1], a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t) + tuple(a[4:]))
        if not ok:
            out.append((parts, ms)); continue
        mid = dict(body=body)
        if 'ball' in parts and 'ball' in nxt:
            ba, bb = parts['ball'], nxt['ball']
            mid['ball'] = tuple(ba[j] + (bb[j] - ba[j]) * t for j in range(3)) + (ba[3],)
        elif 'ball' in parts:
            mid['ball'] = parts['ball']
        k1 = int(round(ms * 0.6 / 10) * 10)
        out.append((parts, k1))
        out.append((mid, ms - k1))
    return out


def leg_smear(fr, p0, p1, occl):
    """motion smear for a fast foot: tapered white->grey ribbon from the old to the new foot position"""
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 7:
        return
    rm = ramp('W')
    n = int(L * 2) + 1
    # bow the path a little (feet swing in arcs)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    bow = min(4.0, L * 0.18)
    cx, cy = mx + nx * bow, my + ny * bow
    for k in range(n + 1):
        t = k / n
        x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1
        y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1
        w = 0.5 + 2.2 * t                      # thin at the old end, wide at the foot
        for yy in range(int(y - w), int(y + w) + 1):
            for xx in range(int(x - w), int(x + w) + 1):
                d = math.hypot(xx + 0.5 - x, yy + 0.5 - y)
                if d < w and 0 <= xx < CW and 0 <= yy < CH and not occl[yy, xx] and fr.fx.c[yy, xx] == '.':
                    fr.fx.c[yy, xx] = rm[0] if (d < w * 0.5 and t > 0.4) else (rm[1] if t > 0.25 else rm[2])


def render_move(fn, d, smooth=True):
    seq = fn(d)
    if smooth:
        seq = inbetween(seq)
    shifts = declutter(seq, d)
    out = [(render_parts(parts, d, shifts), ms) for parts, ms in seq]
    # foot smears between consecutive frames (same actor id, big foot travel, no teleport)
    for k in range(1, len(out)):
        a_prev = {a['id']: a for a in out[k - 1][0].actors}
        fr = out[k][0]
        if getattr(fr, 'nosmear', False):
            continue
        for a in fr.actors:
            p = a_prev.get(a['id'])
            if p is None or not hasattr(a['layer'], 'feet_px') or not hasattr(p['layer'], 'feet_px'):
                continue
            if abs(a['x'] - p['x']) + abs(a['z'] - p['z']) > 4 or a['turn'] != p['turn']:
                continue
            for side in (1, -1):
                f0, f1 = p['layer'].feet_px[side], a['layer'].feet_px[side]
                L = math.hypot(f1[0] - f0[0], f1[1] - f0[1])
                if L > 9:
                    leg_smear(fr, f0, f1, fr.occupied)
    return out
