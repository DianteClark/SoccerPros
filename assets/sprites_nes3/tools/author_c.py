#!/usr/bin/env python3
"""Batch C authoring: passing & shooting -> moves/*.json.

Every kick is: [approach] -> plant -> back-swing (anticipation) -> [smear] -> CONTACT (= release) ->
follow-through -> recover. The ball rests where the striking toe (or head) will be on the contact frame
(computed from the rig, so contact is pixel-exact), the ball path stops at release and the engine takes over
(`launch` gives speed / elevation hints)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, write, ANKLE as A  # noqa: E402
import rig3 as R  # noqa: E402

PLANT = (2.0, -2.5)


def toe_local(p, leg="legR"):
    sk = R.skeleton(p, 0.0)
    return sk[leg]["toe"]


def place_ball(frames, contact, how="laces", lift=0.0):
    """ball rests at the striking toe on the contact frame (+ a nudge in the strike direction)"""
    t = toe_local(frames[contact])
    if how == "inside":
        b = [t[0] + 0.6, t[1] - 1.8]
    elif how == "stab":
        b = [t[0] + 0.4, t[1] - 0.2]
    else:
        b = [t[0] + 1.2, t[1] - 0.2]
    z = max(0.0, t[2] - 0.6) if lift else 0.0
    for f, p in enumerate(frames):
        if f <= contact:
            p["ball"] = [round(b[0], 2), round(b[1], 2), round(z, 2)]
        else:
            p.pop("ball", None)
    return frames


def run_arms(a):
    return dict(armR=[-45 * a - 4, 20, 85], armL=[45 * a - 4, 20, 85])


# ------------------------------------------------------------------ shared kick key poses
def approach(px=-2.6):
    return [
        # 'arriving' first frame (batch U): still in the run's flight phase - both boots off the turf, body leaning
        # into the stride - so the kick takes over from a moving player instead of a planted one
        (0, pose(pelvis=[px, 0, 8.7], lean=20, twist=6, R=dict(foot=[px - 3.6, 2.1, A + 2.6], foot_pitch=50),
                 L=dict(foot=[px + 2.0, -2.2, A + 1.0], foot_pitch=-15), speed=1, **run_arms(1)), "linear"),
    ]


def kick(name, n, keys, contact, durations, how="laces", events=None, launch=None, note="", cheat=True, lift=0):
    fr = interpolate(keys, n)
    for f in range(1, n):
        fr[f].setdefault("front", ["legR"])
    fr = place_ball(fr, contact, how, lift)
    ev = {"contact": contact, "release": contact}
    ev.update(events or {})
    write(name, fr, durations, loop=False, cheat=cheat, ball_solve=True, events=ev,
          ball_hidden_allow={"N": 3}, launch=launch or {},
          atlas={"note": note + " Ball path stops at release; the engine owns the ball afterwards.",
                 "ball_owner": "anim until release"})


# ------------------------------------------------------------------ power shot (10)
def powershot():
    K = approach(-2.6) + [
        (1, pose(pelvis=[-1.8, 0, 8.0], lean=14, twist=4, R=dict(foot=[-5.4, 2.0, A + 2.6], foot_pitch=50),
                 L=dict(foot=[PLANT[0] - 0.2, PLANT[1], A + 0.5]), armR=[-50, 30, 70], armL=[55, 30, 70]), "in"),
        (2, pose(pelvis=[-1.0, 0, 6.9], lean=10, twist=-8, squash=0.15, R=dict(foot=[-5.6, 2.0, A + 3.2], foot_pitch=55),
                 L=dict(foot=[PLANT[0], PLANT[1], A]), armR=[-60, 40, 50], armL=[65, 50, 60]), "out"),
        (3, pose(pelvis=[-0.6, 0, 7.5], lean=-6, twist=-24, roll=-6, R=dict(foot=[-6.4, 1.9, A + 3.4], foot_pitch=50,
                 knee=[1, 0, -0.4]), L=dict(foot=[PLANT[0], PLANT[1], A]), armR=[-85, 45, 30], armL=[100, 40, 40]), "inout"),
        (4, pose(pelvis=[-0.6, 0, 7.6], lean=-11, twist=-32, roll=-8, R=dict(foot=[-7.4, 1.9, A + 4.4], foot_pitch=60,
                 knee=[1, 0, -0.4]), L=dict(foot=[PLANT[0], PLANT[1], A]), armR=[-95, 50, 25], armL=[115, 40, 40]), "snap"),
        (5, pose(pelvis=[0.0, 0, 7.4], lean=0, twist=-6, R=dict(foot=[0.6, 1.9, A + 1.8], foot_pitch=20),
                 L=dict(foot=[PLANT[0], PLANT[1], A]), armR=[-20, 55, 35], armL=[30, 60, 35],
                 ghosts=[dict(foot=[-4.6, 1.9, A + 2.8], foot_pitch=40, knee=[1, 0, -0.3]),
                         dict(foot=[-2.0, 1.9, A + 2.0], foot_pitch=30)]), "snap"),
        (6, pose(pelvis=[0.5, 0, 7.3], lean=8, twist=16, R=dict(foot=[4.4, 1.3, A + 0.7], foot_pitch=40),
                 L=dict(foot=[PLANT[0], PLANT[1], A]), armR=[45, 50, 35], armL=[-50, 60, 30]), "out"),
        (7, pose(pelvis=[1.3, 0, 8.4], lean=-14, twist=22, R=dict(foot=[6.0, 1.0, A + 8.0], foot_pitch=10),
                 L=dict(foot=[PLANT[0] + 0.5, PLANT[1], A + 1.4], foot_pitch=30), armR=[60, 50, 25], armL=[-60, 60, 25]), "inout"),
        (8, pose(pelvis=[2.2, 0, 8.2], lean=-6, twist=14, R=dict(foot=[5.8, 1.4, A + 5.2], foot_pitch=10),
                 L=dict(foot=[PLANT[0] + 1.0, PLANT[1], A + 1.0], foot_pitch=30), armR=[40, 45, 35], armL=[-40, 50, 35]), "in"),
        (9, pose(pelvis=[3.0, 0, 6.8], lean=12, twist=6, squash=0.14, R=dict(foot=[4.8, 2.0, A]),
                 L=dict(foot=[1.6, -2.4, A + 1.0], foot_pitch=20), armR=[15, 35, 50], armL=[-15, 40, 50]), "hold"),
    ]
    kick("powershot", 10, K, 6, [70, 70, 90, 110, 150, 40, 60, 110, 110, 150],
         events={"plant": 2, "windup_peak": 4, "smear": 5}, launch={"speed_mps": 27, "elev_deg": 6},
         note="Laces strike: plant squash (f2), big back-lift (f3-4), smear (f5), contact f6, high follow-through with "
              "a hop, landing squash.")


# ------------------------------------------------------------------ placed shot (9) - side-foot finesse
def placed_shot():
    K = approach(-2.2)[:1] + [
        (1, pose(pelvis=[-1.2, 0, 7.4], lean=12, squash=0.1, R=dict(foot=[-4.4, 2.0, A + 2.2], foot_pitch=40),
                 L=dict(foot=[PLANT[0] - 0.4, PLANT[1] - 0.3, A]), armR=[-40, 35, 60], armL=[45, 45, 60]), "inout"),
        (3, pose(pelvis=[-0.6, 0, 7.6], lean=4, twist=-14, R=dict(foot=[-4.8, 2.6, A + 2.8], foot_pitch=35, foot_yaw=-40),
                 L=dict(foot=[PLANT[0] - 0.4, PLANT[1] - 0.3, A]), armR=[-60, 45, 40], armL=[70, 55, 40]), "snap"),
        (4, pose(pelvis=[0.2, 0, 7.4], lean=12, twist=10, R=dict(foot=[3.0, 1.6, A + 0.8], foot_pitch=0, foot_yaw=-70),
                 L=dict(foot=[PLANT[0] - 0.4, PLANT[1] - 0.3, A]), armR=[30, 50, 40], armL=[-30, 60, 40]), "out"),
        (5, pose(pelvis=[0.8, -0.4, 7.6], lean=10, twist=18, roll=-6, R=dict(foot=[5.0, -1.4, A + 2.6], foot_yaw=-70),
                 L=dict(foot=[PLANT[0] - 0.4, PLANT[1] - 0.3, A, ]), armR=[40, 55, 35], armL=[-40, 60, 35]), "inout"),
        (7, pose(pelvis=[1.6, -0.6, 7.6], lean=12, twist=8, R=dict(foot=[4.0, 0.0, A + 0.6], foot_yaw=-30),
                 L=dict(foot=[PLANT[0], PLANT[1], A + 0.6], foot_pitch=20), armR=[15, 35, 50], armL=[-15, 40, 50]), "inout"),
        (8, pose(pelvis=[2.0, -0.4, 7.8], lean=10, R=dict(foot=[3.6, 1.6, A]), L=dict(foot=[1.6, -2.4, A]),
                 armR=[5, 20, 40], armL=[-5, 20, 40]), "hold"),
    ]
    kick("placed_shot", 9, K, 4, [80, 90, 90, 100, 60, 90, 90, 100, 130], how="inside",
         events={"plant": 1, "windup_peak": 3}, launch={"speed_mps": 17, "elev_deg": 3, "curl": "inside-out"},
         note="Side-foot finesse: body over the ball, inside of the foot (f4), follow-through across the body.")


# ------------------------------------------------------------------ short pass (8)
def short_pass():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.6, -2.2, A]),
                 armR=[-5, 18, 40], armL=[5, 18, 40]), "inout"),
        (1, pose(pelvis=[0.4, 0, 7.4], lean=8, squash=0.06, R=dict(foot=[-1.0, 2.3, A + 1.0], foot_pitch=25),
                 L=dict(foot=[PLANT[0] - 0.6, PLANT[1], A]), armR=[-20, 25, 40], armL=[20, 30, 40]), "inout"),
        (2, pose(pelvis=[0.4, 0, 7.5], lean=6, twist=-10, R=dict(foot=[-2.6, 2.6, A + 1.6], foot_pitch=20, foot_yaw=-50),
                 L=dict(foot=[PLANT[0] - 0.6, PLANT[1], A]), armR=[-35, 35, 40], armL=[35, 45, 40]), "snap"),
        (3, pose(pelvis=[0.6, 0, 7.4], lean=8, twist=6, R=dict(foot=[2.6, 1.6, A + 0.6], foot_yaw=-75),
                 L=dict(foot=[PLANT[0] - 0.6, PLANT[1], A]), armR=[15, 40, 40], armL=[-15, 45, 40]), "out"),
        (4, pose(pelvis=[0.8, 0, 7.5], lean=8, twist=10, R=dict(foot=[4.6, 1.2, A + 1.4], foot_yaw=-75),
                 L=dict(foot=[PLANT[0] - 0.6, PLANT[1], A]), armR=[25, 40, 40], armL=[-25, 45, 40]), "inout"),
        (6, pose(pelvis=[1.0, 0, 7.7], lean=8, twist=4, R=dict(foot=[3.0, 2.0, A + 0.4], foot_yaw=-20),
                 L=dict(foot=[PLANT[0] - 0.6, PLANT[1], A]), armR=[5, 25, 40], armL=[-5, 25, 40]), "inout"),
        (7, pose(pelvis=[1.0, 0, 7.8], lean=8, R=dict(foot=[2.4, 2.2, A]), L=dict(foot=[1.4, -2.2, A]),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    kick("short_pass", 8, K, 3, [70, 80, 90, 50, 80, 80, 90, 110], how="inside", cheat=True,
         events={"plant": 1, "backswing": 2}, launch={"speed_mps": 11, "elev_deg": 0},
         note="Inside-foot pass: small back-swing (f2), side-foot contact f3, short follow-through.")


# ------------------------------------------------------------------ driven pass (9)
def driven_pass():
    K = approach(-2.0)[:1] + [
        (1, pose(pelvis=[-1.2, 0, 7.3], lean=14, squash=0.1, R=dict(foot=[-4.6, 2.0, A + 2.4], foot_pitch=45),
                 L=dict(foot=[PLANT[0], PLANT[1], A]), armR=[-45, 35, 60], armL=[50, 45, 60]), "inout"),
        (3, pose(pelvis=[-0.6, 0, 7.4], lean=10, twist=-16, R=dict(foot=[-5.6, 2.0, A + 3.4], foot_pitch=55,
                 knee=[1, 0, -0.3]), L=dict(foot=[PLANT[0], PLANT[1], A]), armR=[-70, 45, 35], armL=[80, 50, 40]), "snap"),
        (4, pose(pelvis=[0.4, 0, 7.2], lean=16, twist=10, R=dict(foot=[4.0, 1.4, A + 0.7], foot_pitch=45),
                 L=dict(foot=[PLANT[0], PLANT[1], A]), armR=[35, 50, 35], armL=[-40, 55, 35]), "out"),
        (5, pose(pelvis=[1.2, 0, 7.6], lean=14, twist=14, R=dict(foot=[6.4, 1.2, A + 3.0], foot_pitch=30),
                 L=dict(foot=[PLANT[0] + 0.4, PLANT[1], A + 0.6], foot_pitch=30), armR=[45, 45, 35], armL=[-45, 50, 35]), "inout"),
        (7, pose(pelvis=[2.4, 0, 7.4], lean=14, twist=6, R=dict(foot=[5.4, 2.0, A]),
                 L=dict(foot=[2.2, -2.4, A + 1.4], foot_pitch=30), armR=[-20, 25, 80], armL=[20, 25, 80]), "inout"),
        (8, pose(pelvis=[2.8, 0, 7.8], lean=10, R=dict(foot=[5.0, 2.0, A]), L=dict(foot=[4.0, -2.2, A]),
                 armR=[0, 18, 50], armL=[0, 18, 50]), "hold"),
    ]
    kick("driven_pass", 9, K, 4, [70, 80, 90, 100, 50, 80, 80, 90, 110], cheat=True,
         events={"plant": 1, "windup_peak": 3}, launch={"speed_mps": 20, "elev_deg": 2},
         note="Laces, body over the ball, low punchy follow-through (ball stays low).")


# ------------------------------------------------------------------ through ball (9)
def through_ball():
    K = [
        (0, pose(pelvis=[-0.6, 0, 8.0], lean=10, R=dict(foot=[-1.8, 2.2, A + 1.0], foot_pitch=30),
                 L=dict(foot=[1.2, -2.2, A]), armR=[-20, 20, 60], armL=[20, 20, 60]), "inout"),
        (1, pose(pelvis=[-0.2, 0, 7.5], lean=12, squash=0.08, R=dict(foot=[-2.8, 2.2, A + 1.6], foot_pitch=35),
                 L=dict(foot=[PLANT[0] - 0.3, PLANT[1], A]), armR=[-30, 30, 50], armL=[35, 40, 50]), "inout"),
        (2, pose(pelvis=[0.0, 0, 7.6], lean=8, twist=-14, R=dict(foot=[-4.2, 2.6, A + 2.4], foot_pitch=40, foot_yaw=-30),
                 L=dict(foot=[PLANT[0] - 0.3, PLANT[1], A]), armR=[-55, 40, 40], armL=[60, 50, 40], roll=-4), "snap"),
        (3, pose(pelvis=[0.4, 0, 7.4], lean=12, twist=8, R=dict(foot=[2.8, 1.5, A + 0.6], foot_pitch=10, foot_yaw=-60),
                 L=dict(foot=[PLANT[0] - 0.3, PLANT[1], A]), armR=[30, 45, 40], armL=[-30, 50, 40]), "out"),
        (4, pose(pelvis=[0.9, 0, 7.6], lean=12, twist=14, R=dict(foot=[5.8, 0.6, A + 2.2], foot_yaw=-60),
                 L=dict(foot=[PLANT[0] - 0.3, PLANT[1], A + 0.4], foot_pitch=20), armR=[45, 45, 35], armL=[-45, 50, 35]), "inout"),
        (6, pose(pelvis=[1.6, 0, 7.6], lean=12, twist=6, R=dict(foot=[4.4, 1.8, A + 0.4]),
                 L=dict(foot=[PLANT[0] + 0.2, PLANT[1], A + 0.6], foot_pitch=20), armR=[10, 30, 50],
                 armL=[-10, 30, 50]), "inout"),
        (8, pose(pelvis=[2.0, 0, 7.8], lean=10, R=dict(foot=[4.0, 2.2, A]), L=dict(foot=[3.0, -2.2, A]),
                 armR=[0, 18, 45], armL=[0, 18, 45]), "hold"),
    ]
    kick("through_ball", 9, K, 3, [70, 80, 100, 50, 80, 80, 80, 90, 110], how="inside", cheat=True,
         events={"plant": 1, "backswing": 2}, launch={"speed_mps": 16, "elev_deg": 1},
         note="Weighted slide-rule pass: compact back-swing, inside-laces contact f3, follow-through toward the target.")


# ------------------------------------------------------------------ lofted / long pass (10)
def lofted_pass():
    K = approach(-2.6) + [
        (2, pose(pelvis=[-1.0, 0, 7.0], lean=6, squash=0.12, R=dict(foot=[-5.2, 2.0, A + 2.8], foot_pitch=50),
                 L=dict(foot=[PLANT[0] - 0.8, PLANT[1] - 0.4, A]), armR=[-50, 45, 50], armL=[60, 55, 60]), "inout"),
        (4, pose(pelvis=[-0.8, 0, 7.4], lean=-8, twist=-24, R=dict(foot=[-6.2, 2.0, A + 3.8], foot_pitch=55,
                 knee=[1, 0, -0.4]), L=dict(foot=[PLANT[0] - 0.8, PLANT[1] - 0.4, A]), armR=[-80, 50, 30],
                 armL=[95, 55, 40]), "snap"),
        (5, pose(pelvis=[-0.2, 0, 7.2], lean=-14, twist=8, R=dict(foot=[3.2, 1.6, A + 0.4], foot_pitch=15),
                 L=dict(foot=[PLANT[0] - 0.8, PLANT[1] - 0.4, A]), armR=[40, 60, 30], armL=[-40, 70, 30]), "out"),
        (6, pose(pelvis=[0.4, 0, 7.8], lean=-18, twist=16, R=dict(foot=[5.0, 1.2, A + 8.6], foot_pitch=-10),
                 L=dict(foot=[PLANT[0] - 0.8, PLANT[1] - 0.4, A + 0.8], foot_pitch=30), armR=[70, 60, 20],
                 armL=[-60, 70, 20]), "inout"),
        (8, pose(pelvis=[1.4, 0, 7.6], lean=-4, twist=8, R=dict(foot=[4.4, 2.0, A + 2.0], foot_pitch=10),
                 L=dict(foot=[PLANT[0] - 0.4, PLANT[1], A]), armR=[30, 40, 40], armL=[-30, 45, 40]), "inout"),
        (9, pose(pelvis=[2.2, 0, 7.4], lean=8, squash=0.08, R=dict(foot=[4.4, 2.2, A]), L=dict(foot=[1.6, -2.4, A]),
                 armR=[5, 25, 50], armL=[-5, 25, 50]), "hold"),
    ]
    kick("lofted_pass", 10, K, 5, [70, 70, 90, 100, 140, 50, 110, 100, 100, 130], cheat=True,
         events={"plant": 2, "windup_peak": 4}, launch={"speed_mps": 21, "elev_deg": 32},
         note="Long ball: wide plant behind the ball, lean back, foot under the ball (f5), leg finishes high.")


# ------------------------------------------------------------------ cross (10) - whipped, across the body
def cross():
    K = approach(-2.4) + [
        (2, pose(pelvis=[-1.0, 0, 7.0], lean=8, roll=-6, squash=0.12, R=dict(foot=[-5.0, 2.4, A + 2.6], foot_pitch=45),
                 L=dict(foot=[PLANT[0] - 0.6, PLANT[1] - 0.6, A]), armR=[-45, 50, 50], armL=[50, 70, 50]), "inout"),
        (4, pose(pelvis=[-0.6, 0.3, 7.4], lean=-4, twist=-26, roll=-10, R=dict(foot=[-5.0, 3.8, A + 3.8], foot_pitch=50,
                 foot_yaw=-30, knee=[1, 0.4, -0.3]), L=dict(foot=[PLANT[0] - 0.6, PLANT[1] - 0.6, A]),
                 armR=[-70, 70, 30], armL=[80, 80, 30]), "snap"),
        (5, pose(pelvis=[0.0, 0, 7.2], lean=-8, twist=12, roll=-12, R=dict(foot=[3.4, 1.6, A + 0.6], foot_pitch=20,
                 foot_yaw=-55), L=dict(foot=[PLANT[0] - 0.6, PLANT[1] - 0.6, A]), armR=[40, 70, 30],
                 armL=[-30, 80, 30]), "out"),
        (6, pose(pelvis=[0.6, -0.6, 7.6], lean=-10, twist=26, roll=-14, R=dict(foot=[4.6, -2.6, A + 5.0], foot_yaw=-70),
                 L=dict(foot=[PLANT[0] - 0.6, PLANT[1] - 0.6, A + 0.6], foot_pitch=30), armR=[60, 60, 25],
                 armL=[-60, 75, 25]), "inout"),
        (8, pose(pelvis=[1.2, -0.8, 7.4], lean=4, twist=10, roll=-4, R=dict(foot=[3.0, -1.0, A + 1.0], foot_yaw=-30),
                 L=dict(foot=[PLANT[0], PLANT[1], A]), armR=[20, 40, 45], armL=[-20, 45, 45]), "inout"),
        (9, pose(pelvis=[1.6, -0.6, 7.8], lean=8, R=dict(foot=[3.2, 1.4, A]), L=dict(foot=[1.8, -2.6, A]),
                 armR=[0, 20, 45], armL=[0, 20, 45]), "hold"),
    ]
    kick("cross", 10, K, 5, [70, 70, 90, 100, 130, 50, 100, 100, 100, 130], how="inside", cheat=True,
         events={"plant": 2, "windup_peak": 4}, launch={"speed_mps": 22, "elev_deg": 18, "curl": "in-swinging"},
         note="Whipped cross: open hips, wrap the inside of the foot round the ball (f5), leg swings across the body.")


# ------------------------------------------------------------------ chip (9) - stab under the ball
def chip():
    K = approach(-1.8)[:1] + [
        (1, pose(pelvis=[-1.0, 0, 7.4], lean=10, squash=0.08, R=dict(foot=[-4.2, 2.0, A + 2.0], foot_pitch=40),
                 L=dict(foot=[PLANT[0] - 0.5, PLANT[1], A]), armR=[-35, 35, 50], armL=[40, 45, 50]), "inout"),
        (3, pose(pelvis=[-0.6, 0, 7.6], lean=-4, twist=-12, R=dict(foot=[-4.6, 2.0, A + 3.2], foot_pitch=50,
                 knee=[1, 0, -0.4]), L=dict(foot=[PLANT[0] - 0.5, PLANT[1], A]), armR=[-55, 45, 40],
                 armL=[65, 55, 40]), "snap"),
        (4, pose(pelvis=[-0.2, 0, 7.3], lean=-14, twist=4, R=dict(foot=[3.0, 1.6, A + 0.2], foot_pitch=55),
                 L=dict(foot=[PLANT[0] - 0.5, PLANT[1], A]), armR=[30, 60, 30], armL=[-30, 65, 30]), "out"),
        (5, pose(pelvis=[0.2, 0, 7.6], lean=-16, twist=6, R=dict(foot=[3.8, 1.6, A + 1.8], foot_pitch=40),
                 L=dict(foot=[PLANT[0] - 0.5, PLANT[1], A]), armR=[45, 60, 25], armL=[-40, 65, 25]), "inout"),
        (7, pose(pelvis=[0.6, 0, 7.6], lean=0, R=dict(foot=[3.0, 2.0, A + 0.4]), L=dict(foot=[PLANT[0] - 0.3, PLANT[1], A]),
                 armR=[15, 35, 40], armL=[-15, 40, 40]), "inout"),
        (8, pose(pelvis=[0.8, 0, 7.8], lean=6, R=dict(foot=[2.6, 2.2, A]), L=dict(foot=[1.2, -2.2, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    kick("chip", 9, K, 4, [70, 90, 90, 120, 50, 120, 100, 100, 130], how="stab", cheat=True,
         events={"plant": 1, "windup_peak": 3}, launch={"speed_mps": 13, "elev_deg": 48, "spin": "back"},
         note="Chip: lean back, toe stabs under the ball (f4), almost no follow-through.")


# ------------------------------------------------------------------ volley (10) - side-on, ball dropping in
def volley():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[-5, 25, 40], armL=[5, 25, 40]), "inout"),
        (2, pose(pelvis=[0.2, -0.6, 7.2], lean=4, roll=-14, twist=-10, squash=0.08, R=dict(foot=[-1.6, 2.8, A + 1.6], foot_pitch=30),
                 L=dict(foot=[1.0, -2.6, A]), armR=[-20, 60, 40], armL=[20, 75, 40]), "inout"),
        (4, pose(pelvis=[0.2, -1.2, 7.4], lean=-2, roll=-28, twist=-30, R=dict(foot=[-3.4, 4.2, A + 5.4], foot_pitch=20,
                 knee=[1, 0.6, 0]), L=dict(foot=[1.0, -2.6, A]), armR=[-40, 80, 30], armL=[30, 95, 30]), "snap"),
        (5, pose(pelvis=[0.4, -1.2, 7.4], lean=0, roll=-34, twist=-6, R=dict(foot=[1.4, 5.0, A + 6.0], foot_pitch=20),
                 L=dict(foot=[1.0, -2.6, A]), armR=[0, 85, 30], armL=[-10, 95, 30],
                 ghosts=[dict(foot=[-2.2, 4.8, A + 5.8], foot_pitch=20, knee=[1, 0.6, 0])]), "snap"),
        (6, pose(pelvis=[0.6, -1.2, 7.4], lean=2, roll=-34, twist=12, R=dict(foot=[4.6, 2.6, A + 6.0], foot_pitch=30),
                 L=dict(foot=[1.0, -2.6, A]), armR=[30, 80, 30], armL=[-40, 90, 30]), "out"),
        (7, pose(pelvis=[0.8, -1.0, 7.6], lean=4, roll=-26, twist=26, R=dict(foot=[3.4, -2.0, A + 5.0], foot_pitch=20),
                 L=dict(foot=[1.0, -2.6, A + 0.6], foot_pitch=30), armR=[50, 70, 30], armL=[-50, 75, 30]), "inout"),
        (8, pose(pelvis=[1.0, -0.6, 7.4], lean=8, roll=-10, twist=10, R=dict(foot=[2.6, 0.4, A + 1.2]),
                 L=dict(foot=[1.0, -2.6, A]), armR=[20, 45, 45], armL=[-20, 50, 45]), "inout"),
        (9, pose(pelvis=[1.0, 0, 7.8], lean=8, R=dict(foot=[2.4, 2.2, A]), L=dict(foot=[1.2, -2.2, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    for f in range(3, 9):
        fr[f]["front"] = ["legR"]
    c = 6
    t = toe_local(fr[c])
    tgt = [t[0] + 1.4, t[1] - 0.4, max(0.0, t[2] - 1.0)]
    # incoming dropping ball (from ahead, high) reaching the boot on the contact frame
    for f in range(10):
        if f <= c:
            k = (c - f)
            fr[f]["ball"] = [round(tgt[0] + 3.2 * k, 2), round(tgt[1] + 0.3 * k, 2), round(tgt[2] + 1.6 * k + 0.25 * k * k, 2)]
        else:
            fr[f].pop("ball", None)
    write("volley", fr, [80, 80, 80, 90, 120, 40, 60, 100, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, events={"contact": c, "release": c, "windup_peak": 4, "smear": 5},
          launch={"speed_mps": 25, "elev_deg": 4},
          atlas={"note": "side-on volley: lean away, hip turns over, laces meet the dropping ball at knee/hip height "
                         "(f6). Align the engine's incoming ball with ball[0..6].", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ header (10) - jump + neck snap
def header():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (1, pose(pelvis=[0.2, 0, 6.4], lean=18, squash=0.16, R=dict(foot=[0.4, 2.3, A]), L=dict(foot=[0.6, -2.3, A]),
                 armR=[-40, 30, 70], armL=[-40, 30, 70]), "snap"),
        (3, pose(pelvis=[0.6, 0, 10.6], lean=-14, R=dict(foot=[-0.6, 2.0, A + 3.6], foot_pitch=45),
                 L=dict(foot=[0.0, -2.0, A + 3.0], foot_pitch=40), armR=[60, 50, 60], armL=[60, 50, 60]), "out"),
        (4, pose(pelvis=[0.8, 0, 11.6], lean=-22, R=dict(foot=[-1.4, 2.0, A + 4.4], foot_pitch=55, knee=[1, 0, -0.4]),
                 L=dict(foot=[-0.8, -2.0, A + 4.0], foot_pitch=50, knee=[1, 0, -0.4]), armR=[80, 65, 40],
                 armL=[80, 65, 40]), "snap"),
        (5, pose(pelvis=[1.0, 0, 11.4], lean=18, R=dict(foot=[-0.6, 2.0, A + 3.8], foot_pitch=45),
                 L=dict(foot=[0.0, -2.0, A + 3.4], foot_pitch=40), armR=[-30, 50, 30], armL=[-30, 50, 30]), "out"),
        (6, pose(pelvis=[1.2, 0, 10.0], lean=26, R=dict(foot=[0.4, 2.0, A + 2.4], foot_pitch=30),
                 L=dict(foot=[0.8, -2.0, A + 2.0], foot_pitch=30), armR=[-50, 40, 40], armL=[-50, 40, 40]), "in"),
        (7, pose(pelvis=[1.4, 0, 6.6], lean=16, squash=0.16, R=dict(foot=[1.6, 2.4, A]), L=dict(foot=[1.6, -2.4, A]),
                 armR=[-20, 35, 60], armL=[-20, 35, 60]), "out"),
        (9, pose(pelvis=[1.4, 0, 7.8], lean=8, R=dict(foot=[1.8, 2.2, A]), L=dict(foot=[1.4, -2.2, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    c = 5
    sk = R.skeleton(fr[c], 0.0)
    h = sk["head"]
    tgt = [h[0] + 4.6, h[1], max(0.0, h[2] - 2.0)]
    for f in range(10):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(tgt[0] + 3.6 * k, 2), 0.0, round(tgt[2] + 0.9 * k - 0.05 * k * k, 2)]
        else:
            fr[f].pop("ball", None)
    write("header", fr, [80, 90, 70, 70, 90, 60, 80, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, events={"crouch": 1, "takeoff": 2, "head_contact": c, "release": c, "land": 7},
          launch={"speed_mps": 15, "elev_deg": -8},
          atlas={"note": "attacking header: crouch (f1), spring up, arch back (f4), neck snap forward through the ball "
                         "(f5), land with a squash (f7). Ball h is in px above the ground.", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ throw-in (10)
def throw_in():
    def p(f, pel_z, lean, sw, elb, ball_x, ball_z, **k):
        q = pose(pelvis=[0, 0, pel_z], lean=lean, R=dict(foot=[0.6, 2.0, A]), L=dict(foot=[-1.6, -2.0, A]),
                 armR=[sw, 8, elb], armL=[sw, 8, elb], **k)
        q["ball"] = [ball_x, 0.0, ball_z]
        return (f, q, "inout")
    K = [
        p(0, 7.9, 6, 100, 30, 3.6, 14.0),
        p(2, 7.6, -6, 160, 60, 1.0, 21.0),
        p(4, 7.2, -18, 185, 95, -2.2, 21.4, squash=0.06),
        p(5, 7.3, -10, 175, 70, -0.6, 22.0),
        p(6, 7.6, 10, 150, 20, 3.8, 20.4),
        p(7, 7.8, 22, 120, 0, 6.4, 15.6),
        p(9, 7.8, 14, 60, 20, 6.4, 15.6),
    ]
    fr = interpolate(K, 10)
    # ball held between the hands until release (f6); afterwards the engine owns it
    for f in range(10):
        if f > 6:
            fr[f].pop("ball", None)
    for f in range(10):
        fr[f]["R"]["foot_pitch"] = 0
        fr[f]["L"]["foot_pitch"] = 25 if 3 <= f <= 6 else 0
    write("throw_in", fr, [90, 90, 100, 110, 140, 60, 50, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, events={"windup_peak": 4, "release": 6},
          launch={"speed_mps": 12, "elev_deg": 25},
          atlas={"note": "two-handed throw: ball over the head, arch back (f4), whip forward, release on f6 with both "
                         "feet on the ground. Ball h is in px above the ground.", "ball_owner": "anim until release"})


if __name__ == "__main__":
    for fn in (short_pass, driven_pass, through_ball, lofted_pass, cross, chip, powershot, placed_shot, volley, header,
               throw_in):
        fn()
    print("batch C moves written")
