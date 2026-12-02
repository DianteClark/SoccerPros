#!/usr/bin/env python3
"""Batch Q authoring: SSS keeper payoff, awe, ego dribble / steal, flash step with the ball, ego celebration,
awakening on the run. Glow uses the batch-P tint keys (fx_tint / fx_tint_over).

    python3 author_q.py && python3 build3.py <moves> && python3 qa3.py
"""
import copy
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, gait, write, ANKLE as A, ROOT  # noqa: E402
from author_l import interpolate  # noqa: E402
from author_e import gloves, hands, HOLD, READY_ARMS, ALLOW_HOLD  # noqa: E402
from author_h import hand_off_pelvis, retarget_x  # noqa: E402
from author_p import sprint_frames  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = ["gk_sss_brace", "gk_blown_back", "gk_sss_hold", "awe_look", "ego_dribble", "ego_steal",
         "sss_flash_step_ball", "cel_ego_pose", "ego_awaken_run"]
STAND = dict(R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]))


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


def load_frames(name):
    return copy.deepcopy(json.load(open(os.path.join(ROOT, "moves", name + ".json")))["frames"])


BRACE_END = dict(pelvis=[-0.4, 0, 6.6], lean=-4, R=dict(foot=[0.2, 3.2, A]), L=dict(foot=[-0.6, -3.2, A]),
                 armR=[95, 11, 25], armL=[95, 11, 25])


# ------------------------------------------------------------------ 1. keeper braces against an SSS shot
def gk_sss_brace():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (2, pose(pelvis=[0, 0, 6.6], lean=18, squash=0.08, R=dict(foot=[0.4, 3.2, A]), L=dict(foot=[0.4, -3.2, A]),
                 armR=[70, 30, 40], armL=[70, 30, 40]), "out"),
        (4, pose(pelvis=[-0.2, 0, 6.6], lean=6, R=dict(foot=[0.4, 3.2, A]), L=dict(foot=[0.0, -3.2, A]),
                 armR=[92, 13, 30], armL=[92, 13, 30]), "inout"),
        (5, pose(pelvis=[-0.3, 0.2, 6.5], lean=2, roll=3, R=dict(foot=[0.3, 3.2, A]), L=dict(foot=[-0.2, -3.2, A]),
                 armR=[94, 13, 28], armL=[94, 13, 28]), "linear"),
        (6, pose(pelvis=[-0.3, -0.2, 6.6], lean=0, roll=-3, R=dict(foot=[0.3, 3.2, A]), L=dict(foot=[-0.4, -3.2, A]),
                 armR=[95, 13, 26], armL=[95, 13, 26]), "linear"),
        (7, pose(**BRACE_END), "hold"),
    ]
    fr = gloves(interpolate(K, 8))
    c = 7
    h = hands(fr[c])
    bc = [round(h[0] + 0.5, 2), round(h[1], 2), round(max(0.0, h[2] - 1.0), 2)]
    for f in range(8):
        k = c - f
        fr[f]["ball"] = [round(bc[0] + 6.0 * k, 2), bc[1], round(bc[2] + 0.2 * k, 2)]
    for f in range(3, 8):
        fr[f]["aura_flare"] = 1 if f < 6 else 2
        fr[f]["crackle"] = f - 2
    fr[5]["dust"] = [[-0.6, 3.2, 1.4], [-0.6, -3.2, 1.4]]
    fr[7]["dust"] = [[-1.0, 3.4, 1.8], [-1.0, -3.4, 1.8]]
    write("gk_sss_brace", fr, [80, 80, 70, 70, 80, 80, 80, 60], loop=False, ball_solve=True, solver_no_mirror=True,
          ball_hidden_allow=ALLOW_HOLD, root_local_px=[[0, 0], [0, 0], [0, 0], [0, 0], [-0.4, 0], [-0.4, 0], [-0.6, 0], [-0.6, 0]],
          events={"set": 2, "hands_up": 4, "pressure": 5, "hand_contact": c},
          atlas={"note": "keeper sets against an SSS shot (~0.6 s): low wide base, both gloves up in front, the shot's "
                         "aura pushes on him (tint layers: flare + crackle grow; tint with the SHOOTER's colour), the "
                         "studs drag back a little. Ends at the moment of contact (f7): chain gk_blown_back (beaten) "
                         "or gk_sss_hold (saved). Align the engine's ball with ball[0..7].",
                 "ball_owner": "anim until hand_contact"})


