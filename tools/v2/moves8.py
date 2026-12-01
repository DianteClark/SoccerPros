"""Batch 8: dribbles from reference clips (round 2)."""
from turnmoves import *
from base_anims import T as SLIDE_SEQ, F as FALL_SEQ

SLIDE = dict(SLIDE_SEQ[2][0]); SLIDE.pop('dz', None)
DOWN = dict(FALL_SEQ[3][0]); DOWN.pop('dz', None)
R = 'r'


def stepover_quick_touch(d):
    f = []
    f.append((dict(body=[(ST, 0, 0, 0), (DEF, 4, 0, 15, R)], ball=(0.6, 0, 3.5, 0)), 150))
    # right leg circles OVER the ball, defender bites
    f.append((dict(body=[(dict(ST, torso=-6, fl=100, fk=140, ffoot=60, lspread=34, fa=110, fe=90, ba=230, be=250, aspread=60), 0, 0.2, 0),
                         (dict(DEF, torso=18, fl=150, fk=160, lspread=26), 4, 1.2, 15, R)], ball=(0.6, 0, 3.5, 0),
                    fx=[('arc3', [(-0.8, 0.5, 4.4), (0.4, 3.2, 4.6), (2.2, 2.6, 4.2), (3.0, 0.5, 3.6)])]), 120))
    f.append((dict(body=[(dict(ST, torso=4, fl=170, fk=185, lspread=32, aspread=55), 0, 0.9, 0),
                         (dict(DEF, torso=22, fl=145, fk=150, lspread=34), 4, 2.4, 14.8, R)], ball=(0.6, 0, 3.5, 1)), 120))
    # quick outside touch the other way
    f.append((dict(body=[(dict(LUNGE, torso=26), 7, 0.2, 0.6), (dict(DEF, torso=24, fl=140, fk=140, lspread=38), 4, 2.8, 14.8, R)],
                    ball=(-3.0, 0, 6.2, 2), fx=[('swoosh', [(0.6, 3.5), (-1.4, 5.0), (-3.0, 6.2)]), ('dust', 0.9, 0)]), 100))
    f.append((dict(ghost=[(dict(LUNGE, torso=26), 7, 0.2, 0.6)],
                    body=[(RUNC, 7, -2.4, 6.2), (dict(DEF, torso=18), 4, 2.8, 14.8, R)], ball=(-4.4, 0, 11.4, 0),
                    fx=[('lines', -2.4, 6.2, 0, -0.35, 0.94)]), 80))
    f.append((dict(ghost=[(RUNC, 7, -2.4, 6.2)],
                    body=[(RUNU, 7, -4.0, 12.2), (dict(DEF, torso=8, fa=200, ba=160), 5, 2.6, 14.8, R)], ball=(-5.2, 0, 17.4, 1),
                    fx=[('lines', -4.0, 12.2, 1, -0.3, 0.95)]), 80))
    f.append((dict(body=[(dict(I0), 6, 2.4, 14.8, R), (RUNM, 0, -5.0, 18.4)], ball=(-5.6, 0, 23.4, 2)), 200))
    return f


def hook_and_go(d):
    f = []
    f.append((dict(body=[(ST, 0, 0, 0), (DEF, 4, 0, 14.5, R)], ball=(0.5, 0, 3.5, 0)), 150))
    # sole pulls it back
    f.append((dict(body=[(dict(ST, torso=0, fl=140, fk=160, ffoot=95, aspread=45), 0, 0, 0), (DEF, 4, 0, 12.5, R)],
                    ball=(0.5, 0, 1.6, 1), fx=[('swoosh', [(0.5, 3.5), (0.5, 1.6)])]), 110))
    # open the body
    f.append((dict(body=[(dict(ST, torso=10, aspread=70, fa=100, fe=100, lspread=20), 1, 0, 0), (dict(DEF, torso=18), 4, 0.2, 11.0, R)],
                    ball=(1.0, 0, 1.6, 2)), 130))
    # hook it forward-right past him
    f.append((dict(body=[(dict(LUNGE, torso=30), 1, 0.6, 0.6), (dict(DEF, torso=20, fl=150, fk=155, lspread=30), 4, -0.6, 11.0, R)],
                    ball=(4.0, 0, 5.2, 0), fx=[('swoosh', [(1.0, 1.6), (2.8, 3.0), (4.0, 5.2)]), ('dust', 0.6, 0.6)]), 110))
    f.append((dict(ghost=[(dict(LUNGE, torso=30), 1, 0.6, 0.6)], body=[(RUNC, 1, 3.0, 5.0), (dict(DEF, torso=20), 3, -0.8, 11.0, R)],
                    ball=(5.6, 0, 10.0, 1), fx=[('lines', 3.0, 5.0, 0, 0.45, 0.9)]), 80))
    f.append((dict(ghost=[(RUNC, 1, 3.0, 5.0)], body=[(RUNU, 1, 5.0, 10.2), (dict(DEF, torso=8, fa=200, ba=160), 2, -0.8, 11.0, R)],
                    ball=(7.4, 0, 15.0, 2), fx=[('lines', 5.0, 10.2, 1, 0.4, 0.92)]), 80))
    f.append((dict(body=[(dict(I0), 1, -0.8, 11.0, R), (RUNM, 0, 6.8, 15.2)], ball=(8.6, 0, 20.0, 0)), 200))
    return f


