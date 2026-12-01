#!/usr/bin/env python3
"""Batch E authoring: goalkeeper -> moves/gk_*.json. Keepers wear gloves (slot `gloves`, chunky 3x3 mitts)."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, gait, mirror, write, ANKLE as A, ROOT  # noqa: E402
from author_b import to_local, interp_world, wk  # noqa: E402
from author_d import ball_from_world, rot  # noqa: E402
import rig3 as R  # noqa: E402

READY_ARMS = dict(armR=[45, 30, 70], armL=[45, 30, 70])
HOLD = dict(armR=[55, 14, 120], armL=[55, 14, 120])     # ball clutched to the chest
ALLOW_HOLD = {"N": 12, "NE": 12, "NW": 12}               # ball held against the chest is behind the body there


def gloves(frames):
    for p in frames:
        p["gloves"] = True
    return frames


def hands(p):
    sk = R.skeleton(p, 0.0)
    a, b = sk["armR"]["wr"], sk["armL"]["wr"]
    return (a + b) / 2


def ball_at_hands(p, fwd=1.6, up=-2.0):
    h = hands(p)
    a = math.radians(p.get("yaw", 0))
    return [round(h[0] + fwd, 2), round(h[1], 2), round(max(0.0, h[2] + up), 2)]


# ------------------------------------------------------------------ ready + shuffle
def ready():
    fr = []
    for f in range(8):
        ph = 2 * math.pi * f / 8
        p = pose(pelvis=[0, 0.5 * math.sin(ph), 7.2 - 0.9 * (0.5 + 0.5 * math.cos(2 * ph))], lean=14,
                 roll=2 * math.sin(ph), R=dict(foot=[0.4, 2.8, A + (0.4 if f in (2, 3) else 0)], foot_pitch=20 if f in (2, 3) else 0),
                 L=dict(foot=[0.4, -2.8, A + (0.4 if f in (6, 7) else 0)], foot_pitch=20 if f in (6, 7) else 0),
                 armR=[45 + 10 * math.sin(ph), 30, 70 + 10 * math.cos(ph)], armL=[45 - 10 * math.sin(ph), 30, 70 + 10 * math.cos(ph)])
        fr.append(p)
    write("gk_ready", gloves(fr), [120] * 8, loop=True, events={},
          atlas={"note": "keeper set position: on the toes, knees bent, gloves up and forward"})
    sh = gait(8, 1.6, 4, 1.4, 7.0, 14, 6, 70, axis="y", hip_y=2.6, bob=0.6, arm_abd=30, twist=2,
              contact_pitch=0, push_pitch=0)
    for p in sh:
        p["armR"] = [45 + p["armR"][0] * 0.2, 30, 70]
        p["armL"] = [45 + p["armL"][0] * 0.2, 30, 70]
        p["roll"] = 6
    rm = {"E": {"roll_k": 2.2, "lean_add": 4}, "W": {"roll_k": 2.2, "lean_add": 4}}
    write("gk_shuffle_R", gloves(sh), [90] * 8, loop=True, cycle="distance", body_travel_px_per_frame=1.6,
          travel_axis="y", row_mods=rm, events={}, atlas={"note": "keeper side-step to its RIGHT along the line"})
    write("gk_shuffle_L", gloves([mirror(p) for p in sh]), [90] * 8, loop=True, cycle="distance",
          body_travel_px_per_frame=-1.6, travel_axis="y", row_mods=rm, events={},
          atlas={"note": "keeper side-step to its LEFT along the line"})


# ------------------------------------------------------------------ catches
def incoming(fr, c, bc, step, drop=0.0):
    """ball arrives from ahead along +x to bc on frame c (dx per frame = step, rising by `drop` per frame back)"""
    for f in range(c + 1):
        k = c - f
        fr[f]["ball"] = [round(bc[0] + step * k, 2), round(bc[1], 2), round(max(0.0, bc[2] + drop * k), 2)]


def catch_low():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (2, pose(pelvis=[0.2, 0, 5.6], lean=20, R=dict(foot=[-2.6, 2.0, A + 0.2], foot_pitch=70, knee=[1, 0, -0.8]),
                 L=dict(foot=[1.8, -2.2, A]), armR=[25, 14, 20], armL=[25, 14, 20]), "inout"),
        (4, pose(pelvis=[0.2, 0, 4.6], lean=28, R=dict(foot=[-2.8, 2.0, A], foot_pitch=80, knee=[1, 0, -0.9]),
                 L=dict(foot=[2.0, -2.2, A]), armR=[22, 10, 10], armL=[22, 10, 10]), "inout"),
        (5, pose(pelvis=[0.2, 0, 4.6], lean=30, R=dict(foot=[-2.8, 2.0, A], foot_pitch=80, knee=[1, 0, -0.9]),
                 L=dict(foot=[2.0, -2.2, A]), armR=[24, 10, 20], armL=[24, 10, 20]), "out"),
        (7, pose(pelvis=[0.0, 0, 5.2], lean=14, R=dict(foot=[-2.8, 2.0, A], foot_pitch=80, knee=[1, 0, -0.9]),
                 L=dict(foot=[2.0, -2.2, A]), **HOLD), "inout"),
        (9, pose(pelvis=[0.4, 0, 7.6], lean=6, R=dict(foot=[0.4, 2.4, A]), L=dict(foot=[1.2, -2.4, A]), **HOLD), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    c = 5
    bc = ball_at_hands(fr[c], fwd=0.4)
    bc[2] = 0.0
    incoming(fr, c, bc, 5.0)
    for f in range(c + 1, 10):
        fr[f]["ball"] = ball_at_hands(fr[f], fwd=1.2 if f < 7 else 0.8)
    write("gk_catch_low", fr, [80, 80, 80, 80, 90, 80, 90, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow=ALLOW_HOLD, events={"kneel": 2, "hand_contact": c, "secure": 7},
          atlas={"note": "kneeling scoop of a ground ball: long barrier (right knee down), gloves behind the ball "
                         "(f5), gather to the chest (f7), stand with it. Align the engine's ball with ball[0..5].",
                 "ball_owner": "anim (held at the end)"})


def catch_chest():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (2, pose(pelvis=[0.4, 0, 7.4], lean=12, R=dict(foot=[0.8, 2.6, A]), L=dict(foot=[0.8, -2.6, A]),
                 armR=[80, 20, 40], armL=[80, 20, 40]), "inout"),
        (4, pose(pelvis=[0.4, 0, 7.4], lean=10, R=dict(foot=[0.8, 2.6, A]), L=dict(foot=[0.8, -2.6, A]),
                 armR=[84, 18, 30], armL=[84, 18, 30]), "out"),
        (5, pose(pelvis=[-0.4, 0, 7.0], lean=-4, squash=0.08, R=dict(foot=[0.6, 2.6, A]), L=dict(foot=[0.0, -2.6, A + 0.8], foot_pitch=30),
                 armR=[70, 16, 90], armL=[70, 16, 90]), "inout"),
        (6, pose(pelvis=[-0.6, 0, 7.2], lean=4, R=dict(foot=[0.6, 2.6, A]), L=dict(foot=[-1.0, -2.6, A]), **HOLD), "inout"),
        (8, pose(pelvis=[-0.4, 0, 7.6], lean=8, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[-0.6, -2.4, A]), **HOLD), "hold"),
    ]
    fr = gloves(interpolate(K, 9))
    c = 4
    bc = ball_at_hands(fr[c], fwd=1.6)
    incoming(fr, c, bc, 7.0, drop=0.3)
    for f in range(c + 1, 9):
        fr[f]["ball"] = ball_at_hands(fr[f], fwd=1.0)
    write("gk_catch_chest", fr, [80, 80, 80, 70, 60, 90, 100, 110, 130], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow=ALLOW_HOLD, events={"hand_contact": c, "secure": 6},
          atlas={"note": "chest-height catch: gloves out (W shape), cushion back a step (f5), clutch (f6). Align the "
                         "engine's ball with ball[0..4].", "ball_owner": "anim (held at the end)"})


def catch_high():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (1, pose(pelvis=[0.2, 0, 6.0], lean=20, squash=0.16, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]),
                 armR=[-30, 20, 40], armL=[-30, 20, 40]), "snap"),
        (3, pose(pelvis=[0.4, 0, 11.4], lean=-6, R=dict(foot=[0.0, 2.2, A + 3.4], foot_pitch=40),
                 L=dict(foot=[1.0, -2.2, A + 4.6], foot_pitch=20, knee=[1, 0, 0.4]), armR=[150, 20, 20], armL=[150, 20, 20]), "out"),
        (5, pose(pelvis=[0.6, 0, 12.2], lean=-10, R=dict(foot=[-0.4, 2.2, A + 4.0], foot_pitch=45),
                 L=dict(foot=[1.2, -2.2, A + 5.4], foot_pitch=20, knee=[1, 0, 0.4]), armR=[165, 18, 15], armL=[165, 18, 15]), "in"),
        (7, pose(pelvis=[0.6, 0, 9.6], lean=6, R=dict(foot=[0.4, 2.2, A + 2.0], foot_pitch=20),
                 L=dict(foot=[0.8, -2.2, A + 2.4], foot_pitch=20), **HOLD), "in"),
        (8, pose(pelvis=[0.6, 0, 6.4], lean=14, squash=0.16, R=dict(foot=[0.6, 2.6, A]), L=dict(foot=[0.8, -2.6, A]),
                 **HOLD), "out"),
        (9, pose(pelvis=[0.6, 0, 7.6], lean=8, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.8, -2.4, A]), **HOLD), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    c = 5
    bc = ball_at_hands(fr[c], fwd=0.4, up=-2.0)
    incoming(fr, c, bc, 5.0, drop=-0.8)
    for f in range(c + 1, 10):
        fr[f]["ball"] = ball_at_hands(fr[f], fwd=1.0, up=-1.5)
    write("gk_catch_high", fr, [80, 90, 70, 70, 80, 90, 90, 80, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow=ALLOW_HOLD, events={"takeoff": 2, "hand_contact": c, "secure": 7, "land": 8},
          atlas={"note": "jump catch (knee up for protection): gloves meet the ball above the head at the apex (f5), "
                         "pull it down to the chest, land.", "ball_owner": "anim (held at the end)"})


# ------------------------------------------------------------------ dives (to the keeper's right; left = mirror)
def dive(high, ending):
    zc = 9.6 if high else 3.4
    arms_reach = dict(armR=[10, 165, 10], armL=[20, 150, 10])
    W = [
        wk(0, pel=[0, 0, 7.2], R=[0.4, 2.6, A], L=[0.4, -2.6, A], lean=14, **READY_ARMS),
        wk(1, pel=[0, 0.6, 6.4], R=[0.4, 4.0, A], L=[0.4, -2.4, A], lean=12, roll=6, squash=0.12,
           armR=[40, 60, 60], armL=[40, 40, 60]),
        wk(2, pel=[0, 2.2, 7.0 if high else 6.2], R=[0.4, 4.0, A], L=[0.2, -0.8, A + 1.6, 30], lean=6,
           roll=30, armR=[20, 120, 30], armL=[30, 110, 30]),
        wk(3, pel=[0, 4.6, 8.8 if high else 5.4], R=[0.4, 4.4, A + 0.8, 40], L=[0.0, 0.8, A + 3.4, 30], lean=2,
           roll=58, **arms_reach),
        wk(4, pel=[0.2, 7.2, 10.2 if high else 4.2], R=[0.2, 4.6, A + (5.0 if high else 2.4), 40],
           L=[0.0, 3.4, A + (6.0 if high else 3.0), 30], lean=0, roll=78, **arms_reach),
        wk(5, pel=[0.3, 9.0, zc], R=[0.2, 5.4, A + (5.4 if high else 1.8), 40], L=[0.0, 4.4, A + (6.4 if high else 2.6), 30],
           lean=0, roll=84, armR=[10, 170, 5], armL=[20, 160, 5]),
        wk(6, pel=[0.3, 10.0, 6.4 if high else 2.8], R=[0.2, 6.6, A + (3.2 if high else 1.2), 40],
           L=[0.0, 5.6, A + (4.0 if high else 2.0), 30], lean=0, roll=86, armR=[15, 165, 20], armL=[20, 155, 20]),
        wk(7, pel=[0.3, 10.6, 2.3], R=[0.2, 7.2, A + 0.6, 40], L=[0.0, 6.4, A + 1.2, 30], lean=0, roll=88, squash=0.12,
           armR=[20, 160, 30], armL=[25, 150, 30]),
        wk(8, pel=[0.3, 11.0, 2.2], R=[0.2, 7.6, A + 0.4, 40], L=[0.0, 6.8, A + 1.0, 30], lean=0, roll=88,
           armR=[20, 160, 30], armL=[25, 150, 30]),
    ]
    if ending == "catch":
        W += [wk(10, pel=[0.3, 11.0, 2.4], R=[1.6, 8.6, A + 0.6, 40, 0, [1, 0, 0]], L=[1.2, 7.4, A + 1.6, 30, 0, [1, 0, 0]],
                 lean=20, roll=86, **HOLD),
              wk(11, pel=[0.3, 11.0, 2.4], R=[1.6, 8.6, A + 0.6, 40, 0, [1, 0, 0]], L=[1.2, 7.4, A + 1.6, 30, 0, [1, 0, 0]],
                 lean=22, roll=86, **HOLD)]
    else:
        W += [wk(10, pel=[0.3, 11.0, 2.2], R=[0.2, 7.6, A + 0.4, 40], L=[0.0, 6.8, A + 1.0, 30], lean=6, roll=86,
                 armR=[40, 120, 40], armL=[40, 110, 40]),
              wk(11, pel=[0.3, 11.0, 2.4], R=[0.6, 7.6, A + 0.4, 40], L=[0.4, 6.8, A + 1.0, 30], lean=10, roll=84,
                 armR=[50, 90, 50], armL=[50, 80, 50])]
    raw = interp_world(W, 12)
    fr, rl = to_local(raw)
    gloves(fr)
    pels = [w["pel"] for w in raw]
    yaws = [0.0] * 12
    c = 5
    h = R.skeleton(fr[c], 0.0)["armR"]["wr"]   # leading glove
    hw = [pels[c][0] + h[0], pels[c][1] + h[1] + 0.8, max(0.0, h[2] - 2.0)]
    bw = []
    for f in range(12):
        if f <= c:
            k = c - f
            bw.append([hw[0] + 6.0 * k, hw[1] + 0.2 * k, hw[2] + (0.4 * k if high else 0.0)])
        elif ending == "catch":
            hh = hands(fr[f])
            bw.append([pels[f][0] + hh[0] + 1.0, pels[f][1] + hh[1] + (0.8 if f < 9 else 0.0), max(0.0, hh[2] - 2.0)])
        else:
            bw.append(None)
    ball_from_world(fr, pels, yaws, bw)
    fr[7]["dust"] = [[0.0, 2.0, 2.2], [0.0, -3.0, 1.8], [0.0, 6.0, 1.6]]
    fr[8]["dust"] = [[0.0, 3.0, 2.6], [0.0, -4.0, 2.0]]
    fr[9]["dust"] = [[0.0, 4.0, 1.8]]
    return fr, rl, c


def dives():
    for high in (False, True):
        for ending in ("catch", "parry"):
            fr, rl, c = dive(high, ending)
            nm = "gk_dive_%s_R%s" % ("high" if high else "low", "" if ending == "catch" else "_parry")
            ev = {"push": 2, "hand_contact": c, "land": 7}
            if ending == "catch":
                ev["secure"] = 10
                own = "anim (held at the end)"
            else:
                ev["release"] = c
                own = "anim until release"
            ms = [70, 80, 60, 50, 50, 60, 70, 60, 90, 100, 110, 140]
            allow = {d: 7 for d in ("E", "SE", "S", "SW", "W", "NW", "N", "NE")} if ending == "catch" else {"N": 3}
            meta = dict(loop=False, ball_solve=True, solver_no_mirror=True, ball_hidden_allow=allow, cheat="side",
                        root_local_px=rl, events=ev, holds=[11])
            note = ("full-stretch %s dive to the keeper's %%s: power step, push, fly (f3-5), gloves meet the ball "
                    "(f5), land on the side with dust (f7)" % ("high" if high else "low"))
            note += (", ball pulled into the chest (catch)." if ending == "catch" else
                     ", ball palmed wide (parry, engine takes it on f%d)." % (c + 1))
            launch = {} if ending == "catch" else {"speed_mps": 9, "elev_deg": 15 if high else 5,
                                                   "direction": "wide of the dive (away from goal)"}
            write(nm, fr, ms, launch=launch, atlas={"note": note % "RIGHT", "ball_owner": own,
                                                    "chain": "gk_get_up_R"}, **meta)
            frl = [mirror(p) for p in fr]
            write(nm.replace("_R", "_L"), frl, ms, launch=launch,
                  atlas={"note": note % "LEFT", "ball_owner": own, "chain": "gk_get_up_L"},
                  **dict(meta, root_local_px=[[a, -b] for a, b in rl]))
    return dive(False, "catch")[0][-1]


def get_up(lying):
    lying = dict(lying)
    lying.pop("ball", None)
    lying.pop("dust", None)
    K = [
        (0, lying, "inout"),
        (3, pose(pelvis=[0, 0.6, 3.6], lean=30, roll=40, R=dict(foot=[-1.0, 2.6, A], foot_pitch=60, knee=[1, 0, -0.6]),
                 L=dict(foot=[1.2, -1.0, A]), armR=[60, 80, 30], armL=[40, 40, 40]), "inout"),
        (5, pose(pelvis=[0, 0.2, 5.0], lean=24, roll=14, R=dict(foot=[-0.6, 2.6, A], foot_pitch=40),
                 L=dict(foot=[1.4, -2.2, A]), armR=[30, 40, 40], armL=[30, 40, 40]), "inout"),
        (7, pose(pelvis=[0, 0, 6.6], lean=16, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.6, -2.6, A]),
                 **READY_ARMS), "inout"),
        (9, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    ms = [100, 90, 80, 80, 80, 80, 80, 90, 100, 120]
    write("gk_get_up_R", fr, ms, loop=False, cheat="side", events={"standing": 7},
          atlas={"note": "keeper gets up from a dive to its right (lying on the right side) back to the set position"})
    write("gk_get_up_L", [mirror(p) for p in fr], ms, loop=False, cheat="side", events={"standing": 7},
          atlas={"note": "keeper gets up from a dive to its left back to the set position"})


# ------------------------------------------------------------------ punch / tip over
def punch():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (1, pose(pelvis=[0.4, 0, 6.0], lean=18, squash=0.14, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[1.6, -2.4, A]),
                 armR=[70, 20, 120], armL=[70, 20, 120]), "snap"),
        (3, pose(pelvis=[1.0, 0, 11.0], lean=-4, R=dict(foot=[0.6, 2.2, A + 3.0], foot_pitch=40),
                 L=dict(foot=[2.0, -2.2, A + 4.4], foot_pitch=20, knee=[1, 0, 0.4]), armR=[110, 14, 120], armL=[110, 14, 120]), "snap"),
        (5, pose(pelvis=[1.4, 0, 11.8], lean=4, R=dict(foot=[0.4, 2.2, A + 3.4], foot_pitch=40),
                 L=dict(foot=[2.2, -2.2, A + 4.8], foot_pitch=20, knee=[1, 0, 0.4]), armR=[140, 8, 0], armL=[140, 8, 0]), "out"),
        (6, pose(pelvis=[1.6, 0, 10.6], lean=6, R=dict(foot=[0.6, 2.2, A + 2.4], foot_pitch=30),
                 L=dict(foot=[2.2, -2.2, A + 3.6], foot_pitch=20), armR=[150, 10, 0], armL=[150, 10, 0]), "in"),
        (8, pose(pelvis=[1.8, 0, 6.4], lean=14, squash=0.14, R=dict(foot=[1.6, 2.6, A]), L=dict(foot=[2.4, -2.6, A]),
                 armR=[40, 30, 60], armL=[40, 30, 60]), "out"),
        (9, pose(pelvis=[1.8, 0, 7.2], lean=14, R=dict(foot=[1.6, 2.6, A]), L=dict(foot=[2.0, -2.6, A]), **READY_ARMS), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    c = 5
    bc = ball_at_hands(fr[c], fwd=0.8, up=-2.0)
    incoming(fr, c, bc, 4.0, drop=-1.0)
    for f in range(c + 1, 10):
        fr[f].pop("ball", None)
    write("gk_punch", fr, [80, 90, 60, 60, 70, 50, 80, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, events={"takeoff": 2, "hand_contact": c, "release": c, "land": 8},
          launch={"speed_mps": 14, "elev_deg": 40}, holds=[9],
          atlas={"note": "two-fisted punch clear: spring with the knee up, fists cocked (f3), punch through the ball "
                         "at the apex (f5), land.", "ball_owner": "anim until release"})


def tip_over():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (1, pose(pelvis=[-0.6, 0.4, 6.2], lean=8, squash=0.12, R=dict(foot=[-1.0, 2.8, A]), L=dict(foot=[0.2, -2.4, A]),
                 armR=[60, 40, 60], armL=[40, 30, 60]), "snap"),
        (3, pose(pelvis=[-1.6, 1.2, 10.8], lean=-18, roll=14, R=dict(foot=[-1.0, 2.6, A + 4.2], foot_pitch=40),
                 L=dict(foot=[-0.6, -1.6, A + 3.0], foot_pitch=30), armR=[160, 25, 10], armL=[60, 50, 50]), "out"),
        (5, pose(pelvis=[-2.0, 1.6, 11.6], lean=-26, roll=18, R=dict(foot=[-1.4, 2.6, A + 4.6], foot_pitch=40),
                 L=dict(foot=[-1.0, -1.2, A + 3.6], foot_pitch=30), armR=[178, 18, 0], armL=[50, 60, 40]), "in"),
        (7, pose(pelvis=[-2.4, 1.6, 8.0], lean=-10, roll=10, R=dict(foot=[-2.0, 2.8, A + 1.6], foot_pitch=30),
                 L=dict(foot=[-1.6, -1.8, A + 1.2], foot_pitch=20), armR=[120, 40, 30], armL=[40, 50, 40]), "in"),
        (8, pose(pelvis=[-2.6, 1.4, 6.0], lean=10, squash=0.16, R=dict(foot=[-2.2, 3.0, A]), L=dict(foot=[-1.8, -2.0, A]),
                 armR=[40, 40, 50], armL=[30, 40, 50]), "out"),
        (9, pose(pelvis=[-2.6, 1.2, 7.2], lean=14, R=dict(foot=[-2.2, 3.0, A]), L=dict(foot=[-2.0, -2.2, A]),
                 **READY_ARMS), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    c = 5
    sk = R.skeleton(fr[c], 0.0)
    w = sk["armR"]["wr"]
    bc = [round(w[0] + 0.6, 2), round(w[1], 2), round(w[2] + 0.5, 2)]
    incoming(fr, c, bc, 3.6, drop=0.2)
    for f in range(c + 1, 10):
        fr[f].pop("ball", None)
    write("gk_tip_over", fr, [80, 90, 60, 60, 70, 60, 80, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, events={"takeoff": 2, "hand_contact": c, "release": c, "land": 8},
          launch={"speed_mps": 8, "elev_deg": 75, "direction": "up and back over the bar"},
          atlas={"note": "fingertip save: back-step, leap, top hand stretches up-back and flicks the ball over the "
                         "bar (f5), land.", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ distribution
def throw():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, R=dict(foot=[0.0, 2.2, A]), L=dict(foot=[0.6, -2.2, A]), **HOLD), "inout"),
        (2, pose(pelvis=[-0.6, 0, 7.4], lean=-8, twist=-30, R=dict(foot=[-0.6, 2.4, A]), L=dict(foot=[2.6, -2.0, A + 1.0], foot_pitch=-10),
                 armR=[-70, 60, 60], armL=[90, 30, 20]), "inout"),
        (4, pose(pelvis=[0.2, 0, 7.0], lean=-12, twist=-36, squash=0.06, R=dict(foot=[-0.6, 2.4, A]),
                 L=dict(foot=[3.0, -2.0, A]), armR=[-90, 70, 80], armL=[100, 30, 10]), "snap"),
        (6, pose(pelvis=[1.2, 0, 7.4], lean=14, twist=18, R=dict(foot=[-0.6, 2.4, A + 0.8], foot_pitch=40),
                 L=dict(foot=[3.0, -2.0, A]), armR=[150, 30, 10], armL=[-20, 40, 40]), "out"),
        (7, pose(pelvis=[1.8, 0, 7.4], lean=22, twist=26, R=dict(foot=[0.0, 2.4, A + 1.6], foot_pitch=50),
                 L=dict(foot=[3.0, -2.0, A]), armR=[60, 20, 10], armL=[-40, 40, 40]), "inout"),
        (9, pose(pelvis=[2.2, 0, 7.8], lean=10, R=dict(foot=[3.4, 2.2, A]), L=dict(foot=[3.0, -2.2, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    c = 6
    for f in range(10):
        if f <= c:
            if f == 0:
                fr[f]["ball"] = ball_at_hands(fr[f], fwd=1.0, up=-1.5)
            else:
                w = R.skeleton(fr[f], 0.0)["armR"]["wr"]
                fr[f]["ball"] = [round(w[0] + 0.4, 2), round(w[1] + 0.4, 2), round(max(0.0, w[2] - 1.0), 2)]
        else:
            fr[f].pop("ball", None)
    write("gk_throw", fr, [90, 90, 90, 100, 120, 50, 50, 80, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, events={"windup_peak": 4, "hand_contact": c, "release": c},
          launch={"speed_mps": 16, "elev_deg": 20},
          atlas={"note": "overarm throw: side-on, ball cocked behind the head (f4), whip over the top and release "
                         "(f6).", "ball_owner": "anim until release"})


def roll_out():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, R=dict(foot=[0.0, 2.2, A]), L=dict(foot=[0.6, -2.2, A]), **HOLD), "inout"),
        (2, pose(pelvis=[-0.4, 0, 6.6], lean=16, twist=-20, R=dict(foot=[-1.0, 2.4, A]), L=dict(foot=[2.4, -2.2, A + 0.8]),
                 armR=[-70, 15, 20], armL=[40, 30, 40]), "inout"),
        (4, pose(pelvis=[0.6, 0, 5.2], lean=30, twist=0, squash=0.08, R=dict(foot=[-1.6, 2.4, A + 0.4], foot_pitch=60,
                 knee=[1, 0, -0.6]), L=dict(foot=[3.0, -2.2, A]), armR=[10, 10, 5], armL=[30, 40, 40]), "out"),
        (5, pose(pelvis=[1.0, 0, 5.2], lean=30, twist=10, R=dict(foot=[-1.6, 2.4, A + 0.4], foot_pitch=60,
                 knee=[1, 0, -0.6]), L=dict(foot=[3.0, -2.2, A]), armR=[35, 10, 0], armL=[20, 40, 40]), "out"),
        (7, pose(pelvis=[1.4, 0, 6.8], lean=16, R=dict(foot=[-0.6, 2.4, A]), L=dict(foot=[3.0, -2.2, A]),
                 armR=[50, 15, 10], armL=[0, 30, 40]), "inout"),
        (8, pose(pelvis=[1.8, 0, 7.8], lean=8, R=dict(foot=[1.6, 2.2, A]), L=dict(foot=[3.0, -2.2, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = gloves(interpolate(K, 9))
    c = 5
    for f in range(9):
        if f == 0:
            fr[f]["ball"] = ball_at_hands(fr[f], fwd=1.0, up=-1.5)
        elif f <= c:
            w = R.skeleton(fr[f], 0.0)["armR"]["wr"]
            fr[f]["ball"] = [round(w[0] + 0.8, 2), round(w[1], 2), round(max(0.0, w[2] - 1.6), 2)]
        else:
            fr[f].pop("ball", None)
    write("gk_roll_out", fr, [90, 90, 90, 90, 70, 60, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, events={"windup_peak": 2, "hand_contact": c, "release": c},
          launch={"speed_mps": 10, "elev_deg": 0, "rolling": True},
          atlas={"note": "bowling roll-out: step, low crouch, under-arm swing, ball released along the grass (f5).",
                 "ball_owner": "anim until release"})


def goal_kick():
    import author_c as C
    C.write_orig = C.write

    def w2(name, frames, durations, **meta):
        if name == "lofted_pass":
            name = "gk_goal_kick"
            gloves(frames)
            meta["launch"] = {"speed_mps": 25, "elev_deg": 30}
            meta["atlas"]["note"] = ("Keeper goal kick: run-up, wide plant behind the ball, lean back, laces under "
                                     "the ball (f5), leg finishes high. Ball path stops at release; the engine owns "
                                     "the ball afterwards.")
        return C.write_orig(name, frames, durations, **meta)
    C.write = w2
    C.lofted_pass()
    C.write = C.write_orig


# ------------------------------------------------------------------ smother at the feet (2 actors)
def smother():
    W = [
        wk(0, pel=[0, 0, 7.6], R=[-1.6, 2.2, A + 1.4, 40], L=[1.8, -2.2, A], lean=16, armR=[-30, 30, 70], armL=[30, 30, 70]),
        wk(1, pel=[2.2, 0, 7.4], R=[3.6, 2.2, A], L=[0.0, -2.2, A + 1.4, 40], lean=20, armR=[30, 30, 70], armL=[-30, 30, 70]),
        wk(2, pel=[4.2, 0, 6.2], R=[3.6, 2.2, A], L=[5.4, -2.2, A + 0.8], lean=34, squash=0.1, armR=[60, 30, 40],
           armL=[60, 30, 40]),
        wk(3, pel=[6.6, 0.4, 5.0], R=[3.8, 2.4, A + 1.2, 50], L=[6.0, -2.2, A], lean=50, roll=14, armR=[100, 25, 20],
           armL=[100, 25, 20]),
        wk(4, pel=[8.8, 0.8, 3.6], R=[4.6, 2.6, A + 2.2, 60], L=[5.6, -1.6, A + 1.4, 50], lean=68, roll=26,
           armR=[120, 20, 10], armL=[120, 20, 10]),
        wk(5, pel=[10.2, 1.0, 2.6], R=[5.6, 2.8, A + 1.6, 70], L=[6.2, -1.2, A + 1.0, 60], lean=78, roll=34,
           armR=[125, 18, 15], armL=[125, 18, 15]),
        wk(6, pel=[10.6, 1.0, 2.4], R=[6.6, 3.4, A + 0.8, 70], L=[7.0, -0.6, A + 0.8, 60], lean=72, roll=46,
           squash=0.1, armR=[100, 20, 60], armL=[100, 20, 60]),
        wk(8, pel=[10.6, 1.0, 2.6], R=[8.4, 4.2, A + 0.6, 0, 0, [1, 0, 0.6]], L=[8.6, 0.6, A + 1.2, 0, 0, [1, 0, 0.6]],
           lean=40, roll=60, **HOLD),
        wk(9, pel=[10.6, 1.0, 2.6], R=[8.4, 4.2, A + 0.6, 0, 0, [1, 0, 0.6]], L=[8.6, 0.6, A + 1.2, 0, 0, [1, 0, 0.6]],
           lean=42, roll=60, **HOLD),
    ]
    raw = interp_world(W, 10)
    fr, rl = to_local(raw)
    gloves(fr)
    pels = [w["pel"] for w in raw]
    c = 5
    h = hands(fr[c])
    hw = [pels[c][0] + h[0] + 1.6, pels[c][1] + h[1], 0.0]
    bw = []
    for f in range(10):
        if f <= c:
            k = c - f
            bw.append([hw[0] - 0.3 * k, hw[1] - 0.2 * k, 0.0])   # attacker's touch carries it slightly towards GK
        else:
            hh = hands(fr[f])
            bw.append([pels[f][0] + hh[0] + 0.8, pels[f][1] + hh[1], max(0.0, hh[2] - 2.2)])
    ball_from_world(fr, pels, [0.0] * 10, bw)
    fr[5]["dust"] = [[0.0, 2.6, 2.0], [-3.0, -1.4, 1.6]]
    fr[6]["dust"] = [[-1.0, 3.0, 2.4]]
    write("gk_smother", fr, [70, 70, 70, 60, 60, 60, 90, 100, 110, 140], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow=ALLOW_HOLD, root_local_px=rl, holds=[9],
          events={"rush": 0, "launch": 3, "hand_contact": c, "secure": 8, "steal_window": [4, 6]},
          atlas={"note": "keeper rushes out and spreads at the attacker's feet, gloves on the ball (f5), curls round "
                         "it (f8).",
                 "partner": {"anim": "tackled", "offset_local_m": [1.25, 0.0], "facing": "opposite",
                             "start_on_frame": 5},
                 "ball_owner": "anim (held at the end)"})


if __name__ == "__main__":
    ready()
    catch_low()
    catch_chest()
    catch_high()
    lying = dives()
    get_up(lying)
    punch()
    tip_over()
    throw()
    roll_out()
    goal_kick()
    smother()
    print("batch E moves written")
