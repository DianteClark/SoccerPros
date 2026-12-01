#!/usr/bin/env python3
"""Batch B authoring: ball skills -> moves/*.json.

Ball choreography rule ("lanes"): at true depth the body hides a ball that sits straight ahead on the rows
facing away from the camera, so the ball lives in a RIGHT lane (y ~ +4.5) or LEFT lane (y ~ -4.5), just
outside the feet, and crosses the centre lane in a single frame. One-shot skills also use the 35 deg N/S body
turn (cheat) and the NW row is mirrored where the right lane would face away from the camera.
"""
import copy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, gait, write, ANKLE  # noqa: E402


def to_local(frames_w):
    """frames_w: list of dicts with 'pel' [x,y,z] world-start coords, 'yaw', 'R'/'L' world feet [x,y,z,(pitch,(fyaw))],
    'ball' world [x,y] or None, plus pose extras. Returns (poses, root_local_px)."""
    poses, pts = [], []
    for w in frames_w:
        pel, yaw = w["pel"], w.get("yaw", 0)
        a = math.radians(yaw)
        c, s = math.cos(-a), math.sin(-a)

        def loc(x, y):
            dx, dy = x - pel[0], y - pel[1]
            return [round(dx * c - dy * s, 3), round(dx * s + dy * c, 3)]
        extra = {k: v for k, v in w.items() if k not in ("pel", "yaw", "R", "L", "ball")}
        p = pose(pelvis=[0, 0, pel[2]], yaw=yaw, **extra)
        for side in ("R", "L"):
            v = w[side]
            q = {"foot": loc(v[0], v[1]) + [v[2]]}
            if len(v) > 3:
                q["foot_pitch"] = v[3]
            if len(v) > 4:
                q["foot_yaw"] = v[4]
            if len(v) > 5:
                q["knee"] = v[5]
            p[side] = q
        if w.get("ball") is not None:
            p["ball"] = loc(*w["ball"]) + [0.0]
        poses.append(p)
        pts.append(pel[:2])
    roots = [[0.0, 0.0]] + [[round(b[0] - a[0], 3), round(b[1] - a[1], 3)] for a, b in zip(pts, pts[1:])]
    return poses, roots


def wk(f, **k):
    return (f, k)


def interp_world(keys, n, eases=None):
    """interpolate world-space key dicts (numbers / lists); non-numeric keys taken from the previous key"""
    out = []
    ks = sorted(keys, key=lambda k: k[0])
    for f in range(n):
        prev = max([k for k in ks if k[0] <= f], key=lambda k: k[0])
        nxt = [k for k in ks if k[0] > f]
        if not nxt or prev[0] == f:
            out.append(copy.deepcopy(prev[1]))
            continue
        nx = min(nxt, key=lambda k: k[0])
        t = (f - prev[0]) / (nx[0] - prev[0])
        e = (eases or {}).get(prev[0], "inout")
        t = {"linear": t, "inout": t * t * (3 - 2 * t), "in": t * t, "out": 1 - (1 - t) ** 2}[e]
        d = {}
        for k in set(prev[1]) | set(nx[1]):
            a, b = prev[1].get(k), nx[1].get(k)
            if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                d[k] = a + (b - a) * t
            elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b) and all(
                    isinstance(x, (int, float)) for x in a + b):
                d[k] = [x + (y - x) * t for x, y in zip(a, b)]
            else:
                d[k] = copy.deepcopy(a if a is not None else b)
        out.append(d)
    return out


# ------------------------------------------------------------------ dribble (close control run)
def dribble():
    n = 10
    fr = gait(n, 3.2, 3, 3.0, 8.2, 11, 34, 80, bob=0.7, sq=0.05)
    bx = [8.6, 9.4, 9.9, 10.1, 10.0, 9.6, 9.0, 8.4, 7.6, 6.8]
    for f, p in enumerate(fr):
        p["ball"] = [bx[f], 4.3, 0.0]
    t = fr[9]["R"]
    t["foot"] = [round(t["foot"][0], 3), 2.9, ANKLE + 0.5]
    t["foot_pitch"] = 25
    t["foot_yaw"] = 10
    fr[9]["front"] = ["legR"]
    fr[8]["front"] = ["legR"]
    write("dribble", fr, [72] * n, loop=True, cycle="distance", body_travel_px_per_frame=3.2, events={"touch_R": [9]},
          ball_solve=True,
          atlas={"note": "close-control run: right-foot touch every cycle (f9), ball rolls ahead in the right lane; "
                         "NW row uses the left foot so the ball stays visible", "ball_owner": "anim"})


