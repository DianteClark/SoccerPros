#!/usr/bin/env python3
"""Batch J authoring: flashy anime showpieces.

    python3 author_j.py && python3 build3.py <moves> && python3 qa3.py
Uses the opt-in fx keys added for this batch (build3): `trail` (afterimages of the previous N frames, in fx.png,
placed by the move's root motion) and `burst` ([x, y, z, r] impact starburst in fx_over.png).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, write, ANKLE as A, ROOT  # noqa: E402
from author_d import rot  # noqa: E402
from author_e import hands  # noqa: E402
from author_h import retarget_x, hand_off_pelvis  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = ["tornado_volley", "power_charge_shot", "phantom_step", "sombrero_volley", "flip_throw", "scorpion_clear",
         "cel_slide_pose"]


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


def to_yaw_frame(fr, bw):
    """world (start-frame) ball positions -> each frame's body (yaw) frame; pelvis assumed at x=y=0 in-frame"""
    for p, b in zip(fr, bw):
        if b is None:
            p.pop("ball", None)
            continue
        lx, ly = rot(b[0] - p["pelvis"][0], b[1] - p["pelvis"][1], -p.get("yaw", 0))
        p["ball"] = [round(lx + p["pelvis"][0], 2), round(ly + p["pelvis"][1], 2), round(max(0.0, b[2]), 2)]


def world_toe(p, leg="legR"):
    t = toe(p, leg)
    x, y = rot(t[0] - p["pelvis"][0], t[1] - p["pelvis"][1], p.get("yaw", 0))
    return [x + p["pelvis"][0], y + p["pelvis"][1], t[2]]