# ------------------------------------------------------------------ 2a. blown back into the net
def gk_blown_back():
    K = [
        (0, pose(**BRACE_END), "snap"),
        (1, pose(pelvis=[-3.0, 0, 8.4], lean=-34, R=dict(foot=[-0.6, 3.0, A + 1.6], foot_pitch=-20),
                 L=dict(foot=[-1.0, -3.0, A + 1.2], foot_pitch=-20), armR=[150, 60, 20], armL=[150, 60, 20]), "out"),
        (3, pose(pelvis=[-9.0, 0, 9.6], lean=-58, R=dict(foot=[-4.0, 3.0, A + 5.0], foot_pitch=-30),
                 L=dict(foot=[-4.6, -3.0, A + 4.0], foot_pitch=-30), armR=[165, 80, 20], armL=[165, 80, 20]), "linear"),
        (5, pose(pelvis=[-16.0, 0, 6.6], lean=-70, R=dict(foot=[-10.6, 3.0, A + 5.0], foot_pitch=-30),
                 L=dict(foot=[-11.0, -3.0, A + 4.2], foot_pitch=-30), armR=[160, 90, 30], armL=[160, 90, 30]), "in"),
        (6, pose(pelvis=[-20.0, 0, 2.6], lean=-52, squash=0.14, R=dict(foot=[-15.0, 3.0, A + 2.6], foot_pitch=-30),
                 L=dict(foot=[-15.4, -3.0, A + 2.0], foot_pitch=-30), armR=[120, 80, 30], armL=[120, 80, 30],
                 dust=[[-21.0, 0.0, 2.6], [-17.0, 3.0, 1.8], [-17.0, -3.0, 1.8]]), "out"),
        (7, pose(pelvis=[-22.0, 0, 2.4], lean=-40, R=dict(foot=[-16.6, 3.0, A + 1.4], foot_pitch=-20, knee=[1, 0.2, 0.8]),
                 L=dict(foot=[-17.0, -3.0, A + 0.8], foot_pitch=-20, knee=[1, -0.2, 0.8]), armR=[-30, 70, 30],
                 armL=[-30, 70, 30]), "inout"),
        (9, pose(pelvis=[-22.6, 0, 2.4], lean=-26, R=dict(foot=[-17.2, 3.0, A + 0.8], foot_pitch=-20, knee=[1, 0.2, 0.8]),
                 L=dict(foot=[-17.6, -3.0, A + 0.6], foot_pitch=-20, knee=[1, -0.2, 0.8]), armR=[-20, 55, 20],
                 armL=[-20, 55, 20]), "inout"),
        (11, pose(pelvis=[-22.6, 0, 2.3], lean=-12, roll=4, R=dict(foot=[-17.2, 3.0, A + 0.6], foot_pitch=-20, knee=[1, 0.2, 0.8]),
                  L=dict(foot=[-17.6, -3.0, A + 0.4], foot_pitch=-20, knee=[1, -0.2, 0.8]), armR=[-10, 40, 20],
                  armL=[-10, 40, 20]), "hold"),
    ]
    fr = gloves(interpolate(K, 12))
    for p in fr:                                   # stretch the flight to ~1.8 m
        p["pelvis"][0] *= 1.3
        for s_ in ("R", "L"):
            p[s_]["foot"][0] = p[s_]["foot"][0] * 1.3 if p[s_]["foot"][0] < -1 else p[s_]["foot"][0]
    rl = hand_off_pelvis(fr, axes=(0,))
    fr[0]["burst"] = [4.0, 0.0, 12.0, 9]
    fr[1]["burst"] = [3.0, 0.0, 12.0, 6]
    for f in (1, 2, 3, 4):
        fr[f]["trail"] = 2
        fr[f]["aura_flare"] = 2
    fr[0]["crackle"] = 6
    fr[1]["crackle"] = 4
    write("gk_blown_back", fr, [50, 60, 60, 60, 70, 80, 100, 120, 140, 160, 200, 300], loop=False,
          root_local_px=rl, holds=[11], cheat="side",
          events={"impact": 0, "airborne": 1, "land": 6, "slump": 9},
          atlas={"note": "SSS shot beats the keeper: the impact (f0, huge burst) lifts him off his feet and drives "
                         "him backwards ~1.8 m with afterimages, he crashes down (f6, dust) and ends slumped sitting "
                         "in the net (hold f11). Rows = the shot's direction reversed is the facing (same as the "
                         "brace). The ball is the engine's (it carries on into the net).", "chain_from": "gk_sss_brace"})