# ------------------------------------------------------------------ crossover (12, between the feet)
def crossover():
    """12 frames, snappy rhythm: push - cross (1 frame through the centre) - receive - cushion - set - shape."""
    n, d = 12, 1.0
    by = [5.4, 0.0, -5.4, -5.8, -5.9, -5.7, -5.4, 0.0, 5.4, 5.8, 5.9, 5.7]
    bx = [4.8, 5.1, 4.8, 4.5, 4.4, 4.6, 4.8, 5.1, 4.8, 4.5, 4.4, 4.6]
    frames = []
    for f in range(n):
        p = pose()
        # right foot: touch f0 (push) - lands f1 - planted f1..f5 - swings f6, f7 - receives f8, cushions f9-11
        if 1 <= f <= 5:
            R = dict(foot=[3.6 - (f - 1) * d, 2.4, ANKLE])
        elif f in (6, 7):
            R = dict(foot=[[0.8, 2.4][f - 6], [4.0, 5.6][f - 6], ANKLE + [2.0, 2.2][f - 6]], foot_pitch=20)
        else:
            R = dict(foot=[bx[f] - 1.0, by[f] + 1.9, ANKLE + (0.7 if f in (8, 0) else 0.9)], foot_pitch=-5)
        # left foot mirrors with a 6-frame offset
        g = (f + 6) % n
        if 1 <= g <= 5:
            L = dict(foot=[3.6 - (g - 1) * d, -2.4, ANKLE])
        elif g in (6, 7):
            L = dict(foot=[[0.8, 2.4][g - 6], [-4.0, -5.6][g - 6], ANKLE + [2.0, 2.2][g - 6]], foot_pitch=20)
        else:
            L = dict(foot=[bx[f] - 1.0, by[f] - 1.9, ANKLE + (0.7 if g in (8, 0) else 0.9)], foot_pitch=-5)
        p["R"], p["L"] = R, L
        side = 1 if 1 <= f <= 5 else -1
        heading = [-1, -1, -0.6, -0.2, 0, 0.3, 1, 1, 0.6, 0.2, 0, -0.3][f]
        p["pelvis"] = [0, 1.0 * side, 7.3 - (0.5 if f in (2, 8) else 0.0)]
        p["squash"] = 0.1 if f in (2, 8) else 0.0
        p["lean"] = 13
        p["roll"] = 12 * side
        p["twist"] = -16 * (by[f] / 5.0)
        p["armR"] = [-10 + 25 * heading, 45 + 25 * max(0, -side), 50]
        p["armL"] = [-10 - 25 * heading, 45 + 25 * max(0, side), 50]
        p["ball"] = [bx[f], by[f], 0.0]
        if f in (8, 9, 10, 11, 0):
            p["front"] = ["legR"]
        if f in (2, 3, 4, 5, 6):
            p["front"] = ["legL"]
        frames.append(p)
    write("crossover", frames, [60, 45, 70, 80, 80, 70, 60, 45, 70, 80, 80, 70], loop=True, cycle="distance",
          body_travel_px_per_frame=d, ball_solve=True,
          ball_hidden_allow={"N": 2},
          events={"touch_R": [0], "receive_L": [2], "touch_L": [6], "receive_R": [8]},
          atlas={"note": "ball snaps across between the feet in ONE frame each way (f1, f7) at true depth: right foot "
                         "pushes f0, left receives f2, cushions/sets f3-5, pushes back f6, right receives f8.",
                 "ball_owner": "anim"})


