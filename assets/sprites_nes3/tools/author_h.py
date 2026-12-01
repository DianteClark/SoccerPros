#!/usr/bin/env python3
"""Batch H authoring (audit batch B): fatigue, scanning, flying interception, diving header, ankle break,
and the fall -> injured_down side roll.

    python3 author_h.py && python3 build3.py <moves> && python3 qa3.py
New pose keys used here (opt-in, see rig3 / build3): head_yaw (look round), glint (vision sparkle in fx_over),
row_mods.yaw_to (per-row body turn ramped over the move).
"""
import copy
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, gait, write, ANKLE as A, ROOT  # noqa: E402
from author_b import to_local, interp_world, wk  # noqa: E402
from author_d import ball_from_world, rot  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = ["fatigue_jog", "hands_on_knees", "scan", "flying_intercept", "diving_header", "ankle_break", "side_roll"]


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


def hand_off_pelvis(fr, axes=(0, 1)):
    """move the pelvis' in-frame travel to the engine: returns root_local_px, feet stay world-fixed"""
    pts = [[p["pelvis"][0], p["pelvis"][1]] for p in fr]
    for p in fr:
        x, y = p["pelvis"][:2]
        for s in ("R", "L"):
            if 0 in axes:
                p[s]["foot"][0] -= x
            if 1 in axes:
                p[s]["foot"][1] -= y
        if "ball" in p and p["ball"]:
            if 0 in axes:
                p["ball"][0] -= x
            if 1 in axes:
                p["ball"][1] -= y
        if 0 in axes:
            p["pelvis"][0] = 0.0
        if 1 in axes:
            p["pelvis"][1] = 0.0
    return [[0.0, 0.0]] + [[round((b[0] - a[0]) if 0 in axes else 0.0, 3), round((b[1] - a[1]) if 1 in axes else 0.0, 3)]
                           for a, b in zip(pts, pts[1:])]


def retarget_x(fr, local_x):
    """keep the pelvis at local_x[f] in the frame (forward axis); the rest of its travel goes to the engine"""
    r = [p["pelvis"][0] - lx for p, lx in zip(fr, local_x)]
    for p, rv in zip(fr, r):
        p["pelvis"][0] = round(p["pelvis"][0] - rv, 3)
        for s in ("R", "L"):
            p[s]["foot"][0] = round(p[s]["foot"][0] - rv, 3)
        if p.get("ball"):
            p["ball"][0] = round(p["ball"][0] - rv, 3)
    return [[0.0, 0.0]] + [[round(b - a, 3), 0.0] for a, b in zip(r, r[1:])]


# ------------------------------------------------------------------ fatigue jog (distance loop)
def fatigue_jog():
    n = 10
    fr = gait(n, 2.6, 4, 2.0, 7.4, 22, 14, 20, bob=1.0, sq=0.05, twist=4, arm_abd=10, push_pitch=20)
    for f, p in enumerate(fr):
        ph = 2 * math.pi * f / n
        p["roll"] = round(5 * math.sin(ph), 2)         # heavy side-to-side sway
        p["lean"] = round(22 + 3 * math.cos(2 * ph), 2)
        p["armR"][1] = 8
        p["armL"][1] = 8
    write("fatigue_jog", fr, [85] * n, loop=True, cycle="distance", body_travel_px_per_frame=2.6, events={},
          atlas={"note": "exhausted jog (loop): hunched, low dangling arms, heavy sway, feet barely lifted. Use in "
                         "place of jog/run when stamina is low (no subs, so tiredness shows on the body)."})


# ------------------------------------------------------------------ hands on knees (idle loop)
def hands_on_knees():
    fr = []
    for f in range(6):
        ph = 2 * math.pi * f / 6
        s, c = math.sin(ph), math.cos(ph)
        fr.append(pose(pelvis=[-0.6, 0, 6.6 + 0.3 * c], lean=48 - 5 * c, roll=1.5 * s, twist=0,
                       R=dict(foot=[0.6, 2.8, A], knee=[1, 0.3, 0.3]), L=dict(foot=[0.6, -2.8, A], knee=[1, -0.3, 0.3]),
                       armR=[70 - 6 * c, 14, 30 - 8 * c], armL=[70 - 6 * c, 14, 30 - 8 * c]))
    write("hands_on_knees", fr, [170, 150, 150, 170, 150, 150], loop=True, events={},
          atlas={"note": "gassed at a stoppage (idle loop): bent over, hands on the knees, back heaving with each "
                         "breath. Use for tired players when play is dead."})