# ------------------------------------------------------------------ 2b. survives: slides back with the ball held
def gk_sss_hold():
    K = [
        (0, pose(**BRACE_END), "snap"),
        (1, pose(pelvis=[-1.6, 0, 6.2], lean=-16, squash=0.08, R=dict(foot=[-0.8, 3.2, A]), L=dict(foot=[-1.2, -3.2, A]), **HOLD), "out"),
        (3, pose(pelvis=[-5.0, 0, 6.0], lean=-12, R=dict(foot=[-3.6, 3.2, A]), L=dict(foot=[-4.4, -3.2, A]), **HOLD), "out"),
        (5, pose(pelvis=[-8.0, 0, 6.2], lean=-6, R=dict(foot=[-6.6, 3.2, A]), L=dict(foot=[-7.4, -3.2, A]), **HOLD), "out"),
        (7, pose(pelvis=[-9.6, 0, 6.6], lean=4, R=dict(foot=[-8.2, 3.0, A]), L=dict(foot=[-9.0, -3.0, A]), **HOLD), "inout"),
        (9, pose(pelvis=[-10.0, 0, 7.2], lean=12, R=dict(foot=[-8.6, 2.8, A]), L=dict(foot=[-9.4, -2.8, A]), **HOLD), "inout"),
        (11, pose(pelvis=[-10.0, 0, 7.6], lean=6, R=dict(foot=[-8.6, 2.6, A]), L=dict(foot=[-9.4, -2.6, A]), **HOLD), "hold"),
    ]
    fr = gloves(interpolate(K, 12))
    for f in range(12):
        h = hands(fr[f])
        fr[f]["ball"] = [round(h[0] + 1.0, 2), round(h[1], 2), round(max(0.0, h[2] - 1.8), 2)]
    for f in range(1, 7):
        fr[f]["dust"] = [[fr[f]["R"]["foot"][0] + 1.4, 3.2, 1.4 + 0.2 * (f % 2)], [fr[f]["L"]["foot"][0] + 1.4, -3.2, 1.6]]
    for f in range(1, 10):                       # the impact still shudders through him while he slides
        fr[f]["roll"] = 5 * (1 if f % 2 else -1)
        fr[f]["lean"] = fr[f]["lean"] + (3 if f % 2 else -3)
    fr[0]["burst"] = [3.0, 0.0, 10.0, 8]
    for f in (0, 1, 2):
        fr[f]["aura_flare"] = 2
        fr[f]["crackle"] = 5 - f
    fr[11]["glint"] = 2
    rl = hand_off_pelvis(fr, axes=(0,))
    write("gk_sss_hold", fr, [50, 60, 60, 70, 70, 80, 90, 100, 110, 130, 160, 300], loop=False, root_local_px=rl,
          ball_solve=True, solver_no_mirror=True, ball_hidden_allow=ALLOW_HOLD, holds=[11],
          events={"impact": 0, "slide": 1, "stop": 7, "secure": 9},
          atlas={"note": "SSS shot SAVED: the impact (f0, burst) shoves him back ~0.6 m, studs ploughing two dust "
                         "trails (f1-6), the ball clutched to the chest, he stops, straightens and glints (hold f11). "
                         "Chain from gk_sss_brace.", "ball_owner": "anim (held)", "chain_from": "gk_sss_brace"})