# ------------------------------------------------------------------ stepover
def stepover():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[0.6, 2.2, ANKLE]), L=dict(foot=[0.4, -2.2, ANKLE]),
                 armR=[-5, 20, 40], armL=[5, 20, 40], ball=[5.6, 2.4, 0]), "inout"),
        (2, pose(pelvis=[0.3, -0.5, 7.4], lean=12, roll=-8, R=dict(foot=[3.4, 0.4, ANKLE + 2.2], foot_pitch=20),
                 L=dict(foot=[0.4, -2.2, ANKLE]), armR=[10, 45, 40], armL=[-10, 40, 40], ball=[5.6, 2.4, 0],
                 front=["legR"]), "inout"),
        (4, pose(pelvis=[0.6, 0.0, 7.6], lean=14, roll=0, twist=8, R=dict(foot=[6.6, 2.8, ANKLE + 3.6], foot_pitch=10),
                 L=dict(foot=[0.4, -2.2, ANKLE]), armR=[20, 55, 30], armL=[-20, 55, 30], ball=[5.6, 2.4, 0],
                 front=["legR"]), "in"),
        (5, pose(pelvis=[0.6, 0.6, 7.2], lean=14, roll=12, twist=14, R=dict(foot=[5.6, 5.6, ANKLE + 1.6], foot_pitch=0),
                 L=dict(foot=[0.4, -2.2, ANKLE + 0.4], foot_pitch=20), armR=[10, 70, 30], armL=[-20, 50, 40],
                 ball=[5.6, 2.4, 0], front=["legR"]), "out"),
        (6, pose(pelvis=[0.8, 1.4, 6.6], lean=12, roll=20, twist=16, squash=0.1, R=dict(foot=[4.8, 5.6, ANKLE]),
                 L=dict(foot=[0.6, -2.0, ANKLE + 0.6], foot_pitch=30), armR=[0, 80, 30], armL=[-30, 40, 50],
                 ball=[5.6, 2.4, 0]), "inout"),
        (7, pose(pelvis=[0.9, 1.6, 6.5], lean=12, roll=22, twist=12, R=dict(foot=[4.8, 5.6, ANKLE]),
                 L=dict(foot=[2.6, 1.6, ANKLE + 1.2], foot_pitch=10), armR=[0, 80, 30], armL=[-20, 50, 50],
                 ball=[5.7, 2.4, 0], front=["legL"]), "snap"),
        (8, pose(pelvis=[1.2, 1.0, 6.8], lean=14, roll=4, twist=-6, R=dict(foot=[4.8, 5.6, ANKLE], foot_pitch=30),
                 L=dict(foot=[4.4, 4.0, ANKLE + 0.6], foot_pitch=0, foot_yaw=-20), armR=[-20, 60, 40],
                 armL=[20, 50, 40], ball=[5.9, 2.4, 0], front=["legL"]), "out"),
        (9, pose(pelvis=[1.8, 0.2, 7.2], lean=18, roll=-12, twist=-14, R=dict(foot=[3.6, 4.6, ANKLE + 1.4], foot_pitch=40),
                 L=dict(foot=[5.4, 1.0, ANKLE + 1.0], foot_pitch=10), armR=[-40, 40, 70], armL=[40, 40, 70],
                 ball=[7.8, -0.5, 0]), "inout"),
        (10, pose(pelvis=[2.6, -0.8, 7.6], lean=20, roll=-14, twist=-10, R=dict(foot=[4.4, 2.2, ANKLE + 2.4], foot_pitch=30),
                  L=dict(foot=[5.6, -1.2, ANKLE]), armR=[-55, 25, 85], armL=[55, 25, 85], ball=[10.4, -3.0, 0]), "inout"),
        (11, pose(pelvis=[3.6, -1.6, 7.9], lean=22, roll=-8, R=dict(foot=[7.6, 0.6, ANKLE + 1.2], foot_pitch=0),
                  L=dict(foot=[5.6, -1.2, ANKLE + 0.8], foot_pitch=40), armR=[50, 20, 90], armL=[-50, 20, 90],
                  ball=[13.4, -5.0, 0], speed=2), "hold"),
    ]
    fr = interpolate(K, 12)
    write("stepover", fr, [80, 70, 60, 50, 50, 60, 90, 120, 50, 60, 70, 90], loop=False, cheat=True,
          ball_solve=True, ball_hidden_allow={"N": 3}, events={"fake": 4, "plant": 6, "touch_L": [8]},
          atlas={"note": "right leg circles over the ball and plants outside (fake right), weight sells right (f6-7), "
                         "left foot takes it away left (f8). Body stays on the origin; the ball path is relative to "
                         "the feet; the engine owns the ball after f11.", "ball_owner": "anim until f11"})


