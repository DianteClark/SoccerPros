"""Replay the side-view special moves (moves.py) in 8 directions.

Each move function is run once in 'recording' mode: every player pose and every
effect call is captured with its side-view coordinates. The recording is then
replayed for each facing direction: players are re-drawn with the 8-direction rig
and every effect point is re-projected (forward distance + height).
"""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import moves as M
import rig
import rig3d
from rig import Layer, PAL
from clean import clean_player

SIDE_GROUND = 36          # side view: lowest body row when standing
SCENE_TILT = 1.05         # spacing between things along depth (wider than body tilt so N/S scenes don't pile up)
CW, CH, CX, CY = 200, 180, 100, 110   # big working canvas, ground row CY


# ------------------------------------------------------------------ recording
class Rec:
    def __init__(self):
        self.ops = []

    def put(self, x, y, ch):
        self.ops.append(('put', x, y, ch))


class FrameRec:
    def __init__(self):
        self.pre = []
        self.players = []   # (kind, pose, shirt/col, side_info)
        self.post = []


def _rec(name):
    def f(d, *a, **k):
        d.ops.append((name,) + a + tuple(k.items()))
    return f


def _side_player(pose, shirt='B'):
    lay, info = rig.render_player(pose, 96, 64, shirt=shirt)
    clean_player(lay)
    ys = np.nonzero(np.isin(lay.c, list('KBSrP')).any(axis=1))[0]
    # side layout: GY=37 on a 40-tall canvas; lowest body row standing = 36
    clearance = max(0.0, SIDE_GROUND - ys.max()) if len(ys) else 0.0
    return info, clearance


def rec_scene(items, fx=None, pre=None):
    fr = FrameRec()
    if pre:
        d = Rec(); pre(d); fr.pre = d.ops
    info = {}
    for it in items:
        kind, pose = it[0], it[1]
        extra = it[2] if len(it) > 2 else ('B' if kind == 'p' else 'L')
        inf, clr = _side_player(pose, extra if kind == 'p' else 'B')
        fr.players.append((kind, pose, extra, clr))
        if kind == 'p' and extra in ('B', 'P'):
            info = inf
    if fx:
        d = Rec(); fx(d, info); fr.post = d.ops
    return fr


def rec_frame(pose=None, fx=None, pre=None):
    return rec_scene([('p', pose)] if pose else [], fx, pre)


def record(name):
    saved = {}
    patch = dict(frame=rec_frame, scene=rec_scene,
                 ball=_rec('ball'), shadow=_rec('shadow'), burst=_rec('burst'), trail=_rec('trail'),
                 speed_lines=_rec('speed_lines'), aura=_rec('aura'), dust=_rec('dust'),
                 spiral=_rec('spiral'), swoosh=_rec('swoosh'), rainbow_arc=_rec('rainbow_arc'))
    for k, v in patch.items():
        saved[k] = getattr(M, k); setattr(M, k, v)
    try:
        frames = M.MOVES[name]()
    finally:
        for k, v in saved.items():
            setattr(M, k, v)
    return frames


# ------------------------------------------------------------------ replay
class Proj:
    def __init__(self, d, x0):
        self.cam = rig3d.Cam(d)
        self.d = d
        self.x0 = x0
        self.u = np.array([self.cam.f[0], self.cam.f[1] * SCENE_TILT])
        n = np.linalg.norm(self.u)
        self.u = self.u / n if n else self.u

    def pt(self, x, y):
        """side screen (x, y) -> canvas (X, Y)"""
        z = x - self.x0
        hgt = SIDE_GROUND - y
        return CX + z * self.cam.f[0], CY - hgt + z * self.cam.f[1] * SCENE_TILT

    def depth(self, x):
        return (x - self.x0) * self.cam.f[1]


def opposite(d):
    return rig3d.DIRS[(rig3d.DIRS.index(d) + 4) % 8]


def player_layer(pose, d, shirt, clearance, proj):
    p3 = {k: v for k, v in pose.items() if k not in ('hip', 'facing')}
    facing = pose.get('facing', 1)
    dd = d if facing == 1 else opposite(d)
    if clearance > 0.6:
        p3['air'] = clearance
    lay = rig3d.render(p3, dd, CW, CH, shirt=shirt if shirt != 'L' else 'B', foot_y=CY - 1)
    clean_player(lay)
    # shift so the body sits at its forward distance
    X, Y = proj.pt(pose['hip'][0], SIDE_GROUND)
    dx, dy = int(round(X - CX)), int(round(Y - CY))
    out = Layer(CW, CH)
    h, w = lay.c.shape
    ys, xs = np.nonzero(lay.c != '.')
    for y, x in zip(ys, xs):
        out.put(x + dx, y + dy, lay.c[y, x])
    return out