def pullback_hop(d):
    f = []
    f.append((dict(body=[(RUNC, 0, 0, -7), (DEF, 4, 0, 9, R)], ball=(0.4, 0, -3.0, 0)), 90))
    f.append((dict(body=[(RUNU, 0, 0, -4.5), (dict(DEF, torso=20), 4, 0, 7.5, R)], ball=(0.4, 0, -1.0, 1)), 90))
    # sole drags it back while hopping, defender lunges at where it was
    f.append((dict(body=[(dict(ST, torso=-10, fl=135, fk=155, ffoot=95, bl=190, bk=230, air=1.4, aspread=55), 0, 0, -2.5),
                         (dict(DEF, torso=30, fl=135, fk=120, lspread=10), 4, 0, 4.8, R)], ball=(0.4, 0, -2.8, 2),
                    fx=[('swoosh', [(0.4, -1.0), (0.4, -2.8)])]), 120))
    f.append((dict(body=[(dict(ST, torso=-6, aspread=55), 0, 0, -3.2), (dict(DEF, torso=34, fl=120, fk=105, lspread=8), 4, 0, 3.0, R)],
                    ball=(0.3, 0, -5.0, 0), fx=[('dust', 0, -3.2)]), 120))
    # push it away to his right and go
    f.append((dict(body=[(dict(LUNGE, torso=28), 2, 0.8, -3.6), (dict(DEF, torso=30, fl=125, fk=110), 4, 0, 2.8, R)],
                    ball=(4.2, 0, -5.2, 1), fx=[('swoosh', [(0.3, -5.0), (2.2, -5.4), (4.2, -5.2)])]), 100))
    f.append((dict(ghost=[(dict(LUNGE, torso=28), 2, 0.8, -3.6)], body=[(RUNC, 2, 3.8, -4.4), (dict(DEF, torso=14), 3, 0, 2.8, R)],
                    ball=(8.6, 0, -4.8, 2), fx=[('lines', 3.8, -4.4, 0, 1, 0)]), 80))
    f.append((dict(ghost=[(RUNC, 2, 3.8, -4.4)], body=[(RUNU, 2, 8.8, -4.4), (dict(DEF, torso=6, fa=200, ba=160), 2, 0.2, 2.8, R)],
                    ball=(13.4, 0, -4.6, 0), fx=[('lines', 8.8, -4.4, 1, 1, 0)]), 200))
    return f