# ------------------------------------------------------------------ drag-back (+180 turn)
def drag_back():
    W = [
        wk(0, pel=[0, 0, 7.9], yaw=0, R=[0.8, 2.2, ANKLE], L=[0.3, -2.2, ANKLE], ball=[5.6, 3.6], lean=10,
           armR=[-8, 18, 40], armL=[8, 18, 40]),
        wk(2, pel=[0.6, 0.2, 8.3], yaw=0, R=[5.6, 3.6, ANKLE + 3.2, -25], L=[0.6, -2.2, ANKLE], ball=[5.6, 3.6], lean=4,
           armR=[20, 45, 40], armL=[-20, 45, 40], front=["legR"]),
        wk(3, pel=[0.2, 0.2, 8.4], yaw=0, R=[3.8, 3.6, ANKLE + 3.0, -25], L=[0.4, -2.2, ANKLE], ball=[3.8, 3.6], lean=-2,
           armR=[25, 55, 40], armL=[-25, 55, 40], front=["legR"]),
        wk(4, pel=[-0.6, 0.4, 8.6], yaw=10, R=[1.6, 3.6, ANKLE + 3.0, -20], L=[-0.6, -2.0, ANKLE + 1.0, 20],
           ball=[1.8, 3.8], lean=-6, armR=[30, 60, 40], armL=[-30, 60, 40]),
        wk(5, pel=[-1.2, 0.6, 8.0], yaw=45, R=[-0.4, 2.4, ANKLE + 1.6], L=[-1.6, -1.4, ANKLE], ball=[-0.6, 4.2],
           lean=0, roll=10, armR=[10, 60, 40], armL=[-10, 60, 40]),
        wk(6, pel=[-1.6, 0.8, 7.6], yaw=100, R=[-2.6, 2.8, ANKLE + 1.2], L=[-1.6, -1.4, ANKLE], ball=[-2.6, 4.4],
           lean=6, roll=14, squash=0.06, armR=[-10, 50, 50], armL=[10, 50, 50]),
        wk(8, pel=[-2.2, 1.0, 7.6], yaw=170, R=[-3.0, 3.4, ANKLE], L=[-1.0, -1.2, ANKLE + 1.6, 30], ball=[-5.0, 4.4],
           lean=10, roll=6, armR=[-30, 30, 70], armL=[30, 30, 70]),
        wk(9, pel=[-2.8, 1.0, 7.9], yaw=180, R=[-3.0, 3.4, ANKLE, 20], L=[-4.6, -0.8, ANKLE + 1.0], ball=[-6.4, 4.2],
           lean=12, armR=[-35, 20, 80], armL=[35, 20, 80]),
    ]
    fr, rl = to_local(interp_world(W, 10))
    for f in (2, 3):
        fr[f]["front"] = ["legR"]
    write("drag_back", fr, [80, 70, 80, 70, 60, 60, 60, 70, 80, 100], loop=False, cheat=True, ball_solve=True,
          root_local_px=rl, events={"sole": [2], "pull": 3, "turn": 6},
          atlas={"end_turn": 4, "note": "sole on the ball (f2), roll it back past the right foot, hop and turn 180; "
                                        "ends facing dirs[(i+4)%8] with the ball ahead", "ball_owner": "anim"})


