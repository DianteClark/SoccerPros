"""8-direction moves where the body turns mid-move and travels sideways.

World positions are given in the player's ORIGINAL frame (x = his right, z = forward,
h = height). Each frame may set 'turn' (45-degree steps, clockwise on screen) for the
body; the body is drawn with that facing and placed at its world position projected
with the original camera, so ball, body and effects stay consistent.
"""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import rig, rig3d
from rig import Layer, PAL
from clean import clean_player, lint_frame
from base_anims import I0, C, Up, Ps, Dn, mirror

CW, CH, CX, CY = 240, 240, 120, 150
rig.ball_frames('/home/claude/pack/NES Asset Pack Soccer Files/Ball_Icons.png')
BR = 4.0   # ball radius (8x8)


SCENE_TILT = 1.3   # spacing along depth between players/ball (bodies keep their own tilt)


def cam0(d):
    c = rig3d.Cam(d)
    c.tilt = SCENE_TILT
    return c


def P(c, x, h, z):
    (X, Y), D = c.proj(np.array([x, h, z], float), CX, CY + 0.5)
    return X, Y, D


def body(pose, d, turn, x, z, shirt='B'):
    dd = rig3d.DIRS[(rig3d.DIRS.index(d) + turn) % 8]
    lay = rig3d.render(dict(pose), dd, CW, CH, shirt=shirt, foot_y=CY - 1)
    clean_player(lay)
    X, Y, D = P(cam0(d), x, 0, z)
    dx, dy = int(round(X - CX)), int(round(Y - (CY + 0.5)))
    out = Layer(CW, CH)
    ys, xs = np.nonzero(lay.c != '.')
    for yy, xx in zip(ys, xs):
        out.put(xx + dx, yy + dy, lay.c[yy, xx])
    return out, D


def ball_at(dst, d, x, h, z, spin=0, occluders=()):
    """Draw the ball, hidden behind any player nearer to the camera than it is."""
    X, Y, D = P(cam0(d), x, h + BR, z)
    src = rig._BALL[spin % 3]
    x0, y0 = int(round(X - 4)), int(round(Y - 4))
    nearer = [m for (Dp, m) in occluders if Dp > D + 1.0]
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
    return X, Y


def ghost(dst, lay, col='L'):
    ys, xs = np.nonzero(lay.c != '.')
    for y, x in zip(ys, xs):
        if (x + y) % 2 == 0 and dst.c[y, x] == '.':
            dst.c[y, x] = col


