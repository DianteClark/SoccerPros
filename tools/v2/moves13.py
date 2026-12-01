"""Gameplay one-actor moves for the match engine (keeper dives).

MOVES[name] = (fn, frame_w, frame_h, category)  (v1 units; export doubles)
Actor id is 'main_keeper'. Dives move the keeper sideways (to his left/right) inside the frame;
atlas origin marks the start spot.
"""
from base_anims import READY

KP = 'P*'
MOVES = {}


def _dive(side, high):
    turn = 2 if side == 'right' else 6
    s = 1 if side == 'right' else -1
    lift = 3.6 if high else 0.9
    arm = 40 if high else 80

    def fn(d):
        out = []
        def F(pose, tr, x, ms):
            out.append((dict(body=[(pose, tr, x, 0, KP)]), ms))
        F(dict(READY), 0, 0, 110)
        F(dict(READY, torso=26, fl=150, fk=215, bl=160, bk=220, aspread=50, lspread=22), 0, 0.4 * s, 80)
        F(dict(torso=40, head=-6, fl=150, fk=175, bl=230, bk=250, fa=arm - 10, fe=arm - 20, ba=arm, be=arm - 10,
               aspread=24, lspread=8, air=lift * 0.45), turn, 0, 70)
        F(dict(torso=84, head=-10, fl=255, fk=262, bl=240, bk=255, fa=arm, fe=arm - 5, ba=arm + 8, be=arm, aspread=22, lspread=10,
               air=lift), turn, 2.6, 110)
        F(dict(torso=88, head=-8, fl=258, fk=268, bl=246, bk=262, fa=arm + 4, fe=arm, ba=arm + 10, be=arm + 4, aspread=20, lspread=12,
               air=lift * 0.55), turn, 4.6, 90)
        F(dict(torso=90, head=-4, ground=1.3, fl=260, fk=270, bl=250, bk=262, fa=95, fe=120, ba=100, be=130, aspread=30, lspread=14),
          turn, 5.6, 120)
        F(dict(torso=92, head=-2, ground=1.1, fl=262, fk=268, bl=255, bk=262, fa=100, fe=150, ba=105, be=160, aspread=36, lspread=16),
          turn, 6.0, 260)
        return out
    return fn


for side in ('left', 'right'):
    for high in (False, True):
        MOVES[f'keeper_dive_{side}_{"high" if high else "low"}'] = (_dive(side, high), 56, 48, 'base')


def keeper_ready(d):
    a = dict(READY, torso=18, aspread=30, lspread=16)
    b = dict(a, torso=20, fl=154, fk=210, bl=158, bk=210, fa=110, fe=90, ba=110, be=90)
    c = dict(a, air=0.4, torso=16)
    return [(dict(body=[(a, 0, 0, 0, KP)]), 160), (dict(body=[(b, 0, 0, 0, KP)]), 140), (dict(body=[(c, 0, 0, 0, KP)]), 110),
            (dict(body=[(b, 0, 0, 0, KP)]), 140)]


def keeper_jump_catch(d):
    crouch = dict(READY, torso=24, fl=140, fk=220, bl=145, bk=220, aspread=30)
    up = dict(torso=-2, head=-12, fl=172, fk=196, bl=182, bk=200, fa=8, fe=-4, ba=8, be=-4, aspread=16, lspread=6, air=3.4, ball='hands')
    catch = dict(up, fa=40, fe=20, ba=40, be=20, air=2.2)
    land = dict(READY, torso=20, fl=150, fk=215, bl=150, bk=215, fa=60, fe=110, ba=60, be=110, aspread=14, ball='chest')
    hold = dict(STAND_K, ball='chest')
    return [(dict(body=[(dict(READY), 0, 0, 0, KP)]), 100), (dict(body=[(crouch, 0, 0, 0, KP)]), 90),
            (dict(body=[(up, 0, 0, 0, KP)]), 140), (dict(body=[(catch, 0, 0, 0, KP)]), 110),
            (dict(body=[(land, 0, 0, 0, KP)]), 120), (dict(body=[(hold, 0, 0, 0, KP)]), 300)]


STAND_K = dict(torso=4, fl=172, fk=186, bl=188, bk=174, fa=60, fe=110, ba=60, be=110, aspread=14, lspread=8)
MOVES['keeper_ready'] = (keeper_ready, 32, 40, 'base')
MOVES['keeper_jump_catch'] = (keeper_jump_catch, 32, 56, 'base')
