#!/usr/bin/env python3
"""Batch W: carrying turns, outside-foot receive on the run, jog stop, keeper set hop, recovery slide, 50/50 block,
back header, side-on aerial duel.

    python3 author_w.py && python3 build3.py <moves> && python3 qa3.py && python3 hitbox.py
"""
import copy
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, gait, mirror, write, ANKLE as A, ROOT  # noqa: E402
from author_l import interpolate  # noqa: E402
from author_e import gloves, READY_ARMS  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = []
STAND = dict(R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]))


def W(name, *a, **k):
    MOVES.append(name)
    return write(name, *a, **k)


def load(name):
    return copy.deepcopy(json.load(open(os.path.join(ROOT, "moves", name + ".json"))))


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


# ------------------------------------------------------------------ 1. carrying turns
def dribble_turn(deg, n, name):
    dr = load("dribble")
    src = dr["frames"]
    d = dr["body_travel_px_per_frame"]
    order = [(5 + i) % 10 for i in range(n)]                # touch frame (dribble f9) lands on index 4
    fr = [copy.deepcopy(src[k]) for k in order]
    c = order.index(9)
    t0, t1 = c - 1, n - 2                                  # the body turns from just before the touch
    yaws = []
    for f in range(n):
        u = 0 if f < t0 else (1 if f >= t1 else (f - t0) / (t1 - t0))
        yaws.append(deg * (u * u * (3 - 2 * u)))
    pts, x, y = [], 0.0, 0.0
    for f, p in enumerate(fr):
        p["yaw"] = round(yaws[f], 2)
        p["lean"] = p.get("lean", 11) + 4 * math.sin(math.pi * min(1, max(0, (f - t0) / max(1, t1 - t0))))
        p["roll"] = round(deg / 90 * 10 * math.sin(math.pi * min(1, max(0, (f - t0) / max(1, t1 - t0)))), 2)
        a = math.radians(yaws[f])
        if f:
            x += d * math.cos(a)
            y += d * math.sin(a)
        pts.append([x, y])
    rl = [[0.0, 0.0]] + [[round(b[0] - a_[0], 3), round(b[1] - a_[1], 3)] for a_, b in zip(pts, pts[1:])]
    # the turning touch: inside of the right foot steers the ball round on f(c)
    tt = toe(fr[c])
    fr[c]["ball"] = [round(tt[0] + 1.0, 2), round(tt[1] - 0.2, 2), 0.0]
    fr[c]["front"] = ["legR"]
    steps = round(deg / 45)
    ms = [70] * n
    note = ("carrying turn {s} {a} deg: dribble legs and ball rhythm, the body banks and turns {a} deg over f{t0}-{t1}, "
            "the inside of the {foot} foot steers the ball round on f{c} so it never leaves the foot; ends facing "
            "dirs[(i{sg}{st})%8]. ~{m} m of root motion along the curve.")
    allow = {d: 3 for d in R.DIRS}                         # no left-foot mirroring: it would flip the turn
    W(name + "_R", fr, ms, loop=False, ball_solve=True, solver_no_mirror=True, ball_hidden_allow=allow, root_local_px=rl,
      events={"touch_R": [c], "turn": t0},
      atlas={"end_turn": steps, "ball_owner": "anim",
             "note": note.format(s="RIGHT", a=deg, t0=t0, t1=t1, foot="right", c=c, sg="+", st=steps,
                                 m=round(n * d / 16, 2))})
    W(name + "_L", [mirror(p) for p in fr], ms, loop=False, ball_solve=True, solver_no_mirror=True, ball_hidden_allow=allow,
      root_local_px=[[a_, -b] for a_, b in rl], events={"touch_L": [c], "turn": t0},
      atlas={"end_turn": -steps, "ball_owner": "anim",
             "note": note.format(s="LEFT", a=deg, t0=t0, t1=t1, foot="left", c=c, sg="-", st=steps,
                                 m=round(n * d / 16, 2))})


