#!/usr/bin/env python3
"""Batch R1 authoring: the missing named skills, finishes, keeper flights, defending and reactions.

    python3 author_r1.py && python3 build3.py <moves> && python3 qa3.py && python3 hitbox.py
Every ball move carries exact contact events (QA measures the ball centre against the toe / head / glove on those
frames). Keeper flights carry atlas.flight = {takeoff, airborne, land, lateral_m} with the lateral travel in
root_local_m so the engine can move the keeper ACROSS the goal.
"""
import copy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, gait, mirror, write, ANKLE as A  # noqa: E402
from author_l import interpolate  # noqa: E402
from author_b import to_local, interp_world, wk  # noqa: E402
from author_d import rot  # noqa: E402
from author_e import gloves, hands, HOLD, READY_ARMS, ALLOW_HOLD  # noqa: E402
from author_h import hand_off_pelvis, retarget_x  # noqa: E402
import author_c as C  # noqa: E402
import rig3 as R  # noqa: E402

P = C.PLANT
STAND = dict(R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]))
MOVES = []


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


def W(name, *a, **k):
    MOVES.append(name)
    return write(name, *a, **k)


def kick2(name, K, n, c, durations, how="laces", incoming=None, events=None, launch=None, note="", cheat=True,
          extra=None, holds=None, front_from=1, front_to=None, leg="legR"):
    """kick helper: ball rests (or arrives along `incoming` = (dx, dz) per frame back) at the striking toe on the
    contact frame; path stops at release."""
    fr = interpolate(K, n)
    for f in range(front_from, front_to if front_to is not None else n):
        fr[f].setdefault("front", [leg])
    t = toe(fr[c], leg)
    off = {"laces": (1.2, -0.2), "inside": (0.6, -1.8 if leg == "legR" else 1.8), "stab": (0.4, -0.2),
           "outside": (0.6, 1.6 if leg == "legR" else -1.6)}[how]
    b = [t[0] + off[0], t[1] + off[1], max(0.0, t[2] - 0.6) if incoming else 0.0]
    for f in range(n):
        if f <= c:
            k = c - f
            if incoming:
                fr[f]["ball"] = [round(b[0] + incoming[0] * k, 2), round(b[1], 2), round(max(0.0, b[2] + incoming[1] * k), 2)]
            else:
                fr[f]["ball"] = [round(b[0], 2), round(b[1], 2), 0.0]
        else:
            fr[f].pop("ball", None)
    if extra:
        extra(fr, b)
    ev = {"contact": c, "release": c}
    ev.update(events or {})
    W(name, fr, durations, loop=False, cheat=cheat, ball_solve=True, events=ev, ball_hidden_allow={"N": 3},
      launch=launch or {}, holds=holds or [n - 1],
      atlas={"note": note + " Ball path stops at release (engine owns it after).", "ball_owner": "anim until release",
             "contact_ball_px": "see atlas.ball[dir][contact]"})
    return fr