def smear(dst, d, x, h, z, rx, phase, col='W'):
    """horizontal spin ring around the body at height h (dotted ellipse, projected)"""
    c = cam0(d)
    for k in range(48):
        t = k / 48 * 2 * math.pi + phase
        if (k // 3) % 2:
            continue
        X, Y, D = P(c, x + rx * math.cos(t), h, z + rx * math.sin(t))
        xi, yi = int(X), int(Y)
        if 0 <= yi < CH and 0 <= xi < CW and dst.c[yi, xi] == '.':
            dst.c[yi, xi] = col


def lines_behind(dst, d, x, z, dirx, dirz, n=4, length=9, col='W', phase=0):
    """speed lines trailing behind a body moving along (dirx, dirz)"""
    c = cam0(d)
    for k in range(n):
        h = 4 + k * 3.2
        off = ((k * 5 + phase * 3) % 5) - 2
        for s in np.arange(2.5 + off * 0.5, 2.5 + length - (k % 2) * 2, 0.4):
            X, Y, D = P(c, x - dirx * s, h, z - dirz * s)
            xi, yi = int(X), int(Y)
            if 0 <= yi < CH and 0 <= xi < CW and dst.c[yi, xi] == '.':
                dst.c[yi, xi] = col


def dust_at(dst, d, x, z, size=2):
    X, Y, D = P(cam0(d), x, 0, z)
    rig.dust(dst, X, int(round(Y)), size)


# ---------------------------------------------------------------- SAMBA SPIN
LUNGE = dict(torso=42, head=-10, fl=125, fk=200, bl=235, bk=250, fa=60, fe=30, ba=250, be=270,
             aspread=60, lspread=16)
WIDE = dict(aspread=58)


def samba_spin(d):
    frames = []
    def F(parts, dur):
        frames.append((parts, dur))

    # world track: x = player's right, z = forward. Exit is to his LEFT (-x).
    # 1 set: ball a short step in front
    F(dict(body=[(dict(I0), 0, 0, 0)], ball=(0, 0, 4.5, 0)), 160)
    # 2 sole on top of the ball
    F(dict(body=[(dict(torso=4, fl=128, fk=150, ffoot=95, bl=182, bk=180, fa=150, fe=130, ba=200, be=190,
                       aspread=40), 0, 0, 0)], ball=(0.6, 0, 4.0, 0)), 110)
    # 3 sole-roll the ball across to his right
    F(dict(body=[(dict(torso=6, fl=150, fk=165, ffoot=60, bl=190, bk=185, fa=110, fe=90, ba=225, be=240,
                       aspread=55, lspread=14), 0, 0.5, 0)], ball=(3.6, 0, 3.2, 1),
           fx=[('swoosh', [(0.6, 4.0), (2.2, 3.8), (3.6, 3.2)])]), 100)
    # 4 drag it back across the body, hips start to turn
    F(dict(body=[(dict(torso=8, fl=165, fk=175, bl=150, bk=150, bfoot=80, fa=230, fe=250, ba=105, be=85,
                       aspread=58, lspread=18), 1, 0.3, 0.2)], ball=(-2.6, 0, 3.0, 2),
           fx=[('swoosh', [(3.6, 3.2), (0.5, 3.4), (-2.6, 3.0)])]), 100)
    # 5-6 crouched hop-spin over the ball (body whips round), spin smear
    hop = dict(torso=20, fl=135, fk=215, bl=150, bk=225, fa=100, fe=70, ba=110, be=80, aspread=70, lspread=24)
    F(dict(body=[(dict(hop, air=1.6), 3, -0.6, 0.8)], ball=(-2.0, 0, 2.2, 0),
           fx=[('smear', -0.6, 9, 0.8, 7, 0.0), ('smear', -0.6, 4, 0.8, 6, 1.0)]), 90)
    F(dict(body=[(dict(hop, air=1.0), 5, -1.4, 1.0)], ball=(-2.6, 0, 1.6, 1),
           fx=[('smear', -1.4, 9, 1.0, 7, 1.5), ('smear', -1.4, 4, 1.0, 6, 2.5)]), 90)
    # 7 deep lunge, facing his original left (turn 6 = -90 deg), ball at the lead foot
    F(dict(body=[(dict(LUNGE), 6, -2.4, 1.2)], ball=(-6.2, 0, 1.2, 2), fx=[('dust', -2.4, 1.2)]), 170)
    # 8-10 explode out sideways (his left), afterimages + speed lines
    F(dict(ghost=[(dict(LUNGE), 6, -2.4, 1.2)],
           body=[(dict(C, torso=30, aspread=40), 6, -9, 1.2)], ball=(-15, 0, 1.2, 0),
           fx=[('lines', -9, 1.2, 0), ('dust', -3, 1.2)]), 70)
    F(dict(ghost=[(dict(C, torso=30, aspread=40), 6, -9, 1.2)],
           body=[(dict(Up, torso=26, aspread=40), 6, -16, 1.2)], ball=(-22, 0, 1.2, 1),
           fx=[('lines', -16, 1.2, 1)]), 70)
    F(dict(ghost=[(dict(Up, torso=26, aspread=40), 6, -16, 1.2)],
           body=[(dict(mirror(C), torso=22, aspread=36), 6, -22, 1.2)], ball=(-28, 0, 1.2, 2),
           fx=[('lines', -22, 1.2, 2)]), 120)
    return frames


def render_move(fn, d, shirt='B'):
    out = []
    main_lay = [None]
    for parts, dur in fn(d):
        dst = Layer(CW, CH)
        bodymask = np.zeros((CH, CW), bool)
        if parts.get('pre'):
            parts = dict(parts); parts['fx'] = list(parts.get('fx', []))
            pre_fx = parts.pop('pre')
        else:
            pre_fx = []
        def apply(fxlist):
            for f in fxlist:
                if f[0] == 'smear':
                    smear(dst, d, f[1], f[2], f[3], f[4], f[5])
                elif f[0] == 'aura':      # glow around the move's own player only
                    cols = f[1] if len(f) > 1 else ('Y', 'O')
                    if main_lay[0] is not None:
                        tmp = Layer(CW, CH)
                        tmp.c[:, :] = main_lay[0].c
                        rig.aura(tmp, cols, 0)
                        m = (tmp.c != '.') & (main_lay[0].c == '.') & (dst.c == '.')
                        dst.c[m] = tmp.c[m]
                    else:
                        rig.aura(dst, cols, 0)
                elif f[0] == 'ring':      # ground shockwave: ('ring', x, z, radius, col)
                    c = cam0(d)
                    for k in range(64):
                        t = k / 64 * 2 * math.pi
                        if k % 2:
                            continue
                        X, Y, _ = P(c, f[1] + f[3] * math.cos(t), 0.3, f[2] + f[3] * math.sin(t))
                        xi, yi = int(X), int(Y)
                        if 0 <= yi < CH and 0 <= xi < CW and dst.c[yi, xi] == '.':
                            dst.c[yi, xi] = f[4] if len(f) > 4 else 'W'
                elif f[0] == 'burst3':    # ('burst3', x, h, z, r, col, col2)
                    X, Y, _ = P(cam0(d), f[1], f[2], f[3])
                    rig.burst(dst, X, Y, f[4], f[5] if len(f) > 5 else 'W', f[6] if len(f) > 6 else 'Y')
                elif f[0] == 'trail3':    # ('trail3', x0,h0,z0, x1,h1,z1, cols, width) head -> tail
                    c = cam0(d)
                    X0, Y0, _ = P(c, f[1], f[2] + BR, f[3]); X1, Y1, _ = P(c, f[4], f[5] + BR, f[6])
                    rig.trail(dst, X0, Y0, X1, Y1, cols=f[7] if len(f) > 7 else ('Y', 'O', 'R'), width=f[8] if len(f) > 8 else 6)
                elif f[0] == 'vortex':    # ('vortex', x, h, z, r, phase, col)
                    smear(dst, d, f[1], f[2] + BR, f[3], f[4], f[5], f[6] if len(f) > 6 else 'L')
                    smear(dst, d, f[1], f[2] + BR, f[3], f[4] * 0.6, f[5] + 1.0, 'W')
                elif f[0] == 'arc3':      # dotted ball path: ('arc3', [(x,h,z),...], col)
                    c = cam0(d)
                    pts = [P(c, x, h + BR, z)[:2] for x, h, z in f[1]]
                    col = f[2] if len(f) > 2 else 'W'
                    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
                        for k in range(n):
                            if k % 2 == 0:
                                xx = round(x0 + (x1 - x0) * k / n); yy = round(y0 + (y1 - y0) * k / n)
                                if 0 <= yy < CH and 0 <= xx < CW and dst.c[yy, xx] == '.':
                                    dst.c[yy, xx] = col
                elif f[0] == 'lines':
                    dx_, dz_ = (f[4], f[5]) if len(f) > 5 else (-1, 0)
                    lines_behind(dst, d, f[1], f[2], dx_, dz_, phase=f[3])
                elif f[0] == 'trail':   # pass streak: from ball (x0,z0) back toward where it came from (x1,z1)
                    c = cam0(d)
                    X0, Y0, _ = P(c, f[1], BR, f[2]); X1, Y1, _ = P(c, f[3], BR, f[4])
                    rig.trail(dst, X0, Y0, X1, Y1, cols=('W', 'G'), width=3)
                elif f[0] == 'dust':
                    dust_at(dst, d, f[1], f[2])
                elif f[0] == 'swoosh':
                    c = cam0(d)
                    pts = [P(c, x, 1.0, z)[:2] for x, z in f[1]]
                    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
                        for k in range(n):
                            if k % 2 == 0:
                                xx = round(x0 + (x1 - x0) * k / n); yy = round(y0 + (y1 - y0) * k / n)
                                if dst.c[yy, xx] == '.':
                                    dst.c[yy, xx] = 'W'
        apply(pre_fx)
        for g in parts.get('ghost', []):
            pose, turn, x, z = g[:4]
            lay, _ = body(pose, d, turn, x, z, shirt)
            ghost(dst, lay)
        Dmain = 0
        drawn = []
        main_lay[0] = None
        for b in parts.get('body', []):
            pose, turn, x, z = b[:4]
            sh = b[4] if len(b) > 4 else shirt
            is_main = len(b) <= 4 or sh.endswith('*')   # 'P*' = keeper who is the move's own player
            sh = sh.rstrip('*')
            lay, D = body(pose, d, turn, x, z, sh)
            drawn.append((D, len(drawn), lay, sh))
            if is_main:   # the move's own player
                Dmain = D
                main_lay[0] = lay
        for D, _, lay, sh in sorted(drawn, key=lambda t: (round(t[0], 1), t[1])):
            rig.over(dst, lay)
            bodymask |= lay.c != '.'
        apply(parts.get('fx', []))
        ballmask = np.zeros((CH, CW), bool)
        if 'ball' in parts:
            bx, bh, bz, sp = parts['ball']
            if bh > 2.5:
                Xs, Ys, _ = P(cam0(d), bx, 0, bz)
                if 0 <= Ys < CH - 2 and 4 < Xs < CW - 4:
                    rig.shadow(dst, Xs, int(round(Ys)), 6)
            X, Y = ball_at(dst, d, bx, bh, bz, sp, occluders=[(Dd, l.c != '.') for Dd, _, l, _ in drawn])
            ballmask[max(0, int(Y) - 4):int(Y) + 4, max(0, int(X) - 4):int(X) + 4] = True
        out.append((dst, dur, bodymask, ballmask))
    return out


def crop_dir(frs, fw, fh):
    ub = np.any([f[2] for f in frs], axis=0)
    ua = ub | np.any([f[3] for f in frs], axis=0)
    bys, bxs = np.nonzero(ub)
    ays, axs = np.nonzero(ua)
    if axs.max() - axs.min() + 4 <= fw:
        x_0 = (axs.min() + axs.max() + 1) // 2 - fw // 2
    else:
        x_0 = (bxs.min() + bxs.max() + 1) // 2 - fw // 2
    if ays.max() - ays.min() + 5 <= fh:
        y_0 = ays.max() + 3 - fh
    else:
        y_0 = bys.max() + 3 - fh
    res = []
    for dst, dur, _, _ in frs:
        L = Layer(fw, fh)
        for yy in range(fh):
            sy = y_0 + yy
            if 0 <= sy < CH:
                a, b = max(0, x_0), min(CW, x_0 + fw)
                if a < b:
                    L.c[yy, a - x_0:b - x_0] = dst.c[sy, a:b]
        res.append((L, dur))
    return res


MOVES3 = {'samba_spin': (samba_spin, 64, 64)}


def build(name):
    fn, fw, fh = MOVES3[name]
    return {d: crop_dir(render_move(fn, d), fw, fh) for d in rig3d.DIRS}


# ================================================================ REFERENCE MOVES (clips 1-10)
ST = dict(torso=12, fl=165, fk=200, bl=195, bk=205, fa=150, fe=120, ba=205, be=215, aspread=34, lspread=12)   # athletic stance
DEF = dict(torso=14, fl=160, fk=200, bl=200, bk=210, fa=140, fe=110, ba=140, be=110, aspread=45, lspread=16)  # defender ready
RUNC = dict(C, torso=24, aspread=36)
RUNU = dict(Up, torso=22, aspread=36)
RUNM = dict(mirror(C), torso=22, aspread=36)


def drag_cut(d):
    """'Move the defender first': drag it one way, cut the other, burst past."""
    R = 'r'; f = []
    f.append((dict(body=[(ST, 0, 0, 0), (DEF, 4, 0, 15.5, R)], ball=(0.8, 0, 3.5, 0)), 160))
    f.append((dict(body=[(dict(ST, torso=8, fl=150, fk=160, ffoot=60, lspread=20), 0, -1, 0),
                         (dict(DEF, torso=10), 4, -1.2, 15.5, R)], ball=(-2.4, 0, 3.5, 1),
                    fx=[('swoosh', [(0.8, 3.5), (-2.4, 3.5)])]), 110))
    f.append((dict(body=[(dict(ST, torso=6, fl=200, fk=210, bl=150, bk=170, lspread=26, aspread=60), 0, -2.6, 0),
                         (dict(DEF, fl=150, fk=150, lspread=30), 4, -3.0, 15, R)], ball=(-4.2, 0, 3.2, 2)), 120))
    f.append((dict(body=[(dict(ST, torso=26, fl=175, fk=230, bl=150, bk=150, lspread=30, aspread=55), 0, -3.0, 0.3),
                         (dict(DEF, torso=20, fl=150, fk=150, lspread=34), 4, -3.6, 15, R)], ball=(-3.4, 0, 3.2, 0),
                    fx=[('dust', -3.0, 0.3)]), 140))
    f.append((dict(body=[(dict(LUNGE, torso=32), 1, -1.5, 1.5), (dict(DEF, torso=24, fl=145, fk=140, lspread=36), 4, -3.8, 15, R)],
                    ball=(1.8, 0, 6.5, 1), fx=[('swoosh', [(-3.4, 3.2), (-1.0, 5.0), (1.8, 6.5)])]), 110))
    f.append((dict(ghost=[(dict(LUNGE, torso=32), 1, -1.5, 1.5)],
                    body=[(RUNC, 1, 2.2, 6.5), (dict(DEF, torso=20), 3, -3.8, 15, R)], ball=(5.0, 0, 11.5, 2),
                    fx=[('lines', 2.2, 6.5, 0, 0.45, 0.9)]), 80))
    f.append((dict(ghost=[(RUNC, 1, 2.2, 6.5)],
                    body=[(RUNU, 1, 4.6, 14.5), (dict(DEF, torso=8, fa=200, ba=160), 2, -3.4, 15, R)], ball=(6.6, 0, 19.5, 0),
                    fx=[('lines', 4.6, 14.5, 1, 0.45, 0.9)]), 80))
    f.append((dict(body=[(RUNM, 0, 6.0, 21.5), (dict(I0), 1, -3.2, 15, R)], ball=(7.0, 0, 26.0, 1)), 200))
    return f


def block_turn(d):
    """Shield with the body, roll it round the defender, go."""
    R = 'r'; f = []
    f.append((dict(body=[(ST, 0, 0, 0), (DEF, 4, 2.0, 11, R)], ball=(0.5, 0, 3, 0)), 160))
    f.append((dict(body=[(dict(ST, fl=135, fk=160, ffoot=100, aspread=60), 2, -0.6, 1.0), (dict(DEF, torso=18), 4, 2.2, 7.5, R)],
                    ball=(0.4, 0, 1.2, 1)), 120))
    # back to the defender, ball on the far side, arm bar
    f.append((dict(body=[(dict(ST, torso=18, ba=110, be=110, fa=200, fe=210, aspread=75, lspread=20), 4, 0, 2.2),
                         (dict(DEF, torso=26, fa=110, fe=80, ba=110, be=80), 4, 3.4, 5.4, R)], ball=(0.2, 0, -0.8, 2)), 160))
    f.append((dict(body=[(dict(ST, torso=16, fl=140, fk=160, ffoot=60, ba=100, be=95, aspread=75, lspread=22), 5, 1.4, 2.8),
                         (dict(DEF, torso=26, fa=110, fe=80), 4, 3.2, 5.4, R)], ball=(2.8, 0, 1.6, 0),
                    fx=[('smear', 1.4, 7, 2.8, 5, 0.0)]), 110))
    f.append((dict(body=[(dict(ST, torso=20, fl=150, fk=175, aspread=55), 7, 2.8, 4.8), (dict(DEF, torso=20), 3, 1.8, 5.6, R)],
                    ball=(4.0, 0, 6.6, 1), fx=[('smear', 2.8, 7, 4.8, 5, 1.5)]), 110))
    f.append((dict(ghost=[(dict(ST, torso=20), 7, 2.8, 4.8)],
                    body=[(dict(DEF, torso=10, fa=200, ba=160), 2, 1.6, 5.6, R), (RUNC, 0, 4.4, 9.2)], ball=(5.0, 0, 13.5, 2),
                    fx=[('lines', 4.4, 9.2, 0, 0, 1)]), 80))
    f.append((dict(body=[(dict(I0), 1, 1.4, 5.6, R), (RUNU, 0, 4.8, 14.5)], ball=(5.4, 0, 19.0, 0),
                    fx=[('lines', 4.8, 14.5, 1, 0, 1)]), 200))
    return f


def fake_shot(d):
    """Full shooting wind-up... then chop it across with the inside and go."""
    f = []
    f.append((dict(body=[(RUNC, 0, 0, -7)], ball=(0, 0, 3, 0)), 90))
    f.append((dict(body=[(RUNU, 0, 0, -4.5)], ball=(0, 0, 3, 0)), 90))
    WIND = dict(torso=6, bl=176, bk=180, fl=255, fk=262, ffoot=215, fa=65, fe=40, ba=160, be=135, aspread=42)
    f.append((dict(body=[(WIND, 0, 0, -1.5)], ball=(0, 0, 3, 0)), 150))
    f.append((dict(body=[(dict(WIND, fl=262, fk=275, torso=10), 0, 0, -1.5)], ball=(0, 0, 3, 0),
                    fx=[('aura',)]), 160))
    # chop: the leg comes through but cuts across the front of the ball
    f.append((dict(body=[(dict(torso=18, bl=180, bk=185, fl=140, fk=150, ffoot=60, fa=120, fe=90, ba=230, be=250,
                               aspread=50, lspread=-14), 7, -0.6, -0.8)], ball=(-2.8, 0, 3.4, 1),
                    fx=[('swoosh', [(0.3, 3.0), (-1.2, 3.6), (-2.8, 3.4)])]), 110))
    f.append((dict(body=[(dict(LUNGE), 6, -2.0, 0.2)], ball=(-5.5, 0, 3.2, 2), fx=[('dust', -2.0, 0.2)]), 150))
    f.append((dict(ghost=[(dict(LUNGE), 6, -2.0, 0.2)], body=[(RUNC, 6, -8.5, 1.0)], ball=(-13.5, 0, 2.6, 0),
                    fx=[('lines', -8.5, 1.0, 0, -1, 0)]), 80))
    f.append((dict(ghost=[(RUNC, 6, -8.5, 1.0)], body=[(RUNU, 6, -15, 1.4)], ball=(-20, 0, 2.2, 1),
                    fx=[('lines', -15, 1.4, 1, -1, 0)]), 200))
    return f


def outside_touch_receive(d):
    """Pass arrives, defender presses from behind-left, outside-foot touch away into space."""
    R = 'r'; f = []
    PRESS = dict(DEF, torso=20, fa=110, fe=90, ba=120, be=95, aspread=30)
    f.append((dict(body=[(dict(PRESS, torso=12), 0, -4.0, -3.4, R), (ST, 0, 0, 0)], ball=(0.4, 0, 17, 0),
                    fx=[('trail', 0.4, 17, 0.4, 24)]), 110))
    f.append((dict(body=[(PRESS, 0, -3.8, -2.4, R), (ST, 0, 0, 0)], ball=(0.4, 0, 9, 1),
                    fx=[('trail', 0.4, 9, 0.4, 17)]), 100))
    REACH = dict(ST, torso=6, fl=150, fk=165, ffoot=120, lspread=32, fa=120, fe=90, ba=230, be=240, aspread=55)
    f.append((dict(body=[(PRESS, 0, -3.6, -1.8, R), (REACH, 0, 0, 0)], ball=(1.2, 0, 3.0, 2)), 140))
    # outside of the right foot pushes it across to his right, body opens
    f.append((dict(body=[(dict(PRESS, torso=28, fl=150, fk=150), 0, -3.0, -1.4, R),
                         (dict(ST, torso=22, fl=140, fk=150, ffoot=150, lspread=38, aspread=55), 1, 0.4, 0.2)],
                    ball=(4.4, 0, 2.4, 0), fx=[('swoosh', [(1.2, 3.0), (2.8, 2.9), (4.4, 2.4)])]), 110))
    f.append((dict(ghost=[(dict(ST, torso=22), 1, 0.4, 0.2)],
                    body=[(dict(PRESS, torso=24, fa=60, fe=40), 1, -2.6, -1.2, R), (RUNC, 2, 3.0, 1.2)], ball=(7.6, 0, 1.8, 1),
                    fx=[('lines', 3.0, 1.2, 0, 1, 0)]), 80))
    f.append((dict(ghost=[(RUNC, 2, 3.0, 1.2)], body=[(dict(DEF, torso=10), 1, -2.2, -1.0, R), (RUNU, 2, 8.0, 1.2)],
                    ball=(12.5, 0, 1.4, 2), fx=[('lines', 8.0, 1.2, 1, 1, 0)]), 80))
    f.append((dict(body=[(dict(I0), 2, -2.0, -1.0, R), (RUNM, 2, 13.0, 1.2)], ball=(17.5, 0, 1.2, 0)), 200))
    return f


def open_body_receive(d):
    """Body half-open toward the pass, arm pointing the way, receive across the body, touch forward."""
    f = []
    OPEN = dict(ST, torso=8, fa=95, fe=95, aspread=78, ba=200, be=210)
    f.append((dict(body=[(OPEN, 7, 0, 0)], ball=(-17, 0, 1.2, 0), fx=[('trail', -17, 1.2, -24, 1.2)]), 120))
    f.append((dict(body=[(OPEN, 7, 0, 0)], ball=(-9, 0, 1.2, 1), fx=[('trail', -9, 1.2, -17, 1.2)]), 100))
    # far (right) foot meets the ball across the body
    f.append((dict(body=[(dict(OPEN, fl=150, fk=160, ffoot=60, lspread=-18, torso=10), 7, 0, 0)], ball=(-0.6, 0, 2.2, 2)), 140))
    f.append((dict(body=[(dict(ST, torso=20, fl=135, fk=150, ffoot=95, fa=200, fe=220, ba=130, be=100, aspread=45), 0, 0.2, 0.4)],
                    ball=(1.4, 0, 6.0, 0), fx=[('swoosh', [(-0.6, 2.2), (0.6, 4.2), (1.4, 6.0)])]), 110))
    f.append((dict(body=[(RUNC, 0, 0.6, 3.5)], ball=(2.0, 0, 9.5, 1), fx=[('lines', 0.6, 3.5, 0, 0, 1)]), 80))
    f.append((dict(ghost=[(RUNC, 0, 0.6, 3.5)], body=[(RUNU, 0, 1.0, 8.0)], ball=(2.4, 0, 13.5, 2),
                    fx=[('lines', 1.0, 8.0, 1, 0, 1)]), 80))
    f.append((dict(body=[(RUNM, 0, 1.4, 12.5)], ball=(2.8, 0, 17.5, 0)), 200))
    return f


def shield_far_foot(d):
    """Defender tight on his left: arm bar, receive with the far (right) foot, turn away and go."""
    R = 'r'; f = []
    BAR = dict(ST, torso=10, ba=180, be=175, aspread=85, fa=165, fe=150)
    LEAN = dict(DEF, torso=22, fa=100, fe=80, ba=110, be=95, aspread=35)
    f.append((dict(body=[(LEAN, 0, -3.6, -0.8, R), (BAR, 0, 0, 0)], ball=(1.0, 0, 17, 0),
                    fx=[('trail', 1.0, 17, 1.0, 24)]), 120))
    f.append((dict(body=[(LEAN, 0, -3.5, -0.6, R), (BAR, 0, 0, 0)], ball=(1.6, 0, 9, 1),
                    fx=[('trail', 1.6, 9, 1.0, 17)]), 100))
    f.append((dict(body=[(dict(LEAN, torso=26), 0, -3.4, -0.4, R),
                         (dict(BAR, fl=150, fk=165, ffoot=110, lspread=30), 0, 0, 0)], ball=(2.6, 0, 2.8, 2)), 150))
    f.append((dict(body=[(dict(LEAN, torso=28), 0, -3.3, -0.2, R),
                         (dict(BAR, torso=14, fl=160, fk=175, ffoot=80, lspread=30), 1, 0.2, 0)], ball=(2.6, 0, 1.4, 0)), 150))
    f.append((dict(body=[(dict(LEAN, torso=30, fa=70, fe=50), 0, -3.1, 0, R),
                         (dict(ST, torso=22, aspread=55, ba=170, be=160), 2, 0.8, 0.3)], ball=(4.2, 0, 1.0, 1),
                    fx=[('smear', 0.8, 7, 0.3, 4.5, 0.0)]), 110))
    f.append((dict(ghost=[(dict(ST, torso=22), 2, 0.8, 0.3)],
                    body=[(dict(DEF, torso=12, fa=60, fe=40), 1, -2.0, 0.3, R), (RUNC, 2, 4.6, 0.4)], ball=(8.4, 0, 0.6, 2),
                    fx=[('lines', 4.6, 0.4, 0, 1, 0)]), 80))
    f.append((dict(ghost=[(RUNC, 2, 4.6, 0.4)], body=[(dict(I0), 1, -1.8, 0.3, R), (RUNU, 2, 9.4, 0.5)],
                    ball=(13.2, 0, 0.6, 0), fx=[('lines', 9.4, 0.5, 1, 1, 0)]), 200))
    return f


MOVES3.update({
    'drag_cut': (drag_cut, 72, 64),
    'block_turn': (block_turn, 72, 64),
    'fake_shot': (fake_shot, 72, 64),
    'outside_touch_receive': (outside_touch_receive, 72, 64),
    'open_body_receive': (open_body_receive, 72, 64),
    'shield_far_foot': (shield_far_foot, 72, 64),
})
