#!/usr/bin/env python3
"""Batch I authoring (audit batch C): showboat skills, acrobatic finishes, fake shot, Zone awakening, solo charge.

    python3 author_i.py && python3 build3.py <moves> && python3 qa3.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, gait, write, ANKLE as A  # noqa: E402
from author_b import to_local, interp_world, wk  # noqa: E402
from author_d import rot  # noqa: E402
from author_h import retarget_x, hand_off_pelvis  # noqa: E402
import author_c as C  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = ["rainbow_flick", "roulette", "bicycle_kick", "backheel_pass", "fake_shot", "zone_awaken", "solo_charge"]


def sk(p):
    return R.skeleton(p, 0.0)


def toe(p, leg="legR"):
    return sk(p)[leg]["toe"]


def at_toe(p, leg="legR", fwd=1.0, side=0.0):
    t = toe(p, leg)
    return [round(t[0] + fwd, 2), round(t[1] + side, 2), round(max(0.0, t[2] - 0.6), 2)]


# ------------------------------------------------------------------ rainbow flick (12)
def rainbow_flick():
    K = [
        (0, pose(pelvis=[0, 0, 8.0], lean=12, R=dict(foot=[0.6, 2.2, A]), L=dict(foot=[0.2, -2.2, A]),
                 armR=[-10, 20, 50], armL=[10, 20, 50]), "inout"),
        (1, pose(pelvis=[1.0, 0, 7.6], lean=10, R=dict(foot=[3.6, 1.2, A + 0.8], foot_pitch=-10),
                 L=dict(foot=[1.0, -2.2, A]), armR=[-20, 30, 50], armL=[20, 30, 50]), "inout"),
        (2, pose(pelvis=[1.4, 0, 7.6], lean=6, R=dict(foot=[4.2, 0.6, A + 1.2], foot_pitch=-20),
                 L=dict(foot=[2.6, -1.4, A]), armR=[-25, 35, 50], armL=[25, 40, 50], front=["legR"]), "out"),
        (3, pose(pelvis=[2.2, 0, 7.4], lean=8, squash=0.06, R=dict(foot=[2.6, 0.2, A + 0.6], foot_pitch=-10),
                 L=dict(foot=[2.6, -1.4, A]), armR=[-20, 40, 50], armL=[20, 45, 50]), "inout"),
        (4, pose(pelvis=[3.0, 0, 7.8], lean=18, R=dict(foot=[0.6, 0.6, A + 4.6], foot_pitch=-60, knee=[-1, 0, -0.2]),
                 L=dict(foot=[3.0, -1.4, A]), armR=[40, 55, 30], armL=[-40, 55, 30], front=["legR"]), "snap"),
        (5, pose(pelvis=[3.4, 0, 8.4], lean=14, R=dict(foot=[0.6, 1.2, A + 6.4], foot_pitch=-40, knee=[-1, 0, -0.2]),
                 L=dict(foot=[3.4, -1.4, A + 0.6], foot_pitch=30), armR=[50, 70, 25], armL=[-50, 70, 25]), "inout"),
        (7, pose(pelvis=[6.6, 0, 8.6], lean=20, R=dict(foot=[8.6, 2.0, A + 2.4], foot_pitch=20),
                 L=dict(foot=[4.2, -2.0, A + 1.6], foot_pitch=40), armR=[-50, 30, 80], armL=[50, 30, 80], speed=1), "inout"),
        (9, pose(pelvis=[10.8, 0, 8.4], lean=20, R=dict(foot=[9.4, 2.0, A + 1.6], foot_pitch=40),
                 L=dict(foot=[13.0, -2.0, A]), armR=[50, 30, 80], armL=[-50, 30, 80], speed=1), "inout"),
        (11, pose(pelvis=[14.6, 0, 8.0], lean=14, R=dict(foot=[17.0, 1.8, A + 0.6], foot_pitch=-10),
                  L=dict(foot=[14.4, -2.2, A]), armR=[-20, 25, 60], armL=[20, 25, 60], front=["legR"]), "hold"),
    ]
    fr = interpolate(K, 12)
    # ball (world, start-frame axes): rolled back up the calf by the sole (f2), heel-flicked up (f4), arcs over
    # the head and lands in stride ahead (f11)
    t2 = toe(fr[2])
    hl = sk(fr[4])["legR"]["heel"]
    t11 = toe(fr[11])
    bw = {0: [6.0, 1.2, 0.0], 1: [5.4, 1.0, 0.0], 2: [t2[0] + 0.8, t2[1], 0.0], 3: [2.4, -0.2, 0.0],
          4: [hl[0] - 0.2, hl[1], max(0.0, hl[2] - 1.0)]}
    apex_x, land_x = 5.0, t11[0] + 1.0
    for f in range(5, 11):
        u = (f - 4) / 6.0
        x = bw[4][0] + (land_x - bw[4][0]) * u
        z = bw[4][2] * (1 - u) + 4 * 26 * u * (1 - u)
        bw[f] = [x, 0.4 + (t11[1] - 0.4) * u, max(0.0, z)]
    bw[11] = [land_x, t11[1], 0.0]
    for f, p in enumerate(fr):
        p["ball"] = [round(v, 2) for v in bw[f]]
    wx = [p["pelvis"][0] for p in fr]
    rl = retarget_x(fr, [0.0] * 12)
    fr[4]["dust"] = [[0.0, -1.6, 1.2]]
    write("rainbow_flick", fr, [80, 70, 80, 70, 50, 70, 70, 70, 70, 80, 80, 110], loop=False, cheat=True,
          ball_solve=True, ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[11],
          events={"touch_R": [2, 11], "flick": 4, "apex": 7},
          atlas={"note": "rainbow flick: the right sole rolls the ball back (f2) onto the heel, the heel flicks it up "
                         "behind (f4), it loops over the head (apex f7) while the player bursts forward and takes it "
                         "in stride (f11). Engine moves the player 0.9 m (root_local_m). Over a defender: the ball "
                         "is at its highest above the defender at f7.", "ball_owner": "anim"})


# ------------------------------------------------------------------ roulette (360 drag-spin)
def roulette():
    yaws = [0, 0, -15, -50, -95, -140, -185, -230, -275, -320, -350, -360]
    W = [
        wk(0, pel=[0, 0, 7.9], yaw=0, R=[0.6, 2.2, A], L=[0.4, -2.2, A], lean=12, armR=[-10, 20, 50], armL=[10, 20, 50]),
        wk(1, pel=[1.0, 0, 7.6], yaw=0, R=[3.8, 1.4, A + 1.6, -20], L=[1.0, -2.2, A], lean=8, armR=[-20, 35, 50], armL=[20, 35, 50]),
        wk(2, pel=[1.6, 0, 7.6], yaw=-15, R=[4.4, 1.0, A + 1.2, -20], L=[1.6, -2.2, A], lean=6, armR=[-10, 50, 40], armL=[10, 50, 40]),
        wk(3, pel=[2.2, 0.2, 7.4], yaw=-50, R=[4.6, 1.6, A + 0.6], L=[1.6, -2.2, A + 1.2, 30], lean=8, roll=-6,
           armR=[0, 70, 30], armL=[0, 70, 30]),
        wk(4, pel=[2.8, 0.4, 7.6], yaw=-95, R=[4.6, 1.6, A], L=[2.2, 1.8, A + 1.6, 30], lean=8, roll=-8,
           armR=[0, 80, 30], armL=[0, 80, 30], speed=1),
        wk(5, pel=[3.4, 0.4, 7.6], yaw=-140, R=[4.6, 1.6, A + 0.8, 30], L=[3.0, 3.2, A], lean=8, roll=-8,
           armR=[0, 80, 30], armL=[0, 80, 30], speed=1),
        wk(6, pel=[4.0, 0.4, 7.4], yaw=-185, R=[4.6, -0.6, A + 1.6, 20], L=[3.0, 3.2, A], lean=8, roll=-8,
           armR=[0, 75, 30], armL=[0, 75, 30], speed=1),
        wk(7, pel=[4.6, 0.2, 7.6], yaw=-230, R=[5.8, -1.4, A], L=[3.6, 3.0, A + 1.2, -20], lean=6, roll=-6,
           armR=[0, 70, 30], armL=[0, 70, 30], speed=1),
        wk(8, pel=[5.2, 0.0, 7.6], yaw=-275, R=[5.8, -1.4, A], L=[6.6, 1.6, A + 0.8], lean=6, roll=-4,
           armR=[0, 60, 30], armL=[0, 60, 30]),
        wk(9, pel=[5.8, 0.0, 7.6], yaw=-320, R=[5.8, -1.4, A + 1.4, 30], L=[6.6, 1.6, A], lean=10,
           armR=[-10, 45, 40], armL=[10, 45, 40]),
        wk(11, pel=[7.4, 0.0, 7.9], yaw=-360, R=[8.6, 2.2, A], L=[6.4, -2.2, A + 1.2, 30], lean=12,
           armR=[-30, 20, 70], armL=[30, 20, 70]),
    ]
    raw = interp_world(W, 12)
    for w, y in zip(raw, yaws):
        w["yaw"] = y
    fr, rl = to_local(raw)
    pels = [w["pel"] for w in raw]
    # ball: under the right sole (f2) then dragged round and under the left sole (f7); otherwise it rolls on ahead
    path_w = []
    for f in range(12):
        path_w.append([pels[f][0] + 3.2, 0.8])        # the ball stays just ahead; the body spins round it
    for f, p in enumerate(fr):
        a = math.radians(yaws[f])
        lx, ly = rot(path_w[f][0] - pels[f][0], path_w[f][1] - pels[f][1], -yaws[f])
        p["ball"] = [round(lx, 2), round(ly, 2), 0.0]
    fr[2]["ball"] = at_toe(fr[2], "legR", fwd=0.6)
    fr[7]["ball"] = at_toe(fr[7], "legL", fwd=0.6)
    fr[2]["front"] = ["legR"]
    fr[7]["front"] = ["legL"]
    write("roulette", fr, [80, 70, 70, 55, 55, 55, 55, 55, 60, 70, 80, 100], loop=False, ball_solve=True,
          solver_no_mirror=True, ball_hidden_allow={"N": 3, "NE": 2, "NW": 2, "E": 2, "W": 2, "SE": 2, "SW": 2, "S": 2},
          root_local_px=rl, holds=[11],
          events={"touch_R": [2], "spin": 4, "touch_L": [7]},
          atlas={"end_turn": 0, "note": "roulette / Marseille turn: right sole stops and drags the ball (f2), "
                                        "full 360 spin round it (f3-9), left sole drags it on (f7) and the player "
                                        "carries on in the same direction. Defender-proof: the body is always "
                                        "between the ball and the defender's side.", "ball_owner": "anim"})


# ------------------------------------------------------------------ bicycle kick (12)
def bicycle_kick():
    K = [
        (0, pose(pelvis=[0, 0, 8.0], lean=4, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.6, -2.2, A]),
                 armR=[10, 30, 50], armL=[10, 30, 50]), "inout"),
        (1, pose(pelvis=[-0.4, 0, 6.6], lean=0, squash=0.14, R=dict(foot=[0.2, 2.2, A]), L=dict(foot=[0.6, -2.2, A]),
                 armR=[-30, 40, 50], armL=[-30, 40, 50]), "snap"),
        (2, pose(pelvis=[-0.8, 0, 9.4], lean=-30, R=dict(foot=[0.0, 2.2, A + 1.4], foot_pitch=30),
                 L=dict(foot=[2.6, -2.2, A + 4.6], foot_pitch=-20), armR=[40, 80, 30], armL=[40, 80, 30]), "out"),
        (3, pose(pelvis=[-1.2, 0, 11.2], lean=-60, R=dict(foot=[-0.6, 2.0, A + 3.0], foot_pitch=40),
                 L=dict(foot=[1.0, -2.0, A + 12.0], foot_pitch=-30), armR=[60, 100, 20], armL=[60, 100, 20]), "inout"),
        (4, pose(pelvis=[-1.4, 0, 11.8], lean=-85, R=dict(foot=[-1.6, 2.0, A + 6.0], foot_pitch=40, knee=[-1, 0, 0.6]),
                 L=dict(foot=[-0.4, -2.0, A + 14.0], foot_pitch=-30), armR=[70, 110, 10], armL=[70, 110, 10]), "snap"),
        (5, pose(pelvis=[-1.4, 0, 11.6], lean=-100, R=dict(foot=[-1.4, 1.8, A + 15.0], foot_pitch=-40),
                 L=dict(foot=[0.4, -2.0, A + 9.0], foot_pitch=-10), armR=[80, 115, 10], armL=[80, 115, 10],
                 front=["legR"], ghosts=[dict(foot=[-1.8, 2.0, A + 9.0], foot_pitch=40)]), "out"),
        (6, pose(pelvis=[-1.4, 0, 10.6], lean=-105, R=dict(foot=[-3.0, 1.8, A + 16.0], foot_pitch=-50),
                 L=dict(foot=[1.0, -2.0, A + 6.0]), armR=[90, 115, 10], armL=[90, 115, 10], front=["legR"]), "in"),
        (7, pose(pelvis=[-1.2, 0, 7.4], lean=-95, R=dict(foot=[0.6, 1.8, A + 10.0], foot_pitch=-20),
                 L=dict(foot=[2.6, -2.0, A + 5.0]), armR=[110, 100, 10], armL=[110, 100, 10]), "in"),
        (8, pose(pelvis=[-1.0, 0, 3.4], lean=-80, squash=0.1, R=dict(foot=[4.0, 1.8, A + 4.0], foot_pitch=-10),
                 L=dict(foot=[4.6, -2.0, A + 3.0]), armR=[120, 90, 30], armL=[120, 90, 30],
                 dust=[[-5.0, 0.0, 2.6], [-1.0, 3.6, 1.8], [-1.0, -3.6, 1.8]]), "out"),
        (9, pose(pelvis=[-1.0, 0, 2.4], lean=-76, R=dict(foot=[5.6, 1.8, A + 1.0]), L=dict(foot=[5.4, -2.0, A + 0.8]),
                 armR=[130, 80, 40], armL=[130, 80, 40]), "inout"),
        (11, pose(pelvis=[-0.8, 0, 2.6], lean=-50, R=dict(foot=[5.4, 2.0, A], knee=[1, 0, 0.8]),
                  L=dict(foot=[5.6, -2.0, A], knee=[1, 0, 0.8]), armR=[-30, 40, 10], armL=[-30, 40, 10]), "hold"),
    ]
    fr = interpolate(K, 12)
    c = 6
    hit = at_toe(fr[c], fwd=-0.6)
    hit[2] = round(toe(fr[c])[2] - 1.0, 2)
    for f in range(12):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(hit[0] + 3.0 * k, 2), hit[1], round(hit[2] + 0.4 * k - 0.05 * k * k, 2)]
        else:
            fr[f].pop("ball", None)
    write("bicycle_kick", fr, [80, 90, 60, 60, 60, 50, 50, 70, 70, 110, 120, 150], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, holds=[11],
          events={"takeoff": 2, "scissor": 4, "smear": 5, "contact": c, "release": c, "land": 8},
          launch={"speed_mps": 24, "elev_deg": -5, "direction": "backwards over the head (opposite to the row's facing)"},
          atlas={"note": "bicycle / overhead kick: back to goal, spring (f1-2), the left leg swings up first, the body "
                         "goes horizontal, the right foot scissors through the ball above the head (f6) sending it "
                         "BACKWARDS (shoot with the player facing away from goal), land on the back with dust (f8), "
                         "sit up (f11; chain get_up or play the reverse of f8-11). Also scorpion/scissor volleys.",
                 "ball_owner": "anim until release"})


# ------------------------------------------------------------------ backheel pass (8)
def backheel_pass():
    K = [
        (0, pose(pelvis=[-1.2, 0, 8.0], lean=10, R=dict(foot=[-2.4, 2.1, A + 1.0], foot_pitch=30),
                 L=dict(foot=[0.2, -2.2, A]), armR=[-20, 20, 60], armL=[20, 20, 60]), "inout"),
        (1, pose(pelvis=[0.0, 0, 7.8], lean=8, R=dict(foot=[1.8, 1.8, A + 1.2], foot_pitch=-10),
                 L=dict(foot=[1.0, -2.2, A]), armR=[10, 20, 50], armL=[-10, 20, 50]), "inout"),
        (2, pose(pelvis=[0.6, 0, 7.8], lean=6, R=dict(foot=[4.4, 1.6, A + 2.0], foot_pitch=-20),
                 L=dict(foot=[1.0, -2.2, A]), armR=[20, 25, 50], armL=[-20, 25, 50], front=["legR"]), "inout"),
        (3, pose(pelvis=[0.6, 0, 7.6], lean=10, R=dict(foot=[1.2, 1.4, A + 0.8], foot_pitch=10),
                 L=dict(foot=[1.0, -2.2, A]), armR=[-10, 25, 50], armL=[10, 25, 50], front=["legR"]), "snap"),
        (4, pose(pelvis=[0.6, 0, 7.8], lean=14, R=dict(foot=[-2.0, 1.4, A + 2.0], foot_pitch=-30, knee=[1, 0, 0.6]),
                 L=dict(foot=[1.0, -2.2, A]), armR=[-25, 30, 50], armL=[25, 30, 50], front=["legR"]), "out"),
        (5, pose(pelvis=[0.6, 0, 7.8], lean=12, R=dict(foot=[-1.0, 1.8, A + 1.6], foot_pitch=-20),
                 L=dict(foot=[1.0, -2.2, A]), armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (7, pose(pelvis=[1.4, 0, 8.0], lean=10, R=dict(foot=[2.6, 2.2, A]), L=dict(foot=[1.0, -2.2, A + 0.8], foot_pitch=30),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    c = 3
    hl = sk(fr[c])["legR"]["heel"]
    ball = [round(hl[0] - 1.6, 2), round(hl[1], 2), 0.0]
    for f in range(8):
        if f <= c:
            fr[f]["ball"] = list(ball) if f >= 2 else [round(ball[0] + 2.0 - 1.0 * f, 2), ball[1], 0.0]
        else:
            fr[f].pop("ball", None)
    # f2: the foot steps over the ball (ball under the swing), f3 the heel strikes back into it
    write("backheel_pass", fr, [80, 80, 80, 50, 80, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, holds=[7],
          events={"step_over": 2, "heel_contact": c, "release": c},
          launch={"speed_mps": 12, "elev_deg": 0, "direction": "backwards (opposite to the row's facing)"},
          atlas={"note": "backheel / no-look pass: the right foot steps over the ball (f2) and the heel jabs back into "
                         "it (f3, heel_contact = the engine's contact frame); the ball goes BACKWARDS while the "
                         "player keeps looking forward.", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ fake shot (10)
def fake_shot():
    P = C.PLANT
    K = C.approach(-2.6) + [
        (1, pose(pelvis=[-1.8, 0, 8.0], lean=14, twist=4, R=dict(foot=[-5.4, 2.0, A + 2.6], foot_pitch=50),
                 L=dict(foot=[P[0] - 0.2, P[1], A + 0.5]), armR=[-50, 30, 70], armL=[55, 30, 70]), "in"),
        (2, pose(pelvis=[-1.0, 0, 6.9], lean=10, twist=-8, squash=0.15, R=dict(foot=[-5.6, 2.0, A + 3.2], foot_pitch=55),
                 L=dict(foot=[P[0], P[1], A]), armR=[-60, 40, 50], armL=[65, 50, 60]), "out"),
        (3, pose(pelvis=[-0.6, 0, 7.6], lean=-11, twist=-32, roll=-8, R=dict(foot=[-7.4, 1.9, A + 4.4], foot_pitch=60,
                 knee=[1, 0, -0.4]), L=dict(foot=[P[0], P[1], A]), armR=[-95, 50, 25], armL=[115, 40, 40]), "snap"),
        (4, pose(pelvis=[0.0, 0, 7.4], lean=6, twist=-4, R=dict(foot=[2.6, 1.6, A + 3.0], foot_pitch=10),
                 L=dict(foot=[P[0], P[1], A]), armR=[-20, 55, 35], armL=[30, 60, 35]), "out"),
        (5, pose(pelvis=[0.4, -0.4, 7.2], lean=12, twist=-10, roll=-8, R=dict(foot=[4.4, 1.4, A + 1.2], foot_pitch=0,
                 foot_yaw=-70), L=dict(foot=[P[0], P[1], A]), armR=[20, 60, 35], armL=[-20, 65, 35], front=["legR"]), "snap"),
        (6, pose(pelvis=[0.8, -1.6, 7.0], lean=10, twist=-20, roll=-16, R=dict(foot=[4.0, -1.4, A + 0.6], foot_yaw=-80),
                 L=dict(foot=[P[0], P[1], A + 0.6], foot_pitch=30), armR=[30, 70, 30], armL=[-30, 75, 30], front=["legR"]), "out"),
        (7, pose(pelvis=[2.0, -3.4, 7.4], lean=16, twist=-14, roll=-10, R=dict(foot=[4.6, -2.0, A]),
                 L=dict(foot=[1.6, -5.4, A + 1.6], foot_pitch=30), armR=[-30, 40, 70], armL=[30, 40, 70], speed=1), "inout"),
        (9, pose(pelvis=[4.4, -5.6, 8.0], lean=18, R=dict(foot=[3.8, -3.6, A + 1.4], foot_pitch=40),
                 L=dict(foot=[6.4, -7.4, A]), armR=[40, 25, 80], armL=[-40, 25, 80], speed=1), "hold"),
    ]
    fr = interpolate(K, 10)
    for f in range(1, 6):
        fr[f].setdefault("front", ["legR"])
    c = 6
    t5 = toe(fr[5])
    spot = [t5[0] + 0.4, t5[1] - 1.4]          # the ball rests where the 'shot' would hit it
    tc = toe(fr[c])
    for f in range(10):
        if f < c:
            fr[f]["ball"] = [round(spot[0], 2), round(spot[1], 2), 0.0]
        elif f == c:
            fr[f]["ball"] = [round(tc[0] + 0.6, 2), round(tc[1] - 1.2, 2), 0.0]
        else:
            k = f - c
            b6 = fr[c]["ball"]
            fr[f]["ball"] = [round(b6[0] + 2.4 * k, 2), round(b6[1] - 2.6 * k, 2), 0.0]
    rlx = retarget_x(fr, [p["pelvis"][0] if i < 6 else fr[5]["pelvis"][0] for i, p in enumerate(fr)])
    rly = hand_off_pelvis(fr, axes=(1,))
    rl = [[a[0], b[1]] for a, b in zip(rlx, rly)]
    write("fake_shot", fr, [70, 70, 90, 110, 70, 60, 70, 70, 80, 110], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[9],
          events={"plant": 2, "windup_peak": 3, "fake": 5, "touch_R": [c], "burst": 7},
          atlas={"note": "fake shot (dummy): full power-shot wind-up (f3), the leg checks over the ball instead of "
                         "striking (f5), the inside of the right foot chops it across to the left (f6) and the player "
                         "bursts after it. Pair with the defender's crossed_stumble / block-dive. No launch: the ball "
                         "stays in the anim.", "ball_owner": "anim"})


# ------------------------------------------------------------------ zone awakening (10)
def zone_awaken():
    K = [
        (0, pose(pelvis=[0, 0, 7.9], lean=8, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "inout"),
        (1, pose(pelvis=[0, 0, 7.0], lean=24, squash=0.08, R=dict(foot=[0.4, 3.0, A]), L=dict(foot=[0.4, -3.0, A]),
                 armR=[-10, 30, 110], armL=[-10, 30, 110]), "in"),
        (2, pose(pelvis=[0, 0, 6.4], lean=30, squash=0.14, R=dict(foot=[0.4, 3.2, A]), L=dict(foot=[0.4, -3.2, A]),
                 armR=[-20, 25, 125], armL=[-20, 25, 125]), "snap"),
        (3, pose(pelvis=[0, 0, 8.6], lean=-14, R=dict(foot=[0.4, 3.4, A + 0.6], foot_pitch=30),
                 L=dict(foot=[0.4, -3.4, A + 0.6], foot_pitch=30), armR=[30, 120, 10], armL=[30, 120, 10],
                 dust=[[0.0, 5.0, 2.0], [0.0, -5.0, 2.0], [3.0, 0.0, 1.8], [-3.0, 0.0, 1.8]]), "out"),
        (4, pose(pelvis=[0, 0, 8.4], lean=-18, roll=2, R=dict(foot=[0.4, 3.4, A]), L=dict(foot=[0.4, -3.4, A]),
                 armR=[35, 130, 5], armL=[35, 130, 5], dust=[[0.0, 6.2, 2.4], [0.0, -6.2, 2.4], [4.2, 0.0, 2.0], [-4.2, 0.0, 2.0]]), "linear"),
        (5, pose(pelvis=[0, 0, 8.2], lean=-16, roll=-2, R=dict(foot=[0.4, 3.4, A]), L=dict(foot=[0.4, -3.4, A]),
                 armR=[30, 125, 15], armL=[30, 125, 15]), "linear"),
        (6, pose(pelvis=[0, 0, 8.4], lean=-18, roll=2, R=dict(foot=[0.4, 3.4, A]), L=dict(foot=[0.4, -3.4, A]),
                 armR=[35, 130, 5], armL=[35, 130, 5]), "inout"),
        (8, pose(pelvis=[0, 0, 7.2], lean=18, R=dict(foot=[0.6, 2.8, A]), L=dict(foot=[0.2, -2.8, A]),
                 armR=[-15, 35, 90], armL=[-15, 35, 90]), "inout"),
        (9, pose(pelvis=[0, 0, 7.4], lean=16, R=dict(foot=[0.6, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                 armR=[-10, 30, 80], armL=[-10, 30, 80]), "hold"),
    ]
    fr = interpolate(K, 10)
    for f, g in ((3, 2), (4, 2), (5, 1), (6, 2), (7, 1)):
        fr[f]["glint"] = g
    write("zone_awaken", fr, [100, 90, 140, 60, 100, 100, 100, 100, 110, 140], loop=False, holds=[9],
          events={"charge": 1, "awaken": 3, "roar": 4, "settle": 8},
          atlas={"note": "entering the Zone: coil with clenched fists (f1-2), explode upright with the arms flung "
                         "wide, a shock-ring of dust and a burning glint at the eyes (f3), roar with a shiver "
                         "(f4-6), drop into a predatory ready stance (f8-9). Draw the type aura over it as usual."})


# ------------------------------------------------------------------ solo charge (head-down dribble sprint, loop)
def solo_charge():
    n = 10
    d = 5.0
    fr = gait(n, d, 2, 5.4, 8.4, 26, 66, 92, bob=1.1, sq=0.08, twist=12, push_pitch=45)
    t = fr[9]["R"]
    t["foot"] = [round(t["foot"][0], 3), 2.9, A + 0.5]
    t["foot_pitch"] = 25
    t["foot_yaw"] = 10
    fr[9]["front"] = ["legR"]
    fr[8]["front"] = ["legR"]
    tt = toe(fr[9])
    b9 = tt[0] + 1.6
    for f, p in enumerate(fr):
        p["speed"] = 2
        lead = 0.0 if f == 9 else 8.0 * math.sin(math.pi * (f + 1) / 10.0)
        p["ball"] = [round(b9 + lead, 2), 4.3, 0.0]
    write("solo_charge", fr, [60] * n, loop=True, cycle="distance", body_travel_px_per_frame=d, events={"touch_R": [9]},
          ball_solve=True,
          atlas={"note": "lone forward's charge at goal (loop): head down, sprint lean with speed lines, big "
                         "knock-on touch every cycle (f9) and the ball runs up to half a metre ahead. Use for 'solo' "
                         "runs and breakaways.", "ball_owner": "anim"})


if __name__ == "__main__":
    for fn in (rainbow_flick, roulette, bicycle_kick, backheel_pass, fake_shot, zone_awaken, solo_charge):
        fn()
    print("batch I moves written:", " ".join(MOVES))