# ------------------------------------------------------------------ tornado volley (360 spin in the air)
def tornado_volley():
    T = dict(R=dict(foot=[0.6, 1.8, A + 4.4], foot_pitch=30, knee=[1, 0, 0.6]),
             L=dict(foot=[0.2, -1.8, A + 3.6], foot_pitch=30, knee=[1, 0, 0.6]))
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[0, 25, 40], armL=[0, 25, 40]), "inout"),
        (1, pose(pelvis=[0, 0, 6.0], lean=20, squash=0.18, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]),
                 armR=[-40, 40, 60], armL=[-40, 40, 60]), "snap"),
        (2, pose(pelvis=[0, 0, 10.4], lean=0, yaw=-40, **T, armR=[30, 95, 20], armL=[30, 95, 20]), "linear"),
        (3, pose(pelvis=[0, 0, 12.6], lean=-4, yaw=-120, **T, armR=[20, 100, 15], armL=[20, 100, 15]), "linear"),
        (4, pose(pelvis=[0, 0, 13.4], lean=-6, yaw=-200, **T, armR=[20, 100, 15], armL=[20, 100, 15]), "linear"),
        (5, pose(pelvis=[0, 0, 13.0], lean=-10, yaw=-270, R=dict(foot=[-2.6, 2.0, A + 6.6], foot_pitch=50, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.6, -1.8, A + 4.0], foot_pitch=30), armR=[-20, 100, 15], armL=[60, 100, 15]), "snap"),
        (6, pose(pelvis=[0, 0, 12.0], lean=-22, yaw=-340, roll=-10, R=dict(foot=[5.4, 1.4, A + 8.6], foot_pitch=10),
                 L=dict(foot=[-0.6, -1.8, A + 3.0], foot_pitch=30), armR=[40, 100, 15], armL=[-40, 110, 15],
                 front=["legR"]), "out"),
        (7, pose(pelvis=[0, 0, 11.0], lean=-14, yaw=-360, roll=-6, R=dict(foot=[6.0, 0.6, A + 7.2], foot_pitch=0),
                 L=dict(foot=[0.0, -1.8, A + 2.2], foot_pitch=30), armR=[50, 90, 20], armL=[-50, 100, 20],
                 front=["legR"]), "inout"),
        (9, pose(pelvis=[0.6, 0, 6.2], lean=18, squash=0.18, yaw=-360, R=dict(foot=[2.4, 2.4, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[10, 50, 40], armL=[-10, 50, 40]), "out"),
        (11, pose(pelvis=[0.6, 0, 7.8], lean=10, yaw=-360, R=dict(foot=[1.8, 2.2, A]), L=dict(foot=[0.6, -2.2, A]),
                  armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 12)
    c = 6
    tw = world_toe(fr[c])
    hit = [tw[0] + 1.0, tw[1], max(0.0, tw[2] - 1.2)]
    bw = []
    for f in range(12):
        if f <= c:
            k = c - f
            bw.append([hit[0] + 3.2 * k, hit[1] - 0.3 * k, hit[2] + 1.4 * k - 0.12 * k * k])
        else:
            bw.append(None)
    to_yaw_frame(fr, bw)
    for f in (3, 4, 5):
        fr[f]["trail"] = 2
    fr[6]["trail"] = 1
    fr[6]["burst"] = [fr[6]["ball"][0], fr[6]["ball"][1], fr[6]["ball"][2] + 2, 6]
    fr[7]["burst"] = [hit[0] + 3, hit[1], hit[2] + 3, 4]
    fr[2]["dust"] = [[0.0, 3.0, 1.8], [0.0, -3.0, 1.8]]
    fr[9]["dust"] = [[1.0, 3.6, 2.0], [1.0, -3.0, 1.8]]
    write("tornado_volley", fr, [80, 110, 50, 50, 50, 50, 40, 90, 70, 90, 110, 140], loop=False, cheat=True,
          ball_solve=True, solver_no_mirror=True, ball_hidden_allow={d: 3 for d in R.DIRS}, holds=[11],
          events={"takeoff": 2, "spin": 3, "windup_peak": 5, "contact": c, "release": c, "land": 9},
          launch={"speed_mps": 28, "elev_deg": 3},
          atlas={"note": "tornado volley: coil, launch, full 360 spin in the air with afterimages (f3-5), the right "
                         "leg whips out of the spin and volleys the dropping ball at head height (f6) with an impact "
                         "burst, land squash. Align the engine's ball with ball[0..6].",
                 "ball_owner": "anim until release"})


# ------------------------------------------------------------------ power charge shot (leaping strike)
def power_charge_shot():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=18, R=dict(foot=[-3.0, 2.0, A + 1.8], foot_pitch=45), L=dict(foot=[2.6, -2.2, A]),
                 armR=[45, 20, 85], armL=[-45, 20, 85]), "inout"),
        (1, pose(pelvis=[0, 0, 8.4], lean=20, R=dict(foot=[2.8, 2.0, A]), L=dict(foot=[-3.0, -2.2, A + 1.8], foot_pitch=45),
                 armR=[-45, 20, 85], armL=[45, 20, 85], speed=2), "inout"),
        (2, pose(pelvis=[0, 0, 6.8], lean=24, squash=0.16, R=dict(foot=[-2.4, 2.0, A + 2.0], foot_pitch=40),
                 L=dict(foot=[1.6, -2.2, A]), armR=[-60, 30, 70], armL=[-60, 30, 70], speed=2), "snap"),
        (3, pose(pelvis=[0, 0, 12.6], lean=4, R=dict(foot=[-5.4, 2.0, A + 7.2], foot_pitch=50, knee=[1, 0, -0.5]),
                 L=dict(foot=[1.4, -2.2, A + 5.4], foot_pitch=20, knee=[1, 0, 0.6]), armR=[-80, 60, 30], armL=[110, 60, 30],
                 speed=3), "out"),
        (4, pose(pelvis=[0, 0, 12.8], lean=-14, twist=-30, R=dict(foot=[-7.0, 2.0, A + 8.4], foot_pitch=60, knee=[1, 0, -0.5]),
                 L=dict(foot=[1.6, -2.2, A + 4.4], foot_pitch=20, knee=[1, 0, 0.6]), armR=[-100, 70, 20], armL=[125, 65, 30],
                 speed=3), "snap"),
        (5, pose(pelvis=[0, 0, 10.6], lean=-4, twist=-8, R=dict(foot=[-1.2, 2.0, A + 3.6], foot_pitch=40),
                 L=dict(foot=[1.8, -2.2, A + 2.4], foot_pitch=20), armR=[-40, 70, 30], armL=[60, 70, 30],
                 ghosts=[dict(foot=[-5.0, 2.0, A + 6.4], foot_pitch=50, knee=[1, 0, -0.4])]), "out"),
        (6, pose(pelvis=[0, 0, 9.4], lean=2, twist=8, R=dict(foot=[3.2, 1.6, A + 0.4], foot_pitch=30),
                 L=dict(foot=[1.6, -2.2, A + 1.6], foot_pitch=20), armR=[30, 75, 25], armL=[-40, 80, 25], front=["legR"]), "out"),
        (7, pose(pelvis=[0, 0, 10.4], lean=-18, twist=22, R=dict(foot=[6.2, 1.0, A + 10.0], foot_pitch=0),
                 L=dict(foot=[0.6, -2.2, A + 1.6], foot_pitch=30), armR=[60, 70, 20], armL=[-60, 80, 20], front=["legR"]), "in"),
        (8, pose(pelvis=[0, 0, 6.4], lean=16, squash=0.2, R=dict(foot=[3.4, 2.4, A + 2.4], foot_pitch=20),
                 L=dict(foot=[0.4, -2.4, A]), armR=[30, 60, 40], armL=[-30, 60, 40]), "out"),
        (10, pose(pelvis=[0, 0, 7.6], lean=12, R=dict(foot=[2.4, 2.2, A]), L=dict(foot=[0.2, -2.2, A]),
                  armR=[0, 25, 40], armL=[0, 25, 40]), "inout"),
        (11, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[2.2, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                  armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 12)
    root = [0.0, 0.33, 0.3, 0.45, 0.35, 0.22, 0.12, 0.12, 0.1, 0.03, 0.0, 0.0]
    cum = [sum(root[:f + 1]) * 16 for f in range(12)]
    c = 6
    t = toe(fr[c])
    bwx = t[0] + 1.2 + cum[c]
    for f in range(12):
        if f <= c:
            fr[f]["ball"] = [round(bwx - cum[f], 2), round(t[1] - 0.2, 2), 0.0]
        else:
            fr[f].pop("ball", None)
        if 1 <= f <= 7:
            fr[f].setdefault("front", ["legR"])
    for f in (3, 4, 5):
        fr[f]["trail"] = 2
    fr[6]["trail"] = 1
    fr[6]["burst"] = [fr[c]["ball"][0], fr[c]["ball"][1], 3, 7]
    fr[7]["burst"] = [fr[c]["ball"][0] + 4, fr[c]["ball"][1], 4, 4]
    fr[2]["dust"] = [[-1.0, 2.0, 2.0], [-2.0, -1.0, 1.6]]
    fr[8]["dust"] = [[0.4, -2.4, 2.4], [3.0, 2.6, 1.8]]
    write("power_charge_shot", fr, [70, 70, 90, 70, 140, 40, 40, 100, 80, 100, 110, 150], loop=False, cheat=True,
          ball_solve=True, ball_hidden_allow={"N": 3}, root_m=root, holds=[11],
          events={"plant": 2, "takeoff": 3, "windup_peak": 4, "smear": 5, "contact": c, "release": c, "land": 8},
          launch={"speed_mps": 32, "elev_deg": 6},
          atlas={"note": "charged power shot: two driving strides, a bound that takes both feet off the ground "
                         "(f3), huge mid-air back-lift held for a beat (f4), the leg cracks down through the ball "
                         "while still airborne (f6) with an impact burst, follow-through above the head, land. 2 m of "
                         "root_m in total.", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ phantom step (double touch with afterimages)
def phantom_step():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=12, R=dict(foot=[0.6, 2.2, A]), L=dict(foot=[0.2, -2.2, A]),
                 armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (1, pose(pelvis=[0.4, 0.4, 7.2], lean=10, roll=8, R=dict(foot=[3.6, 1.0, A + 0.6], foot_yaw=-60),
                 L=dict(foot=[0.2, -2.2, A]), armR=[-10, 50, 40], armL=[10, 60, 40], front=["legR"]), "snap"),
        (2, pose(pelvis=[1.0, -4.0, 7.0], lean=14, roll=-18, R=dict(foot=[1.2, -1.4, A + 1.6], foot_pitch=30),
                 L=dict(foot=[1.6, -6.4, A]), armR=[20, 80, 30], armL=[-20, 85, 30]), "out"),
        (3, pose(pelvis=[1.4, -5.2, 7.2], lean=12, roll=-10, R=dict(foot=[2.0, -2.8, A]),
                 L=dict(foot=[2.6, -6.6, A + 0.6], foot_yaw=60), armR=[10, 60, 40], armL=[-10, 70, 40], front=["legL"]), "snap"),
        (4, pose(pelvis=[1.8, -5.0, 7.0], lean=12, roll=10, R=dict(foot=[2.0, -2.8, A]),
                 L=dict(foot=[4.6, -4.6, A + 0.6], foot_pitch=-10, foot_yaw=60), armR=[-20, 70, 30], armL=[20, 60, 30],
                 front=["legL"]), "snap"),
        (5, pose(pelvis=[3.0, -1.0, 7.2], lean=16, roll=16, R=dict(foot=[3.6, 1.4, A]), L=dict(foot=[2.4, -3.0, A + 1.4], foot_pitch=30),
                 armR=[-40, 60, 50], armL=[40, 60, 50], speed=2), "out"),
        (6, pose(pelvis=[5.6, 0.0, 8.2], lean=24, R=dict(foot=[3.0, 2.2, A + 1.6], foot_pitch=45), L=dict(foot=[8.0, -2.0, A]),
                 armR=[60, 25, 90], armL=[-60, 25, 90], speed=3), "inout"),
        (7, pose(pelvis=[8.8, 0.0, 8.4], lean=24, R=dict(foot=[11.4, 2.0, A]), L=dict(foot=[6.4, -2.0, A + 1.8], foot_pitch=45),
                 armR=[-60, 25, 90], armL=[60, 25, 90], speed=3), "inout"),
        (9, pose(pelvis=[13.4, 0.0, 8.2], lean=20, R=dict(foot=[12.0, 2.0, A + 1.4], foot_pitch=40), L=dict(foot=[15.6, -2.0, A]),
                 armR=[50, 25, 85], armL=[-50, 25, 85], speed=2), "hold"),
    ]
    fr = interpolate(K, 10)
    # ball (world): sits right (f0), right inside touch sends it left (f1), the left foot catches it (f3) and
    # cuts it forward (f4); it then runs ahead of the burst
    t1, t3, t4 = toe(fr[1]), toe(fr[3], "legL"), toe(fr[4], "legL")
    bw = {0: [t1[0] + 2.0, t1[1] + 0.6, 0.0], 1: [t1[0] + 0.6, t1[1] - 0.8, 0.0], 2: [t3[0] + 1.0, t3[1] + 3.0, 0.0],
          3: [t3[0] + 0.6, t3[1] + 0.8, 0.0], 4: [t4[0] + 0.8, t4[1] + 0.6, 0.0]}
    for f in range(5, 10):
        k = f - 4
        bw[f] = [bw[4][0] + 3.6 * k, bw[4][1] + 1.1 * k if k < 4 else bw[4][1] + 4.4, 0.0]
    for f, p in enumerate(fr):
        p["ball"] = [round(v, 2) for v in bw[f]]
    rl = hand_off_pelvis(fr)
    for f, n in ((2, 2), (3, 1), (5, 2), (6, 2), (7, 1)):
        fr[f]["trail"] = n
    write("phantom_step", fr, [80, 50, 40, 60, 40, 40, 50, 60, 70, 90], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[9],
          events={"touch_R": [1], "blink_L": 2, "touch_L": [3, 4], "blink_R": 5, "burst": 6},
          atlas={"note": "phantom double touch: the right inside sends the ball across (f1) and the body blinks "
                         "left leaving afterimages (f2), the left foot catches and cuts it forward (f3-4), the body "
                         "blinks back and bursts away with speed lines (f5-9). On mirrored rows the sideways root "
                         "motion is mirrored too: negate the right component of root_local_m there.",
                 "ball_owner": "anim"})


# ------------------------------------------------------------------ sombrero volley (flick over the head, turn, volley)
def sombrero_volley():
    n = 14
    yaws = [0, 0, 0, 0, -20, -60, -105, -150, -180, -180, -180, -180, -180, -180]
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.2, -2.2, A]),
                 armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (1, pose(pelvis=[0.6, 0, 7.4], lean=6, R=dict(foot=[2.6, 1.4, A + 0.4], foot_pitch=-20),
                 L=dict(foot=[1.0, -2.2, A]), armR=[-15, 35, 50], armL=[15, 35, 50], front=["legR"]), "inout"),
        (2, pose(pelvis=[0.6, 0, 7.6], lean=-6, R=dict(foot=[3.6, 1.2, A + 3.0], foot_pitch=-40),
                 L=dict(foot=[1.0, -2.2, A]), armR=[20, 50, 40], armL=[20, 55, 40], front=["legR"]), "out"),
        (3, pose(pelvis=[0.6, 0, 7.8], lean=-12, R=dict(foot=[2.6, 2.0, A + 1.4], foot_pitch=0),
                 L=dict(foot=[1.0, -2.2, A]), armR=[60, 60, 30], armL=[60, 60, 30]), "inout"),
        (4, pose(pelvis=[0.6, 0, 7.4], lean=4, R=dict(foot=[1.2, 2.4, A]), L=dict(foot=[0.2, -2.0, A + 1.4], foot_pitch=30),
                 armR=[20, 60, 40], armL=[-20, 60, 40]), "inout"),
        (8, pose(pelvis=[0.6, 0, 7.6], lean=8, R=dict(foot=[0.8, 2.4, A]), L=dict(foot=[0.6, -2.2, A]),
                 armR=[10, 40, 40], armL=[-10, 40, 40]), "inout"),
        (9, pose(pelvis=[0.6, 0, 7.4], lean=0, squash=0.08, R=dict(foot=[-2.6, 2.2, A + 3.6], foot_pitch=55, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.8, -2.2, A]), armR=[-60, 60, 30], armL=[80, 60, 30]), "snap"),
        (10, pose(pelvis=[0.6, 0, 7.6], lean=-10, roll=-12, R=dict(foot=[-4.0, 2.4, A + 4.6], foot_pitch=60, knee=[1, 0, -0.4]),
                  L=dict(foot=[0.8, -2.2, A]), armR=[-80, 70, 25], armL=[100, 65, 30]), "snap"),
        (11, pose(pelvis=[0.6, 0, 7.6], lean=-16, roll=-20, R=dict(foot=[5.0, 1.2, A + 4.4], foot_pitch=10),
                  L=dict(foot=[0.8, -2.2, A + 0.4]), armR=[40, 80, 25], armL=[-40, 90, 25], front=["legR"]), "out"),
        (12, pose(pelvis=[0.8, 0, 7.8], lean=-10, roll=-10, R=dict(foot=[6.2, 0.4, A + 6.4], foot_pitch=0),
                  L=dict(foot=[0.8, -2.2, A + 0.8], foot_pitch=30), armR=[50, 70, 25], armL=[-50, 80, 25], front=["legR"]), "inout"),
        (13, pose(pelvis=[1.2, 0, 7.8], lean=10, R=dict(foot=[3.0, 2.2, A]), L=dict(foot=[0.8, -2.2, A]),
                  armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, n)
    for p, y in zip(fr, yaws):
        p["yaw"] = y
    c = 11
    t2 = world_toe(fr[2])
    tc = world_toe(fr[c])
    hit = [tc[0] - 1.0, tc[1], max(0.0, tc[2] - 1.2)]          # facing back (yaw 180): 'ahead' is -x
    bw = [[t2[0] + 1.6, t2[1], 0.0], [t2[0] + 1.2, t2[1], 0.0], [t2[0] + 0.6, t2[1], max(0.0, t2[2] - 1.0)]]
    start = bw[-1]
    for f in range(3, c + 1):
        u = (f - 2) / (c - 2)
        bw.append([start[0] + (hit[0] - start[0]) * u, start[1] + (hit[1] - start[1]) * u,
                   start[2] * (1 - u) + hit[2] * u + 4 * 22 * u * (1 - u)])
    bw += [None] * (n - c - 1)
    to_yaw_frame(fr, bw)
    for f in (5, 6, 7):
        fr[f]["trail"] = 2
    fr[c]["burst"] = [fr[c]["ball"][0], fr[c]["ball"][1], fr[c]["ball"][2] + 2, 6]
    fr[c + 1]["burst"] = [fr[c]["ball"][0] + 4, fr[c]["ball"][1], fr[c]["ball"][2] + 3, 4]
    write("sombrero_volley", fr, [80, 70, 60, 70, 60, 60, 60, 60, 70, 80, 120, 40, 100, 140], loop=False,
          cheat=True, ball_solve=True, solver_no_mirror=True, ball_hidden_allow={d: 4 for d in R.DIRS}, holds=[13],
          events={"touch_R": [2], "flick": 2, "turn": 5, "apex": 6, "windup_peak": 10, "contact": c, "release": c},
          launch={"speed_mps": 26, "elev_deg": 8, "direction": "back the way the player came (body ends facing "
                                                               "dirs[(i+4)%8])"},
          atlas={"end_turn": 4,
                 "note": "sombrero + volley: the right toe scoops the ball up and back over the head (f2), the player "
                         "spins 180 with afterimages while it loops overhead (apex f6), then volleys it out of the air "
                         "before it lands (f11) with an impact burst. Use with the player's back to goal (a defender "
                         "behind it gets lobbed), or as a juggle-and-volley showpiece.",
                 "ball_owner": "anim until release"})


# ------------------------------------------------------------------ flip throw (handspring throw-in)
def flip_throw():
    UP = dict(armR=[175, 12, 30], armL=[175, 12, 30])
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=10, R=dict(foot=[-2.4, 2.0, A + 1.6], foot_pitch=40), L=dict(foot=[2.2, -2.0, A]), **UP), "inout"),
        (1, pose(pelvis=[2.4, 0, 8.4], lean=14, R=dict(foot=[4.8, 2.0, A]), L=dict(foot=[0.0, -2.0, A + 1.6], foot_pitch=40), **UP), "inout"),
        (2, pose(pelvis=[4.6, 0, 7.6], lean=40, R=dict(foot=[3.0, 2.0, A + 1.0], foot_pitch=40), L=dict(foot=[7.0, -2.0, A]),
                 armR=[130, 12, 10], armL=[130, 12, 10]), "in"),
        (3, pose(pelvis=[6.6, 0, 8.4], lean=95, R=dict(foot=[3.4, 2.0, A + 5.0], foot_pitch=60), L=dict(foot=[6.6, -2.0, A + 1.0]),
                 armR=[178, 10, 0], armL=[178, 10, 0]), "linear"),
        (4, pose(pelvis=[9.0, 0, 11.0], lean=150, R=dict(foot=[7.0, 2.0, A + 16.0], foot_pitch=60), L=dict(foot=[5.6, -2.0, A + 12.0]),
                 armR=[178, 10, 0], armL=[178, 10, 0]), "linear"),
        (5, pose(pelvis=[11.0, 0, 11.6], lean=210, R=dict(foot=[14.6, 2.0, A + 14.0], foot_pitch=60),
                 L=dict(foot=[13.0, -2.0, A + 16.0]), armR=[178, 10, 0], armL=[178, 10, 0]), "linear"),
        (6, pose(pelvis=[13.0, 0, 9.6], lean=280, R=dict(foot=[18.0, 2.0, A + 3.0], foot_pitch=20),
                 L=dict(foot=[17.4, -2.0, A + 5.0]), armR=[160, 20, 30], armL=[160, 20, 30]), "out"),
        (7, pose(pelvis=[14.6, 0, 6.6], lean=-30, squash=0.12, R=dict(foot=[17.4, 2.2, A]), L=dict(foot=[16.4, -2.2, A]),
                 armR=[200, 10, 60], armL=[200, 10, 60]), "snap"),
        (8, pose(pelvis=[15.4, 0, 7.6], lean=14, R=dict(foot=[17.4, 2.2, A]), L=dict(foot=[16.4, -2.2, A + 0.6], foot_pitch=30),
                 armR=[120, 12, 10], armL=[120, 12, 10]), "out"),
        (9, pose(pelvis=[15.8, 0, 7.8], lean=22, R=dict(foot=[17.4, 2.2, A]), L=dict(foot=[17.0, -2.2, A + 0.8], foot_pitch=30),
                 armR=[60, 20, 20], armL=[60, 20, 20]), "inout"),
        (11, pose(pelvis=[15.8, 0, 7.8], lean=10, R=dict(foot=[17.4, 2.2, A]), L=dict(foot=[16.2, -2.2, A]),
                  armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 12)
    for f in range(12):
        lean = fr[f]["lean"]
        fr[f]["lean"] = lean if lean <= 180 else lean - 360       # keep the rig's lean in -180..180
    rel = 8
    for f in range(rel + 1):
        h = hands(fr[f])
        fr[f]["ball"] = [round(h[0] + 0.8, 2), round(h[1], 2), round(max(0.0, h[2] - 2.2), 2)]
    for f in range(rel + 1, 12):
        fr[f].pop("ball", None)
    for f in (4, 5, 6):
        fr[f]["trail"] = 2
    for f in range(12):                      # inverted frames: the head is pasted upside-down too
        if abs(fr[f]["lean"]) > 120:
            fr[f]["head_flip"] = True
    fr[3]["dust"] = [[8.0, 0.0, 2.0]]
    fr[7]["dust"] = [[2.6, 2.6, 2.2], [2.0, -2.6, 2.0]]
    fr[rel]["burst"] = [fr[rel]["ball"][0] + 2, 0.0, fr[rel]["ball"][2] + 2, 5]
    rl = retarget_x(fr, [0.0] * 12)
    write("flip_throw", fr, [90, 80, 70, 60, 50, 50, 50, 70, 50, 90, 110, 150], loop=False, cheat=True,
          root_local_px=rl, holds=[11], ball_solve=True, solver_no_mirror=True, ball_hidden_allow={d: 3 for d in R.DIRS},
          events={"plant": 3, "flip": 4, "land": 7, "hand_contact": rel, "release": rel},
          launch={"speed_mps": 18, "elev_deg": 22},
          atlas={"note": "flip throw-in: runs up with the ball overhead, plants it on the turf (f3), handsprings "
                         "over it with afterimages (f4-6), lands arched back (f7) and whips the throw out (f8) with a "
                         "burst. 1 m of root motion: start it a metre behind the line.",
                 "ball_owner": "anim until release"})


# ------------------------------------------------------------------ scorpion clearance / save
def scorpion_clear():
    fall_end = json.load(open(os.path.join(ROOT, "moves", "fall.json")))["frames"][-1]
    K = [
        (0, pose(pelvis=[0, 0, 8.0], lean=16, R=dict(foot=[-2.6, 2.0, A + 1.6], foot_pitch=40), L=dict(foot=[2.4, -2.2, A]),
                 armR=[-40, 20, 85], armL=[40, 20, 85]), "inout"),
        (1, pose(pelvis=[1.6, 0, 6.8], lean=40, squash=0.1, R=dict(foot=[3.0, 2.0, A]), L=dict(foot=[-1.0, -2.2, A + 1.6], foot_pitch=40),
                 armR=[60, 25, 40], armL=[60, 25, 40]), "snap"),
        (2, pose(pelvis=[4.0, 0, 7.4], lean=70, R=dict(foot=[0.6, 2.0, A + 2.4], foot_pitch=60), L=dict(foot=[-0.4, -2.0, A + 4.4], foot_pitch=60),
                 armR=[130, 25, 10], armL=[130, 25, 10], speed=2), "out"),
        (3, pose(pelvis=[6.4, 0, 6.0], lean=86, R=dict(foot=[3.4, 1.6, A + 7.6], foot_pitch=-30, knee=[0, 0, -1]),
                 L=dict(foot=[3.0, -1.6, A + 6.8], foot_pitch=-30, knee=[0, 0, -1]), armR=[150, 20, 10], armL=[150, 20, 10]), "in"),
        (4, pose(pelvis=[7.6, 0, 5.2], lean=88, R=dict(foot=[8.4, 1.2, A + 11.6], foot_pitch=-60, knee=[0, 0, -1]),
                 L=dict(foot=[6.4, -1.4, A + 9.0], foot_pitch=-50, knee=[0, 0, -1]), armR=[165, 25, 5], armL=[165, 25, 5],
                 front=["legR"]), "snap"),
        (5, pose(pelvis=[8.0, 0, 4.8], lean=88, R=dict(foot=[11.2, 1.0, A + 11.0], foot_pitch=-80, knee=[0, 0, -1]),
                 L=dict(foot=[8.6, -1.4, A + 9.6], foot_pitch=-60, knee=[0, 0, -1]), armR=[168, 25, 5], armL=[168, 25, 5],
                 front=["legR"]), "out"),
        (6, pose(pelvis=[8.6, 0, 3.6], lean=88, R=dict(foot=[8.0, 1.4, A + 7.0], foot_pitch=-40),
                 L=dict(foot=[6.6, -1.6, A + 6.0], foot_pitch=-40), armR=[150, 45, 30], armL=[150, 45, 30]), "in"),
        (7, pose(pelvis=[9.6, 0, 2.6], lean=90, squash=0.1, R=dict(foot=[3.4, 2.2, A + 2.6], foot_pitch=80),
                 L=dict(foot=[3.0, -2.2, A + 3.0], foot_pitch=80), armR=[150, 55, 30], armL=[150, 55, 30]), "out"),
        (9, pose(pelvis=[10.8, 0, 2.4], lean=90, R=dict(foot=[10.8 - 8.6, 2.4, A + 0.2], foot_pitch=88),
                 L=dict(foot=[10.8 - 8.4, -2.4, A + 0.2], foot_pitch=88), armR=list(fall_end["armR"]),
                 armL=list(fall_end["armL"])), "hold"),
    ]
    fr = interpolate(K, 10)
    c = 5
    t = toe(fr[c])
    hit = [t[0] + 0.6, t[1], max(0.0, t[2] - 1.0)]
    for f in range(10):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(hit[0] + 4.0 * k, 2), round(hit[1], 2), round(hit[2] + 0.5 * k, 2)]
        else:
            fr[f].pop("ball", None)
    fr[3]["trail"] = 1
    fr[4]["trail"] = 2
    fr[c]["burst"] = [hit[0], hit[1], hit[2] + 2, 6]
    fr[7]["dust"] = [[13.0, 0.0, 2.4], [8.0, 2.8, 1.8], [8.0, -2.8, 1.8]]
    wx = [p["pelvis"][0] for p in fr]
    rl = retarget_x(fr, [x * 5.4 / wx[-1] for x in wx])          # ends on fall's last frame -> chain get_up
    write("scorpion_clear", fr, [70, 70, 60, 60, 50, 50, 80, 100, 140, 200], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[9],
          events={"takeoff": 2, "curl": 3, "contact": c, "release": c, "land": 7},
          launch={"speed_mps": 18, "elev_deg": 35, "save": {"speed_mps": 12, "elev_deg": 55}},
          atlas={"note": "scorpion kick: dives forward under a dropping ball, the heels whip up over the back "
                         "(f3-4, afterimages) and strike it (f5) with an impact burst, belly landing (f7), ends "
                         "face-down = get_up's first frame. A clearance (launch) or a desperate save on the line "
                         "(launch.save). Align the engine's ball with ball[0..5].", "ball_owner": "anim until release",
                 "chain": "get_up"})