# ------------------------------------------------------------------ Cruyff turn
def cruyff():
    W = [
        wk(0, pel=[0, 0, 7.9], yaw=0, R=[0.6, 2.2, ANKLE], L=[0.6, -2.2, ANKLE], ball=[5.0, 1.0], lean=12,
           armR=[-10, 18, 50], armL=[10, 18, 50]),
        wk(1, pel=[1.4, 0.0, 7.4], yaw=0, R=[-0.6, 2.2, ANKLE + 1.2, 30], L=[4.2, -1.6, ANKLE], ball=[5.0, 1.0],
           lean=8, squash=0.08, armR=[-35, 30, 50], armL=[40, 35, 50]),
        wk(3, pel=[1.8, 0.0, 7.6], yaw=-10, R=[-2.0, 2.2, ANKLE + 4.2, 60, 0, [1, 0, -0.5]], L=[4.2, -1.6, ANKLE],
           ball=[5.0, 1.0], lean=-8, twist=-20, armR=[-70, 45, 30], armL=[90, 45, 40]),
        wk(4, pel=[2.6, 0.2, 7.4], yaw=-5, R=[6.6, 1.6, ANKLE + 0.8, -10, -160], L=[4.2, -1.6, ANKLE], ball=[5.0, 1.0],
           lean=8, twist=10, armR=[30, 55, 40], armL=[-30, 55, 40], front=["legR"]),
        wk(5, pel=[3.0, 0.0, 7.2], yaw=-15, R=[4.6, 0.6, ANKLE + 0.8, -10, -170], L=[4.2, -1.6, ANKLE],
           ball=[3.6, -0.2], lean=10, roll=-10, armR=[30, 60, 40], armL=[-20, 60, 40], front=["legR"]),
        wk(6, pel=[3.2, -0.8, 7.2], yaw=-45, R=[2.8, -0.6, ANKLE + 1.8, 10], L=[4.2, -1.6, ANKLE], ball=[2.0, -2.0],
           lean=12, roll=-16, armR=[10, 60, 40], armL=[-10, 60, 40]),
        wk(7, pel=[3.0, -1.8, 7.0], yaw=-100, R=[1.8, -3.6, ANKLE + 1.6, 10], L=[4.2, -1.6, ANKLE, 20],
           ball=[0.4, -3.4], lean=14, roll=-16, armR=[-10, 50, 50], armL=[10, 50, 50]),
        wk(8, pel=[2.6, -2.6, 7.2], yaw=-150, R=[1.6, -4.8, ANKLE + 0.8], L=[4.0, -1.4, ANKLE + 1.0, 30],
           ball=[-1.2, -4.4], lean=14, roll=-8, armR=[-30, 35, 70], armL=[30, 35, 70]),
        wk(9, pel=[2.2, -2.8, 7.6], yaw=-180, R=[1.6, -5.0, ANKLE], L=[2.6, -1.0, ANKLE + 1.8, 20],
           ball=[-2.8, -5.0], lean=16, armR=[-40, 25, 80], armL=[40, 25, 80]),
        wk(11, pel=[0.6, -2.8, 7.9], yaw=-180, R=[1.6, -5.0, ANKLE + 1.4, 40], L=[-0.6, -0.8, ANKLE],
           ball=[-5.8, -5.6], lean=16, armR=[40, 20, 85], armL=[-40, 20, 85]),
    ]
    fr, rl = to_local(interp_world(W, 12))
    for f in (4, 5):
        fr[f]["front"] = ["legR"]
    write("cruyff", fr, [80, 80, 90, 120, 50, 60, 60, 60, 70, 80, 80, 100], loop=False, cheat=True,
          ball_solve=True, ball_hidden_allow={"N": 3}, root_local_px=rl,
          events={"plant": 1, "fake_peak": 3, "touch_R": [4], "turn": 7},
          atlas={"end_turn": 4, "note": "fake shot (f3), inside of the right foot drags the ball behind the standing "
                                        "leg (f4-6), 180 turn to the left; ends facing dirs[(i+4)%8]",
                 "ball_owner": "anim"})


