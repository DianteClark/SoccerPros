#!/usr/bin/env python3
"""Batch A authoring: core locomotion + reactions -> moves/*.json (then run build3.py / qa3.py / previews3.py)."""
import math
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, mirror, gait, write, ANKLE  # noqa: E402


def world_frame(pel, yaw, feet, **k):
    """Author in the move's start frame (x fwd, y right): pel = [x, y, z], feet = {"R": [x,y,z,pitch?], ...}.
    Returns (pose with body-local feet, root position [x, y])."""
    a = math.radians(yaw)
    c, s = math.cos(-a), math.sin(-a)
    p = pose(pelvis=[0, 0, pel[2]], yaw=yaw, **k)
    for side, v in feet.items():
        dx, dy = v[0] - pel[0], v[1] - pel[1]
        q = dict(p[side])
        q["foot"] = [round(dx * c - dy * s, 3), round(dx * s + dy * c, 3), v[2]]
        if len(v) > 3:
            q["foot_pitch"] = v[3]
        p[side] = q
    return p, [pel[0], pel[1]]


def roots(points):
    """per-frame deltas (px, start frame) from absolute root positions"""
    out = [[0.0, 0.0]]
    for a, b in zip(points, points[1:]):
        out.append([round(b[0] - a[0], 3), round(b[1] - a[1], 3)])
    return out


# ------------------------------------------------------------------ cycles
def cycles():
    n = 10
    write("walk", gait(n, 1.7, 6, 1.6, 8.2, 4, 22, 18, bob=0.5), [100] * n, loop=True, cycle="distance",
          body_travel_px_per_frame=1.7, events={})
    write("jog", gait(n, 3.4, 3, 3.4, 8.3, 9, 42, 85, bob=0.8, sq=0.06), [75] * n, loop=True, cycle="distance",
          body_travel_px_per_frame=3.4, events={})
    sp = gait(n, 5.6, 2, 5.8, 8.6, 24, 72, 92, bob=1.1, sq=0.1, twist=12, push_pitch=45)
    for p in sp:
        p["speed"] = 3
    write("sprint", sp, [55] * n, loop=True, cycle="distance", body_travel_px_per_frame=5.6, events={},
          atlas={"note": "speed-burst / dash run: extra lean, speed lines in fx.png"})
    bp = gait(n, -1.8, 5, 1.9, 7.6, -6, 28, 55, bob=0.6, arm_abd=30, twist=12, contact_pitch=5, push_pitch=-10)
    write("backpedal", bp, [90] * n, loop=True, cycle="distance", body_travel_px_per_frame=-1.8, events={},
          atlas={"note": "travels BACKWARDS (opposite to the row's facing); frames advance by |distance|"})
    jr = gait(8, 1.5, 4, 1.4, 6.9, 12, 10, 40, axis="y", hip_y=2.4, bob=0.7, arm_abd=50, twist=2,
              contact_pitch=0, push_pitch=0)
    for p in jr:
        p["roll"] = 8  # lean into the shuffle
    rmods = {"E": {"roll_k": 2.4, "lean_add": 4}, "W": {"roll_k": 2.4, "lean_add": 4}}
    write("jockey_R", jr, [90] * 8, loop=True, cycle="distance", body_travel_px_per_frame=1.5, travel_axis="y",
          events={}, row_mods=rmods, atlas={"note": "side shuffle to the facing's RIGHT (screen-clockwise); row = direction to the ball"})
    write("jockey_L", [mirror(p) for p in jr], [90] * 8, loop=True, cycle="distance",
          body_travel_px_per_frame=-1.5, travel_axis="y", events={}, row_mods=rmods,
          atlas={"note": "side shuffle to the facing's LEFT; row = direction to the ball"})


# ------------------------------------------------------------------ idle
def idle():
    keys = []
    for f, (bz, hy, arm, tw) in enumerate([(0.0, 0.0, 0, 0), (-0.5, 0.4, 4, 3), (-1.0, 0.8, 8, 5), (-0.5, 0.4, 4, 3),
                                           (0.0, 0.0, 0, 0), (-0.5, -0.4, -4, -3), (-1.0, -0.8, -8, -5),
                                           (-0.5, -0.4, -4, -3)]):
        keys.append((f, pose(pelvis=[0, hy, 7.6 + bz], lean=8, twist=tw, roll=hy * 4,
                              R=dict(foot=[0.6, 2.6, ANKLE], foot_yaw=10), L=dict(foot=[0.0, -2.6, ANKLE], foot_yaw=-10),
                              armR=[6 + arm, 18, 35 - bz * 10], armL=[-2 - arm, 18, 35 - bz * 10]), "linear"))
    write("idle", interpolate(keys, 8), [130] * 8, loop=True, events={})


