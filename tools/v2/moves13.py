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