BALLMASK = None


OCCLUDERS = []   # (depth, mask) of every player in the current frame


def _ball(dst, x, y, spin=0, behind=False, depth=None):
    src = rig._BALL[spin % 3]
    nearer = [m for (Dp, m) in OCCLUDERS if depth is not None and Dp > depth + 1.0]
    x0, y0 = int(round(x - 4)), int(round(y - 4))
    for j in range(8):
        for i in range(8):
            ch = src.c[j, i]
            if ch == '.':
                continue
            yy, xx = y0 + j, x0 + i
            if 0 <= yy < CH and 0 <= xx < CW:
                if any(m[yy, xx] for m in nearer):
                    continue
                dst.c[yy, xx] = ch
    if BALLMASK is not None:
        x0, y0 = int(round(x - 4)), int(round(y - 4))
        BALLMASK[max(0, y0):max(0, y0 + 8), max(0, x0):max(0, x0 + 8)] = True


def run_ops(dst, ops, proj, main_x):
    for op in ops:
        kind, a = op[0], op[1:]
        kw = {}
        while a and isinstance(a[-1], tuple) and len(a[-1]) == 2 and isinstance(a[-1][0], str):
            kw[a[-1][0]] = a[-1][1]; a = a[:-1]
        if kind == 'put':
            X, Y = proj.pt(a[0], a[1]); dst.put(int(X), int(Y), a[2])
        elif kind == 'ball':
            x, y = a[0], a[1]; spin = a[2] if len(a) > 2 else kw.get('spin', 0)
            X, Y = proj.pt(x, y)
            _ball(dst, X, Y, spin, depth=proj.depth(x))
        elif kind == 'shadow':
            cx, gy = a[0], a[1]; wd = a[2] if len(a) > 2 else kw.get('wdt', 10)
            X, Y = proj.pt(cx, SIDE_GROUND)
            if 0 <= Y < CH - 2 and wd / 2 < X < CW - wd / 2:
                rig.shadow(dst, X, int(round(Y)), wd)
        elif kind == 'burst':
            X, Y = proj.pt(a[0], a[1]); rig.burst(dst, X, Y, *a[2:], **kw)
        elif kind == 'trail':
            X0, Y0 = proj.pt(a[0], a[1]); X1, Y1 = proj.pt(a[2], a[3])
            rig.trail(dst, X0, Y0, X1, Y1, *a[4:], **kw)
        elif kind == 'dust':
            X, Y = proj.pt(a[0], SIDE_GROUND); rig.dust(dst, X, int(round(Y)), *a[2:], **kw)
        elif kind == 'aura':
            rig.aura(dst, *a, **kw)
        elif kind == 'spiral':
            cx, cy, rx, ry = a[:4]; rest = list(a[4:])
            phase = rest[0] if rest else kw.get('phase', 0)
            col = rest[1] if len(rest) > 1 else kw.get('col', 'L')
            X, Y = proj.pt(cx, cy)
            for k in range(40):
                t = k / 40 * 2 * math.pi + phase
                if (k // 4) % 2:
                    continue
                xx, yy = int(X + rx * math.cos(t)), int(Y + ry * math.sin(t))
                if 0 <= yy < CH and 0 <= xx < CW and dst.c[yy, xx] == '.':
                    dst.c[yy, xx] = col
        elif kind == 'swoosh':
            pts = [proj.pt(x, y) for x, y in a[0]]
            col = a[1] if len(a) > 1 else kw.get('col', 'W')
            _swoosh(dst, pts, col)
        elif kind == 'rainbow_arc':
            pts = [proj.pt(x, y) for x, y in a[0]]
            for (x0, y0) in pts:
                for j, col in enumerate(M.RAINBOW[:4]):
                    xx, yy = int(x0), int(y0) + j - 1
                    if 0 <= yy < CH and 0 <= xx < CW and dst.c[yy, xx] == '.':
                        dst.c[yy, xx] = col
        elif kind == 'speed_lines':
            rows, x0, x1 = a[0], a[1], a[2]
            col = a[3] if len(a) > 3 else kw.get('col', 'W')
            phase = a[4] if len(a) > 4 else kw.get('phase', 0)
            _speed(dst, proj, rows, x0, x1, col, phase)


def _swoosh(d, pts, col):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for k in range(n):
            if k % 2 == 0:
                x = round(x0 + (x1 - x0) * k / n); y = round(y0 + (y1 - y0) * k / n)
                if 0 <= y < CH and 0 <= x < CW and d.c[y, x] == '.':
                    d.c[y, x] = col


def _speed(dst, proj, rows, x0, x1, col, phase):
    """motion lines parallel to the (projected) direction of travel, behind the action"""
    u = proj.u
    perp = np.array([-u[1], u[0]])
    if perp[1] > 0 or (perp[1] == 0 and perp[0] < 0):
        perp = -perp
    my = sum(rows) / len(rows)
    cx, cy = proj.pt((x0 + x1) / 2, my)
    L = x1 - x0
    for k, r in enumerate(rows):
        off = (my - r)
        s = ((k * 5 + phase * 3) % 7) - 3
        ln = L - (k % 3) * 2
        base = np.array([cx, cy]) + perp * off * (1 if abs(u[0]) > 0.5 else 0.8)
        for t in np.arange(-ln / 2 + s / 2, ln / 2, 0.5):
            p = base + u * t
            xx, yy = int(p[0]), int(p[1])
            if 0 <= yy < CH and 0 <= xx < CW and dst.c[yy, xx] == '.':
                dst.c[yy, xx] = col


def render_frame(fr, d, x0):
    global BALLMASK
    BALLMASK = np.zeros((CH, CW), bool)
    proj = Proj(d, x0)
    dst = Layer(CW, CH)
    run_ops(dst, fr.pre, proj, x0)
    # players back-to-front: larger forward*fD is nearer the camera
    order = sorted(range(len(fr.players)),
                   key=lambda i: (round(proj.depth(fr.players[i][1]['hip'][0]) * 2) / 2
                                  - (0.3 if fr.players[i][1]['hip'][1] < 28 else 0), i))
    body = np.zeros((CH, CW), bool)
    OCCLUDERS.clear()
    for i in order:
        kind, pose, extra, clr = fr.players[i]
        if kind == 'p':
            lay = player_layer(pose, d, extra, clr, proj)
            rig.over(dst, lay)
            body |= lay.c != '.'
            OCCLUDERS.append((proj.depth(pose['hip'][0]), lay.c != '.'))
        else:
            lay = player_layer(pose, d, 'B', clr, proj)
            ys, xs = np.nonzero(lay.c != '.')
            for y, x in zip(ys, xs):
                if (x + y) % 2 == 0 and dst.c[y, x] == '.':
                    dst.c[y, x] = extra
    mains = [p for p in fr.players if p[0] == 'p' and p[2] in ('B', 'P')]
    main_x = mains[0][1]['hip'][0] if mains else x0
    run_ops(dst, fr.post, proj, main_x)
    return dst, (body, BALLMASK.copy())


def port(name, fw=64, fh=56):
    rec = record(name)
    first = rec[0][0]
    mains = [p for p in first.players if p[0] == 'p' and p[2] in ('B', 'P')]
    x0 = (mains[0] if mains else first.players[0])[1]['hip'][0]
    out = {}
    for d in rig3d.DIRS:
        frs = [(render_frame(fr, d, x0), dur) for fr, dur in rec]
        ub = np.any([b[0] for (_, b), _ in frs], axis=0)
        ua = ub | np.any([b[1] for (_, b), _ in frs], axis=0)
        bys, bxs = np.nonzero(ub)
        ays, axs = np.nonzero(ua)
        # horizontal: fit player+ball if it fits, else centre on the player
        if axs.max() - axs.min() + 4 <= fw:
            x_0 = (axs.min() + axs.max() + 1) // 2 - fw // 2
        else:
            lo = max(axs.min() - 2, bxs.max() + 3 - fw)
            x_0 = min(lo, bxs.min() - 2)
        # vertical: same idea, bottom-anchored
        if ays.max() - ays.min() + 5 <= fh:
            y_0 = ays.max() + 3 - fh
        else:
            y_0 = min(ays.max() + 3, max(bys.max() + 3, bys.min() - 2 + fh)) - fh
        crops = []
        for (lay, _), dur in frs:
            L = Layer(fw, fh)
            for yy in range(fh):          # safe crop (window may hang off the work canvas)
                sy = y_0 + yy
                if 0 <= sy < CH:
                    a, b = max(0, x_0), min(CW, x_0 + fw)
                    if a < b:
                        L.c[yy, a - x_0:b - x_0] = lay.c[sy, a:b]
            crops.append((L, dur))
        out[d] = crops
    return out
