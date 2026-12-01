"""Batch 9: anime-style ball control (inspired by the reference clips, generic versions)."""
from turnmoves import *
from base_anims import F as FALL_SEQ, READY, CROUCH, ARMS_UP

DOWN = dict(FALL_SEQ[3][0]); DOWN.pop('dz', None)
R = 'r'
LOOKUP = dict(ST, head=-22, torso=4)


def _rainbow(pts):
    """three stacked coloured arcs following a ball path"""
    return [('arc3', [(x, h + o, z) for x, h, z in pts], col) for o, col in ((1.2, 'R'), (0.4, 'Y'), (-0.4, 'L'))]


def aerial_trap(d):
    """A high ball dropping out of the sky is killed dead on the boot - it just stops."""
    f = []
    path = [(0.5, 30, 11), (0.5, 22, 8.5), (0.5, 15, 6)]
    f.append((dict(body=[(LOOKUP, 0, 0, 0)], ball=(0.5, 26, 10, 0), fx=[('arc3', [(0.5, 34, 13), (0.5, 26, 10)], 'W')]), 140))
    f.append((dict(body=[(dict(LOOKUP, torso=-8, fl=100, fk=112, ffoot=20, aspread=60, fa=100, fe=80, ba=110, be=90), 0, 0, 0)],
                    ball=(0.6, 15, 6, 1), fx=[('arc3', path, 'W')]), 120))
    # contact: the ball is swallowed - a dark vortex and the world goes still
    f.append((dict(body=[(dict(LOOKUP, torso=-10, head=-10, fl=95, fk=105, ffoot=20, aspread=60, fa=100, fe=80, ba=110, be=90), 0, 0, 0)],
                    ball=(0.6, 6.5, 3.4, 2), fx=[('vortex', 0.6, 6.5, 3.4, 4.5, 0.0, 'K'), ('vortex', 0.6, 6.5, 3.4, 6.5, 1.2, 'L')]), 260))
    f.append((dict(body=[(dict(ST, torso=-2, fl=130, fk=150, ffoot=60, aspread=48), 0, 0, 0)],
                    ball=(0.6, 3.0, 3.2, 2), fx=[('vortex', 0.6, 3.0, 3.2, 3.5, 2.4, 'L')]), 140))
    # dead at his feet, not a bounce
    f.append((dict(body=[(dict(ST, torso=6), 0, 0, 0)], ball=(0.6, 0, 3.2, 2),
                    fx=[('ring', 0.6, 3.2, 4.0, 'L'), ('ring', 0.6, 3.2, 6.5, 'W')]), 160))
    f.append((dict(body=[(dict(I0), 0, 0, 0)], ball=(0.6, 0, 3.2, 2)), 300))
    return f


def back_heel_control(d):
    """Ball drops in from behind - heel flick behind the body sends it over his head into his stride."""
    f = []
    f.append((dict(body=[(ST, 0, 0, 0)], ball=(0, 14, -9, 0), fx=[('arc3', [(0, 20, -14), (0, 14, -9)], 'W')]), 120))
    f.append((dict(body=[(dict(ST, torso=20, bl=210, bk=260, fa=60, fe=30, ba=210, be=230, aspread=40), 0, 0, 0)],
                    ball=(0, 8, -4.5, 1), fx=[('arc3', [(0, 14, -9), (0, 8, -4.5)], 'W')]), 110))
    # heel flick behind the body
    f.append((dict(body=[(dict(ST, torso=28, bl=215, bk=320, bfoot=350, fa=70, fe=40, ba=220, be=240, aspread=40), 0, 0, 0)],
                    ball=(0, 5, -2.4, 2), fx=[('burst3', 0, 5 + BR, -2.4, 4, 'W', 'L')]), 180))
    f.append((dict(body=[(RUNC, 0, 0, 0.6)], ball=(0, 15, 2.5, 0), fx=[('arc3', [(0, 5, -2.4), (0, 12, 0), (0, 15, 2.5)], 'L')]), 100))
    f.append((dict(body=[(RUNU, 0, 0, 3.0)], ball=(0, 8, 7, 1), fx=[('arc3', [(0, 15, 2.5), (0, 12, 5), (0, 8, 7)], 'L')]), 100))
    f.append((dict(body=[(RUNM, 0, 0, 5.6)], ball=(0, 0, 9.4, 2), fx=[('ring', 0, 9.4, 2.5, 'W')]), 100))
    f.append((dict(body=[(RUNC, 0, 0, 8.4)], ball=(0, 0, 12.4, 0), fx=[('lines', 0, 8.4, 0, 0, 1)]), 200))
    return f


