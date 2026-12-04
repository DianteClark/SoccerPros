#!/usr/bin/env python3
"""Batch X: 7v7 face-off poses, pressure / interception, overtake pair, goal-kick placement, loose-ball chases.

    python3 author_x.py && python3 build3.py <moves> && python3 qa3.py && python3 hitbox.py
"""
import copy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, write, gait, ANKLE as A  # noqa: E402
from author_l import interpolate  # noqa: E402
from author_e import gloves, hands, HOLD, READY_ARMS  # noqa: E402
from author_h import hand_off_pelvis, retarget_x  # noqa: E402
from author_q import load_frames  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = []


def W(name, *a, **k):
    MOVES.append(name)
    return write(name, *a, **k)


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


# ------------------------------------------------------------------ 1. face-off: attacker set over the ball (loop)
def faceoff_set_attack():
    fr = []
    for f in range(4):
        s = [0, 1, 0, -1][f]
        c = [1, 0, -1, 0][f]
        p = pose(pelvis=[0, 0.5 * s, 6.8 + 0.4 * c], lean=26 - 3 * c, roll=4 * s, twist=-10 + 4 * s,
                 R=dict(foot=[1.2, 2.6, A + (0.6 if s > 0 else 0)], foot_pitch=-15 if s > 0 else 0),
                 L=dict(foot=[-0.6, -2.8, A]), armR=[-20 + 6 * c, 45 + 6 * s, 60], armL=[10 - 6 * c, 55 - 6 * s, 50])
        fr.append(p)
    t = toe(fr[0])
    for p in fr:
        p["ball"] = [round(t[0] + 1.4, 2), round(t[1] - 0.8, 2), 0.0]
    fr[1]["front"] = ["legR"]
    W("faceoff_set_attack", fr, [130, 120, 130, 120], loop=True, ball_solve=True, ball_hidden_allow={"N": 4},
      events={},
      atlas={"note": "face-off, carrier set (loop): crouched low over the ball, sole hovering over it (f1), shoulders "
                     "turned to the defender (row = facing the defender), breathing sway. Ball stays put just in front "
                     "of the right boot.", "ball_owner": "anim"})


# ------------------------------------------------------------------ 2. face-off: defender set (loop)
def faceoff_set_defend():
    fr = []
    for f in range(4):
        s = [0, 1, 0, -1][f]
        c = [1, 0, -1, 0][f]
        fr.append(pose(pelvis=[0, 0.5 * s, 6.4 + 0.4 * c], lean=24 - 3 * c, roll=5 * s,
                       R=dict(foot=[0.6, 3.0, A + (0.5 if s < 0 else 0)], foot_pitch=30),
                       L=dict(foot=[0.2, -3.0, A + (0.5 if s > 0 else 0)], foot_pitch=30),
                       armR=[10 + 5 * c, 70 + 8 * s, 30], armL=[10 + 5 * c, 70 - 8 * s, 30]))
    W("faceoff_set_defend", fr, [130, 120, 130, 120], loop=True, events={},
      atlas={"note": "face-off, defender set (loop): low wide jockey stance up on the toes, arms out, bouncing weight "
                     "foot to foot. Row = facing the attacker."})


# ------------------------------------------------------------------ 3. jockey pressure (sideways distance loop)
def jockey_pressure():
    """tight containing shuffle: lower and closer than jockey_R, chest square to the carrier, short quick steps,
    the front (right) hand reaching in and the left arm out for balance. Distance loop, travels to the RIGHT."""
    jp = gait(8, 1.0, 4, 1.2, 6.3, 22, 6, 35, axis="y", hip_y=2.7, bob=0.8, arm_abd=55, twist=2,
              contact_pitch=0, push_pitch=0)
    for f, p in enumerate(jp):
        ph = 2 * math.pi * f / 8
        p["roll"] = 7
        p["lean"] = round(17 + 2 * math.sin(2 * ph), 2)
        p["armR"] = [round(-25 + 8 * math.sin(ph), 1), 62, round(25 + 6 * math.cos(ph), 1)]   # reaching hand
        p["armL"] = [round(15 - 10 * math.sin(ph), 1), round(78 + 8 * math.cos(ph), 1), 30]                               # balance arm out
        for s_ in ("R", "L"):
            p[s_]["foot_pitch"] = 25 if abs(p[s_]["foot"][2] - A) < 0.05 else 10           # up on the toes
    rmods = {"E": {"roll_k": 1.8, "lean_add": 2}, "W": {"roll_k": 1.8, "lean_add": 2}}
    W("jockey_pressure", jp, [80] * 8, loop=True, cycle="distance", body_travel_px_per_frame=1.0, travel_axis="y",
      events={}, row_mods=rmods,
      atlas={"note": "jockey pressure: containing a dribbler up close. Lower and tighter than jockey_R, up on the "
                     "toes, right hand reaching in, left arm out. Sideways shuffle to the facing's RIGHT (travel_axis "
                     "y, short 0.5 m stride); play the frames in reverse to go LEFT (or mirror for a left-footer). "
                     "Row = direction to the carrier. Pairs with faceoff_set_defend / press_close_down (same stance)."})