# ------------------------------------------------------------------ scan (vision: shoulder checks)
def scan():
    base = dict(R=dict(foot=[0.5, 2.4, A]), L=dict(foot=[0.2, -2.4, A]))
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, **base, armR=[0, 18, 40], armL=[0, 18, 40]), "inout"),
        (1, pose(pelvis=[0, 0, 7.7], lean=6, twist=-14, head_yaw=-45, **base, armR=[10, 22, 40], armL=[-10, 30, 40]), "out"),
        (2, pose(pelvis=[0, 0, 7.8], lean=4, twist=-24, head_yaw=-90, **base, armR=[15, 25, 40], armL=[-15, 35, 40]), "inout"),
        (3, pose(pelvis=[0, 0, 7.8], lean=6, twist=-4, head_yaw=-10, **base, armR=[0, 20, 40], armL=[0, 20, 40]), "out"),
        (4, pose(pelvis=[0, 0, 7.7], lean=6, twist=14, head_yaw=45, **base, armR=[-10, 30, 40], armL=[10, 22, 40]), "out"),
        (5, pose(pelvis=[0, 0, 7.8], lean=4, twist=24, head_yaw=90, **base, armR=[-15, 35, 40], armL=[15, 25, 40]), "inout"),
        (6, pose(pelvis=[0, 0, 8.0], lean=-4, twist=0, head_yaw=0, **base, armR=[150, 30, 150], armL=[-5, 20, 40]), "out"),
        (7, pose(pelvis=[0, 0, 8.0], lean=-6, twist=0, head_yaw=0, **base, armR=[155, 30, 155], armL=[-5, 20, 40]), "inout"),
        (9, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[0.5, 2.4, A]), L=dict(foot=[0.2, -2.4, A]),
                 armR=[30, 70, 10], armL=[-5, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    for p in fr:                          # snap the look to whole template steps
        p["head_yaw"] = round(p.get("head_yaw", 0) / 22.5) * 22.5
    fr[2]["glint"] = 1
    fr[5]["glint"] = 1
    fr[7]["glint"] = 2
    fr[8]["glint"] = 1
    write("scan", fr, [90, 70, 160, 70, 70, 160, 80, 220, 120, 140], loop=False, holds=[9],
          events={"check_L": 2, "check_R": 5, "lock": 7, "point": 9},
          atlas={"note": "vision player scans: shoulder check left (f2) and right (f5) with the head turned and a "
                         "glint in fx_over, hand to the brow (f6-7, big glint = target found), points the pass (f9). "
                         "Row = the player's facing; can be played while standing or drifting at walking pace."})


# ------------------------------------------------------------------ flying intercept (airborne lunge)
def flying_intercept():
    W = [
        wk(0, pel=[0, 0, 7.4], yaw=0, R=[0.6, 2.4, A], L=[0.4, -2.4, A], lean=12, armR=[0, 40, 40], armL=[0, 40, 40]),
        wk(1, pel=[0.0, 0.2, 5.8], yaw=10, R=[0.6, 2.4, A], L=[0.4, -2.4, A], lean=18, squash=0.18, roll=4,
           armR=[-50, 40, 60], armL=[-40, 40, 60]),
        wk(2, pel=[1.0, 2.0, 9.6], yaw=30, R=[2.0, 4.6, A + 3.4, 10], L=[-0.4, -1.4, A + 2.6, 50], lean=10, roll=24,
           armR=[60, 90, 30], armL=[-30, 90, 30], dust=[[0.0, -0.4, 2.0]]),
        wk(3, pel=[2.0, 4.2, 12.6], yaw=45, R=[4.0, 8.4, A + 6.6, -10], L=[0.6, 1.6, A + 5.2, 40], lean=4, roll=40,
           armR=[80, 120, 10], armL=[-60, 110, 10], speed=2),
        wk(4, pel=[2.6, 5.8, 12.2], yaw=50, R=[4.6, 11.4, A + 5.0, -15], L=[0.8, 2.8, A + 4.4, 40], lean=0, roll=50,
           armR=[80, 130, 10], armL=[-70, 120, 10], speed=2),
        wk(5, pel=[2.8, 6.6, 10.0], yaw=50, R=[4.8, 12.0, A + 2.2, -15, 20], L=[1.4, 3.4, A + 3.0, 40], lean=2,
           roll=46, armR=[60, 120, 15], armL=[-60, 110, 15], front=["legR"]),
        wk(6, pel=[3.0, 7.2, 6.6], yaw=45, R=[4.8, 11.4, A + 0.4], L=[1.8, 4.0, A + 1.2, 30], lean=14, roll=24,
           squash=0.1, armR=[20, 80, 30], armL=[-30, 70, 30], front=["legR"]),
        wk(7, pel=[3.2, 7.8, 6.0], yaw=30, R=[4.8, 11.0, A], L=[2.6, 5.0, A], lean=18, roll=10, squash=0.16,
           armR=[0, 50, 40], armL=[-10, 50, 40], dust=[[1.6, 6.6, 2.4], [4.6, 3.0, 1.6]]),
        wk(9, pel=[3.6, 8.2, 7.8], yaw=0, R=[5.0, 10.4, A], L=[4.0, 6.0, A], lean=10, armR=[0, 20, 40], armL=[0, 20, 40]),
    ]
    raw = interp_world(W, 10)
    fr, rl = to_local(raw)
    pels = [w["pel"] for w in raw]
    yaws = [w.get("yaw", 0) for w in raw]
    c = 5
    t = toe(fr[c])
    tw = rot(t[0], t[1], yaws[c])
    bc = [pels[c][0] + tw[0] + 0.6, pels[c][1] + tw[1] + 1.2, max(0.0, t[2] - 1.2)]
    bw = []
    for f in range(10):
        if f <= c:
            k = c - f
            bw.append([bc[0] + 0.5 * k, bc[1] + 6.5 * k, bc[2] + 0.5 * k])     # pass skims in from the right
        else:
            k = f - c
            bw.append([bc[0] - 0.4 * k, bc[1] + 0.4 * k - 0.1 * k * k, max(0.0, bc[2] - 1.6 * k)])
    ball_from_world(fr, pels, yaws, bw)
    for f in (3, 4, 5, 6):
        fr[f].setdefault("front", ["legR"])
    write("flying_intercept", fr, [70, 90, 50, 50, 60, 70, 70, 90, 100, 120], loop=False, ball_solve=True,
          ball_hidden_allow={"N": 3}, root_local_px=rl,
          events={"read": 1, "takeoff": 2, "contact": c, "land": 7, "control": 8, "steal_window": [3, 6]},
          atlas={"note": "skill interception: deep load, then an airborne scissor leap across the passing lane "
                         "(f2-4, speed lines), the trailing right boot kills the ball in mid-air (f5), lands with "
                         "dust (f7) and gathers it. Align the engine's pass with ball[0..5] (it comes from the "
                         "defender's right); the ball ends at the defender's feet.",
                 "ball_owner": "anim (ends at the defender's feet)"})


# ------------------------------------------------------------------ diving header (attack + diving clearance)
def diving_header():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=18, R=dict(foot=[-2.6, 2.1, A + 1.6], foot_pitch=40), L=dict(foot=[2.4, -2.2, A]),
                 armR=[-40, 20, 85], armL=[40, 20, 85]), "inout"),
        (1, pose(pelvis=[1.0, 0, 6.6], lean=34, squash=0.12, R=dict(foot=[2.6, 2.1, A]), L=dict(foot=[-2.0, -2.2, A + 1.4], foot_pitch=40),
                 armR=[-60, 25, 60], armL=[-50, 25, 60]), "snap"),
        (2, pose(pelvis=[3.0, 0, 7.6], lean=62, R=dict(foot=[-0.6, 2.1, A + 1.4], foot_pitch=60),
                 L=dict(foot=[-2.6, -2.2, A + 3.4], foot_pitch=60), armR=[110, 30, 20], armL=[110, 30, 20],
                 dust=[[0.0, 1.6, 1.8]]), "out"),
        (3, pose(pelvis=[5.6, 0, 7.2], lean=82, R=dict(foot=[-1.6, 2.0, A + 5.2], foot_pitch=80),
                 L=dict(foot=[-2.0, -2.0, A + 6.0], foot_pitch=80), armR=[150, 35, 10], armL=[150, 35, 10], speed=2), "inout"),
        (4, pose(pelvis=[7.8, 0, 6.4], lean=88, R=dict(foot=[0.4, 2.0, A + 5.8], foot_pitch=85),
                 L=dict(foot=[0.0, -2.0, A + 6.6], foot_pitch=85), armR=[160, 45, 10], armL=[160, 45, 10], speed=2), "in"),
        (5, pose(pelvis=[9.2, 0, 4.8], lean=88, R=dict(foot=[2.0, 2.0, A + 4.2], foot_pitch=85),
                 L=dict(foot=[1.6, -2.0, A + 4.8], foot_pitch=85), armR=[150, 50, 20], armL=[150, 50, 20]), "in"),
        (6, pose(pelvis=[10.0, 0, 3.0], lean=88, squash=0.12, R=dict(foot=[3.6, 2.2, A + 1.6], foot_pitch=85),
                 L=dict(foot=[3.2, -2.2, A + 2.0], foot_pitch=85), armR=[135, 55, 30], armL=[135, 55, 30],
                 dust=[[14.0, 0.0, 2.4], [9.0, 2.8, 1.8], [9.0, -2.8, 1.8]]), "out"),
        (7, pose(pelvis=[11.0, 0, 2.6], lean=90, R=dict(foot=[4.8, 2.4, A + 0.6], foot_pitch=88),
                 L=dict(foot=[4.6, -2.4, A + 0.8], foot_pitch=88), armR=[150, 55, 40], armL=[150, 55, 40],
                 dust=[[16.0, 0.4, 2.0]]), "inout"),
        (9, pose(pelvis=[11.2, 0, 2.4], lean=90, R=dict(foot=[11.2 - 8.6, 2.4, A + 0.2], foot_pitch=88),
                 L=dict(foot=[11.2 - 8.4, -2.4, A + 0.2], foot_pitch=88), armR=[170, 55, 40], armL=[165, 55, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    wx = [p["pelvis"][0] for p in fr]
    rl = retarget_x(fr, [x * 5.4 / wx[-1] for x in wx])     # last frame == fall's last frame (pelvis 5.4 px ahead)
    # ball meets the forehead at f4 (ball path in the frame-4 local axes, travelling towards the player)
    c = 4
    h = R.skeleton(fr[c], 0.0)["head"]
    cum = [sum(r[0] for r in rl[:f + 1]) for f in range(10)]
    hw = [cum[c] + h[0] + 3.0, h[1], max(0.0, h[2] - 3.0)]   # world (start frame) ball at contact
    for f in range(10):
        if f <= c:
            k = c - f
            bx, bz = hw[0] + 5.5 * k, hw[2] + 0.4 * k
            fr[f]["ball"] = [round(bx - cum[f], 2), round(hw[1], 2), round(bz, 2)]
        else:
            fr[f].pop("ball", None)
    for f in range(2, 6):
        fr[f]["front"] = ["armR", "armL"]
    write("diving_header", fr, [70, 70, 60, 50, 50, 60, 80, 110, 140, 200], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[9],
          events={"takeoff": 2, "head_contact": c, "release": c, "land": 6},
          launch={"speed_mps": 18, "elev_deg": 4, "clearance": {"speed_mps": 15, "elev_deg": 30}},
          atlas={"note": "full-length diving header: two-footed spring (f1-2), flies flat with the arms forward "
                         "(f3), forehead meets the ball (f4), belly-flop landing with dust (f6), ends face-down "
                         "(chain get_up). As a defender's diving clearance use launch.clearance. Align the "
                         "engine's ball with ball[0..4].", "ball_owner": "anim until release", "chain": "get_up"})


# ------------------------------------------------------------------ ankle break (crossed, ends sat on the turf)
def ankle_break():
    K = [
        (0, pose(pelvis=[0, 0, 6.9], lean=12, R=dict(foot=[0.3, 2.6, A]), L=dict(foot=[0.3, -2.6, A]),
                 armR=[0, 50, 40], armL=[0, 50, 40]), "inout"),
        (2, pose(pelvis=[0.2, 2.4, 6.2], lean=16, roll=18, twist=-12, R=dict(foot=[0.6, 5.2, A]),
                 L=dict(foot=[0.0, -1.4, A + 0.8], foot_pitch=30), armR=[10, 60, 30], armL=[-20, 65, 40],
                 squash=0.08), "out"),
        (3, pose(pelvis=[0.2, 3.8, 5.6], lean=10, roll=30, twist=-20, R=dict(foot=[1.2, 6.4, A + 0.4], foot_pitch=-10),
                 L=dict(foot=[-0.8, 0.0, A + 1.8], foot_pitch=40), armR=[40, 80, 20], armL=[-40, 85, 30]), "in"),
        (4, pose(pelvis=[0.0, 3.6, 4.6], lean=-10, roll=12, twist=14, R=dict(foot=[3.4, 6.8, A + 1.4], foot_pitch=-30),
                 L=dict(foot=[-1.2, 0.2, A]), armR=[80, 90, 10], armL=[-70, 80, 20], squash=0.08,
                 dust=[[3.6, 6.8, 1.6]]), "in"),
        (5, pose(pelvis=[-0.6, 3.2, 3.4], lean=-26, roll=0, twist=10, R=dict(foot=[4.4, 5.2, A + 2.4], foot_pitch=-30),
                 L=dict(foot=[1.6, 0.8, A + 1.2], foot_pitch=-20), armR=[100, 70, 20], armL=[-60, 80, 20]), "in"),
        (6, pose(pelvis=[-1.0, 3.0, 2.2], lean=-30, squash=0.12, R=dict(foot=[4.0, 5.0, A + 0.4], foot_pitch=-20, knee=[1, 0.2, 0.8]),
                 L=dict(foot=[3.2, 1.2, A], foot_pitch=-20, knee=[1, -0.2, 0.8]), armR=[-40, 30, 10], armL=[-40, 30, 10],
                 dust=[[-1.6, 3.0, 2.6], [1.0, 6.4, 1.8], [1.0, -0.4, 1.8]]), "out"),
        (7, pose(pelvis=[-1.0, 3.0, 2.4], lean=-18, R=dict(foot=[3.8, 5.0, A + 0.6], foot_pitch=-20, knee=[1, 0.2, 0.8]),
                 L=dict(foot=[3.0, 1.2, A + 0.2], foot_pitch=-20, knee=[1, -0.2, 0.8]), armR=[-30, 30, 20], armL=[-30, 30, 20]), "inout"),
        (9, pose(pelvis=[-1.0, 3.0, 2.4], lean=-10, roll=4, R=dict(foot=[3.6, 5.0, A + 0.4], foot_pitch=-10, knee=[1, 0.2, 0.8]),
                 L=dict(foot=[3.0, 1.2, A], foot_pitch=-10, knee=[1, -0.2, 0.8]), armR=[-30, 30, 20], armL=[-30, 30, 20]), "inout"),
        (11, pose(pelvis=[0.4, 3.0, 4.0], lean=40, R=dict(foot=[1.6, 5.0, A], knee=[1, 0.2, 0.4]),
                  L=dict(foot=[1.4, 1.0, A + 0.4], foot_pitch=60, knee=[1, -0.2, -0.6]), armR=[60, 25, 20], armL=[60, 25, 20]), "inout"),
        (13, pose(pelvis=[0.8, 3.0, 6.4], lean=22, R=dict(foot=[1.6, 4.8, A]), L=dict(foot=[0.6, 1.2, A]),
                  armR=[20, 25, 40], armL=[10, 25, 40]), "inout"),
        (15, pose(pelvis=[0.8, 3.0, 7.4], lean=14, R=dict(foot=[1.6, 4.6, A]), L=dict(foot=[0.4, 1.4, A]),
                  armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 16)
    for f in (7, 8, 9, 10):
        fr[f]["stars"] = f * 0.9
    rl = hand_off_pelvis(fr)
    write("ankle_break", fr, [70, 60, 50, 50, 50, 60, 90, 140, 140, 140, 140, 110, 100, 100, 110, 140], loop=False,
          root_local_px=rl, holds=[15], cheat=True,
          events={"commit": 2, "slip": 4, "down": 6, "rise": 11, "stun_until": 14},
          row_mods={"E": {"roll_k": 1.6, "lean_k": 1.2}, "W": {"roll_k": 1.6, "lean_k": 1.2}},
          atlas={"note": "ankles broken: defender bites hard to its right (f2), the legs go (f4) and it lands sat on "
                         "the turf with dust (f6), dazed with stars (f7-10), then scrambles up (f11-15). For the "
                         "2nd/3rd defender beaten in a gauntlet. To skip the get-up, hold frame 9 (sitting)."})


# ------------------------------------------------------------------ side roll: fall (face-down) -> injured_down
def side_roll():
    fall = json.load(open(os.path.join(ROOT, "moves", "fall.json")))["frames"][-1]
    inj = json.load(open(os.path.join(ROOT, "moves", "injured_down.json")))["frames"][0]
    fall, inj = copy.deepcopy(fall), copy.deepcopy(inj)
    for k in ("dust", "speed", "stars"):
        fall.pop(k, None)
    mid = pose(pelvis=[2.6, 0, 3.4], lean=55, roll=45, R=dict(foot=[0.6, -0.4, A + 2.4], foot_pitch=50, knee=[1, 0, 0.4]),
               L=dict(foot=[-1.8, -3.6, A + 0.8], foot_pitch=60), armR=[120, 30, 50], armL=[110, 40, 60])
    K = [(0, fall, "inout"), (1, pose(**dict(copy.deepcopy(fall), lean=84, roll=14, armR=[150, 60, 40])), "inout"),
         (3, mid, "inout"), (5, inj, "hold")]
    inj["pelvis"][0] += 5.4
    for s_ in ("R", "L"):
        inj[s_]["foot"][0] += 5.4
    mid["pelvis"][0] = 5.4
    for s_ in ("R", "L"):
        mid[s_]["foot"][0] += 2.8
    fr = interpolate(K, 6)
    rl = retarget_x(fr, [5.4 * (1 - f / 5) for f in range(6)])
    # body facing: fall uses the N/S anti-foreshortening turn, injured_down the E/W 'side' turn -> ramp per row
    rm = {}
    for d in R.DIRS:
        a = R.DIR_ANGLE[d]
        dy = (R.body_facing(a, "side") - R.body_facing(a, True) + 180) % 360 - 180
        if dy:
            rm[d] = {"yaw_to": round(dy, 2)}
    fr[2]["dust"] = [[2.0, 3.0, 1.4]]
    write("side_roll", fr, [90, 90, 90, 100, 110, 130], loop=False, cheat=True, root_local_px=rl, row_mods=rm,
          events={"on_side": 5},
          atlas={"note": "transition: starts on fall's last frame (face-down) and rolls onto the right side into "
                         "injured_down's first frame (same rows, same facing turns). Play it backwards (frames "
                         "5..0, root motion negated) to go from injured_down back to face-down before get_up.",
                 "from": "fall", "to": "injured_down", "reverse_to": "get_up"})


if __name__ == "__main__":
    for fn in (fatigue_jog, hands_on_knees, scan, flying_intercept, diving_header, ankle_break, side_roll):
        fn()
    print("batch H moves written:", " ".join(MOVES))
