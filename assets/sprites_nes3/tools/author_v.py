#!/usr/bin/env python3
"""Batch V: moving shield, run-to-stop deceleration, receiving on the half-turn while moving.

    python3 author_v.py && python3 build3.py <moves> && python3 qa3.py && python3 hitbox.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, gait, write, ANKLE as A  # noqa: E402
from author_l import interpolate  # noqa: E402
from author_b import to_local, interp_world, wk  # noqa: E402
from author_d import rot  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = []


def W(name, *a, **k):
    MOVES.append(name)
    return write(name, *a, **k)


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


# ------------------------------------------------------------------ shield while moving (distance loop)
def shield_walk():
    n, d = 10, 2.2                                   # 10 frames, 2.2 px/frame -> stride_m 1.375
    fr = gait(n, d, 4, 1.6, 7.4, 16, 10, 50, bob=0.5, sq=0.04, twist=4, hip_y=2.4)
    for f, p in enumerate(fr):
        ph = 2 * math.pi * f / n
        p["twist"] = round(-30 + 4 * math.sin(ph), 2)          # shoulders turned side-on to the opponent (left)
        p["roll"] = round(-6 + 2 * math.sin(2 * ph), 2)        # leaning the left shoulder into him
        p["armL"] = [15 + 6 * math.sin(ph), 85, 25]            # left arm out, fending
        p["armR"] = [-15, 30, 60]
    # ball on the far (right) foot: rolls along the right lane, the right sole/inside re-gathers it on f9
    t = fr[9]["R"]
    t["foot"] = [round(t["foot"][0], 3), 3.4, A + 0.5]
    t["foot_pitch"] = 15
    t["foot_yaw"] = 20
    fr[9]["front"] = ["legR"]
    tt = toe(fr[9])
    bx0 = tt[0] + 0.9
    for f, p in enumerate(fr):
        u = ((f + 1) % n) / n                                  # 0 at the touch, grows away from it
        p["ball"] = [round(bx0 + 2.4 * math.sin(math.pi * u), 2), round(tt[1] + 0.4, 2), 0.0]
    W("shield_walk", fr, [90] * n, loop=True, cycle="distance", body_travel_px_per_frame=d, ball_solve=True,
      events={"touch_R": [9]},
      atlas={"note": "shielding on the move (loop, stride_m 1.375, ~1.5-3 m/s): side-on with the shoulders turned to "
                     "the opponent on his LEFT, left arm out fending, body leaning into him, ball kept in the right "
                     "lane on the far foot and re-gathered every cycle (touch_R f9). Row = direction of travel. "
                     "Keep `shield` for the standing hold-up.", "ball_owner": "anim"})


# ------------------------------------------------------------------ run -> stop deceleration
def run_stop():
    K = [
        (0, pose(pelvis=[0, 0, 8.4], lean=18, R=dict(foot=[-3.0, 2.0, A + 1.8], foot_pitch=45), L=dict(foot=[2.8, -2.2, A + 0.6], foot_pitch=-10),
                 armR=[45, 20, 85], armL=[-45, 20, 85]), "inout"),
        (1, pose(pelvis=[0, 0, 7.8], lean=6, R=dict(foot=[-1.0, 2.0, A + 1.2], foot_pitch=30), L=dict(foot=[2.6, -2.2, A], foot_pitch=-25),
                 armR=[20, 25, 70], armL=[-20, 25, 70], dust=[[3.4, -2.2, 1.4]]), "out"),
        (2, pose(pelvis=[0, 0, 7.2], lean=-6, squash=0.06, R=dict(foot=[2.4, 2.2, A], foot_pitch=-20), L=dict(foot=[0.6, -2.2, A]),
                 armR=[-10, 35, 50], armL=[10, 35, 50], dust=[[3.0, 2.2, 1.6]]), "out"),
        (3, pose(pelvis=[0, 0, 7.4], lean=-2, R=dict(foot=[1.4, 2.4, A]), L=dict(foot=[0.2, -2.4, A + 0.6], foot_pitch=20),
                 armR=[-5, 28, 45], armL=[5, 28, 45]), "inout"),
        (4, pose(pelvis=[0, 0, 7.7], lean=6, R=dict(foot=[0.8, 2.4, A]), L=dict(foot=[0.6, -2.4, A]),
                 armR=[0, 22, 40], armL=[0, 22, 40]), "inout"),
        (5, pose(pelvis=[0, 0, 7.8], lean=8, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    fr = interpolate(K, 6)
    W("run_stop", fr, [70, 80, 90, 100, 110, 140], loop=False, root_m=[0.0, 0.32, 0.22, 0.12, 0.05, 0.0], holds=[5],
      events={"brake": 1, "plant": 2, "settle": 4},
      atlas={"note": "run -> stop: from the run's flight phase, two braking steps (heel digs in with a little dust "
                     "f1-2, body leans back), settle into idle. 0.71 m of root_m (decelerating 0.32 / 0.22 / 0.12 / "
                     "0.05 m per frame). Chain idle / jockey."})


# ------------------------------------------------------------------ receive on the half-turn while moving
def half_turn_receive():
    Wd = [
        wk(0, pel=[0, 0, 8.0], yaw=-60, R=[0.6, 2.4, A + 1.2, 30], L=[1.2, -2.0, A], lean=10, armR=[-30, 30, 70], armL=[30, 40, 60]),
        wk(1, pel=[1.2, 0, 7.8], yaw=-60, R=[2.6, 1.6, A], L=[1.2, -2.0, A + 1.0, 30], lean=8, armR=[20, 35, 60], armL=[-20, 45, 60]),
        wk(2, pel=[2.2, 0, 7.6], yaw=-55, R=[2.6, 1.6, A], L=[3.6, -1.2, A + 0.6, 20], lean=6, armR=[0, 45, 50], armL=[10, 60, 40]),
        wk(3, pel=[2.8, 0, 7.6], yaw=-45, R=[3.2, 1.8, A + 0.8, 0, -40], L=[3.6, -1.2, A], lean=4, armR=[-10, 50, 40], armL=[20, 65, 40],
           front=["legR"]),
        wk(4, pel=[3.2, 0, 7.5], yaw=-30, R=[5.0, 1.6, A + 0.8, 0, -70], L=[3.6, -1.2, A], lean=8, armR=[-10, 55, 40], armL=[20, 65, 40],
           front=["legR"]),
        wk(5, pel=[3.8, 0, 7.6], yaw=-15, R=[5.4, 2.2, A + 1.0, 20], L=[3.6, -1.2, A, 20], lean=12, armR=[-30, 35, 60], armL=[30, 40, 60]),
        wk(6, pel=[5.0, 0, 8.0], yaw=0, R=[6.6, 2.2, A], L=[3.6, -1.6, A + 1.4, 40], lean=16, armR=[-40, 25, 80], armL=[40, 25, 80]),
        wk(7, pel=[6.6, 0, 8.2], yaw=0, R=[6.6, 2.2, A + 1.4, 40], L=[8.6, -2.2, A], lean=18, armR=[40, 22, 85], armL=[-40, 22, 85]),
        wk(9, pel=[9.8, 0, 8.2], yaw=0, R=[11.8, 2.2, A], L=[8.6, -2.2, A + 1.6, 40], lean=18, armR=[-40, 22, 85], armL=[40, 22, 85]),
    ]
    raw = interp_world(Wd, 10)
    fr, rl = to_local(raw)
    pels = [w["pel"] for w in raw]
    yaws = [w.get("yaw", 0) for w in raw]
    c = 4
    t = toe(fr[c])
    tw = rot(t[0], t[1], yaws[c])
    bc = [pels[c][0] + tw[0] + 0.6, pels[c][1] + tw[1] - 1.0]
    bw = []
    for f in range(10):
        if f <= c:                                    # pass arrives from behind-left
            k = c - f
            bw.append([bc[0] - 3.2 * k, bc[1] - 1.4 * k])
        else:                                          # pushed on up the pitch in the row direction
            k = f - c
            bw.append([bc[0] + 2.6 * k, bc[1] + 0.2 * k])
    for p, pel, yaw, b in zip(fr, pels, yaws, bw):
        lx, ly = rot(b[0] - pel[0], b[1] - pel[1], -yaw)
        p["ball"] = [round(lx, 2), round(ly, 2), 0.0]
    W("half_turn_receive", fr, [80, 80, 80, 70, 70, 70, 70, 70, 80, 90], loop=False, ball_solve=True,
      ball_hidden_allow={d: 3 for d in R.DIRS}, root_local_px=rl,
      events={"open_hips": 2, "touch_R": [c], "control": c, "drive": 6},
      atlas={"note": "receiving on the half-turn while moving: jogging side-on (body open 60 deg to the left, i.e. "
                     "towards the passer behind), the pass arrives from behind-left, the inside of the right foot "
                     "takes it forward in stride (f4, the contact/control frame) while the hips turn up-field, then "
                     "he drives on. Row = up-field (final facing, end_turn 0); ~0.6 m root motion. Align the "
                     "engine's incoming pass with ball[0..4].", "ball_owner": "anim"})


if __name__ == "__main__":
    for fn in (shield_walk, run_stop, half_turn_receive):
        fn()
    print(len(MOVES), "batch V moves:", " ".join(MOVES))