def chop_past_lunge(d):
    f = []
    f.append((dict(body=[(RUNC, 0, 0, -6), (dict(RUNC), 4, 0.3, 11, R)], ball=(0.4, 0, -2.4, 0)), 90))
    f.append((dict(body=[(RUNU, 0, 0, -3.5), (dict(DEF, torso=22), 4, 0.3, 6.5, R)], ball=(0.4, 0, -0.2, 1)), 90))
    # he dives in; the ball is chopped across behind the standing leg
    f.append((dict(body=[(dict(LUNGE, torso=26), 7, 0, -1.2), (SLIDE, 4, 0.5, 4.0, R)], ball=(-2.6, 0, 1.0, 2),
                    fx=[('swoosh', [(0.4, -0.2), (-1.2, 0.8), (-2.6, 1.0)]), ('dust', 0.5, 4.5)]), 140))
    f.append((dict(body=[(dict(LUNGE, torso=32), 6, -1.6, -0.2), (SLIDE, 4, 0.8, 1.2, R)], ball=(-5.2, 0, 1.0, 0),
                    fx=[('dust', 0.8, 1.8)]), 120))
    f.append((dict(ghost=[(dict(LUNGE, torso=32), 6, -1.6, -0.2)], body=[(DOWN, 4, 1.0, -1.0, R), (RUNC, 6, -6.4, 0.4)],
                    ball=(-10.4, 0, 0.8, 1), fx=[('lines', -6.4, 0.4, 0, -1, 0)]), 80))
    f.append((dict(ghost=[(RUNC, 6, -6.4, 0.4)], body=[(DOWN, 4, 1.0, -1.0, R), (RUNU, 6, -11.6, 0.6)],
                    ball=(-15.8, 0, 0.6, 2), fx=[('lines', -11.6, 0.6, 1, -1, 0)]), 200))
    return f


def double_weave(d):
    f = []
    D1 = lambda p, t, x, z: (p, t, x, z, R)
    f.append((dict(body=[(RUNC, 0, 0, -4), D1(DEF, 4, -1.5, 7), D1(DEF, 4, 2.2, 13.5)], ball=(0.5, 0, -0.4, 0)), 90))
    # touch right: first defender steps across
    f.append((dict(body=[(dict(ST, torso=16, aspread=60), 1, 0.6, -0.6), D1(dict(DEF, fl=150, fk=150, lspread=30), 4, -0.6, 7, ),
                         D1(DEF, 4, 2.2, 13.5)], ball=(2.6, 0, 3.4, 1), fx=[('swoosh', [(0.5, -0.4), (1.8, 1.6), (2.6, 3.4)])]), 100))
    # squeeze past #1
    f.append((dict(body=[(RUNC, 0, 2.4, 4.0), D1(dict(DEF, torso=24, fl=140, fk=140, lspread=36), 4, -0.4, 7),
                         D1(dict(DEF, torso=18), 4, 2.6, 13.0)], ball=(2.2, 0, 8.6, 2), fx=[('lines', 2.4, 4.0, 0, 0, 1)]), 90))
    # snap it left; #2 lunges the wrong way
    f.append((dict(body=[(dict(LUNGE, torso=28), 7, 1.8, 8.4), D1(dict(DEF, torso=10), 3, -0.4, 7),
                         D1(dict(DEF, torso=24, fl=140, fk=140, lspread=36), 4, 3.2, 13.0)], ball=(-1.0, 0, 12.4, 0),
                    fx=[('swoosh', [(2.2, 8.6), (0.6, 10.8), (-1.0, 12.4)]), ('dust', 1.8, 8.4)]), 110))
    f.append((dict(ghost=[(dict(LUNGE, torso=28), 7, 1.8, 8.4)], body=[(RUNC, 0, -0.8, 12.6), D1(dict(I0), 3, -0.4, 7),
                    D1(dict(DEF, torso=26, fl=140, fk=140, lspread=36), 4, 3.4, 13.0)], ball=(-0.8, 0, 17.4, 1),
                    fx=[('lines', -0.8, 12.6, 0, 0, 1)]), 80))
    f.append((dict(ghost=[(RUNC, 0, -0.8, 12.6)], body=[(RUNU, 0, -0.8, 17.6), D1(dict(I0), 2, -0.4, 7),
                    D1(dict(DEF, torso=8, fa=200, ba=160), 3, 3.4, 13.0)], ball=(-0.8, 0, 22.4, 2),
                    fx=[('lines', -0.8, 17.6, 1, 0, 1)]), 80))
    f.append((dict(body=[(RUNM, 0, -0.8, 22.6), D1(dict(I0), 1, -0.4, 7), D1(dict(I0), 2, 3.4, 13.0)], ball=(-0.8, 0, 27.4, 0)), 200))
    return f


MOVES3.update({
    'stepover_quick_touch': (stepover_quick_touch, 72, 72),
    'hook_and_go': (hook_and_go, 72, 72),
    'pullback_hop': (pullback_hop, 72, 72),
    'chop_past_lunge': (chop_past_lunge, 72, 72),
    'double_weave': (double_weave, 80, 88),
})