# ------------------------------------------------------------------ 4. block lunge on a pass (just misses)
def block_lunge_pass():
    K = [
        (0, pose(pelvis=[0, 0, 6.6], lean=20, R=dict(foot=[0.6, 2.8, A]), L=dict(foot=[0.2, -2.8, A]), armR=[0, 60, 40], armL=[0, 60, 40]), "inout"),
        (1, pose(pelvis=[0, 0.6, 6.0], lean=16, roll=10, squash=0.08, R=dict(foot=[0.6, 3.6, A]), L=dict(foot=[0.2, -2.4, A + 0.6], foot_pitch=30),
                 armR=[-10, 70, 40], armL=[10, 70, 40]), "snap"),
        (3, pose(pelvis=[0.6, 3.2, 5.0], lean=6, roll=30, R=dict(foot=[1.6, 8.4, A + 0.6], foot_pitch=-10, foot_yaw=30),
                 L=dict(foot=[0.0, -0.6, A + 0.8], foot_pitch=40), armR=[40, 110, 20], armL=[-30, 90, 20], front=["legR"]), "out"),
        (4, pose(pelvis=[0.8, 3.8, 4.6], lean=4, roll=34, R=dict(foot=[1.8, 9.4, A + 0.4], foot_pitch=-10, foot_yaw=40),
                 L=dict(foot=[0.0, -0.2, A + 0.6], foot_pitch=40), armR=[40, 115, 20], armL=[-30, 95, 20], front=["legR"]), "inout"),
        (5, pose(pelvis=[0.8, 3.7, 4.8], lean=8, roll=30, R=dict(foot=[1.6, 9.0, A + 0.2], foot_pitch=-10, foot_yaw=30),
                 L=dict(foot=[0.0, -0.1, A + 0.6], foot_pitch=40), armR=[60, 100, 20], armL=[-10, 80, 30], front=["legR"]), "inout"),
        (6, pose(pelvis=[0.8, 3.6, 6.0], lean=14, roll=10, R=dict(foot=[1.4, 7.6, A]), L=dict(foot=[0.6, 1.0, A + 1.0], foot_pitch=30),
                 armR=[10, 60, 40], armL=[-10, 60, 40]), "inout"),
        (7, pose(pelvis=[0.8, 3.6, 6.6], lean=18, R=dict(foot=[1.4, 6.6, A]), L=dict(foot=[0.8, 1.2, A]), armR=[0, 50, 40], armL=[0, 50, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    c = 4
    t = toe(fr[c])
    # the pass runs diagonally from ahead-right to behind-right and slips ~7 px beyond the outstretched toe on f4
    b = [t[0] - 0.5, t[1] + 7.5]
    for f in range(8):
        k = f - c
        fr[f]["ball"] = [round(b[0] - 5.0 * k, 2), round(b[1] + 0.8 * k, 2), 0.0]
    fr[3]["dust"] = [[0.0, -0.6, 1.4]]
    rl = hand_off_pelvis(fr)
    W("block_lunge_pass", fr, [80, 70, 50, 50, 70, 90, 100, 130], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[7],
      events={"read": 1, "lunge": 2, "reach": c, "miss": c, "recover": 6},
      atlas={"note": "lunge at a pass that JUST MISSES: reads it (f1), long side-step lunge to his RIGHT (~0.24 m) "
                     "with the leg stretched across the lane; on f4 (reach/miss) the pass slips ~7 px (0.45 m) past "
                     "the toe and runs on behind him; he stays stretched a beat (f5) and recovers (f6-7). ball[] is the "
                     "pass line (diagonal, ahead-right to behind-right, ~5 px/frame): line the engine's pass up with "
                     "it or draw it yourself; the pass is never touched (no contact/release). Mirror for the left side.",
             "ball_owner": "engine (pass is untouched; ball[] shows the matching line)"})


# ------------------------------------------------------------------ 5. press: close down
def press_close_down():
    K = [
        (0, pose(pelvis=[0, 0, 8.6], lean=24, R=dict(foot=[-3.4, 2.0, A + 2.2], foot_pitch=50), L=dict(foot=[3.2, -2.2, A + 0.4]),
                 armR=[60, 20, 90], armL=[-60, 20, 90], speed=2), "inout"),
        (1, pose(pelvis=[0, 0, 8.6], lean=24, R=dict(foot=[3.4, 2.0, A + 0.4]), L=dict(foot=[-3.4, -2.2, A + 2.2], foot_pitch=50),
                 armR=[-60, 20, 90], armL=[60, 20, 90], speed=2), "inout"),
        (2, pose(pelvis=[0, 0, 8.0], lean=10, R=dict(foot=[-1.6, 2.2, A + 1.4], foot_pitch=30), L=dict(foot=[2.6, -2.2, A], foot_pitch=-20),
                 armR=[30, 30, 70], armL=[-30, 30, 70], speed=1), "out"),
        (3, pose(pelvis=[0, 0, 7.2], lean=0, R=dict(foot=[2.4, 2.4, A], foot_pitch=-20), L=dict(foot=[0.6, -2.4, A]),
                 armR=[10, 50, 50], armL=[10, 50, 50], dust=[[2.8, 2.4, 1.4]]), "out"),
        (4, pose(pelvis=[0, 0, 6.6], lean=14, R=dict(foot=[1.0, 2.8, A]), L=dict(foot=[0.4, -2.8, A + 0.6], foot_pitch=30),
                 armR=[10, 65, 35], armL=[10, 65, 35]), "inout"),
        (5, pose(pelvis=[0, 0.4, 6.4], lean=22, roll=4, R=dict(foot=[0.8, 3.0, A], foot_pitch=30), L=dict(foot=[0.2, -3.0, A], foot_pitch=30),
                 armR=[10, 72, 30], armL=[10, 68, 30]), "inout"),
        (7, pose(pelvis=[0, 0, 6.4], lean=24, R=dict(foot=[0.6, 3.0, A], foot_pitch=30), L=dict(foot=[0.2, -3.0, A], foot_pitch=30),
                 armR=[10, 70, 30], armL=[10, 70, 30]), "hold"),
    ]
    fr = interpolate(K, 8)
    W("press_close_down", fr, [60, 60, 70, 80, 90, 100, 110, 140], loop=False, holds=[7],
      root_m=[0.0, 0.32, 0.3, 0.18, 0.08, 0.03, 0.0, 0.0], events={"brake": 2, "plant": 3, "set": 5},
      atlas={"note": "pressing / closing down: two sprint strides, braking steps with dust (f3) and settles into the "
                     "low jockey stance with arms out (f5-7, = faceoff_set_defend). 0.91 m of root_m. Row = towards "
                     "the carrier."})


# ------------------------------------------------------------------ 6. overtake pair (shoulder-to-shoulder race)
def _run_cycle():
    return load_frames("run")  # 8 frames, 6.51 px per frame, 65 ms


RUN_PX = 6.51


def overtake():
    """winner: running level with a rival on his LEFT, leans the left shoulder in (f2), bumps (f3), then surges
    past: lower, longer strides with speed lines (f4-8), settling back to the run on f9."""
    rc = _run_cycle()
    fr = [copy.deepcopy(rc[f % 8]) for f in range(10)]
    roll = [0, -4, -12, -18, -6, 0, 0, 0, 0, 0]
    lean = [16, 16, 17, 15, 26, 28, 28, 26, 22, 17]
    for f, p in enumerate(fr):
        p["roll"] = roll[f]
        p["lean"] = lean[f]
        if 4 <= f <= 8:
            p["speed"] = 2 if f in (4, 8) else 3
            p["pelvis"][2] = round(p["pelvis"][2] - 0.4, 2)
    fr[2]["armL"] = [20, 40, 100]                  # left arm tucked, shoulder leading
    fr[3]["armL"] = [10, 30, 110]
    fr[3]["burst"] = [0.6, -4.6, 10.5, 3]           # shoulder meets shoulder
    root = [RUN_PX, RUN_PX, RUN_PX, RUN_PX * 0.9, RUN_PX * 1.25, RUN_PX * 1.4, RUN_PX * 1.4, RUN_PX * 1.3,
            RUN_PX * 1.15, RUN_PX]
    W("overtake", fr, [65, 65, 70, 70, 55, 55, 55, 55, 60, 65], loop=False,
      root_m=[round(r / 16.0, 3) for r in root], events={"lean_in": 2, "bump": 3, "surge": 4, "settle": 9},
      atlas={"note": "overtake (shoulder race, winner): running level with a rival on his LEFT, leans in (f2), "
                     "shoulder bump (f3, small burst), then surges past with lower, longer strides and speed lines "
                     "(f4-8) and settles to the run on f9 (chain run). root_m is the full forward travel (4.6 m; run pace 6.3 m/s, surge to ~10 m/s on f5-6): "
                     "don't add run speed on top. Over overtaken's 0.57 s he gains ~2 m. Ball is the engine's.",
             "partner": {"anim": "overtaken", "offset_local_m": [0.0, -0.6], "facing": "same", "start_on_frame": 3},
             "chain": "run"})


def overtaken():
    """loser: bumped from his RIGHT, the right foot crosses behind (stumble), arms flail, he checks his stride and
    falls a step behind, then picks the run back up."""
    rc = _run_cycle()
    fr = [copy.deepcopy(rc[f % 8]) for f in (0, 1, 2, 3, 4, 5, 6, 7)]
    K = {
        1: dict(roll=-18, lean=6, pelvis=[0, -0.6, 7.0], armR=[60, 70, 30], armL=[-30, 60, 40]),
        2: dict(roll=-12, lean=-2, pelvis=[0, -1.0, 6.8], R=dict(foot=[-0.6, -1.2, A], foot_pitch=10),
                L=dict(foot=[1.2, -3.6, A + 1.2], foot_pitch=20), armR=[110, 60, 20], armL=[-20, 80, 30]),
        3: dict(roll=-6, lean=-4, pelvis=[0, -0.8, 6.9], R=dict(foot=[-1.2, -0.4, A + 1.4], foot_pitch=30),
                L=dict(foot=[0.4, -3.4, A], foot_pitch=-10), armR=[90, 50, 30], armL=[20, 70, 30]),
        4: dict(roll=0, lean=6, pelvis=[0, -0.4, 7.2], R=dict(foot=[1.6, 2.0, A], foot_pitch=-10),
                L=dict(foot=[-0.8, -2.2, A + 1.0], foot_pitch=30), armR=[-30, 30, 70], armL=[30, 30, 70]),
    }
    for f, kk in K.items():
        for k_, v in kk.items():
            if isinstance(v, dict):
                fr[f][k_] = dict(fr[f][k_], **v)
            else:
                fr[f][k_] = v
    fr[0]["roll"] = 0
    fr[2]["dust"] = [[1.2, -3.6, 1.2]]
    fr[5]["lean"] = 12
    fr[6]["lean"] = 15
    root = [RUN_PX, RUN_PX * 0.8, RUN_PX * 0.45, RUN_PX * 0.35, RUN_PX * 0.5, RUN_PX * 0.75, RUN_PX * 0.9, RUN_PX]
    side = [0, -1.0, -1.4, -0.6, 0, 0, 0, 0]
    W("overtaken", fr, [65, 70, 80, 80, 75, 70, 65, 65], loop=False,
      root_local_px=[[round(r, 3), s_] for r, s_ in zip(root, side)],
      events={"bumped": 1, "stumble": 2, "recover": 4, "run": 7},
      atlas={"note": "overtaken (shoulder race, loser): bumped from his RIGHT (f1), the right foot crosses behind "
                     "and he stumbles a step (f2-3, dust), checks his stride (f4) and picks the run back up (f5-7, "
                     "chain run). root_local_m = full travel (2.34 m forward, 0.19 m to the left): he loses ~2 m on "
                     "overtake (then chain run). Partner of overtake (starts on its f3).", "chain": "run"})


# ------------------------------------------------------------------ 7. keeper places the ball for a goal kick
def gk_place_ball():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]), **HOLD), "inout"),
        (2, pose(pelvis=[0.2, 0, 5.6], lean=50, R=dict(foot=[0.2, 2.4, A]), L=dict(foot=[0.8, -2.4, A]),
                 armR=[70, 12, 20], armL=[70, 12, 20]), "inout"),
        (3, pose(pelvis=[0.2, 0, 5.2], lean=56, R=dict(foot=[0.2, 2.4, A]), L=dict(foot=[0.8, -2.4, A]),
                 armR=[80, 12, 10], armL=[80, 12, 10]), "inout"),
        (4, pose(pelvis=[0.0, 0, 7.2], lean=16, R=dict(foot=[-0.6, 2.2, A + 0.8], foot_pitch=-10), L=dict(foot=[0.4, -2.2, A]),
                 armR=[10, 20, 40], armL=[10, 20, 40]), "inout"),
        (5, pose(pelvis=[-1.2, 0, 7.8], lean=8, R=dict(foot=[-1.8, 2.2, A]), L=dict(foot=[-0.6, -2.2, A + 0.8], foot_pitch=-10),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    fr = gloves(interpolate(K, 6))
    spot = None
    for f in range(6):
        if f <= 3:
            h = hands(fr[f])
            fr[f]["ball"] = [round(h[0] + 0.8, 2), 0.0, round(max(0.0, h[2] - 2.2), 2)]
        else:
            spot = spot or [fr[3]["ball"][0], 0.0, 0.0]
            fr[f]["ball"] = list(spot)
    rl = hand_off_pelvis(fr)
    W("gk_place_ball", fr, [120, 110, 110, 160, 110, 300], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow=dict({d: 3 for d in R.DIRS}, N=6), root_local_px=rl, holds=[5],
      events={"place": 3, "hand_contact": 3, "step_back": 4},
      atlas={"note": "keeper places the ball for a goal kick: bends and sets it down on the spot (f3, hand_contact), "
                     "steps back (~0.08 m) and holds f5; then gk_goal_kick. Ball stays on the spot.",
             "ball_owner": "anim (placed on the spot)"})


# ------------------------------------------------------------------ 8. stretch for a loose / overhit ball
def ball_chase_stretch():
    K = [
        (0, pose(pelvis=[0, 0, 8.6], lean=24, R=dict(foot=[-3.4, 2.0, A + 2.2], foot_pitch=50), L=dict(foot=[3.2, -2.2, A + 0.4]),
                 armR=[60, 20, 90], armL=[-60, 20, 90], speed=2), "inout"),
        (1, pose(pelvis=[0, 0, 8.6], lean=26, R=dict(foot=[3.4, 2.0, A + 0.4]), L=dict(foot=[-3.4, -2.2, A + 2.2], foot_pitch=50),
                 armR=[-60, 20, 90], armL=[60, 20, 90], speed=2), "inout"),
        (2, pose(pelvis=[0.6, 0, 7.6], lean=20, R=dict(foot=[-1.6, 2.2, A + 1.2], foot_pitch=40), L=dict(foot=[3.0, -2.2, A]),
                 armR=[50, 30, 70], armL=[-30, 40, 60]), "out"),
        (3, pose(pelvis=[1.6, 0, 6.2], lean=14, roll=-6, R=dict(foot=[6.4, 1.6, A + 0.8], foot_pitch=-10), L=dict(foot=[0.2, -2.2, A + 0.4], foot_pitch=40),
                 armR=[-20, 60, 30], armL=[30, 70, 30], front=["legR"]), "snap"),
        (4, pose(pelvis=[2.0, 0, 5.6], lean=10, roll=-8, R=dict(foot=[8.6, 1.4, A + 0.6], foot_pitch=-10), L=dict(foot=[0.2, -2.2, A], foot_pitch=40),
                 armR=[-30, 70, 20], armL=[40, 75, 20], front=["legR"], dust=[[0.2, -2.2, 1.4]]), "out"),
        (5, pose(pelvis=[2.6, 0, 6.2], lean=14, R=dict(foot=[6.8, 1.8, A + 0.6]), L=dict(foot=[1.4, -2.2, A + 0.8], foot_pitch=30),
                 armR=[-10, 50, 40], armL=[20, 55, 40]), "inout"),
        (7, pose(pelvis=[4.0, 0, 7.6], lean=12, R=dict(foot=[6.4, 2.2, A]), L=dict(foot=[4.6, -2.2, A + 0.8], foot_pitch=30),
                 armR=[0, 25, 50], armL=[0, 25, 50]), "hold"),
    ]
    fr = interpolate(K, 8)
    c = 4
    t = toe(fr[c])
    b = [t[0] + 1.0, t[1] - 0.2]
    for f in range(8):
        if f <= c:
            fr[f]["ball"] = [round(b[0] + 1.6 * (c - f), 2), round(b[1], 2), 0.0]       # rolling away from him
        else:
            fr[f]["ball"] = [round(b[0] - 1.6 * (f - c), 2) if f < 7 else round(toe(fr[7])[0] + 1.2, 2), round(b[1] + 0.6, 2), 0.0]
    rl = hand_off_pelvis(fr, axes=(0,))
    W("ball_chase_stretch", fr, [55, 55, 60, 60, 70, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[7],
      events={"lunge": 3, "contact": c, "touch_R": [c], "control": 6},
      atlas={"note": "stretch for a loose / overhit ball: sprinting after it, a long lunge with the right leg fully "
                     "extended to toe it back under control (f4, the touch), then recovers over it. Root covers the "
                     "lunge (~0.25 m in-frame + the sprint via engine speed). Align the rolling ball with ball[0..4].",
             "ball_owner": "anim"})


# ------------------------------------------------------------------ 9. check back to a short pass
def come_back_receive():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=-6, R=dict(foot=[1.6, 2.2, A], foot_pitch=-20), L=dict(foot=[-1.0, -2.2, A + 1.0], foot_pitch=20),
                 armR=[-20, 30, 60], armL=[20, 30, 60]), "out"),
        (1, pose(pelvis=[-0.4, 0, 7.6], lean=10, squash=0.06, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[-0.4, -2.4, A]),
                 armR=[30, 30, 70], armL=[-30, 30, 70]), "snap"),
        (2, pose(pelvis=[1.2, 0, 8.0], lean=16, R=dict(foot=[-0.8, 2.2, A + 1.4], foot_pitch=40), L=dict(foot=[2.8, -2.2, A]),
                 armR=[45, 20, 85], armL=[-45, 20, 85], speed=1), "inout"),
        (3, pose(pelvis=[2.6, 0, 8.0], lean=14, R=dict(foot=[4.6, 2.2, A]), L=dict(foot=[1.0, -2.2, A + 1.4], foot_pitch=40),
                 armR=[-40, 20, 80], armL=[40, 20, 80]), "inout"),
        (4, pose(pelvis=[3.4, 0, 7.6], lean=8, R=dict(foot=[4.6, 2.4, A + 0.6], foot_yaw=-30), L=dict(foot=[3.4, -2.2, A]),
                 armR=[-10, 45, 50], armL=[10, 50, 50], front=["legR"]), "out"),
        (5, pose(pelvis=[3.4, 0, 7.6], lean=10, R=dict(foot=[4.2, 2.6, A + 1.0], foot_yaw=-50), L=dict(foot=[3.4, -2.2, A]),
                 armR=[-10, 50, 45], armL=[10, 55, 45], front=["legR"]), "out"),
        (6, pose(pelvis=[3.4, 0, 7.6], lean=10, R=dict(foot=[3.8, 2.4, A + 0.4], foot_yaw=-20), L=dict(foot=[3.4, -2.2, A]),
                 armR=[0, 30, 45], armL=[0, 30, 45]), "inout"),
        (7, pose(pelvis=[3.6, 0, 7.8], lean=8, R=dict(foot=[4.2, 2.2, A]), L=dict(foot=[3.6, -2.2, A]), armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    c = 5
    rl = hand_off_pelvis(fr, axes=(0,))
    cum = [sum(r[0] for r in rl[:f + 1]) for f in range(8)]
    t = toe(fr[c])
    bwc = cum[c] + t[0] + 1.0                         # world x of the ball at the touch
    for f in range(8):
        if f <= c:
            fr[f]["ball"] = [round(bwc + 3.4 * (c - f) - cum[f], 2), round(t[1] - 1.4, 2), 0.0]   # coming towards him
        else:
            fr[f]["ball"] = [round(bwc + 0.6 * (f - c) - cum[f] + 0.4, 2), round(t[1] - 1.4, 2), 0.0]
    W("come_back_receive", fr, [80, 70, 70, 70, 70, 80, 100, 130], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[7],
      events={"read": 0, "check": 1, "contact": c, "touch_R": [c], "control": 6},
      atlas={"note": "checking back to a short pass: sees it's under-hit (f0, leaning back), plants and comes towards "
                     "it (f2-3, ~0.2 m in-frame; add engine speed), meets it with the inside of the right foot and "
                     "cushions (f5), settles it (f6). Row = towards the passer / the ball.", "ball_owner": "anim"})


if __name__ == "__main__":
    for fn in (faceoff_set_attack, faceoff_set_defend, jockey_pressure, block_lunge_pass, press_close_down, overtake,
               overtaken, gk_place_ball, ball_chase_stretch, come_back_receive):
        fn()
    print(len(MOVES), "batch X moves:", " ".join(MOVES))