# ------------------------------------------------------------------ turns (world-locked planted feet)
def turn_r():
    specs = [  # pel(x,y,z), yaw, feet, extras
        ([0.0, 0.0, 8.0], 0, {"R": [0.6, 2.2, ANKLE], "L": [0.3, -2.2, ANKLE]}, dict(lean=8)),
        ([0.9, 0.0, 7.2], 0, {"R": [-1.4, 2.2, ANKLE + 2.0, 30], "L": [2.6, -2.0, ANKLE]}, dict(lean=10, roll=6, squash=0.1)),
        ([1.5, 0.3, 7.0], 18, {"R": [0.2, 2.8, ANKLE + 3.4, 20], "L": [2.6, -2.0, ANKLE]}, dict(lean=12, roll=12)),
        ([1.9, 0.9, 7.0], 42, {"R": [1.6, 4.0, ANKLE + 3.2, 0], "L": [2.6, -2.0, ANKLE, 20]}, dict(lean=14, roll=16)),
        ([2.1, 1.6, 7.2], 64, {"R": [1.4, 4.6, ANKLE], "L": [2.6, -2.0, ANKLE + 0.8, 35]}, dict(lean=14, roll=14, squash=0.06)),
        ([2.2, 2.4, 7.4], 80, {"R": [1.4, 4.6, ANKLE], "L": [3.2, 1.0, ANKLE + 2.8, 25]}, dict(lean=12, roll=8)),
        ([2.2, 3.2, 7.7], 90, {"R": [1.4, 4.6, ANKLE, 20], "L": [4.4, 4.4, ANKLE + 1.6, 0]}, dict(lean=10, roll=2)),
        ([2.2, 3.8, 7.9], 90, {"R": [1.2, 4.8, ANKLE + 0.8, 25], "L": [4.4, 5.6, ANKLE]}, dict(lean=9)),
    ]
    arms = [([-10, 16, 40], [10, 16, 40]), ([-40, 30, 60], [35, 40, 50]), ([-30, 50, 50], [30, 55, 45]),
            ([-10, 60, 40], [20, 60, 40]), ([10, 50, 50], [-10, 45, 50]), ([25, 30, 70], [-25, 25, 70]),
            ([20, 20, 80], [-20, 20, 80]), ([-10, 16, 60], [10, 16, 60])]
    frames, pts = [], []
    for (pel, yaw, feet, ex), (ar, al) in zip(specs, arms):
        p, rt = world_frame(pel, yaw, feet, armR=ar, armL=al, **ex)
        frames.append(p)
        pts.append(rt)
    return frames, roots(pts)


def turns():
    fr, rl = turn_r()
    ms = [60, 70, 60, 60, 60, 60, 70, 80]
    write("turn_R", fr, ms, loop=False, events={"plant": 1, "pivot": 3}, root_local_px=rl,
          atlas={"end_turn": 2, "note": "90 deg cut to the RIGHT: facing after = dirs[(i+2)%8]"})
    write("turn_L", [mirror(p) for p in fr], ms, loop=False, events={"plant": 1, "pivot": 3},
          root_local_px=[[a, -b] for a, b in rl],
          atlas={"end_turn": -2, "note": "90 deg cut to the LEFT: facing after = dirs[(i-2)%8]"})