# ------------------------------------------------------------------ 3. awe look (generic)
def awe_look():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, yaw=-60, head_yaw=0, **STAND, armR=[0, 20, 40], armL=[0, 20, 40]), "out"),
        (1, pose(pelvis=[0, 0, 7.8], lean=8, yaw=-60, head_yaw=45, **STAND, armR=[0, 22, 40], armL=[0, 22, 40]), "inout"),
        (3, pose(pelvis=[0, 0, 7.9], lean=4, yaw=-25, head_yaw=22.5, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.2, -2.0, A + 0.6], foot_pitch=20),
                 armR=[0, 24, 30], armL=[0, 24, 30]), "inout"),
        (5, pose(pelvis=[-0.2, 0, 7.9], lean=-6, yaw=0, head_yaw=0, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.2, -2.4, A]),
                 armR=[-8, 18, 10], armL=[-8, 18, 10]), "out"),
        (7, pose(pelvis=[-0.4, 0, 7.8], lean=-8, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.2, -2.4, A]),
                 armR=[-10, 16, 8], armL=[-10, 16, 8]), "linear"),
        (8, pose(pelvis=[-0.4, 0, 7.9], lean=-9, roll=1.5, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.2, -2.4, A]),
                 armR=[-11, 16, 8], armL=[-9, 16, 8]), "linear"),
        (9, pose(pelvis=[-0.4, 0, 7.8], lean=-8, roll=-1.5, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.2, -2.4, A]),
                 armR=[-9, 16, 8], armL=[-11, 16, 8]), "hold"),
    ]
    fr = interpolate(K, 10)
    for p in fr:
        p["head_yaw"] = round(p.get("head_yaw", 0) / 22.5) * 22.5
    write("awe_look", fr, [70, 80, 80, 80, 90, 100, 120, 160, 160, 160], loop=False, holds=[1, 6, 7, 8, 9],
          events={"notice": 1, "turn": 3, "freeze": 5, "hold_from": 7},
          atlas={"note": "awe: row = direction TO the awakening player. Starts turned 60 deg away (head snaps round "
                         "first, f1), the body follows (f3), then he freezes leaning back with the arms dropped "
                         "(f5). Hold / ping-pong f7-9 for as long as the moment lasts. Either team.",
                 "loop_from": 7})


# ------------------------------------------------------------------ 4. ego dribble (loop, with the ball)
def ego_dribble():
    fr = load_frames("dribble")
    for f, p in enumerate(fr):
        p["aura_trail"] = 2
        p["eyes"] = 2
        p["lean"] = p.get("lean", 11) + 4
        if f % 3 == 0:
            p["crackle"] = 2
    meta = json.load(open(os.path.join(ROOT, "moves", "dribble.json")))
    write("ego_dribble", fr, [68] * len(fr), loop=True, cycle="distance",
          body_travel_px_per_frame=meta["body_travel_px_per_frame"], events=meta["events"], ball_solve=True,
          atlas={"note": "awakened close-control dribble (loop): the dribble cycle and ball rhythm (right-foot touch "
                         "f9, ball in the right lane, same offsets as dribble) with a lower, hungrier lean, two aura "
                         "afterimages, glowing eyes and sparks (tint layers). Use between ego_gauntlet_cut cuts.",
                 "ball_owner": "anim"})