# ------------------------------------------------------------------ nutmeg (2 actors)
def nutmeg():
    W = [
        wk(0, pel=[0, 0, 7.9], yaw=0, R=[0.6, 2.2, ANKLE], L=[0.4, -2.2, ANKLE], ball=[5.0, 1.2], lean=12,
           armR=[-8, 20, 50], armL=[8, 20, 50]),
        wk(2, pel=[0.4, -1.0, 7.2], yaw=0, R=[0.8, 2.0, ANKLE + 0.8, 30], L=[1.4, -3.8, ANKLE], ball=[5.0, 1.2],
           lean=10, roll=-14, twist=-16, armR=[20, 40, 50], armL=[-30, 60, 40]),
        wk(3, pel=[0.6, 0.0, 7.4], yaw=0, R=[2.0, 2.0, ANKLE + 1.4, 20], L=[1.4, -3.8, ANKLE], ball=[5.0, 1.2],
           lean=12, roll=0, twist=-4, armR=[0, 40, 50], armL=[-10, 50, 40]),
        wk(4, pel=[1.2, 0.2, 7.4], yaw=0, R=[3.8, 1.2, ANKLE + 0.5, 35], L=[1.4, -3.8, ANKLE], ball=[5.2, 1.2],
           lean=14, twist=10, armR=[25, 35, 50], armL=[-25, 45, 40], front=["legR"]),
        wk(5, pel=[2.0, 1.8, 7.6], yaw=10, R=[4.6, 2.6, ANKLE + 1.4, 30], L=[1.4, -2.8, ANKLE, 30], ball=[9.0, 0.8],
           lean=16, armR=[-30.0, 26.0, 80], armL=[30.0, 26.0, 80]),
        wk(6, pel=[3.4, 5.8, 7.8], yaw=35, R=[5.0, 6.8, ANKLE], L=[3.0, 2.8, ANKLE + 2.2, 40], ball=[12.6, 0.5],
           lean=18, roll=8, armR=[30.0, 23.4, 85], armL=[-30.0, 23.4, 85]),
        wk(8, pel=[7.0, 10.6, 8.0], yaw=35, R=[6.0, 10.8, ANKLE + 2.0, 40], L=[8.6, 9.0, ANKLE], ball=[19.6, -0.1],
           lean=22, roll=4, armR=[-45.0, 24.4, 90], armL=[45.0, 24.4, 90], speed=2),
        wk(10, pel=[11.4, 11.0, 8.0], yaw=15, R=[13.8, 11.8, ANKLE], L=[10.0, 9.4, ANKLE + 2.0, 40], ball=[26.4, -0.7],
           lean=22, armR=[45.0, 25.4, 90], armL=[-45.0, 25.4, 90], speed=2),
        wk(11, pel=[13.8, 8.8, 8.2], yaw=0, R=[13.8, 10.8, ANKLE + 1.2, 40], L=[16.0, 7.0, ANKLE + 1.0],
           ball=[29.6, -1.0], lean=22, armR=[-45.0, 24.4, 90], armL=[45.0, 24.4, 90], speed=2),
    ]
    fr, rl = to_local(interp_world(W, 12))
    fr[4]["front"] = ["legR"]
    write("nutmeg", fr, [80, 70, 80, 60, 50, 50, 50, 60, 60, 60, 70, 80], loop=False, cheat=True, ball_solve=True, ball_hidden_allow={"N": 3},
          root_local_px=rl, events={"feint": 2, "touch_R": [4], "through_legs": 8},
          atlas={"note": "shoulder feint (f2), right toe pokes the ball through the defender's legs (f4), attacker "
                         "skips round the defender's right; ball path relative to the attacker's start feet",
                 "defender": {"anim": "crossed_stumble", "offset_local_m": [1.25, 0.0], "facing": "opposite (dirs[(i+4)%8])",
                              "start_on_attacker_frame": 2,
                              "note": "ball passes between the defender's feet on attacker f8 (draw the ball after the "
                                      "defender's far leg / before its near leg)"},
                 "ball_owner": "anim until f11"})