# ------------------------------------------------------------------ first touch
def first_touch():
    ball = [(26, 6.0), (21.5, 5.8), (17.2, 5.6), (13.2, 5.4), (9.8, 5.0), (7.0, 4.4), (6.0, 4.3), (5.6, 4.3),
            (5.9, 4.4), (6.6, 4.6)]
    feet_R = [(0.6, 2.2, ANKLE, 0, 0), (0.6, 2.2, ANKLE, 0, 0), (0.8, 2.3, ANKLE + 0.6, 0, -10),
              (1.6, 2.8, ANKLE + 1.4, -10, -25), (3.0, 3.3, ANKLE + 1.6, -10, -40), (4.0, 3.5, ANKLE + 1.3, -5, -45),
              (2.8, 3.1, ANKLE + 1.0, 0, -35), (1.6, 2.4, ANKLE + 0.4, 5, -15), (1.0, 2.2, ANKLE, 0, 0),
              (1.0, 2.2, ANKLE, 0, 0)]
    frames = []
    for f in range(10):
        x, y, z, pitch, fy = feet_R[f]
        reach = max(0, min(1, (f - 2) / 3)) * (1 if f <= 5 else max(0, (8 - f) / 3))
        p = pose(pelvis=[0.2, -0.3 * reach, 7.6 - 0.6 * reach], lean=10 + 6 * reach, roll=-6 * reach, twist=8 * reach,
                 R=dict(foot=[x, y, z], foot_pitch=pitch, foot_yaw=fy), L=dict(foot=[0.2, -2.4, ANKLE], foot_yaw=-8),
                 armR=[-10 - 20 * reach, 20 + 30 * reach, 40], armL=[15 + 20 * reach, 25 + 35 * reach, 40])
        p["ball"] = [ball[f][0], ball[f][1], 0.0]
        if 3 <= f <= 6:
            p["front"] = ["legR"]
        frames.append(p)
    write("first_touch", frames, [70, 70, 70, 70, 70, 90, 80, 80, 90, 120], loop=False, mirror_rows=["NW"],
          events={"contact": 5, "control": 7},
          atlas={"note": "ball arrives from ahead (align the engine's incoming ball to ball[0..5]); inside-foot "
                         "cushion on f5; ball settles on the strong-foot side; engine owns the ball after f7",
                 "ball_owner": "anim until control"})


# ------------------------------------------------------------------ reactions
def crossed_stumble():
    K = [
        (0, pose(pelvis=[0, 0, 6.9], lean=12, R=dict(foot=[0.3, 2.6, ANKLE]), L=dict(foot=[0.3, -2.6, ANKLE]),
                 armR=[0, 50, 40], armL=[0, 50, 40]), "inout"),
        (2, pose(pelvis=[0.2, 2.0, 6.4], lean=14, roll=14, twist=-10, R=dict(foot=[0.6, 4.6, ANKLE]),
                 L=dict(foot=[0.0, -1.6, ANKLE + 0.6], foot_pitch=30), armR=[10, 60, 30], armL=[-20, 60, 40],
                 squash=0.08), "out"),
        (4, pose(pelvis=[0.2, 3.4, 6.0], lean=10, roll=26, twist=-18, R=dict(foot=[0.8, 5.4, ANKLE]),
                 L=dict(foot=[-0.6, -0.4, ANKLE + 1.6], foot_pitch=40), armR=[30, 75, 20], armL=[-40, 80, 30]), "in"),
        (5, pose(pelvis=[0.0, 3.2, 5.2], lean=-6, roll=10, twist=10, R=dict(foot=[2.2, 6.0, ANKLE + 0.6], foot_pitch=-20),
                 L=dict(foot=[-1.2, -0.6, ANKLE]), armR=[60, 85, 10], armL=[-60, 70, 20], squash=0.1), "out"),
        (6, pose(pelvis=[-0.8, 2.6, 4.6], lean=-16, roll=-6, twist=16, R=dict(foot=[2.6, 5.4, ANKLE + 1.4], foot_pitch=-30),
                 L=dict(foot=[-1.2, -0.6, ANKLE]), armR=[80, 70, 20], armL=[-80, 60, 10]), "inout"),
        (8, pose(pelvis=[-0.6, 0.8, 5.6], lean=6, roll=-10, twist=6, R=dict(foot=[1.2, 3.4, ANKLE]),
                 L=dict(foot=[-1.6, -2.4, ANKLE + 1.2], foot_pitch=20), armR=[30, 50, 40], armL=[-30, 70, 40]), "inout"),
        (10, pose(pelvis=[-0.2, 0.2, 6.6], lean=18, roll=-4, R=dict(foot=[0.8, 2.8, ANKLE]),
                  L=dict(foot=[-0.8, -2.6, ANKLE]), armR=[5, 30, 50], armL=[-5, 30, 50]), "inout"),
        (11, pose(pelvis=[0, 0, 6.9], lean=24, roll=-2, R=dict(foot=[0.8, 2.8, ANKLE]), L=dict(foot=[-0.6, -2.6, ANKLE]),
                  armR=[10, 20, 30], armL=[0, 20, 30]), "hold"),
    ]
    fr = interpolate(K, 12)
    fr[4]["dust"] = [[1.0, 6.4, 1.6]]
    fr[5]["dust"] = [[1.6, 7.2, 2.2], [-1.4, -1.4, 1.4]]
    fr[6]["dust"] = [[2.0, 7.6, 2.4]]
    # hips slide in the frame: hand the lateral travel to the engine instead
    pts = []
    for p in fr:
        pts.append([0.0, p["pelvis"][1]])
    rl = roots(pts)
    for p in fr:
        y = p["pelvis"][1]
        for s in ("R", "L"):
            p[s]["foot"][1] -= y
        p["pelvis"][1] = 0.0
    write("crossed_stumble", fr, [80, 70, 60, 60, 50, 70, 90, 90, 90, 100, 110, 140], loop=False,
          root_local_px=rl,
          events={"commit": 2, "slip": 5, "stun_until": 11},
          row_mods={"E": {"roll_k": 1.8, "lean_k": 1.4}, "W": {"roll_k": 1.8, "lean_k": 1.4}},
          atlas={"note": "defender gets crossed: commits to its right, slips, flails, recovers hunched; chain to "
                         "'stunned' or play 'beaten_spin' when beaten the other way"})