# ------------------------------------------------------------------ 5. ego steal (aura lunge)
def ego_steal():
    K = [
        (0, pose(pelvis=[0, 0, 6.9], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                 armR=[0, 50, 40], armL=[0, 50, 40]), "inout"),
        (1, pose(pelvis=[-0.6, 0, 6.0], lean=20, squash=0.12, R=dict(foot=[0.4, 2.6, A + 0.6], foot_pitch=20),
                 L=dict(foot=[0.2, -2.6, A]), armR=[-30, 50, 50], armL=[30, 50, 50]), "snap"),
        (2, pose(pelvis=[3.0, 0, 6.6], lean=30, R=dict(foot=[8.0, 1.8, A + 1.6], foot_pitch=20),
                 L=dict(foot=[1.0, -2.6, A + 0.6], foot_pitch=40), armR=[-50, 50, 50], armL=[50, 60, 50], speed=2), "snap"),
        (3, pose(pelvis=[5.4, 0, 6.0], lean=34, R=dict(foot=[12.6, 1.4, A + 0.9], foot_pitch=30),
                 L=dict(foot=[3.6, -2.6, A]), armR=[-70, 45, 40], armL=[60, 65, 40], speed=2), "out"),
        (4, pose(pelvis=[5.8, 0, 6.0], lean=34, R=dict(foot=[13.4, 1.2, A + 0.8], foot_pitch=20, foot_yaw=-30),
                 L=dict(foot=[3.6, -2.6, A]), armR=[-70, 45, 40], armL=[60, 65, 40]), "out"),
        (6, pose(pelvis=[6.2, 0, 6.6], lean=20, R=dict(foot=[8.6, 2.2, A + 1.2], foot_pitch=10),
                 L=dict(foot=[4.2, -2.6, A]), armR=[-20, 40, 45], armL=[20, 45, 45]), "inout"),
        (8, pose(pelvis=[6.8, 0, 7.4], lean=12, R=dict(foot=[8.8, 2.8, A + 0.7], foot_yaw=-30),
                 L=dict(foot=[5.6, -2.4, A]), armR=[0, 25, 45], armL=[0, 30, 45]), "inout"),
        (9, pose(pelvis=[7.0, 0, 7.8], lean=10, R=dict(foot=[8.8, 2.4, A]), L=dict(foot=[6.4, -2.4, A]),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    c = 4
    t = toe(fr[c])
    bc = [t[0] + 1.0, t[1] - 0.2]
    t8 = toe(fr[8])
    path = [[bc[0] + 1.4, bc[1] + 1.0], [bc[0] + 1.1, bc[1] + 1.1], [bc[0] + 0.8, bc[1] + 0.8], [bc[0] + 0.4, bc[1] + 0.3],
            bc, [bc[0] - 1.8, bc[1] - 0.6], [bc[0] - 3.4, bc[1] - 0.6], [t8[0] + 2.4, t8[1] - 1.4],
            [t8[0] + 0.6, t8[1] - 1.9], [t8[0] + 1.0, t8[1] - 1.6]]
    for f, p in enumerate(fr):
        p["ball"] = [round(path[f][0], 2), round(path[f][1], 2), 0.0]
        if 2 <= f <= 8:
            p["front"] = ["legR"]
    rl = retarget_x(fr, [0.0] * 10)
    for f in range(1, 10):
        fr[f]["eyes"] = 2
    for f in (2, 3, 4):
        fr[f]["aura_trail"] = 2
        fr[f]["aura_flare"] = 1
    fr[c]["burst"] = [fr[c]["ball"][0], fr[c]["ball"][1], 2.0, 5]
    fr[c]["crackle"] = 4
    write("ego_steal", fr, [80, 80, 45, 45, 60, 70, 80, 90, 100, 130], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[9],
          events={"lunge": 2, "contact": c, "steal_window": [2, 5], "control": 8},
          atlas={"note": "defender's EGO steal: coils, then a long aura lunge (~0.45 m, afterimages + speed lines, "
                         "f2-3) whose toe snatches the ball (f4, burst + sparks); it is dragged back to his own feet "
                         "(f8) and he stands tall with the eyes still burning. Partner: tackled / defender_spun on the "
                         "carrier from f4.",
                 "partner": {"anim": "tackled", "offset_local_m": [1.1, 0.0], "facing": "opposite", "start_on_frame": 4},
                 "ball_owner": "anim (ends at the defender's feet)"})


# ------------------------------------------------------------------ 6. SSS flash step with the ball
def sss_flash_step_ball():
    fr = load_frames("sss_flash_step")
    meta = json.load(open(os.path.join(ROOT, "moves", "sss_flash_step.json")))
    for p in fr:
        p.pop("ball", None)
    # dribble lane ahead on the right; vanish frames carry no ball (do NOT draw it: atlas.ball_vanish)
    lane = 4.3
    t6 = toe(fr[6])
    fr[0]["ball"] = [9.0, lane, 0.0]
    fr[1]["ball"] = [8.0, lane, 0.0]
    fr[2]["ball"] = [6.6, lane, 0.0]
    fr[6]["ball"] = [round(t6[0] + 1.0, 2), round(t6[1] + 0.2, 2), 0.0]
    fr[7]["ball"] = [8.0, lane, 0.0]
    fr[8]["ball"] = [9.2, lane, 0.0]
    fr[9]["ball"] = [9.8, lane, 0.0]
    fr[6]["front"] = ["legR"]
    write("sss_flash_step_ball", fr, meta["durations"], loop=False, root_m=meta["root_m"], holds=meta["holds"],
          ball_solve=True, events={"load": 2, "vanish": 3, "reappear": 6, "touch_R": [6], "run": 7},
          atlas={"note": "SSS flash step WITH the ball: as sss_flash_step, the ball vanishes with him on f3-5 "
                         "(atlas.ball_vanish: draw NO ball there, and no shadows) and reappears tucked at his right "
                         "boot on landing (f6, touch_R), then runs ahead in the dribble lane. Same ~2 m teleport in "
                         "root_m.", "shadow_hidden": [3, 4, 5], "ball_vanish": [3, 4, 5], "ball_owner": "anim"})


# ------------------------------------------------------------------ 7. ego celebration (point to self)
def cel_ego_pose():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, yaw=-170, **STAND, armR=[0, 20, 40], armL=[0, 20, 40]), "inout"),
        (2, pose(pelvis=[0, 0, 7.9], lean=4, yaw=-120, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[0.2, -2.2, A + 0.6], foot_pitch=20),
                 armR=[0, 22, 30], armL=[0, 22, 30]), "inout"),
        (4, pose(pelvis=[0, 0, 7.9], lean=0, yaw=-60, R=dict(foot=[0.6, 2.4, A + 0.6], foot_pitch=20), L=dict(foot=[0.2, -2.4, A]),
                 armR=[30, -6, 110], armL=[0, 30, 30]), "inout"),
        (6, pose(pelvis=[0, 0, 8.0], lean=-6, yaw=0, R=dict(foot=[0.6, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                 armR=[55, -14, 150], armL=[10, 80, 10]), "out"),
        (8, pose(pelvis=[0, 0, 8.0], lean=-10, R=dict(foot=[0.6, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                 armR=[58, -14, 152], armL=[20, 95, 5]), "linear"),
        (9, pose(pelvis=[0, 0, 8.1], lean=-11, roll=1.5, R=dict(foot=[0.6, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                 armR=[58, -14, 152], armL=[22, 97, 5]), "linear"),
        (10, pose(pelvis=[0, 0, 8.0], lean=-10, R=dict(foot=[0.6, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                  armR=[58, -14, 152], armL=[20, 95, 5]), "linear"),
        (11, pose(pelvis=[0, 0, 8.1], lean=-11, roll=-1.5, R=dict(foot=[0.6, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                  armR=[58, -14, 152], armL=[18, 93, 5]), "hold"),
    ]
    fr = interpolate(K, 12)
    for f in range(4, 12):
        fr[f]["eyes"] = 2
        fr[f]["aura_flare"] = 1 if f < 6 else 2
        fr[f]["crackle"] = 2 + (f % 3)
    fr[6]["burst"] = [0.0, 0.0, 26.0, 6]
    fr[6]["dust"] = [[0.0, 3.4, 1.8], [0.0, -3.4, 1.8]]
    write("cel_ego_pose", fr, [120, 120, 110, 110, 100, 100, 90, 120, 140, 140, 140, 140], loop=False, cheat=True,
          holds=[8, 9, 10, 11], events={"turn": 2, "point_self": 6, "loop_from": 8},
          atlas={"note": "ego celebration: back to the camera, a slow turn (f0-6) into a thumb-to-the-chest 'me' "
                         "pose with the other arm flung wide, eyes blazing, aura flaring (burst f6). Loop f8-11 "
                         "(breathing + flickering aura) for as long as it lasts.", "loop_from": 8})


# ------------------------------------------------------------------ 8. awakening while running
def ego_awaken_run():
    fr = load_frames("run")
    meta = json.load(open(os.path.join(ROOT, "moves", "run.json")))
    n = len(fr)
    snap = {0: (0, None), 1: (-12, [-40, 60, 120]), 2: (-16, [-45, 70, 125]), 3: (-6, [-35, 55, 110]),
            4: (6, None), 5: (12, None), 6: (16, None), 7: (18, None)}
    for f, p in enumerate(fr):
        dl, arms = snap[f]
        p["lean"] = p.get("lean", 0) + dl
        if arms:
            p["armR"], p["armL"] = list(arms), list(arms)
        if f >= 1:
            p["eyes"] = 2
        if f in (1, 2, 3):
            p["aura_flare"] = 2
            p["crackle"] = 5
        if f >= 4:
            p["aura_trail"] = 2
    fr[1]["burst"] = [0.0, 0.0, 24.0, 6]
    write("ego_awaken_run", fr, meta["durations"], loop=False, cycle="distance",
          body_travel_px_per_frame=meta["body_travel_px_per_frame"], events={"snap": 1, "flare": 2, "drive": 4},
          atlas={"note": "awakening ON THE RUN (~0.45 s at running speed): exactly the run cycle's legs (same "
                         "stride_m, frames advance by distance), while the upper body snaps back chest-out with the "
                         "arms flung wide (f1-2, burst + flaring aura + crackle) and drives forward again into the "
                         "awakened lean with afterimages (f4-7). Play once over one run cycle, then ego_aura_run."})


if __name__ == "__main__":
    for fn in (gk_sss_brace, gk_blown_back, gk_sss_hold, awe_look, ego_dribble, ego_steal, sss_flash_step_ball,
               cel_ego_pose, ego_awaken_run):
        fn()
    print("batch Q moves written:", " ".join(MOVES))