# ------------------------------------------------------------------ 2. outside-foot receive on the run
def receive_outside_run():
    n, d = 10, 3.4
    fr = gait(n, d, 3, 3.4, 8.3, 9, 42, 85, bob=0.8, sq=0.06)
    c = 4
    fr[c]["R"] = dict(foot=[3.0, 2.8, A + 0.8], foot_pitch=-5, foot_yaw=40)
    fr[c]["front"] = ["legR"]
    fr[c - 1]["R"] = dict(foot=[1.0, 2.4, A + 1.6], foot_pitch=20)
    t = toe(fr[c])
    b = [t[0] + 0.6, t[1] + 1.6]
    cum = [f * d for f in range(n)]
    for f, p in enumerate(fr):
        if f <= c:                                    # rolls in from ahead (world)
            wx = b[0] + cum[c] + 5.0 * (c - f)
            p["ball"] = [round(wx - cum[f], 2), round(b[1], 2), 0.0]
        else:                                         # cushioned out into the right lane, carried on
            k = f - c
            wx = b[0] + cum[c] + 4.2 * k
            p["ball"] = [round(wx - cum[f], 2), round(b[1] + 0.5 * min(k, 2), 2), 0.0]
    W("receive_outside_run", fr, [75] * n, loop=False, ball_solve=True, ball_hidden_allow={"N": 3},
      root_m=[0.0] + [round(d / 16, 4)] * (n - 1), events={"touch_R": [c], "control": c + 1},
      atlas={"note": "first touch with the OUTSIDE of the right boot on the run (jog speed, 0.21 m per frame = "
                     "2.8 m/s at 75 ms): the pass comes in from ahead, the toes turn in and the outside of the boot "
                     "cushions it out into the right lane (f4) and he carries on without breaking stride. Align the "
                     "engine's pass with ball[0..4].", "ball_owner": "anim"})


