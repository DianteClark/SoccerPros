import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
from rig import *
from clean import clean_player, lint_frame, lint_player_edges
LOG = []

W, H, GY = 48, 40, 37        # frame size, ground line (feet rest on GY-1)
PACK = "/home/claude/pack/NES Asset Pack Soccer Files"
ball_frames(f"{PACK}/Ball_Icons.png")


def frame(pose=None, fx=None, pre=None):
    """pre(dst): effects behind player; fx(dst, info): effects/ball in front."""
    dst = Layer(W, H)
    info = {}
    if pre:
        pre(dst)
    if pose:
        lay, info = render_player(pose, W, H)
        fixes = clean_player(lay)
        LOG.append(('fix', fixes, lint_player_edges(lay)))
        over(dst, lay)
    if fx:
        fx(dst, info)
    LOG.append(('lint', lint_frame(dst, PAL.keys())))
    return dst


def spiral(dst, cx, cy, rx, ry, phase=0, col='L'):
    for k in range(40):
        t = k / 40 * 2 * math.pi + phase
        if (k // 4) % 2:
            continue
        x, y = cx + rx * math.cos(t), cy + ry * math.sin(t)
        if dst.c[int(y) % H, int(x) % W] == '.':
            dst.put(int(x), int(y), col)


MOVES = {}

# ---------------------------------------------------------------- 1. POWER DRIVE SHOT
def drive_shot():
    fr = []
    bx, by = 26, GY - 4
    # 1 plant + wind-up
    p1 = dict(hip=(15.5, 29), torso=5, fa=75, fe=55, ba=165, be=140,
              bl=172, bk=180, fl=245, fk=245, ffoot=200)
    fr.append((frame(p1, fx=lambda d, i: (ball(d, bx, by), shadow(d, 15, GY - 1, 8))), 140))
    # 2 deeper wind-up, power aura
    p2 = dict(hip=(15.5, 29), torso=8, fa=65, fe=40, ba=160, be=135,
              bl=170, bk=180, fl=257, fk=262, ffoot=215)
    def f2(d, i):
        aura(d, ('Y', 'O'), 0); ball(d, bx, by, 1); shadow(d, 15, GY - 1, 8)
    fr.append((frame(p2, fx=f2), 180))
    def f2b(d, i):
        aura(d, ('O', 'Y'), 1); ball(d, bx, by, 2); shadow(d, 15, GY - 1, 8)
    fr.append((frame(p2, fx=f2b), 120))
    # 3 STRIKE
    p3 = dict(hip=(17.5, 29), torso=-18, fa=40, fe=10, ba=240, be=230,
              bl=170, bk=180, fl=120, fk=105)
    def f3(d, i):
        aura(d, ('Y',), 0)
        fx_, fy_ = i['front_foot']
        ball(d, fx_ + 4, by, 0)
        burst(d, fx_ + 7, by - 1, 6, 'W', 'Y')
        shadow(d, 17, GY - 1, 8)
    fr.append((frame(p3, fx=f3), 200))
    # 4 follow-through, ball launches in flames
    p4 = dict(hip=(17.5, 29), torso=-24, fa=30, fe=0, ba=245, be=240,
              bl=168, bk=180, fl=70, fk=55)
    def f4(d, i):
        trail(d, 34, by - 3, 22, by + 1, width=7)
        ball(d, 34, by - 3, 1)
        shadow(d, 17, GY - 1, 8)
    fr.append((frame(p4, fx=f4,
                     pre=lambda d: speed_lines(d, [8, 12, 16, 20], 2, 14, 'W', 0)), 70))
    def f5(d, i):
        trail(d, 45, by - 6, 26, by - 1, width=7)
        ball(d, 45, by - 6, 2)
        shadow(d, 17, GY - 1, 8)
    fr.append((frame(p4, fx=f5,
                     pre=lambda d: speed_lines(d, [9, 13, 17, 21], 2, 14, 'W', 1)), 70))
    def f6(d, i):
        trail(d, 52, by - 8, 32, by - 4, cols=('O', 'R'), width=5)
        shadow(d, 17, GY - 1, 8)
    fr.append((frame(p4, fx=f6), 90))
    # 5 recovery, cool stance
    p6 = dict(hip=(18.5, 29), torso=-4, fa=175, fe=170, ba=195, be=185,
              bl=176, bk=182, fl=160, fk=185)
    fr.append((frame(p6, fx=lambda d, i: shadow(d, 18, GY - 1, 8)), 400))
    return fr
MOVES['drive_shot'] = drive_shot


# ---------------------------------------------------------------- 2. BICYCLE KICK
def bicycle_kick():
    # Player faces WEST (facing=-1), falls backwards and fires the ball EAST.
    fr = []
    def sh(x):
        return lambda d: None
    # ball drops in from above
    p1 = dict(hip=(24.5, 30.5), torso=12, facing=-1, fa=200, fe=150, ba=210, be=160,
              fl=140, fk=215, bl=150, bk=205)
    fr.append((frame(p1, fx=lambda d, i: (ball(d, 31, 5, 0), shadow(d, 24, GY - 1, 10))), 140))
    # launch: lean back, free leg swings up
    p2 = dict(hip=(24.5, 23), torso=-35, facing=-1, fa=-60, fe=-100, ba=-100, be=-130,
              fl=200, fk=190, bl=60, bk=30)
    fr.append((frame(p2, fx=lambda d, i: (ball(d, 31, 6, 1), shadow(d, 24, GY - 1, 10), dust(d, 24, GY - 1))), 110))
    # horizontal in the air, kicking leg loading
    p3 = dict(hip=(23.5, 19), torso=-95, facing=-1, fa=-150, fe=-170, ba=-130, be=-160,
              fl=40, fk=60, bl=-5, bk=-25)
    fr.append((frame(p3, fx=lambda d, i: (ball(d, 30, 6, 2), shadow(d, 24, GY - 1, 10))), 110))
    # CONTACT - upside down, scissor
    p4 = dict(hip=(23.5, 18), torso=-135, facing=-1, fa=-170, fe=-190, ba=-160, be=-185,
              fl=-15, fk=-40, bl=60, bk=85)
    def f4(d, i):
        x, y = i['front_foot']
        ball(d, x + 2, y - 1, 0)
        burst(d, x + 2, y - 1, 6, 'W', 'Y')
        shadow(d, 24, GY - 1, 10)
    fr.append((frame(p4, fx=f4), 220))
    # ball rockets east
    p5 = dict(hip=(23.5, 21), torso=-115, facing=-1, fa=-170, fe=-190, ba=-160, be=-185,
              fl=-60, fk=-70, bl=100, bk=110)
    def f5(d, i):
        trail(d, 40, 10, 27, 14, width=7)
        ball(d, 40, 10, 1)
        shadow(d, 24, GY - 1, 10)
    fr.append((frame(p5, fx=f5), 80))
    def f6(d, i):
        trail(d, 54, 7, 33, 12, width=7)
        shadow(d, 24, GY - 1, 10)
    p6 = dict(hip=(23.5, 26), torso=-100, facing=-1, fa=-160, fe=-170, ba=-150, be=-175,
              fl=-80, fk=-100, bl=130, bk=150)
    fr.append((frame(p6, fx=f6), 90))
    # land on back
    p7 = dict(hip=(22.5, 33), torso=-92, facing=-1, fa=-140, fe=-120, ba=-40, be=-20,
              fl=60, fk=90, bl=30, bk=80)
    fr.append((frame(p7, fx=lambda d, i: dust(d, 26, GY - 1, 2)), 120))
    fr.append((frame(p7), 400))
    return fr
MOVES['bicycle_kick'] = bicycle_kick


# ---------------------------------------------------------------- 3. DIVING HEADER
def diving_header():
    fr = []
    p1 = dict(hip=(9.5, 29), torso=18, fa=220, fe=250, ba=120, be=60,
              fl=140, fk=200, bl=215, bk=250)
    fr.append((frame(p1, fx=lambda d, i: (ball(d, 40, 20, 0), shadow(d, 9, GY - 1, 8))), 110))
    p2 = dict(hip=(13.5, 27), torso=55, fa=230, fe=230, ba=210, be=200,
              fl=120, fk=170, bl=225, bk=220)
    fr.append((frame(p2, fx=lambda d, i: (ball(d, 35, 22, 1), shadow(d, 13, GY - 1, 8), dust(d, 11, GY - 1))), 100))
    p3 = dict(hip=(17.5, 25), torso=86, head=-10, fa=248, fe=262, ba=240, be=255,
              fl=255, fk=265, bl=262, bk=275)
    def f3(d, i):
        hx, hy = i['head']
        ball(d, hx + 6, hy, 0)
        burst(d, hx + 6, hy, 6, 'W', 'Y')
        shadow(d, 20, GY - 1, 14)
    fr.append((frame(p3, fx=f3, pre=lambda d: speed_lines(d, [20, 24, 28], 0, 9, 'W', 0)), 220))
    p4 = dict(hip=(20.5, 27), torso=92, head=-10, fa=250, fe=265, ba=242, be=258,
              fl=260, fk=268, bl=266, bk=278)
    def f4(d, i):
        trail(d, 42, 22, 31, 23, width=7)
        ball(d, 42, 22, 1)
        shadow(d, 23, GY - 1, 14)
    fr.append((frame(p4, fx=f4, pre=lambda d: speed_lines(d, [21, 25, 29], 0, 12, 'W', 1)), 90))
    p5 = dict(hip=(22.5, 32), torso=95, head=-25, fa=105, fe=95, ba=115, be=100,
              fl=262, fk=280, bl=268, bk=285)
    fr.append((frame(p5, fx=lambda d, i: dust(d, 32, GY - 1, 2)), 120))
    p6 = dict(hip=(23.5, 32), torso=95, head=-30, fa=105, fe=90, ba=115, be=95,
              fl=262, fk=300, bl=268, bk=290)
    fr.append((frame(p6), 400))
    return fr
MOVES['diving_header'] = diving_header


# ---------------------------------------------------------------- 4. CORKSCREW VOLLEY
def corkscrew_volley():
    fr = []
    bx, by = 33, 13
    p1 = dict(hip=(17.5, 30.5), torso=15, fa=230, fe=200, ba=220, be=190,
              fl=140, fk=215, bl=155, bk=205)
    fr.append((frame(p1, fx=lambda d, i: (ball(d, bx, by - 4, 0), shadow(d, 17, GY - 1, 8))), 140))
    tuck = dict(torso=10, fa=110, fe=20, ba=120, be=30, fl=65, fk=175, bl=80, bk=185)
    for k, (facing, hy, ph) in enumerate([(-1, 23, 0), (1, 19, 1), (-1, 17, 2)]):
        p = dict(tuck, hip=(18.5, hy), facing=facing)
        def fx(d, i, ph=ph, hy=hy):
            spiral(d, 19, hy - 4, 9, 4, ph * 1.3, 'W')
            spiral(d, 19, hy + 2, 7, 3, ph * 1.3 + 1)
            ball(d, bx, by - 2 + ph, ph)
            shadow(d, 18, GY - 1, 8)
        fr.append((frame(p, fx=fx), 80))
    # whip volley
    pk = dict(hip=(18.5, 18), torso=-35, fa=20, fe=-10, ba=250, be=230,
              fl=80, fk=82, bl=200, bk=220)
    def fk(d, i):
        x, y = i['front_foot']
        aura(d, ('L',), 0)
        ball(d, x + 3, y, 0)
        burst(d, x + 3, y, 6, 'W', 'L')
        shadow(d, 18, GY - 1, 8)
    fr.append((frame(pk, fx=fk), 200))
    pf = dict(hip=(18.5, 20), torso=-40, fa=10, fe=-20, ba=255, be=240,
              fl=45, fk=40, bl=200, bk=215)
    def ff(d, i):
        trail(d, 44, 17, 29, 19, cols=('W', 'L', 'L'), width=7)
        spiral(d, 37, 18, 7, 4, 0, 'W')
        ball(d, 44, 17, 1)
        shadow(d, 18, GY - 1, 8)
    fr.append((frame(pf, fx=ff), 80))
    def ff2(d, i):
        trail(d, 56, 16, 34, 18, cols=('W', 'L', 'L'), width=7)
        shadow(d, 18, GY - 1, 8)
    pf2 = dict(pf, hip=(18.5, 25), torso=-20, fl=90, fk=120)
    fr.append((frame(pf2, fx=ff2), 90))
    pl = dict(hip=(18.5, 30.5), torso=10, fa=140, fe=110, ba=230, be=200,
              fl=140, fk=210, bl=160, bk=200)
    fr.append((frame(pl, fx=lambda d, i: (dust(d, 18, GY - 1, 2), shadow(d, 18, GY - 1, 8))), 400))
    return fr
MOVES['corkscrew_volley'] = corkscrew_volley


# ================================================================ BATCH 2 helpers
BALL_Y = GY - 4


def scene(items, fx=None, pre=None):
    """items: list of ('p', pose[, shirt]) or ('g', pose, col) drawn in order.
    Returns layer; info of the LAST 'p' item is passed to fx."""
    dst = Layer(W, H)
    info = {}
    if pre:
        pre(dst)
    for it in items:
        kind, pose = it[0], it[1]
        if kind == 'p':
            shirt = it[2] if len(it) > 2 else 'B'
            lay, info_ = render_player(pose, W, H, shirt=shirt)
            fixes = clean_player(lay)
            LOG.append(('fix', fixes, lint_player_edges(lay)))
            over(dst, lay)
            if shirt in ('B', 'P'):
                info = info_
            info.setdefault('by_shirt', {})[shirt] = info_
        else:  # ghost / afterimage
            lay, _ = render_player(pose, W, H)
            clean_player(lay)
            m = lay.c != '.'
            ys, xs = m.nonzero()
            for y, x in zip(ys, xs):
                if (x + y) % 2 == 0 and dst.c[y, x] == '.':
                    dst.c[y, x] = it[2]
    if fx:
        fx(dst, info)
    LOG.append(('lint', lint_frame(dst, PAL.keys())))
    return dst


def run(ph, x, y=29, **kw):
    """4-phase run cycle used by the dribbles."""
    P = [dict(torso=12, fl=140, fk=200, bl=218, bk=255, fa=225, fe=255, ba=125, be=65),
         dict(torso=10, fl=178, fk=195, bl=172, bk=235, fa=195, fe=215, ba=170, be=130, dy=-1),
         dict(torso=12, fl=218, fk=255, bl=140, bk=200, fa=125, fe=65, ba=225, be=255),
         dict(torso=10, fl=172, fk=235, bl=178, bk=195, fa=170, fe=130, ba=195, be=215, dy=-1)][ph % 4]
    P = dict(P)
    dy = P.pop('dy', 0)
    P['hip'] = (x, y + dy)
    P.update(kw)
    return P


def gball(d, x, spin=0, y=None):
    ball(d, x, BALL_Y if y is None else y, spin)


def shd(d, x, w=8):
    shadow(d, x, GY - 1, w)


def swoosh(d, pts, col='W'):
    """dotted motion arc through a list of points"""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for k in range(n):
            if k % 2 == 0:
                x = round(x0 + (x1 - x0) * k / n); y = round(y0 + (y1 - y0) * k / n)
                if 0 <= y < H and 0 <= x < W and d.c[y, x] == '.':
                    d.c[y, x] = col


def defender(x, facing=-1, **kw):
    P = dict(hip=(x, 29), facing=facing, torso=8, fl=148, fk=162, bl=212, bk=198,
             fa=115, fe=150, ba=245, be=210)
    P.update(kw)
    return P


# ---------------------------------------------------------------- 5. DOUBLE STEP-OVER
def step_over():
    fr = []
    fr.append((scene([('p', run(0, 9.5))], lambda d, i: (gball(d, 19, 0), shd(d, 9))), 90))
    fr.append((scene([('p', run(2, 14.5))], lambda d, i: (gball(d, 21, 1), shd(d, 12))), 90))
    # leg 1 circles OVER the ball (ball drawn behind the leg)
    p3 = dict(hip=(15.5, 29), torso=-8, fl=92, fk=135, ffoot=80, bl=178, bk=182,
              fa=55, fe=25, ba=255, be=285)
    fr.append((scene([('p', p3)], lambda d, i: (shd(d, 15), swoosh(d, [(17, 27), (20, 23), (25, 23), (28, 27)])),
              pre=lambda d: gball(d, 22, 1)), 110))
    p4 = dict(hip=(16.5, 29), torso=-12, fl=150, fk=175, bl=200, bk=215,
              fa=75, fe=50, ba=250, be=275)
    fr.append((scene([('p', p4)], lambda d, i: (gball(d, 23, 1), shd(d, 16))), 80))
    # leg 2 circles over the ball
    p5 = dict(hip=(17.5, 29), torso=10, fl=185, fk=182, bl=92, bk=135, bfoot=80,
              fa=255, fe=285, ba=55, be=25)
    fr.append((scene([('p', p5)], lambda d, i: (shd(d, 17), swoosh(d, [(19, 27), (22, 23), (27, 23), (30, 27)])),
              pre=lambda d: gball(d, 23, 1)), 110))
    p6 = dict(hip=(18.5, 30), torso=22, fl=150, fk=200, bl=205, bk=230,
              fa=240, fe=260, ba=120, be=70)
    fr.append((scene([('p', p6)], lambda d, i: (gball(d, 25, 2), shd(d, 18), dust(d, 16, GY - 1))), 90))
    # explode away
    fr.append((scene([('g', run(2, 17.5), 'L'), ('p', run(0, 22.5, torso=22))],
              lambda d, i: (gball(d, 31, 0), shd(d, 22)),
              pre=lambda d: speed_lines(d, [18, 22, 26], 1, 12, 'W', 0)), 70))
    fr.append((scene([('g', run(0, 22.5), 'L'), ('p', run(2, 28.5, torso=18))],
              lambda d, i: (gball(d, 37, 1), shd(d, 28)),
              pre=lambda d: speed_lines(d, [19, 23, 27], 3, 18, 'W', 1)), 70))
    fr.append((scene([('p', run(0, 33.5))], lambda d, i: (gball(d, 41, 2), shd(d, 33))), 90))
    return fr
MOVES['step_over'] = step_over


# ---------------------------------------------------------------- 6. ELASTICO
def elastico():
    fr = []
    fr.append((scene([('p', run(0, 10.5))], lambda d, i: (gball(d, 18, 0), shd(d, 10))), 90))
    fr.append((scene([('p', run(2, 13.5))], lambda d, i: (gball(d, 20, 1), shd(d, 13))), 90))
    # outside push - ball nudged toward camera, body leans the other way
    p3 = dict(hip=(15.5, 29), torso=-12, fl=150, fk=165, ffoot=115, bl=190, bk=185,
              fa=50, fe=20, ba=250, be=280)
    fr.append((scene([('p', p3)], lambda d, i: (gball(d, 22, 1, BALL_Y + 2), shd(d, 15))), 110))
    # snap back inside - ghost of the push, whip arc
    p4 = dict(hip=(16.5, 29), torso=14, fl=135, fk=150, ffoot=60, bl=200, bk=205,
              fa=250, fe=280, ba=60, be=30)
    fr.append((scene([('g', p3, 'L'), ('p', p4)], lambda d, i: (
        swoosh(d, [(22, 37), (25, 35), (25, 30)], 'W'), gball(d, 23, 2, BALL_Y - 2), shd(d, 16))), 140))
    # burst with afterimages
    fr.append((scene([('g', p4, 'L'), ('g', run(2, 19.5), 'L'), ('p', run(0, 23.5, torso=22))],
              lambda d, i: (gball(d, 31, 0), shd(d, 23)),
              pre=lambda d: speed_lines(d, [17, 21, 25], 1, 12, 'W', 0)), 70))
    fr.append((scene([('g', run(0, 23.5), 'L'), ('p', run(2, 29.5, torso=18))],
              lambda d, i: (gball(d, 37, 1), shd(d, 29)),
              pre=lambda d: speed_lines(d, [18, 22, 26], 4, 18, 'W', 1)), 70))
    fr.append((scene([('p', run(0, 34.5))], lambda d, i: (gball(d, 41, 2), shd(d, 34))), 90))
    return fr
MOVES['elastico'] = elastico


# ---------------------------------------------------------------- 7. ROULETTE (360 spin)
def roulette():
    fr = []
    fr.append((scene([('p', run(0, 10.5))], lambda d, i: (gball(d, 18, 0), shd(d, 10))), 90))
    # sole on the ball
    p2 = dict(hip=(13.5, 29), torso=-4, fl=125, fk=150, ffoot=95, bl=182, bk=180,
              fa=60, fe=40, ba=230, be=250)
    fr.append((scene([('p', p2)], lambda d, i: (gball(d, 19, 0), shd(d, 13))), 110))
    # spin: back to camera-ish (facing west), dragging the ball
    p3 = dict(hip=(16.5, 29), torso=0, facing=-1, fl=160, fk=170, bl=205, bk=200,
              fa=80, fe=60, ba=260, be=280)
    fr.append((scene([('p', p3)], lambda d, i: (spiral(d, 17, 22, 9, 3, 0, 'W'),
              gball(d, 21, 1), shd(d, 16))), 90))
    p4 = dict(hip=(19.5, 29), torso=-6, facing=-1, fl=235, fk=215, ffoot=270, bl=172, bk=180,
              fa=75, fe=50, ba=255, be=285)
    fr.append((scene([('g', p3, 'L'), ('p', p4)], lambda d, i: (spiral(d, 20, 22, 9, 3, 2, 'W'),
              gball(d, 24, 2), shd(d, 19))), 90))
    # come back round facing east, sole pulls ball through
    p5 = dict(hip=(22.5, 29), torso=-2, fl=130, fk=155, ffoot=95, bl=195, bk=190,
              fa=65, fe=40, ba=240, be=260)
    fr.append((scene([('g', p4, 'L'), ('p', p5)], lambda d, i: (spiral(d, 23, 22, 8, 3, 4, 'W'),
              gball(d, 28, 0), shd(d, 22))), 90))
    fr.append((scene([('g', p5, 'L'), ('p', run(0, 26.5, torso=20))],
              lambda d, i: (gball(d, 34, 1), shd(d, 26)),
              pre=lambda d: speed_lines(d, [18, 22, 26], 4, 16, 'W', 0)), 80))
    fr.append((scene([('p', run(2, 32.5))], lambda d, i: (gball(d, 40, 2), shd(d, 32))), 90))
    return fr
MOVES['roulette'] = roulette


# ---------------------------------------------------------------- 8. RAINBOW FLICK
RAINBOW = ['R', 'O', 'Y', 'W', 'L', 'B']


def rainbow_arc(d, pts):
    for k, (x0, y0) in enumerate(pts):
        for j, col in enumerate(RAINBOW[:4]):
            x, y = int(x0), int(y0) + j - 1
            if 0 <= y < H and 0 <= x < W and d.c[y, x] == '.':
                d.c[y, x] = col


def arc_pts(x0, x1, top, n, upto):
    pts = []
    for k in range(int(n * upto) + 1):
        t = k / n
        x = x0 + (x1 - x0) * t
        y = BALL_Y - (BALL_Y - top) * 4 * t * (1 - t)
        pts.append((x, y))
    return pts


def rainbow_flick():
    fr = []
    x0, x1, top = 13, 35, 4
    fr.append((scene([('p', run(0, 9.5))], lambda d, i: (gball(d, 17, 0), shd(d, 9))), 90))
    # trap ball between the feet
    p2 = dict(hip=(14.5, 29), torso=14, fl=160, fk=185, bl=200, bk=205,
              fa=235, fe=255, ba=130, be=80)
    fr.append((scene([('p', p2)], lambda d, i: (gball(d, 14, 0, BALL_Y), shd(d, 14))), 110))
    # heel flick - back foot rolls ball up the calf and launches it
    p3 = dict(hip=(15.5, 29), torso=22, fl=165, fk=180, bl=205, bk=300, bfoot=320,
              fa=240, fe=270, ba=120, be=70)
    def f3(d, i):
        burst(d, 11, 25, 3, 'W', 'Y')
        gball(d, 12, 1, 24)
        shd(d, 15)
    fr.append((scene([('p', p3)], f3), 120))
    # ball rainbows over the head
    for k, (u, hx, ph) in enumerate([(0.35, 16.5, 2), (0.6, 18.5, 0), (0.85, 21.5, 2)]):
        def fx(d, i, u=u, hx=hx):
            pts = arc_pts(x0, x1, top, 40, u)
            rainbow_arc(d, pts)
            bx, by = pts[-1]
            ball(d, bx, by, k)
            shd(d, hx)
        fr.append((scene([('p', run(ph, hx, torso=4))], fx), 90))
    # catch it in stride
    fr.append((scene([('p', run(0, 31.5))], lambda d, i: (gball(d, 37, 1), shd(d, 31),
              burst(d, 37, 30, 3, 'W', 'Y'))), 120))
    fr.append((scene([('p', run(2, 35.5))], lambda d, i: (gball(d, 41, 2), shd(d, 35))), 90))
    return fr
MOVES['rainbow_flick'] = rainbow_flick


# ---------------------------------------------------------------- 9. NUTMEG
def nutmeg():
    global W
    W = 64
    try:
        fr = []
        dx = 32.5
        D = lambda **k: ('p', defender(dx, **k), 'r')
        fr.append((scene([D(), ('p', run(0, 10.5))], lambda d, i: (gball(d, 17, 0), shd(d, 10), shd(d, dx))), 100))
        # poke it through
        p2 = dict(hip=(13.5, 29), torso=-6, fl=120, fk=130, ffoot=95, bl=182, bk=182,
                  fa=60, fe=30, ba=235, be=255)
        fr.append((scene([D(), ('p', p2)], lambda d, i: (gball(d, 21, 1), shd(d, 13), shd(d, dx))), 110))
        # ball through the legs, defender looks down
        fr.append((scene([D(head=-25), ('p', run(2, 18.5))],
                  lambda d, i: (gball(d, dx, 2, BALL_Y + 1), swoosh(d, [(23, 34), (27, 34)], 'W'),
                                shd(d, 18), shd(d, dx))), 110))
        # attacker loops round behind (further up-field = higher on screen)
        fr.append((scene([('p', run(0, 28.5, y=24)), D(head=-25)],
                  lambda d, i: (gball(d, 40, 0), shd(d, dx))), 90))
        # defender spun round, dizzy
        fr.append((scene([D(facing=1, head=10, fa=200, ba=160), ('p', run(2, 42.5))],
                  lambda d, i: (gball(d, 49, 1), spiral(d, dx, 9, 4, 1.5, 0, 'Y'),
                                shd(d, 42), shd(d, dx))), 110))
        fr.append((scene([D(facing=1, head=10, fa=200, ba=160), ('p', run(0, 49.5))],
                  lambda d, i: (gball(d, 56, 2), spiral(d, dx, 9, 4, 1.5, 2, 'Y'),
                                shd(d, 49), shd(d, dx))), 250))
        return fr
    finally:
        W = 48
MOVES['nutmeg'] = nutmeg


# ---------------------------------------------------------------- 10. FLOW BURST CUT
def burst_cut():
    fr = []
    fr.append((scene([('p', run(0, 9.5))], lambda d, i: (gball(d, 16, 0), shd(d, 9))), 90))
    # hard plant, heels dig in
    p2 = dict(hip=(10.5, 29.5), torso=-18, fl=140, fk=145, ffoot=70, bl=195, bk=200,
              fa=40, fe=10, ba=230, be=250)
    fr.append((scene([('p', p2)], lambda d, i: (gball(d, 17, 1), shd(d, 10), dust(d, 15, GY - 1, 2))), 120))
    # coil low, aura flares
    p3 = dict(hip=(11.5, 30.5), torso=35, fl=140, fk=210, bl=215, bk=240,
              fa=230, fe=250, ba=150, be=100)
    fr.append((scene([('p', p3)], lambda d, i: (aura(d, ('L', 'W'), 0), gball(d, 18, 1), shd(d, 11))), 140))
    # explode with afterimages
    fr.append((scene([('g', p3, 'L'), ('g', run(2, 17.5, torso=35), 'L'), ('p', run(0, 23.5, torso=32))],
              lambda d, i: (gball(d, 31, 0), shd(d, 23)),
              pre=lambda d: speed_lines(d, [17, 20, 23, 26], 0, 10, 'W', 0)), 60))
    fr.append((scene([('g', run(2, 23.5, torso=32), 'L'), ('g', run(0, 29.5, torso=32), 'L'),
                      ('p', run(2, 35.5, torso=30))],
              lambda d, i: (gball(d, 43, 1), shd(d, 35)),
              pre=lambda d: speed_lines(d, [18, 21, 24, 27], 4, 20, 'W', 1)), 60))
    fr.append((scene([('g', run(0, 35.5, torso=30), 'L')],
              pre=lambda d: speed_lines(d, [18, 21, 24, 27], 14, 34, 'W', 2)), 80))
    return fr
MOVES['burst_cut'] = burst_cut


# ================================================================ BATCH 3: DEFENCE + KEEPER
def wide(w):
    """decorator: render a move on a wider canvas"""
    def deco(fn):
        def inner():
            global W
            old, W = W, w
            try:
                return fn()
            finally:
                W = old
        return inner
    return deco


def attacker(x, ph, **kw):
    return ('p', run(ph, x, **kw), 'r')


# ---------------------------------------------------------------- 11. SHOULDER CHARGE
@wide(64)
def shoulder_charge():
    fr = []
    # red (ball carrier) runs a step further up-field (higher on screen); blue closes from behind
    fr.append((scene([attacker(28.5, 0, y=27), ('p', run(2, 12.5))],
              lambda d, i: (gball(d, 36, 0, BALL_Y - 2), shd(d, 28), shd(d, 12))), 90))
    fr.append((scene([attacker(32.5, 2, y=27), ('p', run(0, 21.5, torso=20))],
              lambda d, i: (gball(d, 40, 1, BALL_Y - 2), shd(d, 32), shd(d, 21)),
              pre=lambda d: speed_lines(d, [18, 22, 26], 2, 12, 'W', 0)), 90))
    # lower the shoulder
    pc = dict(hip=(29.5, 29.5), torso=32, head=-10, fa=150, fe=120, ba=200, be=170,
              fl=150, fk=200, bl=215, bk=245)
    def f3(d, i):
        gball(d, 45, 2, BALL_Y - 2); shd(d, 38); shd(d, 29)
    fr.append((scene([attacker(38.5, 0, y=27), ('p', pc)], f3), 120))
    # IMPACT
    pa_hit = dict(hip=(40.5, 26), torso=-25, head=-15, fa=30, fe=0, ba=320, be=300,
                  fl=150, fk=120, bl=210, bk=260)
    pc2 = dict(pc, hip=(33.5, 29.5), torso=36)
    def fimp(d, i):
        burst(d, 38, 17, 6, 'W', 'Y')
        gball(d, 46, 0, BALL_Y - 2); shd(d, 40); shd(d, 33)
    fr.append((scene([('p', pa_hit, 'r'), ('p', pc2)], fimp), 200))
    # red sent flying, blue takes the ball
    pa_fall = dict(hip=(47.5, 18), torso=70, head=-20, fa=60, fe=30, ba=120, be=90,
                   fl=230, fk=260, bl=200, bk=240)
    fr.append((scene([('p', pa_fall, 'r'), ('p', run(0, 37.5, torso=18))],
              lambda d, i: (gball(d, 45, 1), shd(d, 48), shd(d, 37),
                            swoosh(d, [(38, 14), (41, 12), (44, 11)], 'W'))), 110))
    pa_down = dict(hip=(46.5, 30), torso=92, head=-10, fa=150, fe=120, ba=140, be=100,
                   fl=265, fk=280, bl=260, bk=275)
    pstand = dict(hip=(35.5, 29), torso=-4, fa=175, fe=170, ba=195, be=185,
                  fl=150, fk=185, ffoot=100, bl=185, bk=180)
    fr.append((scene([('p', pa_down, 'r'), ('p', pstand)],
              lambda d, i: (gball(d, 41, 2), shd(d, 35), dust(d, 53, GY - 3, 2),
                            spiral(d, 55, 22, 3, 1.2, 0, 'Y'))), 250))
    return fr
MOVES['shoulder_charge'] = shoulder_charge


# ---------------------------------------------------------------- 12. FLYING BLOCK
@wide(64)
def flying_block():
    fr = []
    shooter = lambda **k: ('p', dict(dict(hip=(52.5, 29), facing=-1, torso=-10,
                                          fa=60, fe=30, ba=230, be=250,
                                          bl=172, bk=180, fl=120, fk=105), **k), 'r')
    # red winds up, blue sprints in
    fr.append((scene([('p', dict(hip=(52.5, 29), facing=-1, torso=5, fa=75, fe=55, ba=165, be=140,
                                 bl=172, bk=180, fl=245, fk=245, ffoot=200), 'r'),
                      ('p', run(0, 14.5, torso=20))],
              lambda d, i: (gball(d, 44, 0), shd(d, 52), shd(d, 14))), 110))
    # shot fired
    fr.append((scene([shooter(), ('p', run(2, 20.5, torso=25))],
              lambda d, i: (trail(d, 36, 31, 44, 32, width=5), gball(d, 36, 1, 31),
                            shd(d, 52), shd(d, 20))), 80))
    # launch: horizontal, feet-first, arms flung back
    pb = dict(hip=(24.5, 24), torso=-75, head=10, fa=-150, fe=-170, ba=-130, be=-160,
              fl=95, fk=95, ffoot=10, bl=105, bk=110, bfoot=20)
    fr.append((scene([shooter(fl=70, fk=55, torso=-24), ('p', pb)],
              lambda d, i: (trail(d, 31, 28, 40, 30, width=5),
                            gball(d, 31, 2, 28), shd(d, 24, 14)),
              pre=lambda d: speed_lines(d, [18, 22, 26], 2, 12, 'W', 0)), 90))
    # BLOCK - ball smashes into the boots
    pb2 = dict(pb, hip=(26.5, 24))
    def fblk(d, i):
        x, y = i['front_foot']
        gball(d, x + 3, 0, y)
        burst(d, x + 3, y, 7, 'W', 'Y')
        shd(d, 26, 14)
    fr.append((scene([shooter(fl=70, fk=55, torso=-24), ('p', pb2)], fblk), 220))
    # ball ricochets up and away, blue drops
    pb3 = dict(pb, hip=(27.5, 30), torso=-82)
    fr.append((scene([('p', dict(hip=(52.5, 29), facing=-1, torso=10, fa=200, fe=200, ba=160, be=160,
                                 bl=175, bk=180, fl=185, fk=180), 'r'), ('p', pb3)],
              lambda d, i: (trail(d, 42, 6, 35, 18, cols=('W', 'G'), width=4), gball(d, 42, 1, 6),
                            dust(d, 27, GY - 1, 2))), 110))
    pb4 = dict(hip=(27.5, 33), torso=-90, head=15, fa=-120, fe=-90, ba=-60, be=-30,
               fl=80, fk=100, bl=95, bk=120)
    fr.append((scene([('p', dict(hip=(52.5, 29), facing=-1, torso=10, fa=200, fe=200, ba=160, be=160,
                                 bl=175, bk=180, fl=185, fk=180), 'r'), ('p', pb4)],
              lambda d, i: None), 300))
    return fr
MOVES['flying_block'] = flying_block


# ---------------------------------------------------------------- 13. INTERCEPTION LUNGE
def interception():
    fr = []
    # a pass zips across; defender reads it
    p1 = dict(hip=(14.5, 29), torso=8, fa=200, fe=220, ba=160, be=140, fl=165, fk=195, bl=195, bk=200)
    fr.append((scene([('p', p1)], lambda d, i: (trail(d, 44, BALL_Y, 50, BALL_Y, cols=('W', 'G'), width=3),
                                                gball(d, 44, 0), shd(d, 14))), 100))
    # eyes flash - reads it
    def f2(d, i):
        hx, hy = i['head']
        for dx, dy in ((3, -3), (4, -4), (5, -3)):
            d.put(int(hx + dx), int(hy + dy), 'Y')
        trail(d, 36, BALL_Y, 46, BALL_Y, cols=('W', 'G'), width=3); gball(d, 36, 1); shd(d, 14)
    fr.append((scene([('p', dict(p1, torso=15, head=-10))], f2), 120))
    # LUNGE - long leg stretch
    pl = dict(hip=(19.5, 31), torso=40, head=-10, fa=250, fe=270, ba=100, be=80,
              fl=110, fk=95, ffoot=20, bl=235, bk=255)
    def f3(d, i):
        x, y = i['front_foot']
        gball(d, x + 2, 2); burst(d, x + 2, BALL_Y, 6, 'W', 'Y'); shd(d, 19, 12)
    fr.append((scene([('p', pl)], f3, pre=lambda d: speed_lines(d, [20, 24, 28], 0, 10, 'W', 0)), 200))
    # ball dies under the foot, recover onto it
    pr = dict(hip=(22.5, 29), torso=10, fa=215, fe=240, ba=140, be=110, fl=150, fk=175, bl=200, bk=215)
    fr.append((scene([('g', pl, 'L'), ('p', pr)], lambda d, i: (gball(d, 30, 0), shd(d, 22))), 120))
    fr.append((scene([('p', run(0, 25.5, torso=18))], lambda d, i: (gball(d, 32, 1), shd(d, 25))), 90))
    fr.append((scene([('p', run(2, 30.5, torso=15))], lambda d, i: (gball(d, 37, 2), shd(d, 30))), 90))
    return fr
MOVES['interception'] = interception


# ---------------------------------------------------------------- 14. CLEARING HEADER
def clearing_header():
    fr = []
    # cross dropping in from the right
    def arc_in(t):
        return 44 - 18 * t, 6 + 8 * t
    p1 = dict(hip=(16.5, 30.5), torso=12, fa=220, fe=200, ba=210, be=190, fl=140, fk=215, bl=155, bk=205)
    bx, by = arc_in(0.0)
    fr.append((scene([('p', p1)], lambda d, i: (gball(d, bx, 0, by), shd(d, 16))), 110))
    p2 = dict(hip=(18.5, 22), torso=-5, fa=40, fe=10, ba=30, be=0, fl=175, fk=200, bl=185, bk=220)
    bx2, by2 = arc_in(0.5)
    fr.append((scene([('p', p2)], lambda d, i: (gball(d, bx2, 1, by2), shd(d, 18), dust(d, 16, GY - 1))), 100))
    # peak: neck snaps, head meets ball
    p3 = dict(hip=(19.5, 18), torso=-18, head=-15, fa=60, fe=30, ba=330, be=300, fl=165, fk=210, bl=195, bk=230)
    def f3(d, i):
        hx, hy = i['head']
        gball(d, hx + 5, 0, hy - 3); burst(d, hx + 5, hy - 3, 6, 'W', 'Y'); shd(d, 19)
    fr.append((scene([('p', p3)], f3), 220))
    # ball rockets back up and out
    p4 = dict(p3, hip=(19.5, 19), torso=-25, head=-20)
    fr.append((scene([('p', p4)], lambda d, i: (trail(d, 40, 2, 27, 9, width=6), gball(d, 40, 1, 3), shd(d, 19))), 80))
    p5 = dict(hip=(19.5, 25), torso=-5, fa=80, fe=60, ba=280, be=250, fl=165, fk=190, bl=195, bk=210)
    fr.append((scene([('p', p5)], lambda d, i: (trail(d, 52, -4, 33, 4, width=6), shd(d, 19))), 90))
    p6 = dict(hip=(19.5, 30.5), torso=12, fa=150, fe=120, ba=210, be=190, fl=140, fk=215, bl=155, bk=205)
    fr.append((scene([('p', p6)], lambda d, i: (dust(d, 19, GY - 1, 2), shd(d, 19))), 300))
    return fr
MOVES['clearing_header'] = clearing_header


# ---------------------------------------------------------------- 15. KEEPER: FINGERTIP SAVE
def keeper(p):
    return ('p', p, 'P')


def keeper_fingertip():
    fr = []
    # keeper faces WEST (goal behind him to the east); shot comes in high from the left
    k1 = dict(hip=(30.5, 29.5), facing=-1, torso=8, fa=150, fe=130, ba=210, be=230, fl=150, fk=200, bl=195, bk=215)
    fr.append((scene([keeper(k1)], lambda d, i: (trail(d, 6, 18, 0, 22, width=5), gball(d, 6, 0, 18), shd(d, 30))), 100))
    # spring up and back
    k2 = dict(hip=(32.5, 22), facing=-1, torso=-20, fa=-10, fe=-20, ba=20, be=10, fl=185, fk=200, bl=170, bk=210)
    fr.append((scene([keeper(k2)], lambda d, i: (trail(d, 17, 12, 7, 17, width=5), gball(d, 17, 1, 12),
                                                 shd(d, 32), dust(d, 30, GY - 1))), 90))
    # full stretch - fingertips
    k3 = dict(hip=(34.5, 17), facing=-1, torso=-35, head=-10, fa=-30, fe=-40, ba=40, be=20,
              fl=190, fk=210, bl=160, bk=180)
    def f3(d, i):
        hx, hy = i['head']
        gball(d, 26, 2, 6); burst(d, 26, 6, 5, 'W', 'Y'); shd(d, 34)
    fr.append((scene([keeper(k3)], f3), 220))
    # ball tipped up over the bar
    fr.append((scene([keeper(dict(k3, hip=(35.5, 19)))],
              lambda d, i: (swoosh(d, [(26, 5), (32, 2), (38, 2)], 'W'), gball(d, 41, 0, 5), shd(d, 35))), 100))
    # fall and roll
    k5 = dict(hip=(29.5, 30), facing=-1, torso=-70, fa=-120, fe=-140, ba=-60, be=-90, fl=140, fk=100, bl=110, bk=80)
    fr.append((scene([keeper(k5)], lambda d, i: dust(d, 31, GY - 1, 2)), 120))
    k6 = dict(hip=(28.5, 32.5), facing=-1, torso=-92, head=10, fa=-150, fe=-120, ba=-40, be=-10, fl=60, fk=100, bl=40, bk=90)
    fr.append((scene([keeper(k6)]), 300))
    return fr
MOVES['keeper_fingertip'] = keeper_fingertip


# ---------------------------------------------------------------- 16. KEEPER: PUNCH CLEAR
def keeper_punch():
    fr = []
    k1 = dict(hip=(32.5, 29.5), facing=-1, torso=8, fa=150, fe=130, ba=210, be=230, fl=150, fk=200, bl=195, bk=215)
    fr.append((scene([keeper(k1)], lambda d, i: (gball(d, 6, 0, 8), shd(d, 32))), 100))
    k2 = dict(hip=(27.5, 22), facing=-1, torso=15, fa=170, fe=40, ba=200, be=60, fl=120, fk=200, bl=200, bk=230)
    fr.append((scene([keeper(k2)], lambda d, i: (gball(d, 13, 1, 10), shd(d, 27), dust(d, 30, GY - 1))), 90))
    # two-fisted punch
    k3 = dict(hip=(24.5, 18), facing=-1, torso=25, fa=55, fe=55, ba=65, be=65, fl=120, fk=190, bl=195, bk=220)
    def f3(d, i):
        burst(d, 13, 9, 7, 'W', 'Y'); gball(d, 13, 0, 9); aura(d, ('Y',), 0); shd(d, 24)
    fr.append((scene([keeper(k3)], f3), 220))
    k4 = dict(k3, hip=(24.5, 20), fa=50, fe=50, ba=60, be=60)
    fr.append((scene([keeper(k4)], lambda d, i: (trail(d, 5, 5, 13, 9, width=6), gball(d, 5, 1, 5), shd(d, 24))), 80))
    k5 = dict(hip=(24.5, 29.5), facing=-1, torso=10, fa=60, fe=40, ba=230, be=250, fl=150, fk=200, bl=195, bk=215)
    fr.append((scene([keeper(k5)], lambda d, i: (dust(d, 24, GY - 1, 2), shd(d, 24))), 300))
    return fr
MOVES['keeper_punch'] = keeper_punch


# ---------------------------------------------------------------- 17. KEEPER: SMOTHER AT THE FEET
@wide(64)
def keeper_smother():
    fr = []
    k1 = dict(hip=(46.5, 29.5), facing=-1, torso=8, fa=150, fe=130, ba=210, be=230, fl=150, fk=200, bl=195, bk=215)
    fr.append((scene([('p', run(0, 12.5), 'r'), keeper(k1)],
              lambda d, i: (gball(d, 20, 0), shd(d, 12), shd(d, 46))), 100))
    fr.append((scene([('p', run(2, 16.5), 'r'), keeper(dict(run(0, 40.5, torso=25), facing=-1))],
              lambda d, i: (gball(d, 24, 1), shd(d, 16), shd(d, 40))), 90))
    # launch low and long
    k3 = dict(hip=(33.5, 28), facing=-1, torso=75, head=-10, fa=80, fe=85, ba=95, be=100,
              fl=260, fk=270, bl=250, bk=265)
    fr.append((scene([('p', run(0, 19.5), 'r'), keeper(k3)],
              lambda d, i: (gball(d, 26, 2), shd(d, 19), shd(d, 33, 14)),
              pre=lambda d: speed_lines(d, [22, 25, 28], 48, 63, 'W', 0)), 90))
    # SMOTHER - arms wrap the ball
    k4 = dict(hip=(33.5, 32), facing=-1, torso=88, head=-5, fa=110, fe=150, ba=120, be=160,
              fl=265, fk=275, bl=258, bk=270)
    def f4(d, i):
        burst(d, 25, BALL_Y, 6, 'W', 'Y'); gball(d, 25, 0); shd(d, 20)
    fr.append((scene([('p', dict(run(2, 20.5), torso=-10), 'r'), keeper(k4)], f4), 220))
    # attacker tumbles over the keeper
    a5 = dict(hip=(26.5, 20), torso=60, head=10, fa=100, fe=60, ba=80, be=40, fl=230, fk=260, bl=200, bk=240)
    fr.append((scene([keeper(k4), ('p', a5, 'r')], lambda d, i: (gball(d, 25, 0), shd(d, 26))), 120))
    a6 = dict(hip=(15.5, 33), torso=-92, fa=-140, fe=-120, ba=-60, be=-20, fl=50, fk=90, bl=30, bk=80)
    fr.append((scene([('p', a6, 'r'), keeper(dict(k4, fa=120, fe=165, ba=130, be=170))],
              lambda d, i: (gball(d, 25, 0), dust(d, 15, GY - 1, 2))), 300))
    return fr
MOVES['keeper_smother'] = keeper_smother
