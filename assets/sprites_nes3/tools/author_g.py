#!/usr/bin/env python3
"""Batch G authoring (audit batch A): reactions, burst, injury, keeper punt, thigh trap, clearance, star block.

    python3 author_g.py && python3 build3.py <moves> && python3 qa3.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, gait, write, ANKLE as A  # noqa: E402
import rig3 as R  # noqa: E402
import author_c as C  # noqa: E402
from author_e import gloves, ball_at_hands, HOLD, READY_ARMS, ALLOW_HOLD  # noqa: E402

MOVES = ["whiff_lunge", "dash_burst", "injured_down", "limp", "gk_punt", "thigh_trap", "clearance", "gk_star_block"]


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


# ------------------------------------------------------------------ whiff lunge (beaten defender misses)
def whiff_lunge():
    K = [
        (0, pose(pelvis=[0, 0, 6.9], lean=12, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                 armR=[0, 50, 40], armL=[0, 50, 40]), "inout"),
        (1, pose(pelvis=[-0.4, 0, 6.4], lean=8, squash=0.08, R=dict(foot=[0.6, 2.6, A + 0.8], foot_pitch=20),
                 L=dict(foot=[0.2, -2.6, A]), armR=[-15, 55, 40], armL=[15, 55, 40]), "snap"),
        (2, pose(pelvis=[1.6, 0, 6.0], lean=26, R=dict(foot=[6.6, 1.8, A + 1.4], foot_pitch=20),
                 L=dict(foot=[0.6, -2.6, A]), armR=[-45, 50, 45], armL=[45, 65, 45]), "out"),
        (3, pose(pelvis=[3.0, 0.2, 5.2], lean=36, roll=8, R=dict(foot=[11.0, 2.2, A + 0.8], foot_pitch=30, foot_yaw=-35),
                 L=dict(foot=[0.6, -2.6, A + 0.4], foot_pitch=40), armR=[-70, 50, 30], armL=[70, 75, 30],
                 front=["legR"]), "inout"),
        (4, pose(pelvis=[4.6, 1.0, 5.0], lean=40, roll=22, twist=-14, R=dict(foot=[9.6, 3.6, A]),
                 L=dict(foot=[2.6, -2.0, A + 2.2], foot_pitch=50), armR=[40, 100, 20], armL=[-50, 95, 20],
                 front=["legR"]), "inout"),
        (5, pose(pelvis=[6.0, 1.6, 5.6], lean=30, roll=14, twist=-6, R=dict(foot=[9.6, 3.6, A + 0.4], foot_pitch=30),
                 L=dict(foot=[8.0, -0.6, A]), armR=[70, 80, 30], armL=[-70, 70, 30]), "inout"),
        (6, pose(pelvis=[6.8, 1.6, 6.4], lean=24, roll=4, R=dict(foot=[8.6, 3.8, A]), L=dict(foot=[8.0, -0.6, A]),
                 armR=[20, 30, 40], armL=[-10, 35, 40]), "inout"),
        (7, pose(pelvis=[7.0, 1.6, 6.8], lean=22, R=dict(foot=[8.6, 4.0, A]), L=dict(foot=[8.0, -0.8, A]),
                 armR=[10, 20, 30], armL=[0, 20, 30]), "hold"),
    ]
    fr = interpolate(K, 8)
    # hand the forward/sideways travel to the engine (root_local_px) so planted feet stay put
    pts = [[p["pelvis"][0], p["pelvis"][1]] for p in fr]
    for p in fr:
        x, y = p["pelvis"][:2]
        for s in ("R", "L"):
            p[s]["foot"][0] -= x
            p[s]["foot"][1] -= y
        p["pelvis"][0] = p["pelvis"][1] = 0.0
    rl = [[0.0, 0.0]] + [[round(b[0] - a[0], 3), round(b[1] - a[1], 3)] for a, b in zip(pts, pts[1:])]
    fr[3]["dust"] = [[1.0, -2.6, 1.4]]
    fr[4]["dust"] = [[5.0, 3.6, 1.8]]
    fr[5]["dust"] = [[3.6, -0.6, 1.4]]
    write("whiff_lunge", fr, [90, 80, 50, 70, 90, 100, 120, 160], loop=False, cheat=True, root_local_px=rl, holds=[7],
          events={"lunge": 2, "miss": 3, "stun_until": 6},
          row_mods={"E": {"roll_k": 1.5}, "W": {"roll_k": 1.5}},
          atlas={"note": "beaten defender stabs at the ball and finds nothing: load (f1), lunge (f2), full stretch "
                         "miss (f3), overbalances forward-right with windmilling arms (f4-5), recovers hunched. "
                         "No ball (the attacker keeps it). Play instead of poke_steal/tackle when the duel is lost."})


# ------------------------------------------------------------------ dash burst (jolting off-ball speed burst)
def dash_burst():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "snap"),
        (1, pose(pelvis=[-0.6, 0, 5.8], lean=34, squash=0.18, R=dict(foot=[-1.4, 2.4, A]), L=dict(foot=[1.0, -2.4, A]),
                 armR=[-70, 25, 80], armL=[50, 25, 90]), "snap"),
        (2, pose(pelvis=[0.6, 0, 7.4], lean=44, R=dict(foot=[-4.6, 2.2, A + 1.2], foot_pitch=60),
                 L=dict(foot=[3.2, -2.0, A + 3.0], foot_pitch=10, knee=[1, 0, 0.6]), armR=[85, 20, 90], armL=[-80, 20, 90],
                 speed=2, dust=[[-5.0, 2.2, 2.2], [-6.5, -0.4, 1.6]]), "out"),
        (3, pose(pelvis=[0.6, 0, 8.4], lean=36, R=dict(foot=[2.8, 2.0, A + 2.6], knee=[1, 0, 0.6]),
                 L=dict(foot=[-4.6, -2.0, A + 2.0], foot_pitch=60), armR=[-80, 20, 90], armL=[80, 20, 90],
                 speed=3, dust=[[-7.0, 1.0, 1.8]]), "inout"),
        (4, pose(pelvis=[0.6, 0, 8.2], lean=30, R=dict(foot=[-4.0, 2.0, A + 1.6], foot_pitch=60),
                 L=dict(foot=[3.6, -2.0, A + 1.4], knee=[1, 0, 0.6]), armR=[75, 20, 92], armL=[-75, 20, 92], speed=3), "inout"),
        (5, pose(pelvis=[0.6, 0, 8.4], lean=26, R=dict(foot=[3.0, 2.0, A + 1.0]), L=dict(foot=[-3.8, -2.0, A + 2.4], foot_pitch=50),
                 armR=[-65, 20, 92], armL=[65, 20, 92], speed=3), "hold"),
    ]
    fr = interpolate(K, 6)
    write("dash_burst", fr, [60, 90, 50, 50, 55, 55], loop=False, cheat=False,
          root_m=[0.0, 0.0, 0.35, 0.45, 0.5, 0.5],
          events={"load": 1, "burst": 2},
          atlas={"note": "off-ball speed-skill burst: coil (f1, deep squash), explosive push-off with dust and speed "
                         "lines (f2), two bounding strides (f3-5); then hand over to the sprint loop. 1.8 m of "
                         "root_m in total.", "chain": "sprint"})


# ------------------------------------------------------------------ injured, down on the turf (loop)
def injured_down():
    fr = []
    for f in range(6):
        ph = 2 * math.pi * f / 6
        s, c = math.sin(ph), math.cos(ph)
        p = pose(pelvis=[0, 0, 2.4], lean=26 + 12 * s, roll=84 - 6 * c,
                 R=dict(foot=[3.0 + 0.8 * s, -1.6, A + 1.6 + 0.6 * c], foot_pitch=20, knee=[1, 0, 0.4]),
                 L=dict(foot=[-1.4 + 1.6 * c, -4.4, A + 0.4 + 0.6 * max(0, s)], foot_pitch=60),
                 armR=[95 + 10 * s, 10, 70], armL=[85 + 10 * s, 25, 80])
        fr.append(p)
    write("injured_down", fr, [150, 150, 150, 150, 150, 150], loop=True, cheat="side", events={},
          atlas={"note": "hurt player lying on his right side, clutching the right knee to the chest and rocking "
                         "(loop). Cut to it from the end of 'fall' or 'tackled'; leave with 'get_up', then 'limp'."})


# ------------------------------------------------------------------ limp (distance loop)
def limp():
    n = 10
    fr = gait(n, 1.3, 6, 1.2, 7.7, 8, 10, 30, bob=0.2, twist=4)
    for f, p in enumerate(fr):
        # right (hurt) leg: drags low on the swing, toe pointed; body lurches when weight is on it
        if p["R"]["foot"][2] > A + 0.01:
            p["R"]["foot"][2] = A + (p["R"]["foot"][2] - A) * 0.35
            p["R"]["foot_pitch"] = 35
        r_planted = abs(fr[f]["R"]["foot"][2] - A) < 0.05
        l_planted = abs(fr[f]["L"]["foot"][2] - A) < 0.05
        weight_r = r_planted and not l_planted
        p["pelvis"][2] = round(7.7 - (1.4 if weight_r else 0.0), 3)
        p["roll"] = -12 if weight_r else 4
        p["lean"] = 14 if weight_r else 8
        p["armR"] = [25, 12, 60]                 # hand pressed to the right thigh
        p["armL"] = [p["armL"][0], 40 if weight_r else 22, 50]
    write("limp", fr, [110] * n, loop=True, cycle="distance", body_travel_px_per_frame=1.3, events={},
          atlas={"note": "injured / exhausted limp (loop): right leg drags low, the body dips and lurches when "
                         "weight goes onto it, right hand on the thigh. ~0.8 m per cycle; walking pace only."})


# ------------------------------------------------------------------ keeper punt / drop kick
def gk_punt():
    P = C.PLANT
    K = [
        (0, pose(pelvis=[-2.4, 0, 7.8], lean=8, R=dict(foot=[-3.6, 2.1, A + 1.4], foot_pitch=40),
                 L=dict(foot=[-0.6, -2.2, A]), **HOLD), "inout"),
        (1, pose(pelvis=[-1.6, 0, 8.0], lean=10, R=dict(foot=[-1.0, 2.1, A]),
                 L=dict(foot=[-3.0, -2.2, A + 1.4], foot_pitch=40), armR=[70, 12, 60], armL=[70, 12, 60]), "inout"),
        (2, pose(pelvis=[-1.0, 0, 7.2], lean=6, squash=0.1, R=dict(foot=[-4.4, 2.0, A + 2.4], foot_pitch=45),
                 L=dict(foot=[P[0] - 1.0, P[1], A]), armR=[85, 10, 10], armL=[85, 10, 10]), "inout"),
        (3, pose(pelvis=[-0.8, 0, 7.4], lean=-4, twist=-14, R=dict(foot=[-5.8, 2.0, A + 3.6], foot_pitch=55,
                 knee=[1, 0, -0.4]), L=dict(foot=[P[0] - 1.0, P[1], A]), armR=[60, 40, 10], armL=[70, 50, 10]), "snap"),
        (4, pose(pelvis=[-0.6, 0, 7.4], lean=-10, twist=-22, R=dict(foot=[-6.4, 2.0, A + 4.4], foot_pitch=60,
                 knee=[1, 0, -0.4]), L=dict(foot=[P[0] - 1.0, P[1], A]), armR=[40, 70, 20], armL=[90, 70, 20]), "snap"),
        (5, pose(pelvis=[0.0, 0, 7.6], lean=-14, twist=6, R=dict(foot=[3.6, 1.6, A + 3.4], foot_pitch=20),
                 L=dict(foot=[P[0] - 1.0, P[1], A]), armR=[20, 80, 20], armL=[-20, 80, 20],
                 ghosts=[dict(foot=[-3.0, 1.9, A + 2.6], foot_pitch=40, knee=[1, 0, -0.3])]), "out"),
        (6, pose(pelvis=[0.6, 0, 8.6], lean=-20, twist=16, R=dict(foot=[5.0, 1.2, A + 9.6], foot_pitch=-10),
                 L=dict(foot=[P[0] - 0.6, P[1], A + 1.2], foot_pitch=40), armR=[60, 70, 20], armL=[-50, 75, 20]), "inout"),
        (8, pose(pelvis=[1.6, 0, 7.4], lean=-2, twist=6, R=dict(foot=[4.4, 2.0, A + 1.4], foot_pitch=10),
                 L=dict(foot=[P[0] + 0.2, P[1], A]), armR=[30, 40, 40], armL=[-20, 45, 40]), "inout"),
        (9, pose(pelvis=[2.2, 0, 7.6], lean=8, squash=0.06, R=dict(foot=[4.2, 2.2, A]), L=dict(foot=[2.0, -2.4, A]),
                 armR=[5, 25, 50], armL=[-5, 25, 50]), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    for f in range(1, 10):
        fr[f].setdefault("front", ["legR"])
    c = 5
    t = toe(fr[c])
    hit = [round(t[0] + 1.0, 2), round(t[1] - 0.2, 2), round(max(0.0, t[2] - 0.6), 2)]
    # held at the chest (f0-1), offered out (f2), dropped (f3-4), struck out of the air (f5)
    for f in range(0, 3):
        fr[f]["ball"] = ball_at_hands(fr[f], fwd=1.2 if f < 2 else 1.6, up=-1.6)
    drop0 = fr[2]["ball"]
    for f, u in ((3, 0.35), (4, 0.75)):
        fr[f]["ball"] = [round(drop0[0] + (hit[0] - drop0[0]) * u, 2), round(drop0[1] + (hit[1] - drop0[1]) * u, 2),
                         round(drop0[2] + (hit[2] - drop0[2]) * u * u, 2)]
    fr[c]["ball"] = hit
    for f in range(c + 1, 10):
        fr[f].pop("ball", None)
    write("gk_punt", fr, [100, 90, 90, 80, 90, 50, 110, 100, 100, 140], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow=ALLOW_HOLD, events={"plant": 2, "drop": 3, "windup_peak": 4, "contact": c, "release": c},
          launch={"speed_mps": 26, "elev_deg": 35, "drop_kick": {"speed_mps": 24, "elev_deg": 18}},
          atlas={"note": "keeper punt from the hands: two steps with the ball at the chest, arms offer it out (f2), "
                         "drop (f3), big back-lift (f4), laces volley the falling ball (f5), leg finishes head-high. "
                         "Also the drop kick (use launch.drop_kick for the flatter half-volley).",
                 "ball_owner": "anim until release"})


# ------------------------------------------------------------------ thigh trap
def thigh_trap():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[-5, 25, 40], armL=[5, 25, 40]), "inout"),
        (2, pose(pelvis=[0.2, 0, 7.6], lean=2, R=dict(foot=[0.8, 2.2, A + 1.6], foot_pitch=30, knee=[1, 0, 0.4]),
                 L=dict(foot=[0.2, -2.2, A]), armR=[-10, 45, 40], armL=[10, 50, 40]), "out"),
        (3, pose(pelvis=[0.2, 0, 7.8], lean=-4, R=dict(foot=[1.6, 2.2, A + 4.2], foot_pitch=50, knee=[1, 0, 0.6]),
                 L=dict(foot=[0.2, -2.2, A]), armR=[-10, 60, 30], armL=[10, 65, 30], front=["legR"]), "out"),
        (4, pose(pelvis=[0.0, 0, 7.6], lean=-8, squash=0.06, R=dict(foot=[1.0, 2.2, A + 3.4], foot_pitch=55,
                 knee=[1, 0, 0.6]), L=dict(foot=[0.0, -2.2, A]), armR=[-5, 65, 30], armL=[5, 70, 30], front=["legR"]), "in"),
        (5, pose(pelvis=[0.0, 0, 7.6], lean=-2, R=dict(foot=[0.6, 2.2, A + 1.6], foot_pitch=40, knee=[1, 0, 0.4]),
                 L=dict(foot=[0.0, -2.2, A]), armR=[-5, 50, 35], armL=[5, 55, 35], front=["legR"]), "inout"),
        (6, pose(pelvis=[0.2, 0, 7.5], lean=8, R=dict(foot=[2.2, 2.6, A + 0.8], foot_yaw=-40),
                 L=dict(foot=[0.0, -2.2, A]), armR=[-5, 35, 40], armL=[5, 40, 40], front=["legR"]), "out"),
        (7, pose(pelvis=[0.4, 0, 7.6], lean=10, R=dict(foot=[1.8, 2.4, A], foot_yaw=-20),
                 L=dict(foot=[0.2, -2.2, A]), armR=[0, 25, 40], armL=[0, 25, 40]), "inout"),
        (9, pose(pelvis=[0.6, 0, 7.8], lean=8, R=dict(foot=[1.4, 2.2, A]), L=dict(foot=[0.6, -2.2, A]),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    c = 4
    knee = R.skeleton(fr[c], 0.0)["legR"]["knee"]
    hip = R.skeleton(fr[c], 0.0)["legR"]["hip"]
    on = [round((knee[0] + hip[0]) / 2 + 0.8, 2), round(knee[1], 2), round(max(knee[2], hip[2]) + 0.4, 2)]
    t6 = toe(fr[6])
    cush = [round(t6[0] + 0.8, 2), round(t6[1] - 1.4, 2), 0.0]
    path = {}
    for f in range(c + 1):
        k = c - f
        path[f] = [on[0] + 4.2 * k, on[1], on[2] + 1.6 * k - 0.15 * k * k]
    path[5] = [on[0] + 1.2, on[1], on[2] - 2.6]
    path[6] = cush
    path[7] = [cush[0] + 0.9, 4.0, 0.0]          # settles in the right lane so it stays visible on every row
    path[8] = [cush[0] + 1.1, 4.6, 0.0]
    path[9] = [cush[0] + 1.1, 4.6, 0.0]
    for f in range(10):
        fr[f]["ball"] = [round(v, 2) for v in path[f]]
    write("thigh_trap", fr, [80, 70, 70, 70, 90, 70, 80, 90, 100, 130], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, holds=[9],
          events={"thigh_contact": c, "touch_R": [6], "control": 7},
          atlas={"note": "thigh control of a dropping ball: right knee lifts (f3), the thigh cushions the ball and "
                         "gives (f4), the ball drops (f5) and the inside of the foot settles it (f6). Align the "
                         "engine's incoming ball with ball[0..4] (thigh_contact = the engine's contact frame); "
                         "engine owns the ball after control.", "ball_owner": "anim until control"})


# ------------------------------------------------------------------ clearance (big hoof)
def clearance():
    P = C.PLANT
    K = C.approach(-2.8) + [
        (2, pose(pelvis=[-1.2, 0, 6.8], lean=4, squash=0.14, R=dict(foot=[-5.6, 2.0, A + 3.2], foot_pitch=55),
                 L=dict(foot=[P[0] - 0.8, P[1] - 0.4, A]), armR=[-55, 55, 50], armL=[65, 70, 50]), "inout"),
        (4, pose(pelvis=[-1.0, 0, 7.4], lean=-12, twist=-30, roll=-6, R=dict(foot=[-7.2, 2.0, A + 5.0], foot_pitch=60,
                 knee=[1, 0, -0.4]), L=dict(foot=[P[0] - 0.8, P[1] - 0.4, A]), armR=[-90, 70, 25],
                 armL=[105, 75, 30]), "snap"),
        (5, pose(pelvis=[-0.2, 0, 7.2], lean=-18, twist=10, R=dict(foot=[3.2, 1.6, A + 0.6], foot_pitch=20),
                 L=dict(foot=[P[0] - 0.8, P[1] - 0.4, A]), armR=[45, 75, 25], armL=[-45, 85, 25],
                 ghosts=[dict(foot=[-4.0, 1.9, A + 3.0], foot_pitch=45, knee=[1, 0, -0.3]),
                         dict(foot=[-1.0, 1.9, A + 1.4], foot_pitch=30)]), "out"),
        (6, pose(pelvis=[0.6, 0, 8.4], lean=-24, twist=20, R=dict(foot=[4.6, 1.0, A + 11.0], foot_pitch=-20),
                 L=dict(foot=[P[0] - 0.4, P[1] - 0.4, A + 1.6], foot_pitch=40), armR=[80, 70, 20],
                 armL=[-70, 80, 20]), "inout"),
        (8, pose(pelvis=[1.8, 0, 7.4], lean=0, twist=8, R=dict(foot=[4.4, 2.0, A + 1.4], foot_pitch=10),
                 L=dict(foot=[P[0] + 0.2, P[1], A]), armR=[30, 40, 40], armL=[-30, 45, 40]), "inout"),
        (9, pose(pelvis=[2.6, 0, 7.2], lean=10, squash=0.1, R=dict(foot=[4.6, 2.2, A]), L=dict(foot=[1.8, -2.4, A]),
                 armR=[5, 25, 50], armL=[-5, 25, 50]), "hold"),
    ]
    C.kick("clearance", 10, K, 5, [70, 70, 80, 100, 130, 40, 120, 100, 100, 140], cheat=True,
           events={"plant": 2, "windup_peak": 4, "smear": 5}, launch={"speed_mps": 24, "elev_deg": 40},
           note="Defensive hoof: long run-in, huge back-lift (f4), smear + contact under the ball (f5), the leg "
                "whips up past head height with a hop (f6).")


# ------------------------------------------------------------------ keeper star block (spread-eagle)
def gk_star_block():
    STAR = dict(armR=[15, 115, 5], armL=[15, 115, 5])
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "snap"),
        (1, pose(pelvis=[0.4, 0, 6.0], lean=18, squash=0.14, R=dict(foot=[0.6, 3.0, A]), L=dict(foot=[0.6, -3.0, A]),
                 armR=[-20, 60, 40], armL=[-20, 60, 40]), "snap"),
        (2, pose(pelvis=[1.2, 0, 8.6], lean=-2, R=dict(foot=[1.0, 5.2, A + 1.6], foot_pitch=20, knee=[1, 0.4, 0.2]),
                 L=dict(foot=[1.0, -5.2, A + 1.6], foot_pitch=20, knee=[1, -0.4, 0.2]), armR=[15, 105, 10],
                 armL=[15, 105, 10]), "out"),
        (3, pose(pelvis=[1.6, 0, 8.8], lean=-6, R=dict(foot=[1.2, 6.2, A + 1.8], foot_pitch=20, knee=[1, 0.5, 0.2]),
                 L=dict(foot=[1.2, -6.2, A + 1.8], foot_pitch=20, knee=[1, -0.5, 0.2]), **STAR), "inout"),
        (4, pose(pelvis=[1.4, 0, 8.4], lean=-12, squash=0.04, R=dict(foot=[1.0, 6.2, A + 1.2], foot_pitch=20, knee=[1, 0.5, 0.2]),
                 L=dict(foot=[1.0, -6.2, A + 1.2], foot_pitch=20, knee=[1, -0.5, 0.2]), armR=[10, 120, 15],
                 armL=[10, 120, 15]), "in"),
        (5, pose(pelvis=[1.4, 0, 6.2], lean=10, squash=0.14, R=dict(foot=[1.2, 4.6, A]), L=dict(foot=[1.2, -4.6, A]),
                 armR=[20, 100, 30], armL=[20, 100, 30]), "out"),
        (7, pose(pelvis=[1.4, 0, 7.2], lean=14, R=dict(foot=[1.4, 2.6, A]), L=dict(foot=[1.4, -2.6, A]),
                 **READY_ARMS), "hold"),
    ]
    fr = gloves(interpolate(K, 8))
    c = 3
    pel = R.skeleton(fr[c], 0.0)["pel"]
    tgt = [round(pel[0] + 3.0, 2), round(pel[1] + 1.2, 2), round(pel[2] + 1.0, 2)]   # hits the midriff / thigh
    for f in range(8):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(tgt[0] + 9.0 * k, 2), tgt[1], round(tgt[2] - 0.6 * k, 2)]
        elif f == c + 1:
            fr[f]["ball"] = [round(tgt[0] + 4.0, 2), round(tgt[1] + 2.0, 2), round(tgt[2] + 2.0, 2)]
        else:
            fr[f].pop("ball", None)
    write("gk_star_block", fr, [70, 80, 60, 90, 90, 90, 100, 130], loop=False, ball_solve=True, cheat="side",
          ball_hidden_allow={"N": 3}, holds=[7],
          events={"spread": 2, "block_contact": c, "release": c + 1, "land": 5},
          launch={"speed_mps": 9, "elev_deg": 25, "direction": "rebounds back out in front"},
          atlas={"note": "keeper star block (1-v-1 / close range): crouch, spring up and spread arms and legs into "
                         "an X (f2-3), the shot hits the body (f3) and rebounds (f4), land (f5). Align the engine's "
                         "shot with ball[0..3]; engine owns the ball from f4.", "ball_owner": "anim until release"})


if __name__ == "__main__":
    for fn in (whiff_lunge, dash_burst, injured_down, limp, gk_punt, thigh_trap, clearance, gk_star_block):
        fn()
    print("batch G moves written:", " ".join(MOVES))