# ------------------------------------------------------------------ elastico
def elastico():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[0.6, 2.2, ANKLE]), L=dict(foot=[0.4, -2.2, ANKLE]),
                 armR=[-5, 20, 40], armL=[5, 20, 40], ball=[5.4, 1.2, 0]), "inout"),
        (2, pose(pelvis=[0.6, 0.0, 7.6], lean=12, roll=6, R=dict(foot=[3.6, 0.0, ANKLE + 0.6], foot_yaw=25),
                 L=dict(foot=[0.6, -2.2, ANKLE]), armR=[10, 40, 40], armL=[-10, 50, 40], ball=[5.4, 1.2, 0],
                 front=["legR"]), "out"),
        (4, pose(pelvis=[0.8, 0.8, 7.4], lean=12, roll=16, twist=12, R=dict(foot=[4.8, 2.6, ANKLE + 0.8], foot_yaw=30),
                 L=dict(foot=[0.6, -2.2, ANKLE + 0.4], foot_pitch=25), armR=[0, 70, 30], armL=[-20, 40, 40],
                 ball=[5.8, 4.0, 0], front=["legR"]), "in"),
        (5, pose(pelvis=[0.9, 1.0, 7.3], lean=12, roll=10, twist=4, R=dict(foot=[5.2, 6.2, ANKLE + 0.8], foot_yaw=-30),
                 L=dict(foot=[0.6, -2.2, ANKLE]), armR=[10, 75, 30], armL=[-30, 50, 40], ball=[6.0, 4.4, 0],
                 front=["legR"]), "snap"),
        (6, pose(pelvis=[1.0, 0.4, 7.2], lean=14, roll=-12, twist=-12, R=dict(foot=[5.6, 4.6, ANKLE + 0.6], foot_yaw=-50),
                 L=dict(foot=[0.8, -2.2, ANKLE], foot_pitch=30), armR=[-20, 55, 40], armL=[20, 65, 40], ball=[6.4, 2.2, 0],
                 front=["legR"]), "out"),
        (7, pose(pelvis=[1.4, -0.4, 7.2], lean=16, roll=-18, twist=-14, R=dict(foot=[5.0, 3.0, ANKLE + 1.6], foot_pitch=20),
                 L=dict(foot=[1.0, -2.4, ANKLE]), armR=[-40, 45, 50], armL=[30, 70, 40], ball=[7.0, -0.6, 0]), "inout"),
        (9, pose(pelvis=[2.4, -1.6, 7.6], lean=20, roll=-12, twist=-8, R=dict(foot=[5.6, 0.4, ANKLE]),
                 L=dict(foot=[1.4, -2.6, ANKLE + 2.0], foot_pitch=40), armR=[45, 25, 85], armL=[-45, 25, 85],
                 ball=[9.0, -4.6, 0]), "inout"),
        (11, pose(pelvis=[3.6, -2.4, 7.9], lean=22, roll=-6, R=dict(foot=[5.6, 0.4, ANKLE + 1.6], foot_pitch=40),
                  L=dict(foot=[7.4, -2.6, ANKLE]), armR=[-50, 20, 90], armL=[50, 20, 90], ball=[12.0, -6.0, 0],
                  speed=2), "hold"),
    ]
    fr = interpolate(K, 12)
    write("elastico", fr, [80, 70, 60, 60, 50, 40, 50, 60, 60, 70, 70, 90], loop=False, cheat=True,
          ball_solve=True, ball_hidden_allow={"N": 3}, events={"touch_R": [2, 6], "snap": 5},
          atlas={"note": "outside of the right foot pushes the ball right (f2-4), the foot whips round it (f5 snap) "
                         "and the inside drags it back left (f6); explode left. Body stays on the origin.",
                 "ball_owner": "anim until f11"})