def stunned():
    fr = []
    for i in range(4):
        a = [0, 1, 0, -1][i]
        # wide, readable daze at game scale: hips and head sway a full pixel or two, knees dip, arms dangle
        p = pose(pelvis=[0, 1.1 * a, 7.0 - 0.9 * abs(a)], lean=22 + 4 * abs(a), roll=13 * a, twist=14 * a,
                 R=dict(foot=[0.5, 2.4, ANKLE], foot_yaw=15), L=dict(foot=[0.0, -2.4, ANKLE], foot_yaw=-15),
                 armR=[-5 + 18 * a, 8 + 6 * abs(a), 10], armL=[-5 - 18 * a, 8 + 6 * abs(a), 10])
        p["stars"] = i * (2 * math.pi / 3) / 0.9 / 1.0 * 0.75
        fr.append(p)
    write("stunned", fr, [160, 160, 160, 160], loop=True, events={},
          atlas={"note": "dazed loop with circling stars (fx_over.png, draw over the body); play until stun_until"})


def fall():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=16, R=dict(foot=[-3.0, 2.0, ANKLE + 1.0], foot_pitch=40),
                 L=dict(foot=[2.6, -2.0, ANKLE]), armR=[30, 20, 80], armL=[-30, 20, 80]), "inout"),
        (1, pose(pelvis=[0.8, 0, 8.0], lean=34, R=dict(foot=[-4.0, 2.0, ANKLE + 0.6], foot_pitch=60),
                 L=dict(foot=[1.2, -2.0, ANKLE + 1.0], foot_pitch=30), armR=[60, 30, 40], armL=[50, 40, 40]), "in"),
        (3, pose(pelvis=[3.0, 0, 6.4], lean=62, R=dict(foot=[-3.2, 2.0, ANKLE + 3.6], foot_pitch=70),
                 L=dict(foot=[-2.0, -2.0, ANKLE + 2.0], foot_pitch=60), armR=[120, 30, 10], armL=[115, 35, 10]), "in"),
        (4, pose(pelvis=[4.6, 0, 3.0], lean=84, squash=0.15, R=dict(foot=[-2.6, 2.2, ANKLE + 1.6], foot_pitch=80),
                 L=dict(foot=[-2.4, -2.2, ANKLE + 1.0], foot_pitch=80), armR=[150, 40, 10], armL=[150, 40, 10]), "out"),
        (5, pose(pelvis=[5.2, 0, 3.6], lean=80, R=dict(foot=[-2.8, 2.2, ANKLE + 2.4], foot_pitch=80),
                 L=dict(foot=[-2.6, -2.2, ANKLE + 1.8], foot_pitch=80), armR=[160, 45, 20], armL=[150, 45, 20]), "in"),
        (6, pose(pelvis=[5.4, 0, 2.6], lean=88, R=dict(foot=[-3.0, 2.2, ANKLE + 0.6], foot_pitch=85),
                 L=dict(foot=[-2.8, -2.2, ANKLE + 0.4], foot_pitch=85), armR=[165, 50, 30], armL=[160, 50, 30]), "inout"),
        (9, pose(pelvis=[5.4, 0, 2.4], lean=90, R=dict(foot=[-3.2, 2.4, ANKLE + 0.2], foot_pitch=88),
                 L=dict(foot=[-3.0, -2.4, ANKLE + 0.2], foot_pitch=88), armR=[170, 55, 40], armL=[165, 55, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    fr[4]["dust"] = [[7.0, 0.0, 2.4], [2.0, 2.6, 1.6], [2.0, -2.6, 1.6]]
    fr[5]["dust"] = [[8.4, 0.4, 2.8], [1.0, 3.2, 1.8], [1.0, -3.2, 1.8]]
    fr[6]["dust"] = [[9.6, 0.6, 2.0]]
    write("fall", fr, [70, 70, 60, 60, 50, 80, 100, 140, 160, 220], loop=False, holds=[7, 8, 9], cheat=True,
          events={"impact": 4, "down": 6},
          root_m=[0.05, 0.12, 0.18, 0.18, 0.12, 0.05, 0.02, 0, 0, 0],
          atlas={"note": "forward trip: face-down on the ground at the end; chain to get_up"})
    return fr[-1]


def get_up(down):
    K = [
        (0, down, "inout"),
        (2, pose(pelvis=[5.0, 0, 3.4], lean=70, R=dict(foot=[-3.2, 2.4, ANKLE + 0.4], foot_pitch=80),
                 L=dict(foot=[-3.0, -2.4, ANKLE + 0.4], foot_pitch=80), armR=[95, 25, 10], armL=[95, 25, 10]), "inout"),
        (4, pose(pelvis=[3.2, 0, 4.0], lean=40, R=dict(foot=[-1.4, 2.4, ANKLE + 0.2], foot_pitch=70, knee=[1, 0, -0.6]),
                 L=dict(foot=[1.6, -2.4, ANKLE]), armR=[70, 20, 20], armL=[60, 20, 20], squash=0.06), "inout"),
        (6, pose(pelvis=[2.0, 0, 5.8], lean=30, R=dict(foot=[-0.4, 2.4, ANKLE + 0.2], foot_pitch=40),
                 L=dict(foot=[1.8, -2.4, ANKLE]), armR=[30, 25, 50], armL=[20, 25, 50]), "inout"),
        (8, pose(pelvis=[1.2, 0, 7.4], lean=14, R=dict(foot=[1.2, 2.3, ANKLE]), L=dict(foot=[1.6, -2.3, ANKLE]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "inout"),
        (9, pose(pelvis=[1.2, 0, 7.9], lean=8, R=dict(foot=[1.2, 2.2, ANKLE]), L=dict(foot=[1.4, -2.2, ANKLE]),
                 armR=[0, 14, 25], armL=[0, 14, 25]), "hold"),
    ]
    fr = interpolate(K, 10)
    fr[1]["dust"] = [[9.0, 0.6, 1.6]]
    write("get_up", fr, [120, 90, 90, 80, 80, 80, 80, 90, 100, 120], loop=False, events={"standing": 8}, cheat=True,
          atlas={"note": "from fall's last frame (face-down) back to standing"})


def beaten_spin():
    n = 12
    yaws = [0, 10, 35, 70, 110, 145, 170, 186, 192, 186, 182, 180]
    frames = []
    for f in range(n):
        u = f / (n - 1)
        a = yaws[f]
        lift = (f % 2 == 1) and 2 <= f <= 8
        p = pose(pelvis=[0, 0, 6.9 - 0.8 * math.sin(math.pi * min(1, u * 1.5))], yaw=a,
                 lean=12 + 8 * math.sin(math.pi * u), roll=14 * math.sin(math.pi * u * 1.4),
                 R=dict(foot=[0.4, 2.6 + (0.8 if lift else 0), ANKLE + (1.6 if lift else 0)], foot_pitch=20 if lift else 0),
                 L=dict(foot=[0.2, -2.6, ANKLE + (1.4 if (not lift and 3 <= f <= 7) else 0)],
                        foot_pitch=20 if (not lift and 3 <= f <= 7) else 0),
                 armR=[-20 + 40 * u, 70 - 40 * u, 30], armL=[30 - 50 * u, 75 - 45 * u, 30])
        if 2 <= f <= 7:
            p["dust"] = [[0.0, 3.4, 1.2 + 0.2 * (f % 3)]]
        frames.append(p)
    write("beaten_spin", frames, [70, 60, 50, 50, 50, 50, 60, 70, 90, 100, 110, 140], loop=False, holds=[11],
          events={"stun_until": 9},
          root_local_px=[[0, 0]] + [[-0.4, 0.2]] * 6 + [[0, 0]] * 5,
          atlas={"end_turn": 4, "note": "defender spun round (beaten the other way): ends facing dirs[(i+4)%8]"})


if __name__ == "__main__":
    cycles()
    idle()
    turns()
    first_touch()
    crossed_stumble()
    stunned()
    get_up(fall())
    beaten_spin()
    print("batch A moves written")