def jumping_outside_control(d):
    """High ball from the right: leaps and takes it on the outside of the boot in mid-air, lands running."""
    f = []
    f.append((dict(body=[(LOOKUP, 0, 0, 0)], ball=(14, 16, 4, 0), fx=[('arc3', [(20, 20, 5), (14, 16, 4)], 'W')]), 120))
    f.append((dict(body=[(dict(CROUCH, head=-15), 0, 0, 0)], ball=(8, 13, 3.6, 1), fx=[('arc3', [(14, 16, 4), (8, 13, 3.6)], 'W')]), 110))
    f.append((dict(body=[(dict(ST, torso=-8, fl=140, fk=150, ffoot=170, lspread=48, bl=190, bk=230, fa=60, fe=30, ba=150, be=120,
                               aspread=55, air=4.5), 0, 0, 0)], ball=(3.4, 8.5, 3.0, 2),
                    fx=[('burst3', 3.4, 8.5 + BR, 3.0, 5, 'W', 'L'), ('smear', 0, 10, 0, 6, 0.0)]), 200))
    f.append((dict(body=[(dict(ST, torso=4, fl=165, fk=185, lspread=30, aspread=45, air=2.0), 1, 0.4, 0)], ball=(3.6, 2.5, 3.2, 0)), 100))
    f.append((dict(body=[(dict(LUNGE, torso=26), 1, 0.8, 0.4)], ball=(4.0, 0, 3.6, 1), fx=[('dust', 0.8, 0.4)]), 120))
    f.append((dict(ghost=[(dict(LUNGE, torso=26), 1, 0.8, 0.4)], body=[(RUNC, 1, 2.8, 3.6)], ball=(5.2, 0, 8.0, 2),
                    fx=[('lines', 2.8, 3.6, 0, 0.45, 0.9)]), 80))
    f.append((dict(body=[(RUNU, 1, 4.8, 8.2)], ball=(6.8, 0, 12.6, 0), fx=[('lines', 4.8, 8.2, 1, 0.45, 0.9)]), 200))
    return f


def rainbow_control(d):
    """First touch scoops a rolling pass up and over the onrushing defender; meets it on the other side."""
    f = []
    path = [(1.0, 1.0, 3.8), (1.0, 9, 6.0), (1.2, 14, 8.5), (1.4, 12, 10.8), (1.6, 5, 12.6), (1.8, 0, 13.6)]
    f.append((dict(body=[(ST, 0, 0, 0), (dict(RUNC), 4, 0.2, 13, R)], ball=(10, 0, 3, 0), fx=[('trail', 10, 3, 17, 3)]), 110))
    f.append((dict(body=[(dict(ST, torso=8), 0, 0, 0), (dict(RUNU), 4, 0.2, 10, R)], ball=(1.2, 0, 2.8, 1), fx=[('trail', 1.2, 2.8, 8, 3)]), 100))
    f.append((dict(body=[(dict(ST, torso=-6, fl=120, fk=95, ffoot=30, aspread=55), 0, 0, 0), (dict(DEF, torso=20), 4, 0.2, 7.5, R)],
                    ball=(1.0, 4, 4.4, 2), fx=_rainbow(path[:2])), 110))
    f.append((dict(body=[(RUNC, 0, 1.6, 2.6), (dict(DEF, torso=6, head=-30), 4, 0.2, 7.2, R)], ball=(1.2, 14, 8.5, 0),
                    fx=_rainbow(path[:3])), 110))
    f.append((dict(body=[(RUNU, 0, 3.8, 6.4), (dict(DEF, torso=0, head=-30), 4, 0.2, 7.2, R)], ball=(1.6, 5, 12.6, 1),
                    fx=_rainbow(path[:5])), 110))
    f.append((dict(body=[(RUNM, 0, 3.2, 10.8), (dict(I0, head=-10), 5, 0.2, 7.2, R)], ball=(1.8, 0, 13.6, 2),
                    fx=_rainbow(path) + [('ring', 1.8, 13.6, 2.5, 'W')]), 110))
    f.append((dict(body=[(dict(I0), 6, 0.2, 7.2, R), (RUNC, 0, 2.2, 13.6)], ball=(2.0, 0, 17.4, 0),
                    fx=[('lines', 2.2, 13.6, 0, 0, 1)]), 220))
    return f