# ------------------------------------------------------------------ 3. jog stop
def jog_stop():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=9, R=dict(foot=[-2.0, 2.0, A + 1.4], foot_pitch=35), L=dict(foot=[2.0, -2.2, A]),
                 armR=[30, 20, 80], armL=[-30, 20, 80]), "inout"),
        (1, pose(pelvis=[0, 0, 7.8], lean=2, R=dict(foot=[1.6, 2.2, A], foot_pitch=-15), L=dict(foot=[-0.4, -2.2, A + 0.8], foot_pitch=25),
                 armR=[0, 25, 60], armL=[0, 25, 60]), "out"),
        (2, pose(pelvis=[0, 0, 7.5], lean=-3, squash=0.04, R=dict(foot=[0.8, 2.2, A]), L=dict(foot=[0.8, -2.4, A]),
                 armR=[-5, 30, 45], armL=[5, 30, 45]), "inout"),
        (3, pose(pelvis=[0, 0, 7.7], lean=5, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[0, 22, 40], armL=[0, 22, 40]), "inout"),
        (4, pose(pelvis=[0, 0, 7.8], lean=8, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    W("jog_stop", interpolate(K, 5), [80, 100, 110, 120, 140], loop=False, root_m=[0.0, 0.2, 0.1, 0.03, 0.0], holds=[4],
      events={"brake": 1, "plant": 2, "settle": 3},
      atlas={"note": "jog -> stop: two short pull-up steps (0.33 m of root_m), no dust, settle into idle."})


# ------------------------------------------------------------------ 4. keeper set hop
def gk_set_hop():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (1, pose(pelvis=[0, 0, 8.4], lean=12, R=dict(foot=[0.4, 2.6, A + 1.2], foot_pitch=30), L=dict(foot=[0.4, -2.6, A + 1.2], foot_pitch=30),
                 armR=[50, 34, 60], armL=[50, 34, 60]), "in"),
        (2, pose(pelvis=[0, 0, 6.4], lean=18, squash=0.1, R=dict(foot=[0.4, 3.2, A]), L=dict(foot=[0.4, -3.2, A]),
                 armR=[40, 40, 60], armL=[40, 40, 60]), "out"),
        (3, pose(pelvis=[0, 0, 6.6], lean=18, R=dict(foot=[0.4, 3.2, A]), L=dict(foot=[0.4, -3.2, A]),
                 armR=[42, 42, 62], armL=[42, 42, 62]), "hold"),
    ]
    W("gk_set_hop", gloves(interpolate(K, 4)), [60, 70, 70, 200], loop=False, holds=[3], events={"hop": 1, "set": 2},
      atlas={"note": "keeper split-step: a tiny hop as the shooter strikes and lands set, wide and low (f2); hold f3, "
                     "then any dive / catch. Play it so f2 lands on the shot's contact frame."})


# ------------------------------------------------------------------ 5. recovery slide from behind/side
def chase_slide():
    mv = load("tackle")
    fr = mv["frames"]
    root = [0.25, 0.1, 0.35, 0.45, 0.35, 0.25, 0.12, 0.05, 0.02, 0.0]
    old = mv["root_m"]
    c = mv["events"]["contact"]
    co = [sum(old[:f + 1]) * 16 for f in range(10)]
    cn = [sum(root[:f + 1]) * 16 for f in range(10)]
    for f, p in enumerate(fr):
        if p.get("ball") is not None and f <= c:
            # ball world-fixed under the NEW root: local x = ball_c + (cn[c] - cn[f])
            p["ball"][0] = round(fr[c]["ball"][0] + (cn[c] - cn[f]), 2)
    for f in (0, 1):
        fr[f]["speed"] = 2
    W("chase_slide", fr, [60, 80, 55, 45, 60, 100, 100, 100, 100, 130], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, root_m=root, events=mv["events"], launch=mv.get("launch", {}),
      atlas={"note": "recovery slide from behind / the side: the slide tackle entered from a sprint (speed lines "
                     "f0-1) with a shorter, flatter slide (1.94 m of root_m); the studs-down boot pokes the ball out "
                     "sideways on contact (f4). Partner: tackled, same facing, 2.0 m ahead from f4.",
             "partner": {"anim": "tackled", "offset_local_m": [2.0, 0.0], "facing": "same", "start_on_frame": 4},
             "ball_owner": "anim until release"})


# ------------------------------------------------------------------ 6. 50/50 block tackle (both play it)
def block_tackle():
    K = [
        (0, pose(pelvis=[0, 0, 8.0], lean=16, R=dict(foot=[-2.0, 2.2, A + 1.2], foot_pitch=35), L=dict(foot=[1.6, -2.2, A]),
                 armR=[30, 25, 70], armL=[-30, 25, 70]), "inout"),
        (1, pose(pelvis=[0.8, 0, 7.4], lean=18, squash=0.06, R=dict(foot=[-1.0, 2.2, A + 1.2], foot_pitch=30), L=dict(foot=[2.4, -2.2, A]),
                 armR=[-20, 40, 60], armL=[30, 45, 60]), "snap"),
        (2, pose(pelvis=[1.6, 0, 7.0], lean=14, R=dict(foot=[4.8, 1.2, A + 1.0], foot_yaw=-60), L=dict(foot=[2.6, -2.2, A]),
                 armR=[-30, 50, 50], armL=[40, 60, 50], front=["legR"]), "out"),
        (3, pose(pelvis=[2.0, 0, 6.8], lean=12, R=dict(foot=[6.6, 1.0, A + 0.8], foot_yaw=-80), L=dict(foot=[2.6, -2.2, A]),
                 armR=[-40, 55, 45], armL=[50, 65, 45], front=["legR"]), "snap"),
        (4, pose(pelvis=[1.4, 0, 7.0], lean=0, roll=6, R=dict(foot=[4.8, 1.6, A + 1.4], foot_yaw=-60), L=dict(foot=[2.6, -2.2, A]),
                 armR=[20, 70, 30], armL=[-20, 70, 30]), "out"),
        (5, pose(pelvis=[0.8, 0, 7.2], lean=-6, R=dict(foot=[2.6, 2.4, A]), L=dict(foot=[1.6, -2.2, A + 0.6], foot_pitch=20),
                 armR=[30, 60, 30], armL=[-30, 60, 30]), "inout"),
        (7, pose(pelvis=[0.8, 0, 7.6], lean=10, R=dict(foot=[2.4, 2.4, A]), L=dict(foot=[1.4, -2.4, A]),
                 armR=[0, 30, 40], armL=[0, 30, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    c = 3
    t = toe(fr[c])
    b = [round(t[0] + 0.6, 2), round(t[1] - 1.6, 2), 0.0]
    for f in range(8):
        if f <= c:
            fr[f]["ball"] = list(b)
        else:
            fr[f].pop("ball", None)
    fr[c]["burst"] = [b[0], b[1], 2.0, 6]
    fr[c]["dust"] = [[b[0], b[1], 1.6]]
    W("block_tackle", fr, [80, 70, 50, 70, 70, 90, 110, 140], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, holds=[7], events={"load": 1, "contact": c, "release": c, "recoil": 4},
      launch={"speed_mps": 4, "elev_deg": 55, "direction": "pops straight up between them, loose (50/50)"},
      atlas={"note": "50/50 block: both players stride in and plant the inside of the right boot through the ball at "
                     "the same moment (f3, burst): the ball pops up loose and both recoil. Both actors play this move "
                     "facing each other ~0.9 m apart (ball sits midway).",
             "partner": {"anim": "block_tackle", "offset_local_m": [0.9, 0.0], "facing": "opposite", "start_on_frame": 0},
             "ball_owner": "anim until release"})


# ------------------------------------------------------------------ 7. back header (ball from behind)
def header_back():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, **STAND, armR=[-10, 25, 50], armL=[10, 25, 50], head_yaw=0), "inout"),
        (1, pose(pelvis=[-0.2, 0, 6.4], lean=4, squash=0.16, R=dict(foot=[0.2, 2.3, A]), L=dict(foot=[0.4, -2.3, A]),
                 armR=[-40, 30, 70], armL=[-40, 30, 70]), "snap"),
        (3, pose(pelvis=[-0.4, 0, 11.0], lean=-18, R=dict(foot=[0.2, 2.0, A + 3.4], foot_pitch=40),
                 L=dict(foot=[0.6, -2.0, A + 3.0], foot_pitch=40), armR=[70, 50, 40], armL=[70, 50, 40]), "out"),
        (4, pose(pelvis=[-0.6, 0, 11.6], lean=-34, R=dict(foot=[0.8, 2.0, A + 4.0], foot_pitch=30),
                 L=dict(foot=[1.2, -2.0, A + 3.6], foot_pitch=30), armR=[90, 60, 30], armL=[90, 60, 30]), "snap"),
        (5, pose(pelvis=[-0.4, 0, 10.6], lean=-6, R=dict(foot=[0.4, 2.0, A + 3.0], foot_pitch=30),
                 L=dict(foot=[0.8, -2.0, A + 2.6], foot_pitch=30), armR=[40, 50, 40], armL=[40, 50, 40]), "in"),
        (6, pose(pelvis=[-0.2, 0, 6.6], lean=14, squash=0.16, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.6, -2.4, A]),
                 armR=[-20, 35, 60], armL=[-20, 35, 60]), "out"),
        (7, pose(pelvis=[-0.2, 0, 7.8], lean=8, **STAND, armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    c = 4
    h = R.skeleton(fr[c], 0.0)["head"]
    tgt = [h[0] - 1.6, h[1], max(0.0, h[2] - 0.6)]
    for f in range(8):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(tgt[0] - 3.8 * k, 2), 0.0, round(tgt[2] + 1.4 * k - 0.05 * k * k, 2)]
        else:
            fr[f].pop("ball", None)
    fr[c]["burst"] = [tgt[0], 0.0, tgt[2] + 3, 4]
    W("header_back", fr, [80, 90, 70, 70, 80, 90, 100, 130], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3, "NE": 3, "NW": 3, "S": 3}, holds=[7],
      events={"crouch": 1, "takeoff": 2, "head_contact": c, "release": c, "land": 6},
      launch={"speed_mps": 11, "elev_deg": 30, "direction": "BACKWARDS (opposite to the row): looped back the way it came"},
      atlas={"note": "back header: a ball dropping from BEHIND him; he jumps, arches right back (f4) and meets it with "
                     "the back/top of the head, looping it back over (launch backwards). Align the engine's ball with "
                     "ball[0..4] (it arrives from behind).", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ 8. side-on aerial duel
def aerial_side():
    win = load("aerial_win")
    fr = win["frames"]
    c = win["events"]["head_contact"]
    for f, p in enumerate(fr):
        p["head_yaw"] = 45 if 2 <= f <= 6 else 0
        p["roll"] = p.get("roll", 0) + (12 if 2 <= f <= 6 else 0)
    h = R.skeleton(fr[c], 0.0)["head"]
    tgt = [h[0] + 0.4, h[1] + 2.4, max(0.0, h[2] - 1.6)]
    for f in range(len(fr)):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(tgt[0], 2), round(tgt[1] + 4.0 * k, 2), round(tgt[2] + 0.8 * k - 0.05 * k * k, 2)]
        else:
            fr[f].pop("ball", None)
    fr[c]["burst"] = [tgt[0], tgt[1], tgt[2] + 3, 4]
    W("aerial_side_win", fr, win["durations"], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3, "NE": 3, "NW": 3}, holds=win.get("holds", []), events=win["events"],
      launch={"speed_mps": 14, "elev_deg": 5, "direction": "glanced on across him (away from the side it came from)"},
      atlas={"note": "side-on aerial duel WON: the ball comes in from his RIGHT (a cross); he rises, turns the head "
                     "and leans into it and glances it on with the side of the forehead (head_contact, small burst). "
                     "Partner aerial_side_lose 0.6 m to his left, same facing.",
             "partner": {"anim": "aerial_side_lose", "offset_local_m": [0.0, -0.6], "facing": "same", "start_on_frame": 0},
             "ball_owner": "anim until release"})
    lose = load("aerial_lose")
    for f, p in enumerate(lose["frames"]):
        p["head_yaw"] = 45 if 2 <= f <= 5 else 0
    W("aerial_side_lose", lose["frames"], lose["durations"], loop=False, cheat=True,
      root_local_px=lose["root_local_px"], holds=lose.get("holds", []), events=lose["events"],
      atlas={"note": "side-on aerial duel LOST: watching the ball come in from the right, he jumps lower, is shouldered "
                     "off it and lands off balance to his left. Partner of aerial_side_win.",
             "partner": {"anim": "aerial_side_win", "offset_local_m": [0.0, 0.6], "facing": "same", "start_on_frame": 0}})


if __name__ == "__main__":
    dribble_turn(45, 8, "dribble_turn_45")
    dribble_turn(90, 10, "dribble_turn_90")
    for fn in (receive_outside_run, jog_stop, gk_set_hop, chase_slide, block_tackle, header_back, aerial_side):
        fn()
    print(len(MOVES), "batch W moves:", " ".join(MOVES))
