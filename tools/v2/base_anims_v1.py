"""Base animation set: 8 directions. Poses use rig3d angle convention."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from rig3d import render, DIRS
from clean import clean_player, lint_frame, lint_player_edges
from rig import PAL, Layer, over

def mirror(p):
    """swap left/right limbs"""
    q = dict(p)
    for a, b in (('fa', 'ba'), ('fe', 'be'), ('fl', 'bl'), ('fk', 'bk'), ('ffoot', 'bfoot')):
        q[a], q[b] = p.get(b), p.get(a)
    return {k: v for k, v in q.items() if v is not None}

# ---------------- IDLE (breathing, weight shift)
I0 = dict(torso=2, fa=172, fe=160, ba=188, be=200, fl=176, fk=184, bl=184, bk=176, aspread=22, lspread=7)
I1 = dict(I0, torso=4, head=4, fa=170, fe=155, ba=190, be=205, fl=170, fk=192, bl=190, bk=170)
I2 = dict(I0, torso=2, head=0)
I3 = dict(I0, torso=0, head=-3, fa=175, fe=165, ba=185, be=195, fl=180, fk=180, bl=180, bk=180)
IDLE = [(I0, 220), (I1, 260), (I2, 220), (I3, 260)]

# ---------------- RUN (8 frames: contact, down, pass, up x2)
C = dict(torso=12, fl=148, fk=168, bl=208, bk=232, fa=218, fe=245, ba=138, be=85, aspread=34)
Dn = dict(torso=14, fl=162, fk=188, bl=200, bk=262, fa=205, fe=230, ba=150, be=100, aspread=34)
Ps = dict(torso=12, fl=182, fk=186, bl=165, bk=245, fa=185, fe=200, ba=170, be=130, aspread=34, air=0.3)
Up = dict(torso=11, fl=205, fk=215, bl=130, bk=195, fa=150, fe=105, ba=210, be=240, aspread=34, air=0.5)
RUN = [(C, 70), (Dn, 70), (Ps, 70), (Up, 70), (mirror(C), 70), (mirror(Dn), 70), (mirror(Ps), 70), (mirror(Up), 70)]

# ---------------- KICK (plant, wind-up, strike, follow-through, recover)
K = [
    (dict(torso=8, fl=150, fk=170, bl=205, bk=225, fa=210, fe=235, ba=140, be=95, aspread=24), 90),
    (dict(torso=-2, bl=178, bk=180, fl=240, fk=290, fa=120, fe=80, ba=220, be=240, aspread=35), 130),
    (dict(torso=-12, bl=176, bk=180, fl=115, fk=105, fa=215, fe=230, ba=110, be=70, aspread=35), 110),
    (dict(torso=-16, bl=176, bk=180, fl=70, fk=60, fa=225, fe=235, ba=95, be=55, aspread=35), 120),
    (dict(torso=4, fl=165, fk=190, bl=185, bk=178, fa=185, fe=180, ba=175, be=165, aspread=22), 160),
]

# ---------------- SLIDE TACKLE (24x24 frames; body travels forward inside the frame)
T = [
    (dict(torso=14, fl=145, fk=170, bl=210, bk=235, fa=215, fe=240, ba=140, be=90, dz=-5, aspread=34), 80),
    (dict(torso=-10, fl=125, fk=125, bl=205, bk=250, fa=60, fe=30, ba=230, be=250, dz=-3, aspread=30), 80),
    (dict(torso=-35, ground=1.6, fl=98, fk=94, bl=200, bk=300, bfoot=250, fa=45, fe=20, ba=225, be=200, dz=0, aspread=35), 110),
    (dict(torso=-35, ground=1.6, fl=96, fk=92, bl=200, bk=300, bfoot=250, fa=45, fe=20, ba=225, be=200, dz=2.5, aspread=35), 110),
    (dict(torso=-20, ground=1.8, fl=110, fk=130, bl=190, bk=290, bfoot=250, fa=80, fe=60, ba=200, be=170, dz=3.5, aspread=30), 140),
    (dict(torso=6, fl=150, fk=200, bl=200, bk=230, fa=200, fe=190, ba=160, be=140, dz=4, aspread=22), 160),
]

# ---------------- FALL (knocked backwards) + GET UP   (24x24)
F = [
    # 1 hit: knees buckle, arms flail
    (dict(torso=-12, head=-12, fl=150, fk=205, bl=170, bk=215, fa=20, fe=-20, ba=120, be=60, aspread=50, dz=-1), 90),
    # 2 sits down hard, hands going back to catch
    (dict(torso=-22, head=-8, ground=1.6, fl=92, fk=110, bl=100, bk=125, fa=205, fe=215, ba=210, be=220, aspread=45, lspread=14, dz=-2.5), 100),
    # 3 rolls onto the back, legs flung up
    (dict(torso=-78, head=-6, ground=1.2, fl=35, fk=55, bl=50, bk=75, ffoot=-30, bfoot=-20, fa=-150, fe=-160, ba=-130, be=-150,
          aspread=65, lspread=18, dz=-4), 110),
    # 4 flat on the back, arms and legs out
    (dict(torso=-90, head=0, ground=1.0, fl=88, fk=92, bl=86, bk=90, ffoot=0, bfoot=0, fa=-120, fe=-110, ba=-120, be=-110,
          aspread=78, lspread=24, dz=-5), 300),
]
G = [
    # sit up
    (dict(torso=-28, head=-5, ground=1.4, fl=92, fk=110, bl=100, bk=125, fa=200, fe=210, ba=205, be=215, aspread=40, lspread=14, dz=-4.5), 140),
    # onto one knee
    (dict(torso=12, ground=2.5, fl=110, fk=220, bl=170, bk=270, bfoot=250, fa=170, fe=150, ba=190, be=170, aspread=30, dz=-3.5), 140),
    (dict(torso=20, fl=140, fk=210, bl=200, bk=230, fa=185, fe=150, ba=180, be=150, aspread=28, dz=-2.5), 120),
    (dict(I0, dz=-2.5), 200),
]

ANIMS = {
    'idle': (IDLE, 16, 24),
    'run': (RUN, 16, 24),
    'kick': (K, 16, 24),
    'slide_tackle': (T, 32, 32),
    'fall': (F, 32, 32),
    'get_up': (G, 32, 32),
}


import numpy as np

GROUPS = {'fall': ['get_up'], 'get_up': ['fall']}


def render_anim(name, d, shirt='B'):
    seq, w, h = ANIMS[name]
    if name.startswith('keeper') and shirt == 'B':
        shirt = 'P'
    out, log = [], []
    if w == 16:
        lays = [render(dict(p), d, w, h, shirt=shirt, foot_y=h - 4.4) for p, _ in seq]
    else:
        # big canvas, then one crop window per direction (same for every frame,
        # so movement inside the animation is preserved); union box centred,
        # its bottom 2px above the frame bottom
        big = [render(dict(p), d, 64, 64, shirt=shirt, foot_y=44) for p, _ in seq]
        group = [big]
        for other in GROUPS.get(name, []):   # share one crop window so chained anims line up
            group.append([render(dict(p), d, 64, 64, shirt=shirt, foot_y=44) for p, _ in ANIMS[other][0]])
        ys, xs = np.nonzero(np.any([b.c != '.' for g in group for b in g], axis=0))
        cx = (xs.min() + xs.max() + 1) // 2
        x0 = cx - w // 2
        y0 = ys.max() + 2 - h + 1
        lays = []
        for b in big:
            L = Layer(w, h)
            L.c[:, :] = b.c[y0:y0 + h, x0:x0 + w]
            lays.append(L)
    for lay, (pose, dur) in zip(lays, seq):
        fx = clean_player(lay)
        issues = lint_frame(lay, PAL.keys())
        hh, ww = lay.c.shape
        body = np.isin(lay.c, list('KBS'))
        if body[0, :].any() or body[-1, :].any() or (ww > 16 and (body[:, 0].any() or body[:, -1].any())):
            issues.append('clipped')
        log.append((fx, issues))
        out.append((lay, dur))
    return out, log


# ================================================================ BATCH 5: CELEBRATIONS
ANG_KEYS = ('torso', 'fa', 'fe', 'ba', 'be', 'fl', 'fk', 'bl', 'bk', 'ffoot', 'bfoot')


def spin(p, delta):
    """rotate a whole pose in the sagittal plane (for flips)"""
    q = dict(p)
    for k in ANG_KEYS:
        if k in q:
            q[k] = q[k] + delta
    if 'ffoot' not in q: q['ffoot'] = p['fk'] - 90 + delta
    if 'bfoot' not in q: q['bfoot'] = p['bk'] - 90 + delta
    return q


ARMS_UP = dict(fa=15, fe=5, ba=15, be=5, aspread=30)
KNEEL = dict(fl=178, fk=268, bl=182, bk=272, ffoot=330, bfoot=330, lspread=10)

KNEE_SLIDE = [
    (dict(C, dz=-7), 70),
    (dict(Up, dz=-5), 70),
    (dict(torso=-5, fl=150, fk=230, bl=200, bk=268, fa=120, fe=100, ba=120, be=100, aspread=45, dz=-3, air=0.4), 90),
    (dict(KNEEL, torso=-15, fa=110, fe=90, ba=110, be=90, aspread=60, dz=-1), 90),
    (dict(KNEEL, torso=-28, head=-15, **ARMS_UP, dz=1.5), 110),
    (dict(KNEEL, torso=-32, head=-20, **ARMS_UP, dz=3), 140),
    (dict(KNEEL, torso=-34, head=-25, fa=5, fe=-5, ba=25, be=15, aspread=34, dz=3.5), 400),
]

AIR = dict(aspread=88, fe=180, be=180, fa=180, ba=180)
AIRPLANE = [(dict(p, **AIR), 80) for p, _ in RUN]
# bank the wings by tipping the arms a little each half-cycle
for k in range(len(AIRPLANE)):
    p, dur = AIRPLANE[k]
    p = dict(p); tip = 12 if k < 4 else -12
    p['fa'], p['ba'] = 180 + tip, 180 - tip
    AIRPLANE[k] = (p, dur)

CROUCH = dict(torso=18, fl=140, fk=215, bl=150, bk=210, fa=210, fe=230, ba=215, be=235, aspread=25)
JUMP_PUMP = [
    (dict(I0), 100),
    (dict(CROUCH), 110),
    (dict(torso=0, fl=175, fk=190, bl=185, bk=200, fa=5, fe=0, ba=200, be=150, aspread=20, air=3.5), 90),
    (dict(torso=-5, head=-10, fl=160, fk=215, bl=175, bk=230, fa=0, fe=-5, ba=210, be=140, aspread=18, air=5), 160),
    (dict(torso=0, fl=170, fk=200, bl=180, bk=210, fa=5, fe=0, ba=200, be=150, aspread=20, air=2.5), 90),
    (dict(CROUCH, fa=60, fe=-30, ba=215, be=235), 110),
    (dict(I0, fa=80, fe=-20), 120),
    (dict(I0, fa=95, fe=10), 120),
    (dict(I0, fa=80, fe=-20), 120),
]

TUCK = dict(torso=0, fl=90, fk=200, bl=95, bk=205, fa=120, fe=200, ba=125, be=205, aspread=20, lspread=6)
BACKFLIP = [
    (dict(CROUCH, fa=230, fe=240, ba=235, be=245), 110),
    (dict(spin(dict(torso=0, fl=180, fk=180, bl=180, bk=180, fa=10, fe=0, ba=10, be=0, aspread=25), -20), air=3, dz=0), 80),
    (dict(spin(TUCK, -90), air=7, dz=-1), 80),
    (dict(spin(TUCK, -180), air=8, dz=-2), 80),
    (dict(spin(TUCK, -270), air=6, dz=-3), 80),
    (dict(CROUCH, fa=100, fe=90, ba=100, be=90, dz=-4), 110),
    (dict(I0, **ARMS_UP, dz=-4), 400),
]

ANIMS.update({
    'knee_slide': (KNEE_SLIDE, 32, 32),
    'airplane_run': (AIRPLANE, 28, 26),
    'jump_fist_pump': (JUMP_PUMP, 32, 32),
    'backflip': (BACKFLIP, 32, 40),
})


# ================================================================ BATCH 6: SET PIECES + KEEPER DISTRIBUTION
THROW_IN = [
    (dict(I0, torso=-4, fa=-4, fe=-18, ba=-4, be=-18, aspread=12, ball=(0, 20.4, -0.4)), 160),
    (dict(torso=-16, head=-8, fl=155, fk=172, bl=195, bk=190, fa=-22, fe=-45, ba=-22, be=-45, aspread=12, ball=(0, 20.0, -2.0)), 150),
    (dict(torso=6, fl=158, fk=172, bl=198, bk=200, fa=15, fe=40, ba=15, be=40, aspread=16, ball='hands'), 70),
    (dict(torso=16, fl=160, fk=175, bl=200, bk=215, fa=70, fe=85, ba=70, be=85, aspread=16, ball=(0, 11, 7)), 80),
    (dict(torso=14, fl=162, fk=178, bl=198, bk=210, fa=115, fe=120, ba=115, be=120, aspread=18, ball=(0, 11, 12)), 90),
    (dict(torso=8, fl=168, fk=182, bl=192, bk=195, fa=150, fe=150, ba=150, be=150, aspread=20, ball=(0, 10, 16)), 250),
]

BALL_G = 2.0   # ball centre height when resting on the grass
SET_KICK = [
    (dict(C, dz=-9, ball=(0, BALL_G, 4)), 90),
    (dict(Up, dz=-7, ball=(0, BALL_G, 4)), 90),
    (dict(torso=-4, bl=178, bk=180, fl=245, fk=245, fa=60, fe=40, ba=160, be=140, aspread=40, dz=-4, ball=(0, BALL_G, 4)), 130),
    (dict(torso=-10, bl=176, bk=180, fl=120, fk=112, fa=40, fe=20, ba=200, be=210, aspread=40, dz=-3, ball=(0, BALL_G, 3.5)), 90),
    (dict(torso=-15, bl=176, bk=180, fl=70, fk=58, fa=30, fe=10, ba=210, be=220, aspread=40, dz=-3, ball=(0.8, 7, 9)), 90),
    (dict(torso=-6, fl=150, fk=180, bl=182, bk=180, fa=150, fe=140, ba=190, be=180, aspread=30, dz=-2, ball=(2.2, 11, 14)), 250),
]

READY = dict(torso=16, fl=158, fk=205, bl=162, bk=205, fa=115, fe=100, ba=115, be=100, aspread=24)
KEEPER_CATCH = [
    (dict(READY, ball=(0, 9, 13)), 110),
    (dict(READY, torso=6, fa=80, fe=72, ba=80, be=72, ball=(0, 9, 7)), 90),
    (dict(READY, torso=4, fa=82, fe=70, ba=82, be=70, ball='hands'), 150),
    (dict(READY, torso=10, fa=150, fe=45, ba=150, be=45, ball='chest'), 120),
    (dict(I0, fa=150, fe=45, ba=150, be=45, aspread=16, ball='chest'), 300),
]

KEEPER_THROW = [
    (dict(I0, fa=150, fe=45, ba=150, be=45, aspread=16, ball='chest'), 150),
    (dict(torso=-12, fl=150, fk=172, bl=195, bk=190, fa=245, fe=265, ba=100, be=70, aspread=22, ball='fhand'), 160),
    (dict(torso=4, fl=152, fk=172, bl=198, bk=200, fa=5, fe=30, ba=150, be=130, aspread=18, ball='fhand'), 70),
    (dict(torso=18, fl=155, fk=176, bl=200, bk=215, fa=75, fe=90, ba=190, be=200, aspread=18, ball=(0, 8, 8)), 80),
    (dict(torso=22, fl=158, fk=180, bl=200, bk=212, fa=130, fe=135, ba=200, be=210, aspread=20, ball=(0, 6, 13)), 90),
    (dict(torso=10, fl=165, fk=182, bl=192, bk=195, fa=160, fe=160, ba=190, be=185, aspread=20, ball=(0, 4, 17)), 250),
]

KEEPER_PUNT = [
    (dict(I0, fa=100, fe=95, ba=100, be=95, aspread=14, ball='hands'), 150),
    (dict(torso=-6, bl=178, bk=180, fl=235, fk=285, fa=120, fe=110, ba=60, be=40, aspread=40, ball=(0, 6.5, 4)), 120),
    (dict(torso=-12, bl=176, bk=180, fl=105, fk=95, fa=60, fe=40, ba=210, be=220, aspread=40, ball=(0, 4.5, 5.5)), 90),
    (dict(torso=-18, bl=176, bk=180, fl=45, fk=30, fa=40, fe=20, ba=215, be=225, aspread=40, ball=(0, 13, 9)), 90),
    (dict(torso=-8, fl=150, fk=180, bl=182, bk=180, fa=150, fe=140, ba=190, be=180, aspread=30, ball=(0, 21, 12)), 250),
]

ANIMS.update({
    'throw_in': (THROW_IN, 32, 32),
    'set_piece_kick': (SET_KICK, 40, 32),
    'keeper_catch_hold': (KEEPER_CATCH, 32, 32),
    'keeper_throw': (KEEPER_THROW, 40, 32),
    'keeper_punt': (KEEPER_PUNT, 32, 40),
})