def fake_volley(d):
    """Sets up a thunderous volley - the keeper dives - then kills it dead and rolls it the other way."""
    f = []
    K = 'P'
    KDIVE = dict(torso=-70, head=-10, ground=1.4, fl=110, fk=130, bl=120, bk=140, fa=-20, fe=-30, ba=-10, be=-20, aspread=30)
    f.append((dict(body=[(LOOKUP, 0, 0, 0), (READY, 4, 0, 19, K)], ball=(-7, 18, 6, 0), fx=[('arc3', [(-12, 24, 8), (-7, 18, 6)], 'W')]), 130))
    # the wind-up: everything says VOLLEY
    f.append((dict(body=[(dict(ST, torso=-22, fl=215, fk=270, ffoot=230, bl=180, bk=180, fa=20, fe=0, ba=60, be=30, aspread=55), 7, 0, 0),
                         (dict(READY, torso=24), 4, 0, 19, K)], ball=(-3.4, 10, 4.6, 1),
                    fx=[('aura', ('Y', 'O')), ('arc3', [(-7, 18, 6), (-3.4, 10, 4.6)], 'W')]), 180))
    # keeper commits... and the swing turns into a cushion
    f.append((dict(body=[(dict(ST, torso=-6, fl=110, fk=118, ffoot=30, aspread=50), 0, 0, 0), (KDIVE, 3, -2.4, 19, K)],
                    ball=(-0.2, 6, 3.6, 2), fx=[('vortex', -0.2, 6, 3.6, 4, 0.5, 'L')]), 200))
    f.append((dict(body=[(dict(ST, torso=8), 0, 0, 0), (DOWN, 3, -3.4, 19.4, K)], ball=(0.4, 0, 3.2, 2),
                    fx=[('ring', 0.4, 3.2, 3.5, 'L')]), 170))
    # calm side-foot finish into the other corner
    f.append((dict(body=[(dict(ST, torso=2, fl=105, fk=92, ffoot=150, aspread=45), 0, 0, 0), (DOWN, 3, -3.4, 19.4, K)],
                    ball=(2.6, 0.8, 9, 0), fx=[('trail3', 2.6, 0.8, 9, 0.4, 0, 3.4, ('W', 'L'), 4)]), 110))
    f.append((dict(body=[(dict(ST, torso=0), 0, 0, 0), (DOWN, 3, -3.4, 19.4, K)], ball=(5.0, 1.4, 16, 1),
                    fx=[('trail3', 5.0, 1.4, 16, 2.6, 0.8, 9, ('W', 'L'), 4)]), 110))
    f.append((dict(body=[(dict(I0, **ARMS_UP), 0, 0, 0), (DOWN, 3, -3.4, 19.4, K)], ball=(6.0, 1.8, 21.5, 2),
                    fx=[('burst3', 6.0, 1.8 + BR, 21.5, 5, 'W', 'Y')]), 320))
    return f


MOVES3.update({
    'aerial_trap': (aerial_trap, 64, 72),
    'back_heel_control': (back_heel_control, 64, 72),
    'jumping_outside_control': (jumping_outside_control, 72, 72),
    'rainbow_control': (rainbow_control, 72, 80),
    'fake_volley': (fake_volley, 80, 96),
})