# ------------------------------------------------------------------ celebration: knee slide into a hero pose
def cel_slide_pose():
    KNEE = dict(R=dict(foot=[-3.6, 2.4, A + 0.4], foot_pitch=80, knee=[1, 0, -0.9]),
                L=dict(foot=[-3.4, -2.4, A + 0.4], foot_pitch=80, knee=[1, 0, -0.9]))
    K = [
        (0, pose(pelvis=[0, 0, 8.4], lean=20, R=dict(foot=[-3.0, 2.0, A + 1.8], foot_pitch=45), L=dict(foot=[2.8, -2.2, A]),
                 armR=[45, 20, 85], armL=[-45, 20, 85], speed=1), "inout"),
        (1, pose(pelvis=[0, 0, 8.4], lean=20, R=dict(foot=[3.0, 2.0, A]), L=dict(foot=[-3.0, -2.2, A + 1.8], foot_pitch=45),
                 armR=[-45, 20, 85], armL=[45, 20, 85], speed=1), "in"),
        (2, pose(pelvis=[0, 0, 6.0], lean=0, **KNEE, armR=[40, 70, 20], armL=[40, 70, 20]), "out"),
        (3, pose(pelvis=[0, 0, 4.8], lean=-24, **KNEE, armR=[60, 100, 10], armL=[60, 100, 10]), "inout"),
        (7, pose(pelvis=[0, 0, 4.6], lean=-34, **KNEE, armR=[80, 110, 10], armL=[80, 110, 10]), "inout"),
        (8, pose(pelvis=[0, 0, 4.6], lean=-20, **KNEE, armR=[30, 80, 60], armL=[30, 80, 60]), "snap"),
        (9, pose(pelvis=[0, 0, 7.0], lean=6, R=dict(foot=[1.6, 2.6, A]), L=dict(foot=[-1.6, -2.6, A + 0.8], foot_pitch=40),
                 armR=[90, 30, 40], armL=[20, 60, 120]), "snap"),
        (10, pose(pelvis=[0, 0, 8.0], lean=-6, R=dict(foot=[1.2, 3.0, A]), L=dict(foot=[-1.0, -3.0, A]),
                  armR=[178, 20, 0], armL=[-20, 50, 130]), "out"),
        (11, pose(pelvis=[0, 0, 8.0], lean=-8, R=dict(foot=[1.2, 3.0, A]), L=dict(foot=[-1.0, -3.0, A]),
                  armR=[176, 15, 0], armL=[-20, 50, 130]), "linear"),
        (12, pose(pelvis=[0, 0, 7.9], lean=-6, R=dict(foot=[1.2, 3.0, A]), L=dict(foot=[-1.0, -3.0, A]),
                  armR=[178, 18, 0], armL=[-20, 50, 130]), "linear"),
        (13, pose(pelvis=[0, 0, 8.0], lean=-7, R=dict(foot=[1.2, 3.0, A]), L=dict(foot=[-1.0, -3.0, A]),
                  armR=[177, 16, 0], armL=[-20, 50, 130]), "hold"),
    ]
    fr = interpolate(K, 14)
    for f in range(3, 8):
        fr[f]["dust"] = [[-2.0 - 2.4 * (f - 3), 3.2, 1.6 + 0.3 * (f % 2)], [-2.0 - 2.4 * (f - 3), -3.2, 1.6 + 0.3 * ((f + 1) % 2)],
                         [-6.0 - 2.4 * (f - 3), 0.0, 2.2]]
    for f in range(3, 8):                        # arms pump and the body rocks while it slides
        sg = 1 if f % 2 else -1
        fr[f]["roll"] = 7 * sg
        fr[f]["armR"][0] += 14 * sg
        fr[f]["armL"][0] -= 14 * sg
    for f in (3, 4, 5):
        fr[f]["trail"] = 1
    w = R.skeleton(fr[10], 0.0)["armR"]["wr"]
    fr[10]["burst"] = [round(w[0], 2), round(w[1], 2), round(w[2] + 1, 2), 7]
    fr[11]["burst"] = [round(w[0], 2), round(w[1], 2), round(w[2] + 1, 2), 4]
    fr[12]["glint"] = 2
    fr[13]["glint"] = 1
    write("cel_slide_pose", fr, [70, 70, 80, 90, 90, 100, 110, 130, 90, 60, 90, 120, 160, 400], loop=False, cheat=True,
          root_m=[0.3, 0.3, 0.45, 0.6, 0.5, 0.4, 0.25, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], holds=[11, 12, 13],
          events={"drop": 2, "slide": 3, "stop": 8, "pose": 10},
          atlas={"note": "celebration: sprint, drop onto the knees and slide (2.9 m, spray + afterimages), snap "
                         "up into a hero pose, right fist to the sky with a starburst (f10), hand on the hip, eye "
                         "glint (f12-13). Hold the last frame as long as the celebration lasts."})


if __name__ == "__main__":
    for fn in (tornado_volley, power_charge_shot, phantom_step, sombrero_volley, flip_throw, scorpion_clear,
               cel_slide_pose):
        fn()
    print("batch J moves written:", " ".join(MOVES))
