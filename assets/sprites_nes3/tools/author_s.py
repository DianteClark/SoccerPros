#!/usr/bin/env python3
"""Batch S moves: 6 new celebrations, keeper distribution variety, long throw, keeper wall-shout loop.

    python3 author_s.py && python3 build3.py <moves> && python3 qa3.py && python3 hitbox.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, gait, write, ANKLE as A  # noqa: E402
from author_l import interpolate  # noqa: E402
from author_e import gloves, hands, HOLD, ball_at_hands  # noqa: E402
from author_h import hand_off_pelvis, retarget_x  # noqa: E402
import author_c as C  # noqa: E402
import rig3 as R  # noqa: E402

STAND = dict(R=dict(foot=[0.4, 2.4, A]), L=dict(foot=[0.4, -2.4, A]))
MOVES = []


def W(name, *a, **k):
    MOVES.append(name)
    return write(name, *a, **k)


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


# ================================================================== celebrations
def cel_robot():
    seq = [  # (armR, armL, twist, lean, pelvis z) - stiff, snapping poses
        ([90, 10, 90], [0, 20, 10], 0, 0, 7.8), ([90, 10, 90], [0, 20, 10], 20, 0, 7.8),
        ([0, 20, 10], [90, 10, 90], 20, 0, 7.6), ([0, 20, 10], [90, 10, 90], -20, 0, 7.6),
        ([90, 80, 90], [90, 80, 90], -20, 0, 7.8), ([90, 80, 90], [90, 80, 90], 0, 0, 7.4),
        ([170, 10, 0], [0, 80, 90], 0, -4, 7.8), ([0, 80, 90], [170, 10, 0], 0, -4, 7.8)]
    fr = []
    for i, (ar, al, tw, ln, z) in enumerate(seq):
        p = pose(pelvis=[0, 0, z], lean=ln, twist=tw, **STAND, armR=ar, armL=al)
        if i % 2:
            p["R"] = dict(foot=[0.4, 2.4, A + 0.8], foot_pitch=-10)
        fr.append(p)
    W("cel_robot", fr, [140] * 8, loop=True, events={"snap": [0, 2, 4, 6]},
      atlas={"note": "robot dance celebration (loop): eight stiff snapping poses - no easing between them on purpose "
                     "(each frame is a hard 'tick'). Row = facing the fans."})


def cel_cartwheel():
    fr = []
    leans = [0, -20, -70, -120, -170, -230, -290, -340, -360, -360]
    for f, rl_ in enumerate([0, 30, 70, 100, 90, 85, 90, 60, 20, 0]):
        rr = math.radians(rl_)
        z = 7.8 + 4.0 * math.sin(math.pi * min(1, f / 8.0))
        p = pose(pelvis=[0, f * 0.9, z], roll=rl_ if f < 8 else 0, lean=0,
                 R=dict(foot=[0.2, f * 0.9 + 2.2 + 3.2 * math.sin(rr), A + max(0, 6 * math.sin(rr))]),
                 L=dict(foot=[0.2, f * 0.9 - 2.2 - 3.0 * math.sin(rr), A + max(0, 5 * math.sin(rr))]),
                 armR=[0, 150 if 1 < f < 8 else 30, 0], armL=[0, 150 if 1 < f < 8 else 30, 0])
        if 80 < rl_:
            p["head_flip"] = rl_ > 95
        fr.append(p)
    fr[8]["burst"] = [0, 0, 24, 4]
    for f in (3, 4, 5):
        fr[f]["trail"] = 1
    rl = hand_off_pelvis(fr, axes=(1,))
    W("cel_cartwheel", fr, [90, 70, 60, 60, 60, 60, 60, 70, 110, 300], loop=False, root_local_px=rl, holds=[9],
      cheat="side", events={"hands_down": 3, "inverted": 4, "land": 8},
      atlas={"note": "cartwheel celebration: a side cartwheel to the RIGHT (~0.5 m sideways), afterimages through the "
                     "inverted frames, lands with arms up (burst f8; hold f9)."})


def cel_heart_hands():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=14, R=dict(foot=[-2.0, 2.2, A + 1.4], foot_pitch=40), L=dict(foot=[1.6, -2.2, A]),
                 armR=[40, 20, 85], armL=[-40, 20, 85]), "inout"),
        (2, pose(pelvis=[0.6, 0, 7.6], lean=0, **STAND, armR=[100, -10, 120], armL=[100, -10, 120]), "out"),
        (3, pose(pelvis=[0.6, 0, 7.8], lean=-6, **STAND, armR=[120, -14, 130], armL=[120, -14, 130]), "inout"),
        (5, pose(pelvis=[0.6, 0, 7.8], lean=-6, twist=12, **STAND, armR=[122, -14, 132], armL=[122, -14, 132]), "inout"),
        (7, pose(pelvis=[0.6, 0, 7.8], lean=-6, twist=-12, **STAND, armR=[122, -14, 132], armL=[122, -14, 132]), "hold"),
    ]
    fr = interpolate(K, 8)
    for f in range(3, 8):
        w = R.skeleton(fr[f], 0.0)["armR"]["wr"]
        fr[f]["glint"] = 1 + (f % 2)
    W("cel_heart_hands", fr, [90, 90, 90, 120, 160, 160, 160, 300], loop=False, cheat=True, holds=[4, 5, 6, 7],
      root_m=[0.3, 0.2, 0.05, 0, 0, 0, 0, 0], events={"form": 3, "show_left": 5, "show_right": 7},
      atlas={"note": "heart-hands celebration: jogs in, makes a heart with both hands in front of the chest (f3) and "
                     "shows it slowly to the fans left and right (twist, f5-7), little glints. Row = facing the fans."})


def cel_salute():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=14, R=dict(foot=[-2.0, 2.2, A + 1.4], foot_pitch=40), L=dict(foot=[1.6, -2.2, A]),
                 armR=[40, 20, 85], armL=[-40, 20, 85]), "inout"),
        (2, pose(pelvis=[0.6, 0, 8.0], lean=0, R=dict(foot=[0.8, 1.2, A]), L=dict(foot=[0.8, -1.2, A]),
                 armR=[0, 10, 10], armL=[0, 10, 10]), "snap"),
        (3, pose(pelvis=[0.6, 0, 8.1], lean=-2, R=dict(foot=[0.8, 1.2, A]), L=dict(foot=[0.8, -1.2, A]),
                 armR=[110, 50, 150], armL=[0, 8, 5]), "snap"),
        (6, pose(pelvis=[0.6, 0, 8.1], lean=-2, R=dict(foot=[0.8, 1.2, A]), L=dict(foot=[0.8, -1.2, A]),
                 armR=[112, 50, 152], armL=[0, 8, 5]), "hold"),
    ]
    fr = interpolate(K, 7)
    fr[3]["burst"] = [0, 2, 22, 3]
    W("cel_salute", fr, [90, 90, 100, 300, 200, 200, 400], loop=False, cheat=True, holds=[4, 5, 6],
      root_m=[0.3, 0.15, 0, 0, 0, 0, 0], events={"attention": 2, "salute": 3},
      atlas={"note": "military salute: snaps to attention, feet together (f2), right hand flashes to the brow (f3, "
                     "small burst), holds it rigid. Row = facing the fans or the bench."})


def cel_arms_crossed():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=14, R=dict(foot=[-2.0, 2.2, A + 1.4], foot_pitch=40), L=dict(foot=[1.6, -2.2, A]),
                 armR=[40, 20, 85], armL=[-40, 20, 85]), "inout"),
        (2, pose(pelvis=[0.4, 0, 7.8], lean=2, R=dict(foot=[0.8, 2.8, A]), L=dict(foot=[0.2, -2.8, A]),
                 armR=[30, -20, 120], armL=[30, -20, 120]), "out"),
        (3, pose(pelvis=[0.4, 0, 7.9], lean=-10, R=dict(foot=[0.8, 2.8, A]), L=dict(foot=[0.2, -2.8, A]),
                 armR=[40, -30, 140], armL=[40, -30, 140]), "inout"),
        (5, pose(pelvis=[0.4, 0, 7.9], lean=-12, roll=4, R=dict(foot=[0.8, 2.8, A]), L=dict(foot=[0.2, -2.8, A]),
                 armR=[40, -30, 140], armL=[40, -30, 140]), "inout"),
        (7, pose(pelvis=[0.4, 0, 7.9], lean=-12, roll=-4, R=dict(foot=[0.8, 2.8, A]), L=dict(foot=[0.2, -2.8, A]),
                 armR=[40, -30, 140], armL=[40, -30, 140]), "hold"),
    ]
    fr = interpolate(K, 8)
    fr[3]["glint"] = 2
    W("cel_arms_crossed", fr, [90, 90, 120, 200, 180, 180, 180, 300], loop=False, cheat=True, holds=[4, 5, 6, 7],
      root_m=[0.3, 0.2, 0, 0, 0, 0, 0, 0], events={"stop": 2, "cross": 3},
      atlas={"note": "'too cool' celebration: stops dead, crosses the arms, leans back and just nods (f3 glint, gentle "
                     "rock f5-7). Loop f4-7."})


def cel_finger_wag():
    fr = []
    for f in range(8):
        s = [0, 1, 0, -1, 0, 1, 0, -1][f]
        fr.append(pose(pelvis=[0, 0, 7.9], lean=4, twist=6 * s, **STAND,
                       armR=[100, 25 + 18 * s, 150], armL=[-10, 25, 30]))
    fr[1]["glint"] = 1
    W("cel_finger_wag", fr, [110] * 8, loop=True, events={"wag": [1, 3, 5, 7]},
      atlas={"note": "'no no no' finger wag (loop): index finger raised by the face wagging side to side, head shaking. "
                     "For a striker celebrating against his old club or after a missed rival chance."})


# ================================================================== keeper distribution
def gk_side_volley():
    P = C.PLANT
    K = [
        (0, pose(pelvis=[-1.6, 0, 7.8], lean=8, R=dict(foot=[-2.6, 2.2, A]), L=dict(foot=[-0.6, -2.2, A + 1.0], foot_pitch=30), **HOLD), "inout"),
        (1, pose(pelvis=[-0.8, 0, 7.6], lean=4, roll=-10, R=dict(foot=[-2.4, 2.4, A + 1.0], foot_pitch=30),
                 L=dict(foot=[P[0] - 1.0, P[1] - 0.4, A]), armR=[60, 40, 30], armL=[80, 70, 10]), "inout"),
        (2, pose(pelvis=[-0.6, -0.4, 7.2], lean=0, roll=-22, twist=-20, R=dict(foot=[-4.0, 3.6, A + 3.6], foot_pitch=40, knee=[1, 0.6, 0]),
                 L=dict(foot=[P[0] - 1.0, P[1] - 0.4, A]), armR=[10, 80, 30], armL=[40, 110, 10]), "snap"),
        (3, pose(pelvis=[-0.4, -0.6, 7.0], lean=0, roll=-34, twist=-30, R=dict(foot=[-3.0, 5.4, A + 4.8], foot_pitch=20, knee=[0.6, 1, 0]),
                 L=dict(foot=[P[0] - 1.0, P[1] - 0.4, A]), armR=[-10, 90, 30], armL=[30, 120, 10]), "snap"),
        (4, pose(pelvis=[-0.2, -0.6, 7.0], lean=2, roll=-38, twist=6, R=dict(foot=[3.0, 2.6, A + 3.2], foot_pitch=0),
                 L=dict(foot=[P[0] - 1.0, P[1] - 0.4, A]), armR=[40, 90, 30], armL=[-20, 120, 20], front=["legR"]), "out"),
        (5, pose(pelvis=[0.2, -0.6, 7.2], lean=4, roll=-30, twist=28, R=dict(foot=[4.2, -2.6, A + 5.0]),
                 L=dict(foot=[P[0] - 1.0, P[1] - 0.4, A + 0.4]), armR=[60, 80, 30], armL=[-40, 100, 20]), "inout"),
        (7, pose(pelvis=[0.8, -0.4, 7.6], lean=8, R=dict(foot=[2.6, -0.6, A]), L=dict(foot=[P[0], P[1], A + 0.8], foot_pitch=30),
                 armR=[10, 30, 40], armL=[-10, 30, 40]), "inout"),
        (8, pose(pelvis=[1.0, -0.2, 7.8], lean=8, R=dict(foot=[2.4, 2.0, A]), L=dict(foot=[1.2, -2.4, A]), armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = gloves(interpolate(K, 9))
    c = 4
    t = toe(fr[c])
    hit = [round(t[0] + 0.8, 2), round(t[1] - 0.6, 2), round(max(0.0, t[2] - 0.8), 2)]
    fr[0]["ball"] = ball_at_hands(fr[0], fwd=1.2, up=-1.6)
    h1 = hands(fr[1])
    fr[1]["ball"] = [round(h1[0] + 1.6, 2), round(h1[1] - 1.0, 2), round(max(0.0, h1[2] - 1.6), 2)]
    for f, u in ((2, 0.45), (3, 0.8)):
        b0 = fr[1]["ball"]
        fr[f]["ball"] = [round(b0[0] + (hit[0] - b0[0]) * u, 2), round(b0[1] + (hit[1] - b0[1]) * u, 2), round(b0[2] + (hit[2] - b0[2]) * u * u, 2)]
    fr[c]["ball"] = hit
    for f in range(c + 1, 9):
        fr[f].pop("ball", None)
    fr[c]["burst"] = [hit[0], hit[1], hit[2] + 2, 5]
    W("gk_side_volley", fr, [100, 90, 80, 70, 50, 100, 100, 110, 140], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3, "NE": 3, "NW": 3}, holds=[8],
      events={"drop": 1, "windup_peak": 3, "contact": c, "release": c},
      launch={"speed_mps": 26, "elev_deg": 14, "note": "flat, fast side-volley distribution"},
      atlas={"note": "keeper side-volley: drops the ball out to his right (f1), leans away with the body tilted, the "
                     "right leg swings round and side-volleys it flat and hard (f4, burst).",
             "ball_owner": "anim until release"})


def gk_quick_roll_sprint():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, R=dict(foot=[0.0, 2.2, A]), L=dict(foot=[0.6, -2.2, A]), **HOLD), "inout"),
        (1, pose(pelvis=[0.4, 0, 6.2], lean=26, R=dict(foot=[-1.6, 2.4, A + 0.4], foot_pitch=50, knee=[1, 0, -0.6]),
                 L=dict(foot=[2.4, -2.2, A]), armR=[-40, 15, 20], armL=[40, 30, 40]), "snap"),
        (2, pose(pelvis=[1.0, 0, 5.6], lean=34, R=dict(foot=[-1.6, 2.4, A + 0.4], foot_pitch=60, knee=[1, 0, -0.6]),
                 L=dict(foot=[2.6, -2.2, A]), armR=[30, 10, 0], armL=[30, 40, 40]), "out"),
        (3, pose(pelvis=[2.4, 0, 7.4], lean=30, R=dict(foot=[0.4, 2.2, A + 2.4], foot_pitch=40), L=dict(foot=[3.2, -2.2, A]),
                 armR=[60, 20, 85], armL=[-60, 20, 85], speed=1), "inout"),
        (4, pose(pelvis=[4.6, 0, 8.2], lean=26, R=dict(foot=[6.4, 2.0, A]), L=dict(foot=[2.6, -2.2, A + 2.4], foot_pitch=45),
                 armR=[-60, 20, 85], armL=[60, 20, 85], speed=2), "inout"),
        (5, pose(pelvis=[7.2, 0, 8.4], lean=24, R=dict(foot=[5.4, 2.0, A + 2.4], foot_pitch=45), L=dict(foot=[9.2, -2.2, A]),
                 armR=[60, 20, 85], armL=[-60, 20, 85], speed=2), "hold"),
    ]
    fr = gloves(interpolate(K, 6))
    c = 2
    for f in range(6):
        if f <= c:
            w = R.skeleton(fr[f], 0.0)["armR"]["wr"]
            fr[f]["ball"] = ball_at_hands(fr[f], fwd=1.0, up=-1.5) if f == 0 else [round(w[0] + 0.8, 2), round(w[1], 2), round(max(0.0, w[2] - 1.6), 2)]
        else:
            fr[f].pop("ball", None)
    rl = retarget_x(fr, [0.0] * 6)
    W("gk_quick_roll_sprint", fr, [80, 70, 60, 60, 60, 60], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, root_local_px=rl, events={"bowl": 1, "hand_contact": c, "release": c, "sprint": 3},
      launch={"speed_mps": 12, "elev_deg": 0, "rolling": True},
      atlas={"note": "quick counter-attack roll: a low bowling release (f2) and he springs straight into a sprint after "
                     "it (f3-5, speed lines, ~0.45 m root motion; chain run/sprint).", "ball_owner": "anim until release"})


def long_throw():
    def p(f, px_, pel_z, lean, sw, elb, R_, L_, ball=None, **k):
        q = pose(pelvis=[px_, 0, pel_z], lean=lean, R=R_, L=L_, armR=[sw, 8, elb], armL=[sw, 8, elb], **k)
        return (f, q, "inout")
    K = [
        p(0, -6.0, 8.2, 10, 160, 60, dict(foot=[-7.8, 2.0, A + 1.6], foot_pitch=40), dict(foot=[-4.0, -2.0, A])),
        p(1, -4.0, 8.4, 8, 165, 70, dict(foot=[-2.2, 2.0, A]), dict(foot=[-6.0, -2.0, A + 1.6], foot_pitch=40)),
        p(2, -2.0, 8.2, 4, 170, 80, dict(foot=[-3.8, 2.0, A + 1.6], foot_pitch=40), dict(foot=[0.0, -2.0, A])),
        p(3, -0.6, 7.4, -14, 185, 100, dict(foot=[-1.4, 2.0, A]), dict(foot=[1.2, -2.0, A]), squash=0.06),
        p(5, 0.0, 7.0, -30, 195, 115, dict(foot=[-1.2, 2.0, A]), dict(foot=[1.8, -2.0, A])),
        p(6, 0.4, 7.2, -16, 180, 80, dict(foot=[-1.2, 2.0, A]), dict(foot=[1.8, -2.0, A])),
        p(7, 1.0, 7.6, 16, 145, 20, dict(foot=[-1.0, 2.0, A]), dict(foot=[1.8, -2.0, A])),
        p(8, 1.6, 7.8, 30, 110, 0, dict(foot=[-0.6, 2.0, A]), dict(foot=[1.8, -2.0, A])),
        p(10, 1.8, 7.8, 16, 50, 20, dict(foot=[0.2, 2.0, A]), dict(foot=[1.8, -2.0, A])),
    ]
    fr = interpolate(K, 11)
    rel = 7
    for f in range(11):
        if f <= rel:
            sk = R.skeleton(fr[f], 0.0)
            w = (sk["armR"]["wr"] + sk["armL"]["wr"]) / 2
            fr[f]["ball"] = [round(w[0] - fr[f]["pelvis"][0] * 0 + 0.6, 2), 0.0, round(max(0.0, w[2] - 0.5), 2)]
        else:
            fr[f].pop("ball", None)
    rl = retarget_x(fr, [0.0] * 11)
    for f in range(11):
        fr[f]["L"]["foot_pitch"] = 25 if 3 <= f <= 7 else fr[f]["L"].get("foot_pitch", 0)
    fr[rel]["burst"] = [fr[rel]["ball"][0] + 2, 0, fr[rel]["ball"][2] + 2, 4]
    W("long_throw", fr, [80, 80, 80, 90, 120, 160, 50, 50, 90, 110, 140], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 4, "S": 2}, root_local_px=rl, holds=[10],
      events={"run_up": 0, "plant": 3, "windup_peak": 5, "hand_contact": rel, "release": rel},
      launch={"speed_mps": 18, "elev_deg": 30, "note": "long throw into the box (~25 m)"},
      atlas={"note": "long throw: a three-step run-up with the ball overhead, both feet plant, a huge arch back (f5), the "
                     "whole body whips forward and releases (f7, small burst); feet stay on the ground. ~0.5 m root "
                     "motion: start 0.5 m behind the line.", "ball_owner": "anim until release"})


def gk_wall_shout():
    fr = []
    for f in range(8):
        s = [0, 1, 2, 1, 0, -1, -2, -1][f]
        p = pose(pelvis=[0, 0.3 * s, 7.4], lean=12 - abs(s) * 2, twist=10 * s, **STAND,
                 armR=[90 + 10 * (s > 0), 60 + 15 * s, 10] if f < 4 else [60, 40, 60],
                 armL=[60, 40, 60] if f < 4 else [90, 60 - 15 * s, 10])
        p["head_yaw"] = 22.5 * (1 if s > 0 else -1 if s < 0 else 0)
        if f in (2, 6):
            p["glint"] = 1
        fr.append(p)
    W("gk_wall_shout", gloves(fr), [130] * 8, loop=True, events={"shout_R": 2, "shout_L": 6},
      atlas={"note": "keeper organising (loop): on his line, waving the wall over with one arm then the other, head "
                     "turning, shouting (glint) - play while the free kick is set up. Row = facing the wall/ball."})


if __name__ == "__main__":
    for fn in (cel_robot, cel_cartwheel, cel_heart_hands, cel_salute, cel_arms_crossed, cel_finger_wag, gk_side_volley,
               gk_quick_roll_sprint, long_throw, gk_wall_shout):
        fn()
    print(len(MOVES), "batch S moves:", " ".join(MOVES))