# ------------------------------------------------------------------ burst cut
def burst_cut():
    W = [
        wk(0, pel=[0, 0, 8.2], yaw=0, R=[-2.0, 2.0, ANKLE + 1.6, 40], L=[2.2, -2.0, ANKLE], ball=[6.0, 3.0], lean=14,
           armR=[-30, 18, 85], armL=[30, 18, 85]),
        wk(1, pel=[1.2, 0.2, 7.8], yaw=0, R=[4.6, 3.4, ANKLE + 0.6, -5, -30], L=[2.2, -2.0, ANKLE, 30], ball=[6.4, 2.8],
           lean=10, roll=8, armR=[20, 30, 60], armL=[-20, 35, 60], front=["legR"]),
        wk(2, pel=[2.2, 0.6, 7.0], yaw=-5, R=[5.0, 3.6, ANKLE], L=[3.0, -0.6, ANKLE + 2.0, 30], ball=[8.0, 1.2],
           lean=6, roll=20, squash=0.12, armR=[-20, 60, 40], armL=[30, 70, 40], dust=[[4.0, 4.6, 2.2], [6.0, 3.0, 1.6]]),
        wk(3, pel=[3.6, 0.0, 7.6], yaw=-25, R=[5.0, 3.6, ANKLE, 40], L=[7.0, -0.8, ANKLE + 2.0, 20], ball=[9.8, -0.6],
           lean=18, roll=-6, armR=[50, 25, 80], armL=[-50, 25, 80], dust=[[3.0, 5.0, 2.4]]),
        wk(4, pel=[5.4, -1.2, 8.0], yaw=-40, R=[5.4, 3.2, ANKLE + 2.4, 50], L=[7.6, -0.4, ANKLE], ball=[11.8, -2.6],
           lean=24, roll=-10, armR=[-60, 20, 90], armL=[60, 20, 90], speed=2),
        wk(6, pel=[9.6, -4.6, 8.4], yaw=-45, R=[11.0, -4.0, ANKLE], L=[8.4, -1.6, ANKLE + 3.0, 50], ball=[16.0, -6.8],
           lean=24, armR=[60, 20, 90], armL=[-60, 20, 90], speed=3),
        wk(8, pel=[14.4, -9.0, 8.4], yaw=-45, R=[12.6, -6.0, ANKLE + 3.0, 50], L=[15.4, -8.4, ANKLE],
           ball=[20.4, -11.2], lean=24, armR=[-60, 20, 90], armL=[60, 20, 90], speed=3),
        wk(9, pel=[16.8, -11.2, 8.4], yaw=-45, R=[17.4, -9.8, ANKLE + 1.6, 30], L=[15.4, -8.4, ANKLE + 1.0, 40],
           ball=[22.6, -13.4], lean=24, armR=[60, 20, 90], armL=[-60, 20, 90], speed=3),
    ]
    fr, rl = to_local(interp_world(W, 10))
    fr[1]["front"] = ["legR"]
    write("burst_cut", fr, [70, 60, 90, 50, 50, 50, 55, 55, 55, 60], loop=False, cheat=True, ball_solve=True,
          root_local_px=rl, events={"touch_R": [1], "plant": 2, "burst": 3},
          atlas={"end_turn": -1, "note": "inside touch (f1), hard plant on the right foot with dust (f2), explode 45 deg "
                                         "left with speed lines; ends facing dirs[(i-1)%8]", "ball_owner": "anim"})


# ------------------------------------------------------------------ shield (loop)
def shield():
    n = 8
    W = []
    for f in range(n):
        ph = 2 * math.pi * f / n
        roll_b = math.sin(ph)
        bxw = -3.8 - 1.3 * math.sin(ph)
        W.append(wk(f, pel=[0, 0, 6.9 - 0.3 * abs(math.sin(ph))], yaw=90,
                    R=[bxw + 0.6, 0.6, ANKLE + 2.4 + 0.3 * math.cos(ph), -20], L=[1.6, 0.2, ANKLE],
                    ball=[bxw, 0.6], lean=14 + 2 * math.cos(ph), roll=-12 - 4 * roll_b, twist=-6,
                    armL=[20 + 10 * math.sin(ph), 80, 15], armR=[-30, 30, 60 + 10 * math.cos(ph)], front=["legR"]))
    fr, _ = to_local([w[1] for w in W])
    write("shield", fr, [110] * n, loop=True, holds=[], ball_solve=True, events={"sole": list(range(n))},
          atlas={"note": "side-on hold-up play: left shoulder and arm towards the opponent (the row direction), "
                         "right sole rolls the ball on the far side", "ball_owner": "anim"})


if __name__ == "__main__":
    dribble()
    crossover()
    stepover()
    drag_back()
    cruyff()
    nutmeg()
    elastico()
    burst_cut()
    shield()
    print("batch B moves written")
