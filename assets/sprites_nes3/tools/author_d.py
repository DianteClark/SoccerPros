#!/usr/bin/env python3
"""Batch D authoring: defending (+ the attacker's 'tackled' reaction) -> moves/*.json."""
import copy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, gait, write, ANKLE as A  # noqa: E402
from author_b import to_local, interp_world, wk  # noqa: E402
import rig3 as R  # noqa: E402


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


def rot(x, y, deg):
    a = math.radians(deg)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def ball_from_world(frames, pels, yaws, bw):
    """bw: list of world ball [x,y,z] (or None) per frame -> body-local ball per frame"""
    for p, pel, yaw, b in zip(frames, pels, yaws, bw):
        if b is None:
            p.pop("ball", None)
            continue
        lx, ly = rot(b[0] - pel[0], b[1] - pel[1], -yaw)
        p["ball"] = [round(lx, 2), round(ly, 2), round(b[2], 2)]


# ------------------------------------------------------------------ tackled (attacker loses the ball)
def tackled():
    K = [
        (0, pose(pelvis=[0, 0, 8.0], lean=12, R=dict(foot=[1.0, 2.2, A]), L=dict(foot=[-1.0, -2.2, A + 0.8], foot_pitch=30),
                 armR=[-20, 20, 70], armL=[20, 20, 70]), "snap"),
        (1, pose(pelvis=[0, 1.2, 7.6], lean=4, roll=20, twist=-14, squash=0.08, R=dict(foot=[1.0, 2.2, A]),
                 L=dict(foot=[-0.6, -2.4, A + 1.6], foot_pitch=20), armR=[20, 85, 20], armL=[-30, 95, 20]), "out"),
        (2, pose(pelvis=[-0.4, 2.6, 7.2], lean=-10, roll=24, twist=-6, R=dict(foot=[0.4, 5.2, A]),
                 L=dict(foot=[-0.8, -0.8, A + 2.0], foot_pitch=20), armR=[50, 100, 10], armL=[-50, 80, 10]), "inout"),
        (3, pose(pelvis=[-0.6, 3.4, 7.8], lean=-12, roll=14, twist=6, R=dict(foot=[0.4, 5.2, A + 1.4], foot_pitch=30),
                 L=dict(foot=[0.0, 1.4, A + 1.0]), armR=[80, 90, 20], armL=[-70, 70, 30]), "inout"),
        (4, pose(pelvis=[-0.4, 4.0, 7.0], lean=-2, roll=6, twist=10, squash=0.08, R=dict(foot=[0.8, 6.6, A + 0.8], foot_pitch=20),
                 L=dict(foot=[0.2, 2.0, A]), armR=[40, 70, 40], armL=[-60, 85, 20]), "inout"),
        (5, pose(pelvis=[0.2, 4.4, 6.8], lean=18, roll=-4, twist=4, R=dict(foot=[1.6, 6.8, A]),
                 L=dict(foot=[0.6, 2.2, A + 1.2], foot_pitch=30), armR=[-30, 60, 50], armL=[40, 70, 40]), "inout"),
        (7, pose(pelvis=[0.4, 4.6, 7.2], lean=22, roll=-6, R=dict(foot=[1.6, 6.8, A]), L=dict(foot=[1.0, 2.6, A]),
                 armR=[0, 30, 40], armL=[0, 30, 40]), "inout"),
        (9, pose(pelvis=[0.4, 4.6, 7.8], lean=12, R=dict(foot=[1.6, 6.8, A]), L=dict(foot=[1.0, 2.6, A]),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    pts = [[p["pelvis"][0], p["pelvis"][1]] for p in fr]
    for p in fr:
        x, y = p["pelvis"][:2]
        for s in ("R", "L"):
            p[s]["foot"][0] -= x
            p[s]["foot"][1] -= y
        p["pelvis"][0] = p["pelvis"][1] = 0.0
    rl = [[0.0, 0.0]] + [[round(b[0] - a[0], 3), round(b[1] - a[1], 3)] for a, b in zip(pts, pts[1:])]
    fr[1]["dust"] = [[0.6, 2.4, 1.4]]
    fr[2]["dust"] = [[0.4, 3.0, 1.8]]
    write("tackled", fr, [60, 60, 70, 80, 80, 90, 100, 110, 120, 140], loop=False, root_local_px=rl,
          events={"impact": 1, "stun_until": 8},
          row_mods={"E": {"roll_k": 1.6, "lean_k": 1.4}, "W": {"roll_k": 1.6, "lean_k": 1.4}},
          atlas={"note": "attacker knocked off the ball (hit from the left): jolt, stagger out to the right, "
                         "windmill, recover hunched. Play when a poke/slide/shoulder charge wins the ball."})


# ------------------------------------------------------------------ poke steal (standing tackle)
def poke_steal():
    K = [
        (0, pose(pelvis=[0, 0, 6.9], lean=12, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                 armR=[0, 50, 40], armL=[0, 50, 40]), "inout"),
        (1, pose(pelvis=[-0.4, 0, 6.6], lean=8, squash=0.06, R=dict(foot=[0.6, 2.6, A + 0.6], foot_pitch=20),
                 L=dict(foot=[0.2, -2.6, A]), armR=[-10, 55, 40], armL=[10, 55, 40]), "in"),
        (2, pose(pelvis=[1.0, 0, 6.4], lean=20, R=dict(foot=[4.6, 1.8, A + 1.6], foot_pitch=20),
                 L=dict(foot=[0.6, -2.6, A]), armR=[-30, 55, 50], armL=[30, 60, 50]), "snap"),
        (3, pose(pelvis=[2.2, 0, 6.0], lean=26, R=dict(foot=[8.6, 1.4, A + 0.9], foot_pitch=30),
                 L=dict(foot=[0.8, -2.6, A]), armR=[-55, 45, 40], armL=[50, 65, 40]), "out"),
        (4, pose(pelvis=[2.5, 0, 6.0], lean=27, R=dict(foot=[9.6, 1.2, A + 0.8], foot_pitch=20, foot_yaw=-30),
                 L=dict(foot=[0.8, -2.6, A]), armR=[-60, 45, 40], armL=[55, 65, 40]), "out"),
        (5, pose(pelvis=[2.2, 0, 6.3], lean=22, R=dict(foot=[7.2, 1.6, A + 1.6], foot_pitch=10),
                 L=dict(foot=[0.8, -2.6, A]), armR=[-40, 45, 45], armL=[40, 55, 45]), "inout"),
        (6, pose(pelvis=[1.6, 0, 6.6], lean=18, R=dict(foot=[4.2, 2.2, A + 1.2], foot_pitch=10),
                 L=dict(foot=[0.8, -2.6, A]), armR=[-20, 40, 45], armL=[20, 45, 45]), "inout"),
        (7, pose(pelvis=[1.2, 0, 7.0], lean=14, R=dict(foot=[2.8, 2.4, A]), L=dict(foot=[0.8, -2.6, A]),
                 armR=[-10, 30, 45], armL=[10, 35, 45]), "inout"),
        (8, pose(pelvis=[1.2, 0, 7.4], lean=12, R=dict(foot=[3.0, 2.8, A + 0.7], foot_yaw=-30),
                 L=dict(foot=[0.8, -2.6, A]), armR=[0, 25, 45], armL=[0, 30, 45]), "inout"),
        (9, pose(pelvis=[1.2, 0, 7.8], lean=10, R=dict(foot=[2.8, 2.4, A]), L=dict(foot=[1.0, -2.4, A]),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    c = 4
    t = toe(fr[c])
    bc = [t[0] + 1.0, t[1] - 0.2]
    t8 = toe(fr[8])
    path = [[bc[0] + 1.2, bc[1] + 1.0], [bc[0] + 0.9, bc[1] + 1.2], [bc[0] + 0.6, bc[1] + 0.8], [bc[0] + 0.3, bc[1] + 0.3],
            bc, [bc[0] - 1.8, bc[1] - 0.6], [bc[0] - 3.8, bc[1] - 0.6], [t8[0] + 2.4, t8[1] - 1.4],
            [t8[0] + 0.6, t8[1] - 1.9], [t8[0] + 1.0, t8[1] - 1.6]]
    for f, p in enumerate(fr):
        p["ball"] = [round(path[f][0], 2), round(path[f][1], 2), 0.0]
        if 2 <= f <= 8:
            p["front"] = ["legR"]
    write("poke_steal", fr, [90, 90, 60, 50, 60, 60, 70, 80, 90, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, events={"lunge": 2, "contact": c, "steal_window": [2, 5], "control": 8},
          atlas={"note": "standing tackle: jockey, load, lunge, toe-poke the attacker's ball (f4); it squirts back "
                         "and the defender controls it at its own feet (f8).",
                 "partner": {"anim": "tackled", "offset_local_m": [1.0, 0.0], "facing": "opposite",
                             "start_on_frame": 4},
                 "ball_owner": "anim (ends at the defender's feet)"})


# ------------------------------------------------------------------ slide tackle (10, new standard)
def slide_tackle():
    old = {
        0: pose(pelvis=[0.0, 0.0, 8.37], lean=18, R=dict(foot=[-3.26, 1.86, 3.23], foot_pitch=40),
                L=dict(foot=[2.79, -1.86, 1.56]), armR=[-40, 20, 90], armL=[45, 20, 90]),
        1: pose(pelvis=[0.47, 0.0, 5.67], lean=30, squash=0.14, R=dict(foot=[-4.19, 2.05, 1.93], foot_pitch=30),
                L=dict(foot=[1.86, -2.23, 1.0]), armR=[-55, 30, 60], armL=[50, 30, 60]),
        2: pose(pelvis=[1.4, 0.0, 4.84], lean=-22, roll=-6, R=dict(foot=[7.44, 1.67, 2.12], foot_pitch=-10, knee=[0.2, 0.3, 1]),
                L=dict(foot=[0.93, -2.23, 1.37], knee=[1, -0.2, 0.6]), armL=[-45, 45, 30], armR=[50, 50, 50],
                front=["legR"]),
        3: pose(pelvis=[1.9, 0, 2.8], lean=-52, roll=-10, R=dict(foot=[12.0, 1.6, 0.9], foot_pitch=-12, knee=[0, 0.3, 1]),
                L=dict(foot=[2.42, -2.42, 1.0], foot_pitch=-10, knee=[0.6, -0.2, 1]), armL=[-65, 60, 15],
                armR=[35, 70, 35], front=["legR"],
                ghosts=[dict(foot=[6.5, 1.67, 1.67], foot_pitch=-10, knee=[0, 0.3, 1]),
                        dict(foot=[3.7, 1.77, 2.23], foot_pitch=-10, knee=[0, 0.3, 1])]),
        4: pose(pelvis=[1.9, 0, 1.7], lean=-76, roll=-14, twist=-6, R=dict(foot=[12.4, 1.5, 0.9], foot_pitch=-15, knee=[0, 0.3, 1]),
                L=dict(foot=[4.6, -2.6, 0.8], foot_pitch=-10, knee=[0.4, -0.3, 1]), armL=[-85, 70, 10],
                armR=[15, 80, 25], front=["legR"]),
        6: pose(pelvis=[2.4, 0, 1.7], lean=-78, roll=-14, twist=-6, R=dict(foot=[12.9, 1.5, 0.9], foot_pitch=-15, knee=[0, 0.3, 1]),
                L=dict(foot=[4.6, -2.6, 0.8], foot_pitch=-10, knee=[0.4, -0.3, 1]), armL=[-85, 70, 10],
                armR=[25, 80, 25], front=["legR"]),
        7: pose(pelvis=[2.0, 0, 3.4], lean=-40, roll=-8, R=dict(foot=[11.0, 1.6, 0.9], foot_pitch=-10, knee=[0, 0.3, 1]),
                L=dict(foot=[3.6, -2.4, 0.9], knee=[1, -0.2, 0.6]), armL=[-70, 50, 20], armR=[20, 50, 40]),
        8: pose(pelvis=[1.8, 0, 5.4], lean=0, R=dict(foot=[7.0, 1.8, A], knee=[0.4, 0.3, 1]),
                L=dict(foot=[2.0, -2.4, A], knee=[1, -0.2, 0.4]), armL=[-35, 40, 30], armR=[20, 35, 40], squash=0.06),
        9: pose(pelvis=[2.6, 0, 7.6], lean=8, R=dict(foot=[4.6, 2.2, A]), L=dict(foot=[2.2, -2.2, A]),
                armL=[-5, 20, 40], armR=[5, 20, 40]),
    }
    K = [(f, p, "snap" if f in (2, 3) else "inout") for f, p in old.items()]
    fr = interpolate(K, 10)
    dust = {3: [[6.0, 4.4, 1.8], [2.0, 4.6, 1.5]], 4: [[2.0, 5.0, 2.6], [-2.5, 4.8, 2.0], [13.5, 2.0, 1.6], [0.0, -5.2, 1.6]],
            5: [[1.0, 5.2, 3.0], [-4.0, 5.2, 2.6], [14.2, 2.4, 2.0], [-1.0, -5.6, 2.0]],
            6: [[-1.0, 5.2, 3.0], [-6.0, 5.0, 2.4], [-1.0, -5.8, 2.2]], 7: [[-4.0, 5.0, 2.6], [-9.0, 4.4, 1.8]],
            8: [[-8.0, 4.6, 1.8]]}
    for f, d in dust.items():
        fr[f]["dust"] = d
    root = [0.35, 0.15, 0.5, 0.65, 0.55, 0.45, 0.3, 0.15, 0.05, 0.0]
    c = 4
    t = toe(fr[c])
    cum = [sum(root[:f + 1]) * 16 for f in range(10)]
    bwx = t[0] + 2.2 + cum[c]                   # ball world x (start frame), fixed until contact
    for f in range(10):
        if f <= c:
            fr[f]["ball"] = [round(bwx - cum[f], 2), round(t[1] + 0.2, 2), 0.0]
        elif f == c + 1:
            fr[f]["ball"] = [round(bwx - cum[f] + 2.0, 2), round(t[1] + 5.0, 2), 1.0]
        else:
            fr[f].pop("ball", None)
    write("tackle", fr, [70, 100, 60, 45, 60, 110, 110, 100, 100, 130], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, root_m=root,
          events={"launch": 2, "smear": 3, "contact": c, "release": c + 1, "steal_window": [3, 6], "recover": 8},
          launch={"speed_mps": 9, "elev_deg": 10, "direction": "sideways (right of the slide)"},
          atlas={"note": "slide tackle (10 f): crouch, launch, smear (f3), sliding studs-down boot meets the ball "
                         "(f4) and knocks it out to the side, slide on with dust, get up. Engine owns the ball from f5.",
                 "partner": {"anim": "tackled", "offset_local_m": [2.5, 0.0], "facing": "opposite", "start_on_frame": 4},
                 "ball_owner": "anim until release"})


# ------------------------------------------------------------------ interception (lunge into the passing lane)
def intercept():
    W = [
        wk(0, pel=[0, 0, 7.4], yaw=0, R=[0.6, 2.4, A], L=[0.4, -2.4, A], lean=12, armR=[0, 40, 40], armL=[0, 40, 40]),
        wk(1, pel=[0.0, 0.4, 6.6], yaw=10, R=[0.6, 2.4, A], L=[0.4, -2.4, A + 0.6, 30], lean=10, squash=0.1, roll=6,
           armR=[-20, 50, 40], armL=[20, 50, 40]),
        wk(2, pel=[0.8, 1.6, 7.6], yaw=30, R=[1.6, 3.6, A + 1.6, 10], L=[0.2, -1.6, A + 0.4, 40], lean=16, roll=18,
           armR=[20, 80, 30], armL=[-30, 70, 30]),
        wk(3, pel=[1.8, 3.4, 8.8], yaw=45, R=[3.4, 6.4, A + 2.4, 0], L=[0.6, 0.2, A + 2.0, 40], lean=18, roll=24,
           armR=[40, 95, 20], armL=[-40, 80, 20]),
        wk(4, pel=[2.4, 4.6, 8.0], yaw=50, R=[4.2, 9.4, A + 1.2, -10], L=[1.0, 1.6, A + 1.2, 30], lean=14, roll=26,
           armR=[50, 100, 15], armL=[-50, 80, 20]),
        wk(5, pel=[2.6, 5.0, 6.8], yaw=50, R=[4.4, 9.8, A + 0.6, -10, 20], L=[1.6, 2.4, A], lean=10, roll=18,
           squash=0.08, armR=[30, 90, 20], armL=[-40, 70, 30], front=["legR"]),
        wk(6, pel=[2.8, 5.4, 6.6], yaw=40, R=[4.4, 9.8, A + 0.4], L=[1.6, 2.4, A], lean=12, roll=10, squash=0.1,
           armR=[10, 60, 40], armL=[-20, 55, 40], dust=[[1.0, 4.0, 1.8]]),
        wk(7, pel=[3.4, 6.0, 7.2], yaw=20, R=[4.4, 9.8, A + 0.8, 20], L=[2.6, 4.0, A], lean=12, roll=4,
           armR=[0, 35, 40], armL=[0, 35, 40]),
        wk(9, pel=[4.0, 6.6, 7.8], yaw=0, R=[5.6, 8.8, A], L=[4.4, 4.6, A], lean=10, armR=[0, 20, 40], armL=[0, 20, 40]),
    ]
    raw = interp_world(W, 10)
    fr, rl = to_local(raw)
    pels = [w["pel"] for w in raw]
    yaws = [w.get("yaw", 0) for w in raw]
    c = 5
    t = toe(fr[c])
    tw = rot(t[0], t[1], yaws[c])
    bc = [pels[c][0] + tw[0] + 0.4, pels[c][1] + tw[1] + 2.0]
    bw = []
    for f in range(10):
        if f <= c:
            k = c - f
            bw.append([bc[0] + 0.5 * k, bc[1] + 6.0 * k, 0.0])
        else:
            k = f - c
            bw.append([bc[0] - 0.2 * k, bc[1] + 0.9 * k - 0.15 * k * k, 0.0])
    ball_from_world(fr, pels, yaws, bw)
    for f in (4, 5, 6):
        fr[f]["front"] = ["legR"]
    write("intercept", fr, [80, 80, 60, 60, 60, 60, 80, 90, 100, 120], loop=False, ball_solve=True,
          ball_hidden_allow={"N": 3}, root_local_px=rl,
          events={"read": 1, "spring": 2, "contact": c, "control": 7, "steal_window": [3, 6]},
          atlas={"note": "defender springs sideways-forward into the passing lane (ball comes from its right), "
                         "stretches and stops the ball with the right boot (f5), lands and gathers it (f7-9). "
                         "Align the engine's pass with ball[0..5]; the ball ends at the defender's feet.",
                 "ball_owner": "anim (ends at the defender's feet)"})


# ------------------------------------------------------------------ block (body block of a shot)
def block():
    K = [
        (0, pose(pelvis=[0, 0, 7.4], lean=12, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                 armR=[0, 40, 40], armL=[0, 40, 40]), "inout"),
        (1, pose(pelvis=[0.4, 0.4, 6.8], lean=14, squash=0.08, yaw=-10, R=dict(foot=[1.0, 3.0, A]),
                 L=dict(foot=[0.4, -2.4, A + 0.6], foot_pitch=30), armR=[-40, 15, 100], armL=[-40, 15, 100]), "snap"),
        (2, pose(pelvis=[1.2, 0.6, 7.2], lean=6, yaw=-35, R=dict(foot=[2.6, 3.4, A + 1.0], foot_pitch=10),
                 L=dict(foot=[0.6, -2.4, A]), armR=[-55, 10, 110], armL=[-55, 10, 110], roll=-6), "out"),
        (3, pose(pelvis=[1.6, 0.6, 7.0], lean=0, yaw=-45, R=dict(foot=[3.6, 3.0, A + 0.6]), L=dict(foot=[0.6, -2.4, A]),
                 armR=[-60, 10, 115], armL=[-60, 10, 115], roll=-8, twist=-10), "snap"),
        (4, pose(pelvis=[1.4, 0.6, 7.2], lean=-12, yaw=-45, R=dict(foot=[3.6, 3.0, A + 0.4]), L=dict(foot=[0.6, -2.4, A]),
                 armR=[-60, 10, 115], armL=[-60, 10, 115], roll=-12, twist=-16, squash=0.08), "out"),
        (5, pose(pelvis=[1.0, 0.6, 7.2], lean=-16, yaw=-40, R=dict(foot=[3.4, 3.0, A]),
                 L=dict(foot=[0.2, -2.4, A + 0.8], foot_pitch=20), armR=[-30, 30, 90], armL=[-20, 40, 80], roll=-8), "inout"),
        (7, pose(pelvis=[0.8, 0.6, 7.4], lean=4, yaw=-20, R=dict(foot=[3.2, 3.0, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[0, 30, 40], armL=[0, 30, 40]), "inout"),
        (8, pose(pelvis=[0.8, 0.6, 7.6], lean=10, yaw=0, R=dict(foot=[2.8, 2.8, A]), L=dict(foot=[0.8, -2.4, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 9)
    c = 4
    sk = R.skeleton(fr[c], fr[c].get("yaw", 0))
    hip = sk["pel"]
    hx, hy = rot(hip[0], hip[1], -fr[c].get("yaw", 0))
    bc = [hx + 3.4, hy + 0.6, 5.0]   # meets the thigh / hip
    for f in range(9):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(bc[0] + 9.0 * k, 2), round(bc[1], 2), round(bc[2] + 0.6 * k, 2)]
        elif f == c + 1:
            fr[f]["ball"] = [round(bc[0] + 4.0, 2), round(bc[1] + 4.0, 2), round(bc[2] + 3.0, 2)]
        else:
            fr[f].pop("ball", None)
    # ball is given in the frame-0 local axes; correct for the body yaw (ball is world-fixed)
    for p in fr:
        if "ball" in p:
            lx, ly = rot(p["ball"][0], p["ball"][1], -p.get("yaw", 0))
            p["ball"][0], p["ball"][1] = round(lx, 2), round(ly, 2)
    write("block", fr, [80, 70, 60, 60, 60, 90, 100, 110, 130], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, events={"set": 1, "block_contact": c, "release": c + 1},
          launch={"speed_mps": 10, "elev_deg": 35, "direction": "deflects up and to the defender's right"},
          atlas={"note": "body block: step into the line, turn side-on with the arms tucked behind the back, the shot "
                         "hits the thigh/hip (f4) and deflects up and wide (f5); engine owns the ball after f5. "
                         "Align the engine's shot with ball[0..4].", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ shoulder charge (2 actors, running)
def shoulder_charge():
    fr = gait(10, 3.0, 3, 3.0, 8.2, 12, 34, 80, bob=0.7, sq=0.04)
    mods = {2: dict(roll=-10, lean=10, twist=-8), 3: dict(roll=-12, lean=8, twist=-10, squash=0.06),
            4: dict(roll=24, lean=14, twist=12, squash=0.1), 5: dict(roll=18, lean=14, twist=8),
            6: dict(roll=6, lean=12)}
    for f, m in mods.items():
        fr[f].update(m)
        if f in (3, 4, 5):
            fr[f]["armR"] = [-20, 8, 110]
            fr[f]["armL"] = [30, 30, 80]
    fr[4]["dust"] = [[0.0, 3.4, 1.4]]
    write("shoulder_charge", fr, [70, 70, 70, 60, 50, 70, 70, 70, 70, 80], loop=False,
          root_m=[0.19] * 4 + [0.12, 0.17] + [0.19] * 4,
          events={"load": 3, "contact": 4},
          atlas={"note": "running shoulder-to-shoulder: load away (f3), drive the right shoulder into the attacker "
                         "on the right (f4), keep running. Feet planted like jog (0.19 m per frame).",
                 "partner": {"anim": "tackled", "offset_local_m": [0.2, 0.9], "facing": "same", "start_on_frame": 4,
                             "note": "attacker running alongside on the defender's right"}})


# ------------------------------------------------------------------ clearing header
def clear_header():
    K = [
        # batch V: frame 0 = the last running stride (both boots off the turf); the run-in travel is in root_local_px
        (0, pose(pelvis=[0, 0, 8.6], lean=18, R=dict(foot=[-3.4, 2.1, A + 2.2], foot_pitch=50),
                 L=dict(foot=[3.6, -2.2, A + 1.0], foot_pitch=-15), armR=[45, 20, 85], armL=[-45, 20, 85], speed=1), "inout"),
        (1, pose(pelvis=[0.0, 0, 6.2], lean=16, squash=0.18, R=dict(foot=[0.4, 2.4, A]), L=dict(foot=[0.6, -2.4, A]),
                 armR=[-50, 30, 70], armL=[-50, 30, 70]), "snap"),
        (3, pose(pelvis=[0.2, 0, 12.0], lean=-10, R=dict(foot=[-0.8, 2.0, A + 4.4], foot_pitch=45, knee=[1, 0, -0.3]),
                 L=dict(foot=[0.4, -2.0, A + 3.6], foot_pitch=40), armR=[100, 60, 40], armL=[100, 60, 40]), "out"),
        (4, pose(pelvis=[0.2, 0, 13.2], lean=-26, R=dict(foot=[-1.8, 2.0, A + 5.6], foot_pitch=55, knee=[1, 0, -0.4]),
                 L=dict(foot=[-1.0, -2.0, A + 5.0], foot_pitch=50, knee=[1, 0, -0.4]), armR=[120, 70, 30],
                 armL=[120, 70, 30]), "snap"),
        (5, pose(pelvis=[0.4, 0, 13.0], lean=-4, R=dict(foot=[-0.8, 2.0, A + 4.8], foot_pitch=45),
                 L=dict(foot=[0.0, -2.0, A + 4.2], foot_pitch=40), armR=[60, 60, 30], armL=[60, 60, 30]), "out"),
        (6, pose(pelvis=[0.4, 0, 11.0], lean=6, R=dict(foot=[0.2, 2.0, A + 3.0], foot_pitch=30),
                 L=dict(foot=[0.6, -2.0, A + 2.6], foot_pitch=30), armR=[20, 50, 40], armL=[20, 50, 40]), "in"),
        (7, pose(pelvis=[0.6, 0, 6.4], lean=16, squash=0.18, R=dict(foot=[1.0, 2.4, A]), L=dict(foot=[1.0, -2.4, A]),
                 armR=[-20, 35, 60], armL=[-20, 35, 60]), "out"),
        (9, pose(pelvis=[0.6, 0, 7.8], lean=8, R=dict(foot=[1.0, 2.2, A]), L=dict(foot=[0.8, -2.2, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    c = 5
    h = R.skeleton(fr[c], 0.0)["head"]
    tgt = [h[0] + 2.6, 0.0, max(0.0, h[2] + 1.0)]
    for f in range(10):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(tgt[0] + 2.8 * k, 2), 0.0, round(tgt[2] + 2.2 * k - 0.1 * k * k, 2)]
        else:
            fr[f].pop("ball", None)
    write("clear_header", fr, [80, 100, 70, 70, 90, 60, 80, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
          root_local_px=[[0, 0], [5.0, 0], [4.0, 0], [2.0, 0]] + [[0, 0]] * 6,
          ball_hidden_allow={"N": 3}, events={"crouch": 1, "takeoff": 2, "head_contact": c, "release": c, "land": 7},
          launch={"speed_mps": 17, "elev_deg": 50},
          atlas={"note": "defensive header: deep crouch, big leap, arch (f4), meet the dropping ball with the "
                         "forehead and send it high and long (f5), land squash (f7).", "ball_owner": "anim until release"})


if __name__ == "__main__":
    for fn in (tackled, poke_steal, slide_tackle, intercept, block, shoulder_charge, clear_header):
        fn()
    print("batch D moves written")