# ================================================================== SHOTS & PASSES
def knuckleball_shot():
    K = C.approach(-2.8) + [
        (1, pose(pelvis=[-1.8, 0, 8.0], lean=14, R=dict(foot=[-5.0, 2.0, A + 2.4], foot_pitch=50), L=dict(foot=[P[0] - 0.2, P[1], A + 0.5]),
                 armR=[-50, 30, 70], armL=[55, 30, 70]), "in"),
        (2, pose(pelvis=[-1.0, 0, 6.9], lean=14, squash=0.14, R=dict(foot=[-5.4, 2.0, A + 3.0], foot_pitch=55), L=dict(foot=[P[0], P[1], A]),
                 armR=[-60, 40, 50], armL=[65, 50, 60]), "out"),
        (3, pose(pelvis=[-0.6, 0, 7.4], lean=6, twist=-20, R=dict(foot=[-6.0, 1.9, A + 3.6], foot_pitch=60, knee=[1, 0, -0.4]),
                 L=dict(foot=[P[0], P[1], A]), armR=[-80, 45, 30], armL=[95, 40, 40]), "snap"),
        (4, pose(pelvis=[0.0, 0, 7.2], lean=14, twist=-4, R=dict(foot=[1.0, 1.9, A + 1.0], foot_pitch=60), L=dict(foot=[P[0], P[1], A]),
                 armR=[-10, 55, 35], armL=[20, 60, 35], ghosts=[dict(foot=[-3.6, 1.9, A + 2.6], foot_pitch=50)]), "snap"),
        (5, pose(pelvis=[0.2, 0, 7.2], lean=16, twist=0, R=dict(foot=[2.2, 1.9, A + 1.4], foot_pitch=65), L=dict(foot=[P[0], P[1], A]),
                 armR=[0, 55, 35], armL=[10, 60, 35]), "inout"),
        (7, pose(pelvis=[0.8, 0, 7.6], lean=10, R=dict(foot=[2.4, 2.2, A]), L=dict(foot=[P[0] + 0.4, P[1], A + 0.8], foot_pitch=20),
                 armR=[0, 30, 45], armL=[0, 30, 45]), "inout"),
        (8, pose(pelvis=[1.0, 0, 7.8], lean=8, R=dict(foot=[2.4, 2.2, A]), L=dict(foot=[1.4, -2.2, A]), armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    kick2("knuckleball_shot", K, 9, 5, [70, 80, 90, 120, 40, 60, 120, 120, 150], events={"plant": 2, "windup_peak": 3, "smear": 4},
          launch={"speed_mps": 29, "elev_deg": 6, "spin": "none", "knuckle": "wobble the flight +/-0.4 m sideways"},
          note="Knuckleball: stiff ankle, toe down, the laces punch through the middle of the ball (f5) and the leg STOPS "
               "(no follow-through) so it doesn't spin.",
          extra=lambda fr, b: fr[5].update(burst=[b[0], b[1], 2.0, 5]))


def trivela_shot():
    K = C.approach(-2.6) + [
        (2, pose(pelvis=[-1.0, 0, 6.9], lean=10, squash=0.14, R=dict(foot=[-5.0, 2.6, A + 3.0], foot_pitch=50), L=dict(foot=[P[0] - 0.4, P[1] - 0.6, A]),
                 armR=[-55, 45, 50], armL=[60, 55, 60]), "out"),
        (4, pose(pelvis=[-0.6, 0, 7.4], lean=-4, twist=-10, R=dict(foot=[-5.6, 3.4, A + 3.8], foot_pitch=55, foot_yaw=30, knee=[1, 0.3, -0.4]),
                 L=dict(foot=[P[0] - 0.4, P[1] - 0.6, A]), armR=[-80, 55, 30], armL=[90, 55, 40]), "snap"),
        (5, pose(pelvis=[0.0, 0.2, 7.3], lean=6, twist=-20, R=dict(foot=[2.4, 1.6, A + 0.8], foot_pitch=30, foot_yaw=40),
                 L=dict(foot=[P[0] - 0.4, P[1] - 0.6, A]), armR=[-30, 60, 35], armL=[40, 60, 35]), "out"),
        (6, pose(pelvis=[0.6, 0.8, 7.6], lean=4, twist=-34, roll=10, R=dict(foot=[4.4, 4.6, A + 4.0], foot_yaw=50),
                 L=dict(foot=[P[0] - 0.4, P[1] - 0.6, A + 0.6], foot_pitch=30), armR=[30, 55, 30], armL=[-40, 60, 30]), "inout"),
        (8, pose(pelvis=[1.4, 0.8, 7.6], lean=10, R=dict(foot=[3.0, 3.6, A + 0.6]), L=dict(foot=[P[0], P[1], A]),
                 armR=[10, 30, 45], armL=[-10, 30, 45]), "inout"),
        (9, pose(pelvis=[1.6, 0.6, 7.8], lean=8, R=dict(foot=[3.0, 3.0, A]), L=dict(foot=[1.6, -2.4, A]), armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    kick2("trivela_shot", K, 10, 5, [70, 70, 90, 100, 140, 50, 100, 100, 110, 140], how="outside",
          events={"plant": 2, "windup_peak": 4}, launch={"speed_mps": 24, "elev_deg": 5, "curl": "outside-in (bends right to left... away from the foot side)"},
          note="Trivela: the OUTSIDE of the right boot (toes turned in) wipes across the ball (f5) and the leg finishes out "
               "to the right, putting reverse curl on it.")


def trivela_pass():
    K = [
        (0, pose(pelvis=[-0.6, 0, 7.9], lean=10, R=dict(foot=[-1.8, 2.2, A + 1.0], foot_pitch=30), L=dict(foot=[1.0, -2.2, A]),
                 armR=[-20, 20, 60], armL=[20, 20, 60]), "inout"),
        (1, pose(pelvis=[-0.2, 0, 7.5], lean=10, squash=0.08, R=dict(foot=[-2.6, 2.6, A + 1.6], foot_pitch=30), L=dict(foot=[P[0] - 0.6, P[1], A]),
                 armR=[-30, 30, 50], armL=[30, 40, 50]), "inout"),
        (2, pose(pelvis=[0.0, 0, 7.6], lean=8, twist=-8, R=dict(foot=[-3.0, 3.2, A + 2.2], foot_pitch=30, foot_yaw=30),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[-45, 40, 40], armL=[45, 50, 40]), "snap"),
        (3, pose(pelvis=[0.4, 0.2, 7.4], lean=10, twist=-14, R=dict(foot=[2.4, 1.8, A + 0.6], foot_yaw=45),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[20, 45, 40], armL=[-20, 50, 40]), "out"),
        (4, pose(pelvis=[0.8, 0.6, 7.6], lean=8, twist=-22, roll=6, R=dict(foot=[4.0, 4.0, A + 2.0], foot_yaw=50),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[30, 45, 40], armL=[-30, 50, 40]), "inout"),
        (6, pose(pelvis=[1.2, 0.6, 7.8], lean=8, R=dict(foot=[3.0, 3.0, A]), L=dict(foot=[P[0], P[1], A + 0.6], foot_pitch=20),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "inout"),
        (7, pose(pelvis=[1.4, 0.4, 7.8], lean=8, R=dict(foot=[3.0, 2.8, A]), L=dict(foot=[1.6, -2.2, A]), armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    kick2("trivela_pass", K, 8, 3, [70, 80, 90, 50, 80, 90, 100, 120], how="outside", events={"plant": 1, "backswing": 2},
          launch={"speed_mps": 17, "elev_deg": 3, "curl": "outside-in"},
          note="Outside-of-the-foot pass: short back-swing, the outside of the boot flicks the ball on (f3) without "
               "opening the body; follow-through out to the right.")


def finesse_curler():
    K = C.approach(-2.4)[:1] + [
        (1, pose(pelvis=[-1.2, 0, 7.4], lean=12, squash=0.1, roll=-8, R=dict(foot=[-4.6, 2.2, A + 2.4], foot_pitch=40),
                 L=dict(foot=[P[0] - 0.4, P[1] - 0.6, A]), armR=[-40, 40, 60], armL=[45, 70, 50]), "inout"),
        (3, pose(pelvis=[-0.8, -0.2, 7.6], lean=2, twist=-20, roll=-14, R=dict(foot=[-5.4, 2.8, A + 3.2], foot_pitch=35, foot_yaw=-40),
                 L=dict(foot=[P[0] - 0.4, P[1] - 0.6, A]), armR=[-70, 50, 40], armL=[80, 80, 30]), "snap"),
        (4, pose(pelvis=[0.0, -0.4, 7.4], lean=10, twist=6, roll=-14, R=dict(foot=[2.8, 1.4, A + 0.8], foot_yaw=-70),
                 L=dict(foot=[P[0] - 0.4, P[1] - 0.6, A]), armR=[30, 55, 40], armL=[-30, 80, 40]), "out"),
        (5, pose(pelvis=[0.6, -0.8, 7.8], lean=6, twist=20, roll=-16, R=dict(foot=[4.6, -2.6, A + 4.6], foot_yaw=-80),
                 L=dict(foot=[P[0] - 0.4, P[1] - 0.6, A]), armR=[50, 55, 30], armL=[-50, 80, 30]), "inout"),
        (7, pose(pelvis=[1.4, -0.8, 7.6], lean=10, twist=8, R=dict(foot=[3.2, -1.0, A + 0.6], foot_yaw=-30),
                 L=dict(foot=[P[0], P[1], A + 0.6], foot_pitch=20), armR=[15, 35, 50], armL=[-15, 40, 50]), "inout"),
        (8, pose(pelvis=[1.8, -0.6, 7.8], lean=8, R=dict(foot=[3.2, 1.4, A]), L=dict(foot=[1.8, -2.6, A]), armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    kick2("finesse_curler", K, 9, 4, [80, 90, 90, 110, 50, 90, 100, 100, 140], how="inside", events={"plant": 1, "windup_peak": 3},
          launch={"speed_mps": 19, "elev_deg": 9, "curl": "strong inside-out (bends back in towards the far post)"},
          note="Finesse curler: leans away from the ball, the inside of the foot wraps round it (f4) and the leg swings "
               "right across the body to the left, arm out wide for balance.")


def panenka():
    K = [
        (0, pose(pelvis=[-2.6, 0, 8.0], lean=12, R=dict(foot=[-4.6, 2.1, A + 1.4], foot_pitch=40), L=dict(foot=[-0.8, -2.2, A]),
                 armR=[30, 20, 70], armL=[-30, 20, 70]), "inout"),
        (2, pose(pelvis=[-1.0, 0, 7.6], lean=10, squash=0.06, R=dict(foot=[-3.8, 2.0, A + 2.6], foot_pitch=50), L=dict(foot=[P[0] - 0.6, P[1], A]),
                 armR=[-50, 30, 60], armL=[55, 40, 60]), "inout"),
        (3, pose(pelvis=[-0.8, 0, 7.6], lean=4, twist=-14, R=dict(foot=[-4.6, 2.0, A + 3.4], foot_pitch=55, knee=[1, 0, -0.4]),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[-70, 40, 40], armL=[80, 45, 40]), "inout"),
        (5, pose(pelvis=[-0.4, 0, 7.4], lean=-10, R=dict(foot=[2.8, 1.8, A + 0.2], foot_pitch=-20),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[20, 45, 30], armL=[-20, 50, 30]), "out"),
        (6, pose(pelvis=[-0.2, 0, 7.6], lean=-14, R=dict(foot=[3.6, 1.8, A + 1.6], foot_pitch=-30),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[30, 45, 25], armL=[-25, 50, 25]), "inout"),
        (8, pose(pelvis=[0.4, 0, 7.8], lean=0, R=dict(foot=[2.6, 2.2, A]), L=dict(foot=[P[0], P[1], A]),
                 armR=[10, 25, 40], armL=[-10, 25, 40]), "inout"),
        (9, pose(pelvis=[0.6, 0, 7.8], lean=-4, R=dict(foot=[2.6, 2.2, A]), L=dict(foot=[1.4, -2.2, A]), armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    kick2("panenka", K, 10, 5, [90, 90, 90, 160, 120, 50, 120, 120, 140, 200], how="stab", events={"plant": 2, "fake_peak": 3},
          launch={"speed_mps": 9, "elev_deg": 42, "spin": "back", "direction": "straight down the middle"},
          note="Panenka: full power-shot run-up and back-lift (sells the blast, f3 held), then the foot slows and "
               "scoops under the ball (f5) to dink it softly down the middle.")


def no_look_pass():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, head_yaw=-67.5, **STAND, armR=[-5, 18, 40], armL=[5, 18, 40]), "inout"),
        (1, pose(pelvis=[0.4, 0, 7.4], lean=8, squash=0.06, head_yaw=-67.5, R=dict(foot=[-1.0, 2.3, A + 1.0], foot_pitch=25),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[-20, 25, 40], armL=[40, 50, 40]), "inout"),
        (2, pose(pelvis=[0.4, 0, 7.5], lean=6, twist=-10, head_yaw=-67.5, R=dict(foot=[-2.6, 2.6, A + 1.6], foot_pitch=20, foot_yaw=-50),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[-35, 35, 40], armL=[60, 60, 30]), "snap"),
        (3, pose(pelvis=[0.6, 0, 7.4], lean=8, twist=6, head_yaw=-67.5, R=dict(foot=[2.6, 1.6, A + 0.6], foot_yaw=-75),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[15, 40, 40], armL=[60, 60, 30]), "out"),
        (4, pose(pelvis=[0.8, 0, 7.5], lean=8, twist=10, head_yaw=-67.5, R=dict(foot=[4.4, 1.2, A + 1.4], foot_yaw=-75),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[25, 40, 40], armL=[50, 55, 30]), "inout"),
        (6, pose(pelvis=[1.0, 0, 7.7], lean=8, head_yaw=-45, R=dict(foot=[3.0, 2.0, A + 0.4], foot_yaw=-20),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[5, 25, 40], armL=[20, 35, 40]), "inout"),
        (7, pose(pelvis=[1.0, 0, 7.8], lean=8, head_yaw=-22.5, R=dict(foot=[2.4, 2.2, A]), L=dict(foot=[1.4, -2.2, A]),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    def ex(fr, b):
        for p in fr:
            p["head_yaw"] = round(p.get("head_yaw", 0) / 22.5) * 22.5
    kick2("no_look_pass", K, 8, 3, [80, 80, 90, 50, 80, 90, 100, 120], how="inside", cheat=False,
          events={"plant": 1, "backswing": 2}, launch={"speed_mps": 12, "elev_deg": 0},
          note="No-look pass: the head stays turned hard LEFT (and the left arm points that way to sell it) while the "
               "inside of the right foot passes straight ahead (f3). Row = pass direction.", extra=ex)


def toe_poke():
    K = [
        (0, pose(pelvis=[-0.4, 0, 8.0], lean=18, R=dict(foot=[-2.4, 2.0, A + 1.6], foot_pitch=40), L=dict(foot=[1.4, -2.2, A]),
                 armR=[30, 20, 80], armL=[-30, 20, 80]), "inout"),
        (1, pose(pelvis=[0.4, 0, 7.6], lean=16, R=dict(foot=[-1.0, 2.0, A + 1.4], foot_pitch=30), L=dict(foot=[1.6, -2.2, A]),
                 armR=[-30, 30, 60], armL=[30, 30, 60]), "snap"),
        (2, pose(pelvis=[1.0, 0, 7.4], lean=18, R=dict(foot=[4.0, 1.6, A + 0.4], foot_pitch=-10), L=dict(foot=[1.6, -2.2, A]),
                 armR=[30, 40, 50], armL=[-30, 40, 50]), "out"),
        (3, pose(pelvis=[1.4, 0, 7.6], lean=16, R=dict(foot=[4.8, 1.6, A + 1.0], foot_pitch=-15), L=dict(foot=[1.8, -2.2, A + 0.6], foot_pitch=30),
                 armR=[20, 35, 50], armL=[-20, 35, 50]), "inout"),
        (5, pose(pelvis=[2.2, 0, 8.0], lean=14, R=dict(foot=[3.8, 2.2, A]), L=dict(foot=[2.2, -2.2, A + 1.0], foot_pitch=30),
                 armR=[-20, 25, 60], armL=[20, 25, 60]), "hold"),
    ]
    kick2("toe_poke", K, 6, 2, [60, 50, 40, 80, 90, 120], how="stab", events={"stab": 2},
          launch={"speed_mps": 22, "elev_deg": 3}, note="Toe-poke: no back-lift at all, a quick stab with the toe (f2) "
          "before the keeper/defender can react. For scrambles in the box.")


def flying_volley():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, **STAND, armR=[0, 40, 40], armL=[0, 40, 40]), "inout"),
        (1, pose(pelvis=[0, -0.4, 6.4], lean=10, squash=0.14, R=dict(foot=[0.2, 2.4, A]), L=dict(foot=[0.6, -2.4, A]),
                 armR=[-30, 50, 50], armL=[-30, 50, 50]), "snap"),
        (2, pose(pelvis=[0.2, -1.2, 9.6], lean=-6, roll=-30, R=dict(foot=[-1.6, 2.2, A + 3.6], foot_pitch=40, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.6, -2.6, A + 2.6]), armR=[-40, 90, 30], armL=[60, 100, 20]), "out"),
        (3, pose(pelvis=[0.2, -1.8, 10.4], lean=-8, roll=-52, R=dict(foot=[-3.0, 2.4, A + 6.6], foot_pitch=50, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.4, -2.4, A + 3.4]), armR=[-60, 100, 20], armL=[80, 110, 10]), "snap"),
        (4, pose(pelvis=[0.4, -2.0, 10.2], lean=0, roll=-60, twist=10, R=dict(foot=[3.6, 2.0, A + 8.0], foot_pitch=10),
                 L=dict(foot=[0.2, -2.6, A + 3.0]), armR=[30, 110, 10], armL=[-30, 110, 10]), "out"),
        (5, pose(pelvis=[0.6, -2.0, 9.0], lean=4, roll=-60, twist=20, R=dict(foot=[5.0, 0.6, A + 8.4]),
                 L=dict(foot=[0.0, -2.6, A + 2.2]), armR=[50, 100, 15], armL=[-50, 100, 15]), "inout"),
        (7, pose(pelvis=[0.6, -2.4, 3.0], lean=-10, roll=-70, squash=0.1, R=dict(foot=[3.0, 0.4, A + 1.6]),
                 L=dict(foot=[0.4, -1.6, A + 0.6]), armR=[60, 90, 30], armL=[0, 90, 40],
                 dust=[[0.0, -3.6, 2.4], [2.0, -1.6, 1.8]]), "out"),
        (9, pose(pelvis=[0.6, -2.4, 2.8], lean=-4, roll=-60, R=dict(foot=[3.4, 0.6, A + 1.0]), L=dict(foot=[0.6, -1.4, A + 0.4]),
                 armR=[40, 80, 40], armL=[-10, 70, 40]), "hold"),
    ]
    def ex(fr, b):
        fr[4]["burst"] = [b[0], b[1], b[2] + 2, 6]
        fr[3]["trail"] = 1
    kick2("flying_volley", K, 10, 4, [80, 90, 70, 60, 40, 80, 90, 110, 140, 200], incoming=(4.0, 0.4),
          events={"takeoff": 2, "windup_peak": 3, "land": 7}, launch={"speed_mps": 28, "elev_deg": 2},
          note="Flying side volley: leaps sideways, the body goes horizontal (roll 60) and the right leg whips over the "
               "top of the dropping ball at hip height (f4, burst); lands on the left side. Align the engine's incoming "
               "ball with ball[0..4].", extra=ex)


def backheel_flick():
    K = [
        (0, pose(pelvis=[-1.0, 0, 8.0], lean=10, R=dict(foot=[-2.2, 2.1, A + 1.0], foot_pitch=30), L=dict(foot=[0.4, -2.2, A]),
                 armR=[-20, 20, 60], armL=[20, 20, 60]), "inout"),
        (1, pose(pelvis=[0.2, 0, 7.8], lean=8, R=dict(foot=[2.2, 1.8, A + 1.4], foot_pitch=-10), L=dict(foot=[1.2, -2.2, A]),
                 armR=[10, 20, 50], armL=[-10, 20, 50], front=["legR"]), "inout"),
        (2, pose(pelvis=[0.6, 0, 7.8], lean=6, R=dict(foot=[4.4, 1.6, A + 2.2], foot_pitch=-20), L=dict(foot=[1.2, -2.2, A]),
                 armR=[20, 25, 50], armL=[-20, 25, 50], front=["legR"]), "inout"),
        (3, pose(pelvis=[0.6, 0, 7.6], lean=12, R=dict(foot=[1.6, 1.4, A + 0.6], foot_pitch=20), L=dict(foot=[1.2, -2.2, A]),
                 armR=[-10, 25, 50], armL=[10, 25, 50], front=["legR"]), "snap"),
        (4, pose(pelvis=[0.6, 0, 7.8], lean=18, R=dict(foot=[-1.6, 1.4, A + 3.4], foot_pitch=-40, knee=[1, 0, 0.6]),
                 L=dict(foot=[1.2, -2.2, A]), armR=[-25, 30, 50], armL=[25, 30, 50], front=["legR"]), "out"),
        (6, pose(pelvis=[0.8, 0, 7.8], lean=10, R=dict(foot=[0.8, 1.8, A + 1.0], foot_pitch=-10), L=dict(foot=[1.2, -2.2, A]),
                 armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (7, pose(pelvis=[1.2, 0, 8.0], lean=10, R=dict(foot=[2.6, 2.2, A]), L=dict(foot=[1.2, -2.2, A + 0.8], foot_pitch=30),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    c = 3
    hl = R.skeleton(fr[c], 0.0)["legR"]["heel"]
    ball = [round(hl[0] - 1.6, 2), round(hl[1], 2), 0.0]
    for f in range(8):
        if f <= c:
            fr[f]["ball"] = list(ball) if f >= 2 else [round(ball[0] + 2.0 - f, 2), ball[1], 0.0]
        else:
            fr[f].pop("ball", None)
    W("backheel_flick", fr, [80, 80, 80, 50, 70, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, holds=[7], events={"step_over": 2, "heel_contact": c, "release": c},
      launch={"speed_mps": 10, "elev_deg": 45, "direction": "BACKWARDS, lofted over the player's own head"},
      atlas={"note": "backheel flick: steps over the ball and the heel snaps up through it (f3, heel_contact = contact "
                     "frame) so it pops up and back over his own head to a runner behind.", "ball_owner": "anim until release"})


def header_down():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, **STAND, armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (1, pose(pelvis=[0.2, 0, 6.3], lean=16, squash=0.16, R=dict(foot=[0.4, 2.3, A]), L=dict(foot=[0.6, -2.3, A]),
                 armR=[-40, 30, 70], armL=[-40, 30, 70]), "snap"),
        (3, pose(pelvis=[0.6, 0, 11.2], lean=-20, R=dict(foot=[-0.6, 2.0, A + 3.8], foot_pitch=45),
                 L=dict(foot=[0.0, -2.0, A + 3.2], foot_pitch=40), armR=[70, 60, 50], armL=[70, 60, 50]), "out"),
        (4, pose(pelvis=[0.8, 0, 11.6], lean=-26, R=dict(foot=[-1.6, 2.0, A + 4.6], foot_pitch=55, knee=[1, 0, -0.4]),
                 L=dict(foot=[-0.8, -2.0, A + 4.2], foot_pitch=50, knee=[1, 0, -0.4]), armR=[85, 65, 40], armL=[85, 65, 40]), "snap"),
        (5, pose(pelvis=[1.0, 0, 11.2], lean=30, R=dict(foot=[-1.0, 2.0, A + 4.0], foot_pitch=45),
                 L=dict(foot=[-0.2, -2.0, A + 3.4], foot_pitch=40), armR=[-40, 50, 30], armL=[-40, 50, 30]), "out"),
        (6, pose(pelvis=[1.2, 0, 9.6], lean=30, R=dict(foot=[0.4, 2.0, A + 2.4], foot_pitch=30),
                 L=dict(foot=[0.8, -2.0, A + 2.0], foot_pitch=30), armR=[-50, 40, 40], armL=[-50, 40, 40]), "in"),
        (7, pose(pelvis=[1.4, 0, 6.6], lean=18, squash=0.16, R=dict(foot=[1.6, 2.4, A]), L=dict(foot=[1.6, -2.4, A]),
                 armR=[-20, 35, 60], armL=[-20, 35, 60]), "out"),
        (9, pose(pelvis=[1.4, 0, 7.8], lean=8, R=dict(foot=[1.8, 2.2, A]), L=dict(foot=[1.4, -2.2, A]), armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    c = 5
    h = R.skeleton(fr[c], 0.0)["head"]
    tgt = [h[0] + 3.4, h[1], max(0.0, h[2] - 1.0)]
    for f in range(10):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(tgt[0] + 3.6 * k, 2), 0.0, round(tgt[2] + 0.9 * k - 0.05 * k * k, 2)]
        else:
            fr[f].pop("ball", None)
    fr[c]["burst"] = [tgt[0] - 1.0, 0.0, tgt[2] + 3, 4]
    W("header_down", fr, [80, 100, 70, 70, 90, 50, 80, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, holds=[9], events={"crouch": 1, "takeoff": 2, "head_contact": c, "release": c, "land": 7},
      launch={"speed_mps": 16, "elev_deg": -22, "bounce": "lands ~4 m out and skips up"},
      atlas={"note": "downward header finish: arches back at the top of the jump (f4) and nods the ball DOWN hard with "
                     "the forehead over the ball (f5, burst) so it bounces before the keeper.", "ball_owner": "anim until release"})


# ================================================================== SKILLS (ball at the feet)
def la_croqueta():
    K = [
        (0, pose(pelvis=[0, 0, 7.9], lean=12, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.4, -2.2, A]), armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (1, pose(pelvis=[0.6, 0.4, 7.6], lean=10, roll=6, R=dict(foot=[2.6, 2.6, A + 0.6], foot_yaw=-60), L=dict(foot=[0.6, -2.2, A]),
                 armR=[-10, 50, 40], armL=[10, 50, 40], front=["legR"]), "snap"),
        (2, pose(pelvis=[1.0, -0.6, 7.4], lean=10, roll=-10, R=dict(foot=[2.4, 1.0, A + 0.6], foot_yaw=-70), L=dict(foot=[1.2, -2.8, A + 0.8], foot_pitch=20),
                 armR=[10, 60, 40], armL=[-10, 60, 40], front=["legR"]), "snap"),
        (3, pose(pelvis=[1.4, -2.4, 7.2], lean=10, roll=-14, R=dict(foot=[1.8, -0.2, A + 1.0], foot_pitch=20), L=dict(foot=[2.6, -4.4, A + 0.4], foot_yaw=60),
                 armR=[20, 70, 30], armL=[-20, 70, 30], front=["legL"]), "out"),
        (4, pose(pelvis=[2.2, -3.6, 7.6], lean=14, roll=-6, R=dict(foot=[3.4, -1.4, A]), L=dict(foot=[3.6, -5.2, A + 0.8], foot_pitch=-10, foot_yaw=40),
                 armR=[-20, 40, 50], armL=[20, 40, 50], front=["legL"]), "inout"),
        (6, pose(pelvis=[4.6, -4.4, 8.0], lean=18, R=dict(foot=[6.0, -2.6, A + 1.4], foot_pitch=40), L=dict(foot=[4.2, -6.4, A]),
                 armR=[40, 20, 80], armL=[-40, 20, 80], speed=1), "inout"),
        (7, pose(pelvis=[6.4, -4.4, 8.2], lean=18, R=dict(foot=[8.0, -2.4, A]), L=dict(foot=[5.2, -6.4, A + 1.4], foot_pitch=40),
                 armR=[-40, 20, 80], armL=[40, 20, 80], speed=1), "hold"),
    ]
    fr = interpolate(K, 8)
    t1, t3, t4 = toe(fr[1]), toe(fr[3], "legL"), toe(fr[4], "legL")
    bw = {0: [t1[0] + 1.6, t1[1] - 0.8, 0.0], 1: [t1[0] + 0.6, t1[1] - 1.2, 0.0], 2: [t1[0] + 0.8, (t1[1] + t3[1]) / 2, 0.0],
          3: [t3[0] + 0.6, t3[1] + 1.0, 0.0], 4: [t4[0] + 0.8, t4[1] + 0.8, 0.0]}
    for f in (5, 6, 7):
        bw[f] = [bw[4][0] + 2.6 * (f - 4), bw[4][1], 0.0]
    for f, p in enumerate(fr):
        p["ball"] = [round(v, 2) for v in bw[f]]
    rl = hand_off_pelvis(fr)
    W("la_croqueta", fr, [80, 60, 50, 60, 70, 70, 70, 90], loop=False, cheat=True, ball_solve=True, ball_hidden_allow={"N": 4},
      root_local_px=rl, holds=[7], events={"touch_R": [1], "touch_L": [3, 4], "shift": 2, "go": 5},
      atlas={"note": "la croqueta: the inside of the right foot slips the ball across (f1) to the inside of the left "
                     "(f3) in one quick shuffle, sidestepping ~0.28 m left past a lunging defender, then away (f5-7). "
                     "Mirrored rows go right.", "ball_owner": "anim"})


def heel_chop():
    yaws = [0, 0, 5, 10, -20, -55, -80, -90, -90, -90]
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=18, R=dict(foot=[-2.6, 2.0, A + 1.8], foot_pitch=45), L=dict(foot=[2.6, -2.2, A]),
                 armR=[45, 20, 85], armL=[-45, 20, 85]), "inout"),
        (1, pose(pelvis=[1.2, 0, 7.8], lean=14, R=dict(foot=[3.6, 1.6, A + 0.6]), L=dict(foot=[2.6, -2.2, A + 1.0], foot_pitch=30),
                 armR=[-20, 30, 70], armL=[20, 30, 70]), "inout"),
        (2, pose(pelvis=[2.2, 0, 7.6], lean=10, R=dict(foot=[3.6, 1.6, A]), L=dict(foot=[5.4, 0.2, A + 1.0], foot_pitch=20),
                 armR=[-30, 50, 50], armL=[30, 50, 50]), "out"),
        (3, pose(pelvis=[3.0, 0, 7.4], lean=10, roll=-8, R=dict(foot=[3.6, 1.6, A + 0.8], foot_pitch=20), L=dict(foot=[5.6, 1.6, A]),
                 armR=[-20, 60, 40], armL=[20, 60, 40]), "inout"),
        (4, pose(pelvis=[3.4, 0, 7.2], lean=12, roll=-14, R=dict(foot=[5.6, 3.4, A + 0.8], foot_pitch=-10, foot_yaw=-150),
                 L=dict(foot=[5.6, 1.6, A]), armR=[20, 70, 30], armL=[-20, 70, 30], front=["legR"]), "snap"),
        (5, pose(pelvis=[3.6, -0.6, 7.4], lean=14, roll=-12, R=dict(foot=[4.6, 0.4, A + 1.2]), L=dict(foot=[5.6, 1.6, A]),
                 armR=[30, 60, 40], armL=[-30, 60, 40]), "inout"),
        (7, pose(pelvis=[3.6, -2.6, 8.0], lean=20, R=dict(foot=[4.6, -1.2, A]), L=dict(foot=[3.0, -3.0, A + 1.6], foot_pitch=40),
                 armR=[-40, 25, 80], armL=[40, 25, 80], speed=1), "inout"),
        (9, pose(pelvis=[3.6, -5.6, 8.2], lean=20, R=dict(foot=[3.0, -6.6, A + 1.4], foot_pitch=40), L=dict(foot=[4.2, -4.6, A]),
                 armR=[40, 25, 80], armL=[-40, 25, 80], speed=1), "hold"),
    ]
    fr = interpolate(K, 10)
    for p, y in zip(fr, yaws):
        p["yaw"] = y
    # ball: rolling ahead on the right; chopped (f4) by the inside of the right heel back behind the standing leg
    c = 4
    t = toe(fr[c])
    bw = {}
    for f in range(c + 1):
        bw[f] = [t[0] + 1.0 + 0.6 * (c - f) * 0, t[1] + 0.4, 0.0]
    for f in range(c + 1):
        bw[f] = [t[0] + 0.8 + (2.4 - 0.6 * f) * (1 if f < c else 0), t[1] + 0.4, 0.0]
    for f in range(c + 1, 10):
        k = f - c
        bw[f] = [bw[c][0] - 0.4 * k, bw[c][1] - 2.0 * k, 0.0]
    for f, p in enumerate(fr):
        lx, ly = rot(bw[f][0] - p["pelvis"][0], bw[f][1] - p["pelvis"][1], -p["yaw"])
        p["ball"] = [round(lx + p["pelvis"][0], 2), round(ly + p["pelvis"][1], 2), 0.0]
    rl = hand_off_pelvis(fr)
    W("heel_chop", fr, [70, 70, 70, 70, 50, 70, 70, 70, 80, 100], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[9], events={"plant": 3, "touch_R": [c], "chop": c, "away": 6},
      atlas={"end_turn": -2, "note": "heel chop: running, the left foot plants past the ball, the right heel chops it "
                                     "back behind the standing leg (f4) and he spins 90 degrees left after it (ends "
                                     "facing dirs[(i-2)%8]).", "ball_owner": "anim"})


def ball_roll():
    K = [
        (0, pose(pelvis=[0, 0, 7.9], lean=12, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.4, -2.2, A]), armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (1, pose(pelvis=[0.2, 0.4, 7.7], lean=10, roll=8, R=dict(foot=[1.8, 3.6, A + 1.4], foot_pitch=-10), L=dict(foot=[0.4, -2.2, A]),
                 armR=[-10, 55, 40], armL=[10, 55, 40], front=["legR"]), "inout"),
        (2, pose(pelvis=[0.2, 0.0, 7.6], lean=10, roll=4, R=dict(foot=[2.0, 2.0, A + 1.4], foot_pitch=-10), L=dict(foot=[0.2, -2.6, A + 0.4]),
                 armR=[-10, 60, 40], armL=[10, 60, 40], front=["legR"]), "linear"),
        (3, pose(pelvis=[0.2, -0.8, 7.5], lean=10, roll=-4, R=dict(foot=[2.0, 0.2, A + 1.4], foot_pitch=-10), L=dict(foot=[0.0, -3.4, A]),
                 armR=[-10, 60, 40], armL=[10, 60, 40], front=["legR"]), "linear"),
        (4, pose(pelvis=[0.2, -1.6, 7.5], lean=10, roll=-8, R=dict(foot=[2.0, -1.4, A + 1.4], foot_pitch=-10), L=dict(foot=[-0.2, -4.4, A + 0.4]),
                 armR=[-10, 55, 40], armL=[10, 55, 40], front=["legR"]), "inout"),
        (5, pose(pelvis=[0.4, -2.4, 7.6], lean=12, roll=-6, R=dict(foot=[0.8, -0.2, A]), L=dict(foot=[0.2, -4.6, A]),
                 armR=[-10, 40, 50], armL=[10, 40, 50]), "inout"),
        (7, pose(pelvis=[1.8, -2.8, 8.0], lean=14, R=dict(foot=[3.4, -0.8, A + 1.2], foot_pitch=30), L=dict(foot=[1.4, -4.8, A]),
                 armR=[-30, 25, 70], armL=[30, 25, 70]), "hold"),
    ]
    fr = interpolate(K, 8)
    tl = [toe(fr[f]) for f in range(8)]
    bw = {0: [tl[1][0] + 0.4, tl[1][1], 0.0]}
    for f in (1, 2, 3, 4):
        bw[f] = [tl[f][0] - 1.2, tl[f][1], 0.0]                        # under the sole
    bw[5] = [bw[4][0] + 0.6, bw[4][1] - 1.2, 0.0]
    bw[6] = [bw[5][0] + 1.6, bw[5][1] - 0.4, 0.0]
    bw[7] = [bw[6][0] + 2.0, bw[6][1], 0.0]
    for f, p in enumerate(fr):
        p["ball"] = [round(v, 2) for v in bw[f]]
    rl = hand_off_pelvis(fr)
    W("ball_roll", fr, [90, 70, 70, 70, 70, 80, 90, 110], loop=False, cheat=True, ball_solve=True, ball_hidden_allow={"N": 3},
      root_local_px=rl, holds=[7], events={"sole": [1, 2, 3, 4], "touch_R": [1, 4], "away": 6},
      atlas={"note": "sole roll: the right sole rolls the ball sideways across the body from right to left (f1-4) "
                     "while he side-steps with it (~0.18 m left), then pushes on (f6-7).", "ball_owner": "anim"})


def scoop_turn():
    W_ = [
        wk(0, pel=[-2.4, 0, 8.2], yaw=0, R=[-1.0, 2.2, A], L=[-4.2, -2.2, A + 1.6, 40], lean=16, armR=[-30, 25, 70],
           armL=[30, 25, 70]),
        wk(1, pel=[0.6, 0, 7.6], yaw=0, R=[3.2, 2.0, A + 0.6, -10, -40], L=[0.8, -2.2, A], lean=10, armR=[-20, 45, 40], armL=[20, 50, 40],
           front=["legR"]),
        wk(2, pel=[0.8, 0, 7.4], yaw=-30, R=[3.6, 0.4, A + 1.0, -20, -110], L=[0.8, -2.2, A], lean=12, roll=-8, armR=[0, 65, 40],
           armL=[0, 65, 40], front=["legR"]),
        wk(3, pel=[0.6, -0.4, 7.4], yaw=-90, R=[2.2, -1.6, A + 0.8, -10, -150], L=[0.8, -2.2, A + 0.6, 30], lean=12, roll=-10,
           armR=[0, 70, 40], armL=[0, 70, 40], front=["legR"]),
        wk(4, pel=[0.0, -0.6, 7.6], yaw=-150, R=[0.0, -2.0, A], L=[-0.6, 0.6, A + 1.0, 30], lean=14, armR=[-20, 40, 60], armL=[20, 40, 60]),
        wk(5, pel=[-1.0, -0.4, 7.9], yaw=-180, R=[-0.2, -2.0, A + 1.2, 30], L=[-2.4, 1.6, A], lean=16, armR=[-40, 25, 80], armL=[40, 25, 80]),
        wk(7, pel=[-3.8, -0.4, 8.2], yaw=-180, R=[-5.4, -2.0, A], L=[-2.6, 1.6, A + 1.4, 40], lean=18, armR=[40, 22, 85], armL=[-40, 22, 85],
           speed=1),
    ]
    raw = interp_world(W_, 8)
    fr, rl = to_local(raw)
    pels = [w["pel"] for w in raw]
    yaws = [w.get("yaw", 0) for w in raw]
    bw = []
    for f in range(8):
        if f <= 3:
            t = R.skeleton(fr[f], 0.0)["legR"]["toe"]
            tw = rot(t[0], t[1], yaws[f])
            bw.append([pels[f][0] + tw[0] + (1.4 if f == 0 else 0.6), pels[f][1] + tw[1] - 0.2])
        else:
            k = f - 3
            bw.append([bw[3][0] - 1.6 * k, bw[3][1] + 0.2 * k])
    for p, pel, yaw, b in zip(fr, pels, yaws, bw):
        lx, ly = rot(b[0] - pel[0], b[1] - pel[1], -yaw)
        p["ball"] = [round(lx, 2), round(ly, 2), 0.0]
    W("scoop_turn", fr, [80, 70, 60, 60, 60, 70, 70, 90], loop=False, ball_solve=True, ball_hidden_allow={d: 3 for d in R.DIRS},
      root_local_px=rl, holds=[7], events={"touch_R": [1, 2, 3], "scoop": 2, "away": 5},
      atlas={"end_turn": 4, "note": "scoop turn: the inside of the right foot hooks round the ball and carries it with "
                                    "him through a 180 (f1-3), then he goes back the way he came (ends facing "
                                    "dirs[(i+4)%8]).", "ball_owner": "anim"})


def sombrero_flick():
    K = [
        (0, pose(pelvis=[0, 0, 7.9], lean=12, R=dict(foot=[0.6, 2.2, A]), L=dict(foot=[0.4, -2.2, A]), armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (1, pose(pelvis=[0.4, 0, 7.6], lean=8, R=dict(foot=[2.6, 1.6, A + 0.4], foot_pitch=-10), L=dict(foot=[0.6, -2.2, A]),
                 armR=[-15, 35, 50], armL=[15, 35, 50], front=["legR"]), "inout"),
        (2, pose(pelvis=[0.6, 0, 7.6], lean=-4, R=dict(foot=[3.4, 1.6, A + 1.6], foot_pitch=-40), L=dict(foot=[0.6, -2.2, A]),
                 armR=[20, 50, 40], armL=[20, 55, 40], front=["legR"]), "out"),
        (3, pose(pelvis=[1.2, 0, 7.8], lean=8, R=dict(foot=[3.2, 2.2, A + 0.8], foot_pitch=20), L=dict(foot=[0.6, -2.2, A + 0.6], foot_pitch=30),
                 armR=[-20, 30, 70], armL=[20, 30, 70]), "inout"),
        (5, pose(pelvis=[5.0, 0.8, 8.4], lean=18, R=dict(foot=[7.4, 2.8, A]), L=dict(foot=[3.2, -1.4, A + 2.0], foot_pitch=40),
                 armR=[-50, 25, 85], armL=[50, 25, 85], speed=1), "inout"),
        (7, pose(pelvis=[9.4, 1.6, 8.4], lean=18, R=dict(foot=[7.6, 3.6, A + 2.0], foot_pitch=40), L=dict(foot=[11.6, -0.4, A]),
                 armR=[50, 25, 85], armL=[-50, 25, 85], speed=1), "inout"),
        (9, pose(pelvis=[13.4, 0.8, 8.0], lean=10, R=dict(foot=[15.2, 2.8, A + 1.0], foot_pitch=-10), L=dict(foot=[12.6, -1.4, A]),
                 armR=[-20, 30, 60], armL=[20, 30, 60], front=["legR"]), "inout"),
        (11, pose(pelvis=[15.4, 0.4, 7.9], lean=10, R=dict(foot=[17.0, 2.4, A]), L=dict(foot=[14.6, -1.8, A + 1.0], foot_pitch=30),
                  armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 12)
    t2, t9 = toe(fr[2]), toe(fr[9])
    start = [t2[0] + 0.6, t2[1] - 0.2, max(0.0, t2[2] - 0.6)]
    land = [t9[0] + 0.8, t9[1] - 0.2, max(0.0, t9[2] - 0.6)]
    bw = {0: [start[0] + 1.0, start[1], 0.0], 1: [start[0] + 0.4, start[1], 0.0], 2: start}
    for f in range(3, 9):
        u = (f - 2) / 7.0
        bw[f] = [start[0] + (land[0] - start[0]) * u, start[1] + (land[1] - start[1]) * u,
                 start[2] * (1 - u) + land[2] * u + 4 * 20 * u * (1 - u)]
    bw[9] = land
    for f in (10, 11):
        bw[f] = [land[0] + 1.6 * (f - 9), land[1], 0.0]
    for f, p in enumerate(fr):
        p["ball"] = [round(v, 2) for v in bw[f]]
    rl = hand_off_pelvis(fr)
    W("sombrero_flick", fr, [80, 70, 60, 70, 70, 70, 70, 70, 70, 70, 80, 110], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[11], events={"touch_R": [2, 9], "flick": 2, "apex": 5, "receive": 9},
      atlas={"note": "sombrero: the toe scoops the ball up and over the defender's head (f2, apex ~1.25 m at f5), he "
                     "runs round him and takes it on the other side (f9, ~0.9 m on). Play sombreroed on the defender "
                     "from f2.", "ball_owner": "anim"})


def keepy_uppy():
    n = 12
    fr = []
    for f in range(n):
        ph = 2 * math.pi * f / n
        p = pose(pelvis=[0, 0.3 * math.sin(ph), 7.8 - 0.3 * abs(math.sin(ph))], lean=10, roll=2 * math.sin(ph),
                 R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.4, -2.4, A]), armR=[0, 35, 30], armL=[0, 35, 30])
        fr.append(p)
    # touches: right foot f0, left foot f6; the kicking foot lifts to the ball
    for f, (side, lift) in {0: ("R", 2.2), 1: ("R", 1.2), 5: ("L", 1.2), 6: ("L", 2.2), 7: ("L", 1.2), 11: ("R", 1.2)}.items():
        q = fr[f][side]
        q["foot"] = [2.2, 2.2 if side == "R" else -2.2, A + lift]
        q["foot_pitch"] = -15
        fr[f]["front"] = ["legR" if side == "R" else "legL"]
    tR, tL = toe(fr[0]), toe(fr[6], "legL")
    for f in range(n):
        if f < 6:
            u = f / 6.0
            x0, y0, z0 = tR[0] + 0.4, tR[1], max(0.0, tR[2] - 0.4)
            x1, y1, z1 = tL[0] + 0.4, tL[1], max(0.0, tL[2] - 0.4)
        else:
            u = (f - 6) / 6.0
            x0, y0, z0 = tL[0] + 0.4, tL[1], max(0.0, tL[2] - 0.4)
            x1, y1, z1 = tR[0] + 0.4, tR[1], max(0.0, tR[2] - 0.4)
        fr[f]["ball"] = [round(x0 + (x1 - x0) * u, 2), round(y0 + (y1 - y0) * u, 2), round(z0 + (z1 - z0) * u + 4 * 9 * u * (1 - u), 2)]
    W("keepy_uppy", fr, [80] * n, loop=True, ball_solve=True, solver_no_mirror=True, ball_hidden_allow=dict({d: 2 for d in R.DIRS}, N=4),
      events={"touch_R": [0], "touch_L": [6]},
      atlas={"note": "keepy-uppy (loop): juggling right foot (f0) to left foot (f6), ball rising ~0.55 m between "
                     "touches. Warm-ups, stoppages, a showboating player waiting for a team-mate.", "ball_owner": "anim"})


def chest_trap():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=4, **STAND, armR=[10, 40, 40], armL=[10, 40, 40]), "inout"),
        (2, pose(pelvis=[-0.2, 0, 8.0], lean=-16, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[-0.4, -2.4, A]), armR=[20, 80, 30], armL=[20, 80, 30]), "out"),
        (3, pose(pelvis=[-0.6, 0, 7.6], lean=-24, squash=0.06, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[-0.4, -2.4, A]), armR=[20, 90, 20], armL=[20, 90, 20]), "inout"),
        (5, pose(pelvis=[-0.2, 0, 7.6], lean=4, R=dict(foot=[0.6, 2.4, A + 0.6], foot_pitch=-10), L=dict(foot=[0.2, -2.4, A]),
                 armR=[-10, 50, 40], armL=[10, 50, 40]), "inout"),
        (6, pose(pelvis=[0.0, 0, 7.6], lean=10, R=dict(foot=[2.0, 2.4, A + 0.8], foot_yaw=-40), L=dict(foot=[0.2, -2.4, A]),
                 armR=[-10, 35, 40], armL=[10, 40, 40], front=["legR"]), "out"),
        (7, pose(pelvis=[0.2, 0, 7.7], lean=10, R=dict(foot=[1.6, 2.4, A], foot_yaw=-20), L=dict(foot=[0.2, -2.2, A]), armR=[0, 25, 40], armL=[0, 25, 40]), "inout"),
        (9, pose(pelvis=[0.4, 0, 7.8], lean=8, R=dict(foot=[1.4, 2.2, A]), L=dict(foot=[0.6, -2.2, A]), armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    sk3 = R.skeleton(fr[3], 0.0)
    chest = sk3["pel"] + sk3["Mt"] @ R.v3(1.6, 0, 4.8)
    cc = [round(chest[0] + 2.6, 2), 0.0, round(max(0.0, chest[2] - 2.0), 2)]
    t6 = toe(fr[6])
    cush = [round(t6[0] + 0.8, 2), round(t6[1] - 1.4, 2), 0.0]
    path = {}
    for f in range(4):
        k = 3 - f
        path[f] = [cc[0] + 4.5 * k, 0.0, cc[2] + 1.6 * k]
    path[4] = [cc[0] + 1.6, 0.0, cc[2] * 0.6]
    path[5] = [(cc[0] + cush[0]) / 2 + 0.6, cush[1] / 2, cc[2] * 0.25]
    path[6] = cush
    for f in (7, 8, 9):
        path[f] = [cush[0] + 0.9, 4.0 if f > 7 else 2.6, 0.0]
    for f in range(10):
        fr[f]["ball"] = [round(v, 2) for v in path[f]]
    W("chest_trap", fr, [80, 80, 90, 110, 80, 80, 90, 100, 110, 130], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, holds=[9], events={"chest_contact": 3, "touch_R": [6], "control": 7},
      atlas={"note": "chest control: leans back, cushions the dropping ball on the chest (f3), it drops in front and "
                     "the inside of the right foot kills it (f6). Use for engine 'chest' takes (instead of first_touch). "
                     "chest_contact = the engine's contact frame.", "ball_owner": "anim until control"})


def burst_cut_R():
    import json
    from keys import ROOT
    mv = json.load(open(os.path.join(ROOT, "moves", "burst_cut.json")))
    fr = [mirror(p) for p in mv["frames"]]
    rl = [[a, -b] for a, b in mv["root_local_px"]]
    W("burst_cut_R", fr, mv["durations"], loop=False, cheat=True, ball_solve=True, root_local_px=rl,
      events={"touch_L": [1], "plant": 2, "burst": 3},
      atlas={"end_turn": 1, "note": "mirror of burst_cut: outside... inside of the LEFT foot (f1), hard plant, explode "
                                    "45 deg RIGHT (ends facing dirs[(i+1)%8]).", "ball_owner": "anim"})


# ================================================================== KEEPERS (lateral flight)
def gk_flight(name_base, high, lateral_px, parry=True):
    zc = 11.0 if high else 4.2
    reach = dict(armR=[12, 168, 6], armL=[22, 152, 10])
    Wk = [
        wk(0, pel=[0, 0, 7.2], R=[0.4, 2.6, A], L=[0.4, -2.6, A], lean=14, **READY_ARMS),
        wk(1, pel=[0, 0.8, 6.2], R=[0.4, 4.0, A], L=[0.4, -2.0, A], lean=12, roll=8, squash=0.14, armR=[40, 60, 60], armL=[40, 40, 60]),
        wk(2, pel=[0, 3.0, 7.4 if high else 6.0], R=[0.4, 4.0, A + 0.4, 30], L=[0.2, -0.4, A + 1.8, 30], lean=6, roll=34,
           armR=[20, 130, 30], armL=[30, 115, 30]),
        wk(3, pel=[0.1, lateral_px * 0.35, 10.0 if high else 5.6], R=[0.2, lateral_px * 0.35 - 3.0, A + (5.4 if high else 2.4), 40],
           L=[0.0, lateral_px * 0.35 - 4.6, A + (6.4 if high else 3.0), 30], lean=0, roll=70, **reach),
        wk(4, pel=[0.2, lateral_px * 0.6, 11.6 if high else 4.8], R=[0.2, lateral_px * 0.6 - 3.0, A + (6.4 if high else 2.2), 40],
           L=[0.0, lateral_px * 0.6 - 4.6, A + (7.4 if high else 2.8), 30], lean=0, roll=82, **reach, speed=2),
        wk(5, pel=[0.3, lateral_px * 0.78, zc], R=[0.2, lateral_px * 0.78 - 3.2, A + (6.0 if high else 1.8), 40],
           L=[0.0, lateral_px * 0.78 - 4.8, A + (7.0 if high else 2.6), 30], lean=0, roll=86, armR=[14, 172, 2], armL=[24, 158, 8]),
        wk(6, pel=[0.3, lateral_px * 0.9, 7.0 if high else 3.2], R=[0.2, lateral_px * 0.9 - 3.4, A + (3.6 if high else 1.2), 40],
           L=[0.0, lateral_px * 0.9 - 5.0, A + (4.4 if high else 2.0), 30], lean=0, roll=88, armR=[20, 160, 20], armL=[25, 150, 20]),
        wk(7, pel=[0.3, lateral_px, 2.3], R=[0.2, lateral_px - 3.6, A + 0.6, 40], L=[0.0, lateral_px - 5.0, A + 1.2, 30], lean=0,
           roll=88, squash=0.12, armR=[20, 160, 30], armL=[25, 150, 30]),
        wk(9, pel=[0.3, lateral_px + 0.4, 2.2], R=[0.2, lateral_px - 3.2, A + 0.4, 40], L=[0.0, lateral_px - 4.6, A + 1.0, 30], lean=6,
           roll=86, armR=[40, 120, 40], armL=[40, 110, 40]),
        wk(11, pel=[0.3, lateral_px + 0.4, 2.4], R=[0.6, lateral_px - 3.2, A + 0.4, 40], L=[0.4, lateral_px - 4.6, A + 1.0, 30],
           lean=10, roll=84, armR=[50, 90, 50], armL=[50, 80, 50]),
    ]
    raw = interp_world(Wk, 12)
    fr, rl = to_local(raw)
    gloves(fr)
    pels = [w["pel"] for w in raw]
    c = 5
    h = R.skeleton(fr[c], 0.0)["armR"]["wr"]
    hw = [pels[c][0] + h[0], pels[c][1] + h[1] + 0.8, max(0.0, h[2] - 1.6)]
    for f in range(12):
        if f <= c:
            k = c - f
            b = [hw[0] + 6.0 * k, hw[1] + 0.2 * k, hw[2] + (0.4 * k if high else 0.0)]
            lx, ly = b[0] - pels[f][0], b[1] - pels[f][1]
            fr[f]["ball"] = [round(lx, 2), round(ly, 2), round(b[2], 2)]
        else:
            fr[f].pop("ball", None)
    for f in (3, 4):
        fr[f]["trail"] = 1
    fr[7]["dust"] = [[0.0, 2.0, 2.2], [0.0, -3.0, 1.8], [0.0, 6.0, 1.6]]
    fr[8]["dust"] = [[0.0, 3.0, 2.6], [0.0, -4.0, 2.0]]
    fr[c]["burst"] = [fr[c]["ball"][0], fr[c]["ball"][1], fr[c]["ball"][2] + 2, 4]
    lat_m = round(sum(r[1] for r in rl) / 16.0, 2)
    meta = dict(loop=False, ball_solve=True, solver_no_mirror=True, ball_hidden_allow={"N": 3}, cheat="side", holds=[11],
                events={"push": 2, "takeoff": 2, "hand_contact": c, "release": c, "land": 7},
                launch={"speed_mps": 9, "elev_deg": 60 if high else 10,
                        "direction": "tipped over the bar / round the post" if high else "palmed wide of the post"})
    ms = [70, 70, 50, 45, 45, 50, 70, 60, 90, 100, 110, 140]
    flight = {"takeoff": 2, "airborne": [3, 6], "land": 7, "lateral_m": abs(lat_m), "peak_height_m": round((11.6 if high else 5.6) / 16, 2),
              "note": "root_local_m[f][1] carries the lateral travel (right = +); the keeper starts on his line and "
                      "lands lateral_m across. Hide nothing; the shadow follows the root."}
    note = ("{w} full-stretch {h} flight to the keeper's {side}: a power step, a long lateral flight (~{m} m, "
            "airborne f3-6 with afterimages), the top glove's fingertips meet the ball at full stretch (f5, burst) "
            "and push it {d}, then a side landing with dust (f7). Chain gk_get_up_{s}.")
    nm_R = name_base + "_R"
    W(nm_R, fr, ms, root_local_px=rl, atlas={"note": note.format(w="Fingertip save:" if high else "Low save:", h="high" if high else "low",
      side="RIGHT", m=abs(lat_m), d="over/round" if high else "wide", s="R"), "flight": flight, "chain": "gk_get_up_R",
      "ball_owner": "anim until release"}, **meta)
    W(name_base + "_L", [mirror(p) for p in fr], ms, root_local_px=[[a, -b] for a, b in rl],
      atlas={"note": note.format(w="Fingertip save:" if high else "Low save:", h="high" if high else "low", side="LEFT", m=abs(lat_m),
                                 d="over/round" if high else "wide", s="L"),
             "flight": dict(flight, note=flight["note"].replace("right = +", "left = -")), "chain": "gk_get_up_L",
             "ball_owner": "anim until release"}, **meta)


def keepers():
    gk_flight("gk_fingertip_topcorner", True, 38.0)
    gk_flight("gk_flight_low", False, 34.0)
    gk_flight("gk_pen_dive", False, 28.0)


def gk_scramble_line():
    K = [
        (0, pose(pelvis=[0, 0.6, 3.6], lean=30, roll=40, R=dict(foot=[-1.0, 2.6, A], foot_pitch=60, knee=[1, 0, -0.6]),
                 L=dict(foot=[1.2, -1.0, A]), armR=[60, 80, 30], armL=[40, 40, 40]), "snap"),
        (2, pose(pelvis=[0, 0.2, 5.4], lean=24, R=dict(foot=[-0.6, 2.6, A], foot_pitch=40), L=dict(foot=[1.4, -2.2, A]),
                 armR=[30, 40, 40], armL=[30, 40, 40]), "snap"),
        (3, pose(pelvis=[0, -1.0, 5.8], lean=14, roll=-20, R=dict(foot=[0.2, 1.0, A + 1.4], foot_pitch=30), L=dict(foot=[0.4, -3.2, A]),
                 armR=[30, 100, 30], armL=[20, 120, 30]), "out"),
        (4, pose(pelvis=[0.2, -4.6, 4.6], lean=4, roll=-60, R=dict(foot=[0.2, -1.6, A + 2.0], foot_pitch=30), L=dict(foot=[0.0, -3.4, A + 1.0]),
                 armR=[20, 150, 10], armL=[10, 165, 5]), "inout"),
        (5, pose(pelvis=[0.3, -8.4, 3.0], lean=0, roll=-80, R=dict(foot=[0.2, -5.0, A + 1.6], foot_pitch=30), L=dict(foot=[0.0, -6.4, A + 0.8]),
                 armR=[170, 20, 5], armL=[176, 12, 4], speed=1), "out"),
        (6, pose(pelvis=[0.3, -10.4, 3.6], lean=6, roll=-80, squash=0.1, R=dict(foot=[0.2, -6.8, A + 0.8]), L=dict(foot=[0.0, -8.2, A + 0.4]),
                 armR=[172, 18, 6], armL=[178, 10, 4], dust=[[0.0, -10.0, 2.4], [0.0, -6.0, 1.8]]), "inout"),
        (8, pose(pelvis=[0.3, -10.8, 2.4], lean=20, roll=-86, R=dict(foot=[1.6, -7.4, A + 0.6, ]), L=dict(foot=[1.2, -8.6, A + 1.4]),
                 **HOLD), "inout"),
        (9, pose(pelvis=[0.3, -10.8, 2.4], lean=22, roll=-86, R=dict(foot=[1.6, -7.4, A + 0.6]), L=dict(foot=[1.2, -8.6, A + 1.4]),
                 **HOLD), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    c = 6
    hh = R.skeleton(fr[c], 0.0)["armL"]["wr"]          # the leading (left) glove smothers it
    hw = [hh[0] + 0.6, hh[1], round(max(0.0, hh[2] - 2.0), 2)]
    for f in range(10):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(hw[0] + 2.2 * k, 2), round(hw[1] + 0.3 * k, 2), round(max(0.0, hw[2] - 0.5 * k), 2)]
        else:
            h2 = hands(fr[f])
            fr[f]["ball"] = [round(h2[0] + 0.8, 2), round(h2[1], 2), round(max(0.0, h2[2] - 2.2), 2)]
    rl = hand_off_pelvis(fr, axes=(1,))
    fr[c]["burst"] = [fr[c]["ball"][0], fr[c]["ball"][1], 2.0, 4]
    W("gk_scramble_line", fr, [70, 70, 60, 50, 50, 60, 80, 100, 110, 160], loop=False, cheat="side", ball_solve=True,
      solver_no_mirror=True, ball_hidden_allow=ALLOW_HOLD, root_local_px=rl, holds=[9],
      events={"push_up": 1, "lunge": 3, "hand_contact": c, "secure": 8},
      atlas={"note": "scramble save on the line: from the ground after a first save, he claws up and throws himself "
                     "back across to his LEFT (~0.68 m, f3-6) to smother the rebound on the line (f6) and hugs it. "
                     "Mirror for the right.", "flight": {"takeoff": 3, "airborne": [4, 5], "land": 6, "lateral_m": 0.68},
             "ball_owner": "anim (held at the end)"})


def gk_sweeper_slide():
    import json
    from keys import ROOT
    mv = json.load(open(os.path.join(ROOT, "moves", "tackle.json")))
    fr = gloves(copy.deepcopy(mv["frames"]))
    W("gk_sweeper_slide", fr, mv["durations"], loop=False, cheat=True, ball_solve=True, ball_hidden_allow={"N": 3},
      root_m=mv["root_m"], events=mv["events"], launch={"speed_mps": 14, "elev_deg": 18, "direction": "cleared out to the side"},
      atlas={"note": "sweeper-keeper slide clearance (outside the box): the slide tackle in keeper gloves, studs "
                     "meeting the ball (f4) and clearing it wide. 2.7 m of root_m.", "ball_owner": "anim until release"})


def gk_punch_one():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (1, pose(pelvis=[0.6, 0, 6.0], lean=18, squash=0.14, R=dict(foot=[0.8, 2.4, A]), L=dict(foot=[2.0, -2.4, A]),
                 armR=[70, 20, 120], armL=[30, 40, 60]), "snap"),
        (3, pose(pelvis=[1.4, 0, 11.6], lean=-4, R=dict(foot=[0.6, 2.2, A + 3.0], foot_pitch=40),
                 L=dict(foot=[2.6, -2.2, A + 5.0], foot_pitch=10, knee=[1, 0, 0.6]), armR=[120, 15, 110], armL=[60, 70, 40]), "snap"),
        (5, pose(pelvis=[1.8, 0, 12.4], lean=4, R=dict(foot=[0.4, 2.2, A + 3.4], foot_pitch=40),
                 L=dict(foot=[2.8, -2.2, A + 5.4], foot_pitch=10, knee=[1, 0, 0.6]), armR=[150, 8, 0], armL=[50, 80, 40]), "out"),
        (6, pose(pelvis=[2.0, 0, 11.0], lean=6, R=dict(foot=[0.6, 2.2, A + 2.4], foot_pitch=30),
                 L=dict(foot=[2.6, -2.2, A + 3.6], foot_pitch=20), armR=[160, 10, 0], armL=[40, 70, 40]), "in"),
        (8, pose(pelvis=[2.2, 0, 6.4], lean=14, squash=0.14, R=dict(foot=[2.0, 2.6, A]), L=dict(foot=[2.8, -2.6, A]),
                 armR=[40, 30, 60], armL=[40, 30, 60]), "out"),
        (9, pose(pelvis=[2.2, 0, 7.2], lean=14, R=dict(foot=[2.0, 2.6, A]), L=dict(foot=[2.4, -2.6, A]), **READY_ARMS), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    c = 5
    w = R.skeleton(fr[c], 0.0)["armR"]["wr"]
    bc = [round(w[0] + 1.0, 2), round(w[1], 2), round(max(0.0, w[2] - 1.0), 2)]
    for f in range(10):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(bc[0] + 4.0 * k, 2), bc[1], round(max(0.0, bc[2] - 1.0 * k), 2)]
        else:
            fr[f].pop("ball", None)
    fr[c]["burst"] = [bc[0], bc[1], bc[2] + 2, 5]
    W("gk_punch_one", fr, [80, 90, 60, 60, 70, 50, 80, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, holds=[9], events={"takeoff": 2, "hand_contact": c, "release": c, "land": 8},
      launch={"speed_mps": 15, "elev_deg": 35}, atlas={"note": "one-fisted punch from a crowd: leaps off the right "
      "foot with the left knee up to protect himself, the left arm fends, the right fist punches through the ball at the "
      "top (f5, burst). For corners with bodies in the six-yard box.", "ball_owner": "anim until release"})


# ================================================================== DEFENDING
def interception_dive():
    Wd = [
        wk(0, pel=[0, 0, 7.4], R=[0.6, 2.4, A], L=[0.4, -2.4, A], lean=12, armR=[0, 40, 40], armL=[0, 40, 40]),
        wk(1, pel=[0, 0.6, 6.2], R=[0.6, 2.4, A], L=[0.4, -2.0, A + 0.6, 30], lean=14, roll=10, squash=0.12, armR=[-20, 50, 40], armL=[20, 50, 40]),
        wk(2, pel=[0.6, 3.4, 6.6], R=[1.0, 6.0, A + 1.6, 0], L=[0.0, 0.4, A + 1.4, 40], lean=10, roll=40, armR=[40, 110, 20], armL=[-30, 100, 20]),
        wk(3, pel=[1.0, 7.0, 4.6], R=[1.4, 11.0, A + 1.0, -10], L=[0.4, 3.4, A + 1.6, 30], lean=0, roll=70, armR=[40, 140, 10], armL=[-20, 130, 10], speed=1),
        wk(4, pel=[1.2, 9.0, 3.2], R=[1.6, 13.4, A + 0.6, -10, 20], L=[0.6, 5.4, A + 1.0, 30], lean=0, roll=80, armR=[40, 150, 10], armL=[-20, 140, 10]),
        wk(5, pel=[1.2, 10.0, 2.4], R=[1.6, 14.0, A + 0.4, -10, 20], L=[0.6, 6.4, A + 0.6], lean=0, roll=86, squash=0.1,
           armR=[50, 140, 20], armL=[-10, 130, 20], dust=[[0.0, 2.0, 2.4], [0.0, -2.0, 2.0]]),
        wk(7, pel=[1.2, 10.4, 2.4], R=[1.6, 14.0, A + 0.4], L=[0.8, 6.8, A + 0.6], lean=10, roll=80, armR=[60, 100, 40], armL=[20, 90, 40]),
        wk(9, pel=[1.2, 10.4, 2.6], R=[1.8, 14.0, A + 0.4], L=[1.0, 6.8, A + 0.6], lean=14, roll=76, armR=[70, 80, 50], armL=[30, 70, 50]),
    ]
    raw = interp_world(Wd, 10)
    fr, rl = to_local(raw)
    pels = [w["pel"] for w in raw]
    c = 4
    t = toe(fr[c])
    bc = [pels[c][0] + t[0] + 0.6, pels[c][1] + t[1] + 1.0]
    for f in range(10):
        if f <= c:
            k = c - f
            b = [bc[0] + 0.4 * k, bc[1] + 5.0 * k]
        elif f == c + 1:
            b = [bc[0] - 0.2, bc[1] + 0.6]
        else:
            fr[f].pop("ball", None)
            continue
        fr[f]["ball"] = [round(b[0] - pels[f][0], 2), round(b[1] - pels[f][1], 2), 0.0]
    for f in (3, 4):
        fr[f]["front"] = ["legR"]
    fr[c]["burst"] = [fr[c]["ball"][0], fr[c]["ball"][1], 2.0, 4]
    W("interception_dive", fr, [80, 80, 60, 50, 50, 70, 100, 110, 120, 140], loop=False, cheat="side", ball_solve=True,
      solver_no_mirror=True, ball_hidden_allow={"N": 3, "NW": 2}, root_local_px=rl, holds=[9],
      events={"read": 1, "dive": 2, "contact": c, "steal_window": [3, 5], "land": 5},
      atlas={"note": "full-length interception dive to the RIGHT: launches sideways (~0.65 m) and stretches out flat, "
                     "the boot cuts out the pass (f4, burst) and he lands on his side (f5) - the ball squirts loose "
                     "(engine). Pass comes from the right. flight = takeoff 2, land 5.",
             "flight": {"takeoff": 2, "airborne": [3, 4], "land": 5, "lateral_m": 0.65}, "ball_owner": "anim until f5 (then loose: engine)"})


def shoulder_battle():
    fr = gait(8, 4.4, 3, 4.0, 8.0, 14, 30, 80, bob=0.8, twist=8)
    for f, p in enumerate(fr):
        p["roll"] = 12 + 4 * math.sin(2 * math.pi * f / 8)
        p["armR"] = [-20 + 10 * math.sin(2 * math.pi * f / 8), 40, 110]
        p["armL"] = [p["armL"][0], 25, 85]
        if f in (2, 6):
            p["dust"] = [[0.0, 3.0, 1.2]]
    W("shoulder_battle", fr, [70] * 8, loop=True, cycle="distance", body_travel_px_per_frame=4.4, events={"lean_in": 2},
      atlas={"note": "shoulder-to-shoulder battle (loop): running while leaning the right shoulder into an opponent on "
                     "the right, right arm bent and fending. Both players play it, same facing, the other 0.75 m to "
                     "the right with its mirror (or this move on the mirrored row set).",
             "partner": {"anim": "shoulder_battle", "offset_local_m": [0.0, 0.75], "facing": "same", "start_on_frame": 4,
                         "mirror": True}})


def shirt_tug():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=16, R=dict(foot=[-2.6, 2.0, A + 1.6], foot_pitch=40), L=dict(foot=[2.6, -2.2, A]),
                 armR=[40, 20, 80], armL=[-40, 20, 80]), "inout"),
        (2, pose(pelvis=[0.8, 0, 7.8], lean=14, R=dict(foot=[2.6, 2.0, A]), L=dict(foot=[-1.6, -2.2, A + 1.2], foot_pitch=30),
                 armR=[80, 40, 10], armL=[-30, 30, 60]), "out"),
        (3, pose(pelvis=[0.6, 0, 7.4], lean=-6, R=dict(foot=[2.6, 2.0, A]), L=dict(foot=[0.6, -2.2, A]),
                 armR=[70, 35, 30], armL=[-20, 40, 50]), "inout"),
        (5, pose(pelvis=[-0.4, 0, 7.2], lean=-18, R=dict(foot=[2.6, 2.0, A]), L=dict(foot=[-0.4, -2.2, A]),
                 armR=[60, 30, 60], armL=[-40, 50, 50]), "inout"),
        (7, pose(pelvis=[-0.6, 0, 7.6], lean=0, R=dict(foot=[2.0, 2.0, A]), L=dict(foot=[-0.2, -2.2, A]),
                 armR=[30, 70, 10], armL=[30, 70, 10]), "hold"),
    ]
    fr = interpolate(K, 8)
    W("shirt_tug", fr, [70, 70, 80, 90, 100, 110, 120, 200], loop=False, holds=[7], root_m=[0.2, 0.15, 0.05, 0, 0, 0, 0, 0],
      events={"grab": 2, "pull": 3, "release": 6, "innocent": 7},
      atlas={"note": "shirt-tug foul: reaches out and grabs the runner's shirt (f2), leans back hauling on it (f3-5), "
                     "lets go and spreads his arms innocently (f7). Partner shirt_tugged, same facing, 0.6 m ahead.",
             "partner": {"anim": "shirt_tugged", "offset_local_m": [0.6, 0.0], "facing": "same", "start_on_frame": 2}})


def shirt_tugged():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=18, R=dict(foot=[2.6, 2.0, A]), L=dict(foot=[-2.6, -2.2, A + 1.6], foot_pitch=40),
                 armR=[-40, 20, 80], armL=[40, 20, 80]), "inout"),
        (1, pose(pelvis=[0.4, 0, 8.0], lean=10, R=dict(foot=[2.6, 2.0, A + 1.0], foot_pitch=20), L=dict(foot=[0.4, -2.2, A]),
                 armR=[-60, 50, 40], armL=[40, 40, 60]), "out"),
        (3, pose(pelvis=[0.0, 0, 7.8], lean=-14, R=dict(foot=[2.0, 2.0, A]), L=dict(foot=[0.4, -2.2, A + 1.0], foot_pitch=20),
                 armR=[-80, 70, 20], armL=[-40, 80, 20]), "inout"),
        (5, pose(pelvis=[-0.4, 0, 7.6], lean=-10, R=dict(foot=[1.6, 2.0, A]), L=dict(foot=[-0.4, -2.2, A]),
                 armR=[-30, 80, 30], armL=[30, 80, 30]), "inout"),
        (7, pose(pelvis=[-0.4, 0, 7.8], lean=6, R=dict(foot=[1.6, 2.0, A]), L=dict(foot=[0.0, -2.2, A]),
                 armR=[90, 30, 30], armL=[0, 25, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    W("shirt_tugged", fr, [70, 70, 80, 90, 100, 110, 120, 200], loop=False, holds=[7], root_m=[0.25, 0.1, -0.05, -0.05, 0, 0, 0, 0],
      events={"yanked": 1, "held": 3, "appeal": 7},
      atlas={"note": "being shirt-tugged: running, yanked back (f1), arms flung back and out as he's held (f3-5), then "
                     "turns to appeal to the referee (f7). Partner of shirt_tug."})


# ================================================================== REACTIONS
def nutmegged():
    K = [
        (0, pose(pelvis=[0, 0, 6.9], lean=12, R=dict(foot=[0.3, 3.0, A]), L=dict(foot=[0.3, -3.0, A]), armR=[0, 50, 40], armL=[0, 50, 40]), "inout"),
        (2, pose(pelvis=[0, 0, 6.6], lean=18, R=dict(foot=[0.6, 3.4, A]), L=dict(foot=[0.6, -3.4, A]), armR=[-10, 50, 40], armL=[-10, 50, 40]), "snap"),
        (4, pose(pelvis=[-0.6, 0, 5.6], lean=62, R=dict(foot=[0.6, 3.4, A]), L=dict(foot=[0.6, -3.4, A]), armR=[60, 30, 20], armL=[60, 30, 20]), "out"),
        (5, pose(pelvis=[-0.8, 0, 5.4], lean=70, R=dict(foot=[0.6, 3.4, A]), L=dict(foot=[0.6, -3.4, A]), armR=[70, 25, 15], armL=[70, 25, 15]), "linear"),
        (6, pose(pelvis=[-0.8, 0, 5.4], lean=72, roll=4, R=dict(foot=[0.6, 3.4, A]), L=dict(foot=[0.6, -3.4, A]), armR=[72, 25, 15], armL=[68, 25, 15]), "inout"),
        (8, pose(pelvis=[-0.4, 0, 7.0], lean=20, yaw=-90, R=dict(foot=[0.4, 3.0, A]), L=dict(foot=[0.0, -2.6, A + 1.0], foot_pitch=30),
                 armR=[20, 40, 50], armL=[-20, 40, 50]), "inout"),
        (9, pose(pelvis=[-0.4, 0, 7.4], lean=18, yaw=-150, R=dict(foot=[0.4, 3.0, A]), L=dict(foot=[-0.6, -2.4, A]),
                 armR=[0, 30, 40], armL=[0, 30, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    W("nutmegged", fr, [80, 80, 60, 80, 100, 120, 120, 90, 90, 140], loop=False, holds=[2, 6, 9],
      events={"legs_open": 2, "through": 3, "look_between": 5, "turn": 8},
      atlas={"end_turn": -3, "note": "nutmegged: legs spread, the ball goes through (engine/partner: nutmeg f8 = our f3), "
                                     "he bends double to look back between his own legs (f5-6), then turns to chase "
                                     "(ends facing dirs[(i-3)%8]). Partner of nutmeg (replaces crossed_stumble there)."})


def sombreroed():
    yaws = [0, 0, 0, 0, -40, -100, -160, -180, -180, -180]
    K = [
        (0, pose(pelvis=[0, 0, 6.9], lean=14, R=dict(foot=[0.3, 2.8, A]), L=dict(foot=[0.3, -2.8, A]), armR=[0, 50, 40], armL=[0, 50, 40]), "inout"),
        (2, pose(pelvis=[0, 0, 7.8], lean=-22, R=dict(foot=[0.3, 2.8, A]), L=dict(foot=[0.3, -2.8, A]), armR=[60, 40, 40], armL=[60, 40, 40]), "out"),
        (3, pose(pelvis=[0, 0, 8.6], lean=-38, R=dict(foot=[0.3, 2.8, A + 0.6], foot_pitch=30), L=dict(foot=[0.3, -2.8, A + 0.6], foot_pitch=30),
                 armR=[150, 30, 30], armL=[120, 40, 40]), "inout"),
        (5, pose(pelvis=[-0.4, 0, 7.8], lean=-30, R=dict(foot=[0.3, 2.8, A]), L=dict(foot=[-0.6, -2.4, A + 1.0], foot_pitch=20),
                 armR=[90, 50, 40], armL=[60, 60, 40]), "inout"),
        (7, pose(pelvis=[-1.0, 0, 7.4], lean=0, R=dict(foot=[0.0, 2.6, A]), L=dict(foot=[-1.4, -2.4, A]), armR=[20, 40, 50], armL=[-20, 40, 50]), "inout"),
        (9, pose(pelvis=[-1.2, 0, 7.6], lean=16, R=dict(foot=[0.0, 2.6, A]), L=dict(foot=[-1.6, -2.4, A]), armR=[0, 30, 50], armL=[0, 30, 50]), "hold"),
    ]
    fr = interpolate(K, 10)
    for p, y in zip(fr, yaws):
        p["yaw"] = y
    W("sombreroed", fr, [80, 70, 70, 120, 80, 70, 70, 80, 100, 140], loop=False, holds=[9],
      events={"look_up": 2, "reach": 3, "turn": 4, "chase": 8},
      atlas={"end_turn": 4, "note": "sombrero'd: the ball goes over his head - he looks straight up, rises on his toes "
                                    "reaching (f3), then spins round to see it land behind him (ends facing "
                                    "dirs[(i+4)%8]). Partner of sombrero_flick from f2."})


def elastico_fall():
    K = [
        (0, pose(pelvis=[0, 0, 6.9], lean=12, R=dict(foot=[0.3, 2.6, A]), L=dict(foot=[0.3, -2.6, A]), armR=[0, 50, 40], armL=[0, 50, 40]), "inout"),
        (2, pose(pelvis=[0.2, 1.6, 6.4], lean=16, roll=14, R=dict(foot=[0.6, 4.4, A]), L=dict(foot=[0.0, -0.6, A + 1.0], foot_pitch=30),
                 armR=[10, 60, 30], armL=[-20, 65, 40]), "snap"),
        (3, pose(pelvis=[0.0, 0.4, 6.2], lean=10, roll=-14, R=dict(foot=[0.6, 4.4, A]), L=dict(foot=[0.4, 3.0, A + 1.4], foot_pitch=20),
                 armR=[40, 80, 20], armL=[-30, 80, 30]), "snap"),
        (4, pose(pelvis=[-0.4, -0.8, 5.0], lean=-10, roll=-24, R=dict(foot=[0.8, 1.4, A + 1.6], foot_pitch=-20), L=dict(foot=[1.0, 3.6, A]),
                 armR=[90, 90, 10], armL=[-60, 80, 20]), "in"),
        (5, pose(pelvis=[-1.0, -1.4, 3.0], lean=-26, roll=-20, R=dict(foot=[2.6, 0.6, A + 2.2], foot_pitch=-30), L=dict(foot=[2.0, 3.0, A + 0.8]),
                 armR=[100, 70, 20], armL=[-70, 70, 20]), "in"),
        (6, pose(pelvis=[-1.2, -1.4, 2.2], lean=-32, roll=-10, squash=0.12, R=dict(foot=[3.6, 0.4, A + 0.6], foot_pitch=-20, knee=[1, 0, 0.8]),
                 L=dict(foot=[3.0, 2.8, A], foot_pitch=-20, knee=[1, 0, 0.8]), armR=[-40, 30, 10], armL=[-40, 30, 10],
                 dust=[[-1.6, -1.4, 2.6], [1.0, 2.0, 1.8]]), "out"),
        (8, pose(pelvis=[-1.2, -1.4, 2.4], lean=-18, R=dict(foot=[3.6, 0.4, A + 0.6], foot_pitch=-20, knee=[1, 0, 0.8]),
                 L=dict(foot=[3.0, 2.8, A], foot_pitch=-20, knee=[1, 0, 0.8]), armR=[-30, 30, 20], armL=[-30, 30, 20]), "inout"),
        (9, pose(pelvis=[-1.2, -1.4, 2.4], lean=-14, roll=3, R=dict(foot=[3.6, 0.4, A + 0.6], foot_pitch=-20, knee=[1, 0, 0.8]),
                 L=dict(foot=[3.0, 2.8, A], foot_pitch=-20, knee=[1, 0, 0.8]), armR=[-28, 30, 20], armL=[-32, 30, 20]), "hold"),
    ]
    fr = interpolate(K, 10)
    for f in (7, 8, 9):
        fr[f]["stars"] = f * 0.9
    rl = hand_off_pelvis(fr)
    W("elastico_fall", fr, [70, 60, 50, 50, 60, 70, 90, 130, 140, 160], loop=False, root_local_px=rl, holds=[9],
      events={"bite_right": 2, "bite_left": 3, "legs_cross": 4, "down": 6, "stun_until": 9},
      atlas={"note": "beaten by an elastico: bites right (f2), snaps back left (f3), the legs cross and tangle (f4) and "
                     "he sits down hard (f6, dust) with stars. Partner of elastico from f2."})


def gk_chipped():
    yaws = [0, 0, 0, 0, 0, -40, -110, -170, -180, -180]
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (1, pose(pelvis=[-0.6, 0, 7.0], lean=6, R=dict(foot=[-1.0, 2.6, A]), L=dict(foot=[0.2, -2.6, A + 0.6], foot_pitch=20),
                 armR=[60, 30, 50], armL=[60, 30, 50]), "inout"),
        (2, pose(pelvis=[-1.4, 0, 6.4], lean=-4, squash=0.1, R=dict(foot=[-1.6, 2.6, A]), L=dict(foot=[-1.2, -2.6, A]),
                 armR=[100, 30, 40], armL=[100, 30, 40]), "snap"),
        (3, pose(pelvis=[-2.0, 0, 10.6], lean=-24, R=dict(foot=[-2.4, 2.4, A + 3.0], foot_pitch=40), L=dict(foot=[-2.0, -2.4, A + 3.2], foot_pitch=40),
                 armR=[175, 25, 5], armL=[165, 30, 10]), "out"),
        (4, pose(pelvis=[-2.4, 0, 8.4], lean=-16, R=dict(foot=[-2.6, 2.4, A + 1.4], foot_pitch=30), L=dict(foot=[-2.2, -2.4, A + 1.6], foot_pitch=30),
                 armR=[170, 30, 10], armL=[160, 30, 10]), "in"),
        (5, pose(pelvis=[-2.6, 0, 6.6], lean=6, squash=0.12, R=dict(foot=[-2.6, 2.6, A]), L=dict(foot=[-2.2, -2.6, A]),
                 armR=[90, 40, 40], armL=[90, 40, 40]), "out"),
        (7, pose(pelvis=[-2.6, 0, 7.4], lean=-6, R=dict(foot=[-2.6, 2.6, A]), L=dict(foot=[-2.4, -2.6, A]),
                 armR=[20, 40, 60], armL=[20, 40, 60]), "inout"),
        (9, pose(pelvis=[-2.6, 0, 7.4], lean=12, R=dict(foot=[-2.6, 2.6, A]), L=dict(foot=[-2.4, -2.6, A]),
                 armR=[150, 45, 145], armL=[150, 45, 145]), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    for p, y in zip(fr, yaws):
        p["yaw"] = y
    rl = hand_off_pelvis(fr, axes=(0,))
    W("gk_chipped", fr, [80, 80, 70, 70, 70, 80, 80, 100, 140, 300], loop=False, root_local_px=rl, holds=[9],
      events={"backpedal": 1, "leap": 2, "reach": 3, "land": 5, "turn": 6, "despair": 9},
      atlas={"end_turn": 4, "note": "keeper beaten by a chip: scrambles back, leaps with both arms up (f3) but it's over "
                                    "him, lands, turns round to watch it drop into the net and puts his hands on his "
                                    "head (hold f9; ends facing dirs[(i+4)%8], i.e. towards his own goal)."})


if __name__ == "__main__":
    for fn in (knuckleball_shot, trivela_shot, trivela_pass, finesse_curler, panenka, no_look_pass, toe_poke,
               flying_volley, backheel_flick, header_down, la_croqueta, heel_chop, ball_roll, scoop_turn, sombrero_flick,
               keepy_uppy, chest_trap, burst_cut_R, keepers, gk_scramble_line, gk_sweeper_slide, gk_punch_one,
               interception_dive, shoulder_battle, shirt_tug, shirt_tugged, nutmegged, sombreroed, elastico_fall,
               gk_chipped):
        fn()
    print(len(MOVES), "batch R1 moves written:", " ".join(MOVES))
