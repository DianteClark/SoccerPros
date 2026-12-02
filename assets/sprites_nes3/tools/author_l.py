#!/usr/bin/env python3
"""Batch L authoring: set pieces, reactions, celebrations, referee advantage.

    python3 author_l.py && python3 build3.py <moves> && python3 qa3.py
"""
import copy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, write, ANKLE as A  # noqa: E402
from keys import interpolate as _interpolate  # noqa: E402


def interpolate(keys, n):
    """keys.interpolate, minus the None values it leaves when only one side of a span sets an optional foot key"""
    fr = _interpolate(keys, n)
    for p in fr:
        for s in ("R", "L"):
            p[s] = {k: v for k, v in p[s].items() if v is not None}
    return fr
from author_e import gloves, hands  # noqa: E402
from author_h import hand_off_pelvis  # noqa: E402

MOVES = ["freekick_setup", "wall_jump", "penalty_stutter_runup", "gk_penalty_ready", "miss_hands_on_head",
         "kneel_dejected", "cramp_down", "hobble_up", "cel_team_hug", "cel_badge_kiss", "ref_advantage"]

STAND = dict(R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]))
KNEEL = dict(R=dict(foot=[-3.4, 2.4, A + 0.3], foot_pitch=80, knee=[1, 0, -0.9]),
             L=dict(foot=[-3.2, -2.4, A + 0.3], foot_pitch=80, knee=[1, 0, -0.9]))
SIT_CRAMP = pose(pelvis=[0, 0, 2.4], lean=14, R=dict(foot=[7.2, 2.2, A + 0.4], foot_pitch=-40, knee=[0, 0, 1]),
                 L=dict(foot=[3.6, -1.6, A], knee=[1, -0.2, 0.8]), armR=[70, 10, 5], armL=[-40, 30, 10])


# ------------------------------------------------------------------ free-kick setup
def freekick_setup():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, **STAND, armR=[30, 10, 90], armL=[30, 10, 90]), "inout"),
        (2, pose(pelvis=[0.2, 0, 5.6], lean=50, R=dict(foot=[0.2, 2.4, A]), L=dict(foot=[0.8, -2.4, A]),
                 armR=[70, 12, 20], armL=[70, 12, 20]), "inout"),
        (3, pose(pelvis=[0.2, 0, 5.2], lean=56, R=dict(foot=[0.2, 2.4, A]), L=dict(foot=[0.8, -2.4, A]),
                 armR=[80, 12, 10], armL=[80, 12, 10]), "inout"),
        (5, pose(pelvis=[0.0, 0, 7.8], lean=8, **STAND, armR=[0, 18, 40], armL=[0, 18, 40]), "inout"),
        (6, pose(pelvis=[-1.2, 0, 7.8], lean=4, R=dict(foot=[-1.8, 2.2, A + 1.2], foot_pitch=-10), L=dict(foot=[0.4, -2.2, A]),
                 armR=[10, 18, 40], armL=[-10, 18, 40]), "inout"),
        (7, pose(pelvis=[-2.6, 0, 7.8], lean=4, R=dict(foot=[-3.0, 2.2, A]), L=dict(foot=[-1.6, -2.2, A + 1.2], foot_pitch=-10),
                 armR=[-10, 18, 40], armL=[10, 18, 40]), "inout"),
        (8, pose(pelvis=[-4.0, 0, 7.8], lean=4, R=dict(foot=[-4.6, 2.2, A + 1.2], foot_pitch=-10), L=dict(foot=[-3.2, -2.2, A]),
                 armR=[10, 18, 40], armL=[-10, 18, 40]), "inout"),
        (9, pose(pelvis=[-5.2, 0, 7.8], lean=4, R=dict(foot=[-5.6, 2.2, A]), L=dict(foot=[-4.8, -2.2, A + 0.8], foot_pitch=-10),
                 armR=[0, 18, 40], armL=[0, 18, 40]), "inout"),
        (10, pose(pelvis=[-5.4, -0.6, 7.6], lean=10, R=dict(foot=[-5.6, 2.2, A]), L=dict(foot=[-5.2, -3.4, A]),
                  armR=[-10, 40, 60], armL=[-10, 40, 60]), "inout"),
        (11, pose(pelvis=[-5.4, -0.6, 7.4], lean=14, R=dict(foot=[-5.6, 2.2, A]), L=dict(foot=[-5.2, -3.4, A]),
                  armR=[-15, 45, 60], armL=[-15, 45, 60]), "hold"),
    ]
    fr = interpolate(K, 12)
    spot = None
    for f in range(12):
        if f <= 3:
            h = hands(fr[f])
            fr[f]["ball"] = [round(h[0] + 0.8, 2), 0.0, round(max(0.0, h[2] - 2.2), 2)]
        else:
            if spot is None:
                spot = list(fr[3]["ball"][:2]) + [0.0]
            fr[f]["ball"] = list(spot)
    rl = hand_off_pelvis(fr)
    write("freekick_setup", fr, [120, 110, 110, 160, 110, 100, 120, 120, 120, 120, 140, 400], loop=False,
          root_local_px=rl, holds=[11], cheat=True, ball_solve=True, ball_hidden_allow={d: 4 for d in
                                                                                       ("N", "NE", "NW")},
          events={"place": 3, "step_back": 6, "ready": 11},
          atlas={"note": "free-kick setup: carries the ball in, bends and places it (f3), backs off four steps "
                         "(~0.35 m, root_local_m) and settles into a hands-out stance staring at the ball (hold "
                         "f11 until the whistle, then a kick move). The ball stays on the spot.",
                 "ball_owner": "anim (placed on the spot)"})


# ------------------------------------------------------------------ wall jump
def wall_jump():
    COVER = dict(armR=[22, -4, 70], armL=[22, -4, 70])
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, **STAND, **COVER), "inout"),
        (1, pose(pelvis=[0, 0, 6.2], lean=14, squash=0.16, **STAND, **COVER), "snap"),
        (3, pose(pelvis=[0, 0, 12.0], lean=-2, R=dict(foot=[0.0, 2.0, A + 4.2], foot_pitch=40),
                 L=dict(foot=[0.0, -2.0, A + 4.2], foot_pitch=40), armR=[18, -6, 80], armL=[18, -6, 80]), "out"),
        (4, pose(pelvis=[0, 0, 11.4], lean=-6, R=dict(foot=[-0.4, 2.0, A + 3.6], foot_pitch=45, knee=[1, 0, -0.3]),
                 L=dict(foot=[-0.4, -2.0, A + 3.6], foot_pitch=45, knee=[1, 0, -0.3]), armR=[16, -6, 85], armL=[16, -6, 85]), "in"),
        (5, pose(pelvis=[0, 0, 6.4], lean=12, squash=0.16, **STAND, **COVER), "out"),
        (7, pose(pelvis=[0, 0, 7.8], lean=6, **STAND, **COVER), "hold"),
    ]
    fr = interpolate(K, 8)
    fr[5]["dust"] = [[0.0, 2.6, 1.6], [0.0, -2.6, 1.6]]
    write("wall_jump", fr, [140, 90, 60, 60, 70, 80, 100, 140], loop=False, holds=[4, 7],
          events={"crouch": 1, "jump": 2, "apex": 3, "land": 5},
          atlas={"note": "defensive wall: hands covering, crouch and jump as the free kick is struck (apex f3), land. "
                         "Use frame 0 as the waiting pose (hold it) and play the rest on the kick."})


# ------------------------------------------------------------------ penalty stutter run-up
def penalty_stutter_runup():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, R=dict(foot=[-1.6, 2.2, A + 1.0], foot_pitch=30), L=dict(foot=[1.2, -2.2, A]),
                 armR=[30, 20, 70], armL=[-30, 20, 70]), "inout"),
        (1, pose(pelvis=[0, 0, 8.0], lean=10, R=dict(foot=[1.6, 2.2, A]), L=dict(foot=[-1.6, -2.2, A + 1.0], foot_pitch=30),
                 armR=[-30, 20, 70], armL=[30, 20, 70]), "inout"),
        (2, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[-1.6, 2.2, A + 1.0], foot_pitch=30), L=dict(foot=[1.4, -2.2, A]),
                 armR=[30, 20, 70], armL=[-30, 20, 70]), "inout"),
        (3, pose(pelvis=[0, 0, 7.6], lean=6, R=dict(foot=[0.6, 2.0, A]), L=dict(foot=[0.2, -2.2, A + 0.6], foot_pitch=20),
                 armR=[0, 25, 60], armL=[0, 25, 60]), "out"),
        (4, pose(pelvis=[0, 0, 7.4], lean=2, R=dict(foot=[0.6, 2.0, A]), L=dict(foot=[0.6, -2.0, A]),
                 armR=[-5, 30, 50], armL=[-5, 30, 50]), "inout"),
        (6, pose(pelvis=[0, 0, 7.6], lean=0, roll=4, R=dict(foot=[0.6, 2.0, A + 0.4], foot_pitch=20), L=dict(foot=[0.6, -2.0, A]),
                 armR=[-8, 32, 50], armL=[-5, 28, 50]), "snap"),
        (7, pose(pelvis=[0, 0, 7.8], lean=12, R=dict(foot=[-1.8, 2.2, A + 1.4], foot_pitch=40), L=dict(foot=[1.8, -2.2, A]),
                 armR=[35, 20, 70], armL=[-35, 20, 70], speed=1), "inout"),
        (8, pose(pelvis=[0, 0, 8.2], lean=14, R=dict(foot=[2.0, 2.2, A]), L=dict(foot=[-2.2, -2.2, A + 1.4], foot_pitch=40),
                 armR=[-40, 20, 75], armL=[40, 20, 75], speed=1), "inout"),
        (9, pose(pelvis=[0, 0, 8.3], lean=16, twist=6, R=dict(foot=[-3.0, 2.1, A + 2.0], foot_pitch=45),
                 L=dict(foot=[2.6, -2.2, A + 1.2], foot_pitch=-5), armR=[45, 20, 85], armL=[-45, 20, 85]), "hold"),
    ]
    fr = interpolate(K, 10)
    write("penalty_stutter_runup", fr, [110, 110, 110, 110, 160, 220, 140, 80, 80, 80], loop=False, cheat=True,
          root_m=[0.0, 0.2, 0.2, 0.15, 0.05, 0.0, 0.0, 0.25, 0.3, 0.3], holds=[5],
          events={"stutter": 4, "pause": 5, "go": 7},
          atlas={"note": "penalty run-up with a stutter: two jog steps, a stop with the feet together (f4-6) to freeze "
                         "the keeper, then two driving strides; f9 is the approach pose of placed_shot / powershot "
                         "frame 0, so chain straight into the shot. 1.45 m of root_m. The ball is the engine's (on "
                         "the spot ahead)."})


# ------------------------------------------------------------------ keeper penalty ready (loop)
def gk_penalty_ready():
    fr = []
    for f in range(8):
        ph = 2 * math.pi * f / 8
        s, c = math.sin(ph), math.cos(ph)
        up = 0.5 + 0.5 * math.cos(2 * ph)
        fr.append(pose(pelvis=[0, 0.9 * s, 7.0 + 0.8 * up], lean=12 + 7 * c, roll=4 * s, twist=8 * s,
                       R=dict(foot=[0.4, 3.2 + 0.4 * s, A + 0.6 * max(0, -c) * up], foot_pitch=20 * max(0, -c)),
                       L=dict(foot=[0.4, -3.2 + 0.4 * s, A + 0.6 * max(0, c) * up], foot_pitch=20 * max(0, c)),
                       armR=[20 + 18 * c, 95 + 16 * s, 25], armL=[20 - 18 * c, 95 - 16 * s, 25]))
    write("gk_penalty_ready", gloves(fr), [110] * 8, loop=True, events={},
          atlas={"note": "keeper on the line facing a penalty (loop): bouncing side to side on the toes, arms spread "
                         "wide and waving to put the taker off. Row = facing the taker."})


# ------------------------------------------------------------------ miss: hands on head
def miss_hands_on_head():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, **STAND, armR=[10, 25, 40], armL=[10, 25, 40]), "snap"),
        (1, pose(pelvis=[-0.4, 0, 8.2], lean=-10, **STAND, armR=[90, 50, 60], armL=[90, 50, 60]), "out"),
        (2, pose(pelvis=[-0.8, 0, 8.0], lean=-18, R=dict(foot=[0.0, 2.2, A]), L=dict(foot=[-1.6, -2.2, A + 0.8], foot_pitch=30),
                 armR=[160, 40, 150], armL=[160, 40, 150]), "out"),
        (4, pose(pelvis=[-1.2, 0, 7.6], lean=-22, R=dict(foot=[0.0, 2.2, A]), L=dict(foot=[-2.0, -2.2, A]),
                 armR=[150, 45, 145], armL=[150, 45, 145]), "inout"),
        (6, pose(pelvis=[-1.0, 0, 7.0], lean=20, R=dict(foot=[0.0, 2.2, A]), L=dict(foot=[-2.0, -2.2, A]),
                 armR=[150, 45, 145], armL=[150, 45, 145]), "inout"),
        (8, pose(pelvis=[-1.0, 0, 7.2], lean=26, roll=4, R=dict(foot=[0.0, 2.2, A]), L=dict(foot=[-2.0, -2.2, A]),
                 armR=[148, 45, 145], armL=[152, 45, 145]), "inout"),
        (9, pose(pelvis=[-1.0, 0, 7.2], lean=26, roll=-4, R=dict(foot=[0.0, 2.2, A]), L=dict(foot=[-2.0, -2.2, A]),
                 armR=[152, 45, 145], armL=[148, 45, 145]), "hold"),
    ]
    fr = interpolate(K, 10)
    write("miss_hands_on_head", fr, [70, 70, 90, 110, 130, 130, 140, 160, 200, 300], loop=False, holds=[3, 4, 7, 9],
          events={"react": 1, "hands": 2, "slump": 6},
          atlas={"note": "near miss: jerks back with both hands flying to the head (f2), stays there disbelieving, "
                         "then slumps forward (f6-9). Row = facing the goal."})


# ------------------------------------------------------------------ kneel dejected
def kneel_dejected():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=12, **STAND, armR=[0, 20, 30], armL=[0, 20, 30]), "inout"),
        (2, pose(pelvis=[0.4, 0, 6.6], lean=20, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[-2.4, -2.4, A + 0.6], foot_pitch=70, knee=[1, 0, -0.8]),
                 armR=[10, 25, 30], armL=[10, 25, 30]), "in"),
        (4, pose(pelvis=[0.4, 0, 4.8], lean=10, **KNEEL, armR=[5, 20, 20], armL=[5, 20, 20],
                 dust=[[2.0, 2.4, 1.4], [2.0, -2.4, 1.4]]), "out"),
        (6, pose(pelvis=[0.0, 0, 3.8], lean=36, **KNEEL, armR=[40, 15, 20], armL=[40, 15, 20]), "inout"),
        (8, pose(pelvis=[-0.4, 0, 3.4], lean=50, **KNEEL, armR=[50, 12, 10], armL=[50, 12, 10]), "inout"),
        (9, pose(pelvis=[-0.4, 0, 3.5], lean=48, **KNEEL, armR=[50, 12, 10], armL=[50, 12, 10]), "hold"),
    ]
    fr = interpolate(K, 10)
    write("kneel_dejected", fr, [120, 110, 100, 100, 160, 140, 140, 160, 300, 600], loop=False, holds=[9], cheat=True,
          events={"kneel": 4, "slump": 8},
          atlas={"note": "beaten at full time / conceded late: sinks to the knees (f4), sits back on the heels and "
                         "hangs the head, hands on the thighs (hold f9)."})


# ------------------------------------------------------------------ cramp down + hobble up
def cramp_down():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, **STAND, armR=[0, 20, 40], armL=[0, 20, 40]), "snap"),
        (1, pose(pelvis=[0, 0, 7.6], lean=14, R=dict(foot=[-1.6, 2.2, A + 2.6], foot_pitch=-30, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.4, -2.2, A]), armR=[40, 30, 40], armL=[-20, 40, 40]), "out"),
        (2, pose(pelvis=[0.2, 0, 7.4], lean=40, roll=8, R=dict(foot=[-2.0, 2.4, A + 3.0], foot_pitch=-30, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.4, -2.2, A]), armR=[-60, 20, 30], armL=[20, 60, 40]), "inout"),
        (3, pose(pelvis=[0.0, -0.6, 7.6], lean=36, roll=10, R=dict(foot=[-2.0, 2.0, A + 3.2], foot_pitch=-30, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.2, -2.6, A + 1.2]), armR=[-60, 20, 30], armL=[20, 70, 40]), "inout"),
        (4, pose(pelvis=[-0.2, -0.8, 7.0], lean=30, roll=6, R=dict(foot=[-1.6, 2.0, A + 2.8], foot_pitch=-30, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.0, -2.6, A]), armR=[-55, 20, 30], armL=[30, 60, 40]), "in"),
        (6, pose(pelvis=[-0.6, 0, 2.6], lean=-10, squash=0.1, R=dict(foot=[4.0, 2.2, A + 1.4], foot_pitch=-20),
                 L=dict(foot=[2.6, -1.6, A], knee=[1, -0.2, 0.8]), armR=[-30, 30, 10], armL=[-30, 30, 10],
                 dust=[[-1.0, 0.0, 2.4]]), "out"),
        (8, pose(pelvis=[0, 0, 2.4], lean=4, R=dict(foot=[6.8, 2.2, A + 0.6], foot_pitch=-30, knee=[0, 0, 1]),
                 L=dict(foot=[3.6, -1.6, A], knee=[1, -0.2, 0.8]), armR=[60, 10, 10], armL=[-35, 30, 10]), "inout"),
        (10, SIT_CRAMP, "inout"),
        (11, pose(**dict(copy.deepcopy(SIT_CRAMP), lean=18, armR=[76, 10, 5])), "hold"),
    ]
    fr = interpolate(K, 12)
    write("cramp_down", fr, [70, 70, 90, 80, 80, 70, 90, 110, 130, 150, 200, 300], loop=False, cheat=True, holds=[11],
          events={"seize": 1, "grab": 2, "down": 6, "stretch": 10},
          atlas={"note": "cramp: the right calf seizes (f1), grabs it and hops (f2-4), sits down hard (f6) and "
                         "stretches the leg, pulling the toes back (f10-11). Hold f11 (or alternate f10/f11) while "
                         "the player recovers; then hobble_up (its f0 = this f11)."})


def hobble_up():
    sit_end = pose(**dict(copy.deepcopy(SIT_CRAMP), lean=18, armR=[76, 10, 5]))
    HOLD_THIGH = dict(armR=[25, 12, 60])
    K = [
        (0, sit_end, "inout"),
        (2, pose(pelvis=[0.4, 0, 3.4], lean=40, R=dict(foot=[5.0, 2.2, A + 0.4], foot_pitch=-10), L=dict(foot=[1.6, -2.0, A],
                 knee=[1, -0.2, 0.6]), armR=[60, 20, 20], armL=[70, 25, 20]), "inout"),
        (4, pose(pelvis=[1.6, 0, 5.4], lean=34, R=dict(foot=[4.0, 2.2, A + 0.6], foot_pitch=10), L=dict(foot=[2.0, -2.0, A]),
                 armR=[40, 20, 30], armL=[60, 25, 30]), "inout"),
        (6, pose(pelvis=[2.0, -0.4, 7.2], lean=16, roll=-8, R=dict(foot=[3.6, 2.2, A + 1.0], foot_pitch=30), L=dict(foot=[2.2, -2.2, A]),
                 armL=[-10, 35, 40], **HOLD_THIGH), "inout"),
        (7, pose(pelvis=[2.6, -0.4, 7.4], lean=14, roll=-6, R=dict(foot=[4.0, 2.2, A + 0.6], foot_pitch=35), L=dict(foot=[2.2, -2.2, A]),
                 armL=[-10, 40, 40], **HOLD_THIGH), "inout"),
        (8, pose(pelvis=[3.2, 0.0, 6.6], lean=14, roll=-12, R=dict(foot=[4.2, 2.2, A]), L=dict(foot=[2.6, -2.2, A + 0.8], foot_pitch=30),
                 armL=[-10, 40, 40], **HOLD_THIGH), "inout"),
        (9, pose(pelvis=[3.6, -0.2, 7.4], lean=10, roll=-4, R=dict(foot=[4.2, 2.2, A]), L=dict(foot=[4.4, -2.2, A]),
                 armL=[-10, 30, 40], **HOLD_THIGH), "hold"),
    ]
    fr = interpolate(K, 10)
    rl = hand_off_pelvis(fr, axes=(0,))
    write("hobble_up", fr, [140, 120, 110, 100, 100, 100, 110, 110, 120, 150], loop=False, cheat=True, root_local_px=rl,
          holds=[9], events={"push_up": 2, "standing": 6, "test_leg": 8},
          atlas={"note": "gets up after cramp_down (f0 = cramp_down's last frame): pushes up off the left leg, stands "
                         "holding the right thigh and tests it with a wince (f8). Chain limp or fatigue_jog."})


# ------------------------------------------------------------------ team hug (two actors)
def cel_team_hug():
    HUG = dict(armR=[80, 40, 100], armL=[80, 40, 100])
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=18, R=dict(foot=[-2.6, 2.0, A + 1.6], foot_pitch=40), L=dict(foot=[2.6, -2.2, A]),
                 armR=[60, 40, 40], armL=[60, 40, 40]), "inout"),
        (1, pose(pelvis=[0, 0, 8.4], lean=16, R=dict(foot=[2.6, 2.0, A]), L=dict(foot=[-2.6, -2.2, A + 1.6], foot_pitch=40),
                 armR=[90, 70, 20], armL=[90, 70, 20]), "inout"),
        (2, pose(pelvis=[0, 0, 7.0], lean=8, squash=0.1, **STAND, armR=[100, 80, 30], armL=[100, 80, 30]), "inout"),
        (3, pose(pelvis=[0, 0, 7.8], lean=10, **STAND, **HUG), "inout"),
        (4, pose(pelvis=[0, 0, 10.4], lean=8, R=dict(foot=[-0.4, 2.2, A + 2.6], foot_pitch=40),
                 L=dict(foot=[-0.4, -2.2, A + 2.6], foot_pitch=40), **HUG), "in"),
        (5, pose(pelvis=[0, 0, 7.2], lean=12, squash=0.1, **STAND, **HUG), "out"),
        (6, pose(pelvis=[0, 0, 10.0], lean=8, R=dict(foot=[-0.4, 2.2, A + 2.4], foot_pitch=40),
                 L=dict(foot=[-0.4, -2.2, A + 2.4], foot_pitch=40), armR=[82, 42, 102], armL=[78, 38, 98]), "in"),
        (7, pose(pelvis=[0, 0, 7.2], lean=12, squash=0.1, **STAND, armR=[82, 42, 102], armL=[78, 38, 98]), "out"),
        (9, pose(pelvis=[0, 0, 7.8], lean=10, **STAND, **HUG), "hold"),
    ]
    fr = interpolate(K, 10)
    fr[4]["glint"] = 1
    fr[6]["glint"] = 2
    write("cel_team_hug", fr, [80, 80, 90, 100, 120, 100, 120, 100, 140, 300], loop=False, cheat=True,
          root_m=[0.25, 0.25, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], holds=[9],
          events={"embrace": 3, "jump": 4, "jump2": 6},
          atlas={"note": "team hug: two players run in, wrap their arms round each other and jump together twice "
                         "(f4, f6). Both actors play this move, facing each other 0.5 m apart. Frames 3-8 can be "
                         "looped for a longer celebration.",
                 "partner": {"anim": "cel_team_hug", "offset_local_m": [0.5, 0.0], "facing": "opposite",
                             "start_on_frame": 0}})


# ------------------------------------------------------------------ badge kiss
def cel_badge_kiss():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, **STAND, armR=[0, 20, 40], armL=[0, 20, 40]), "inout"),
        (2, pose(pelvis=[0, 0, 7.8], lean=0, **STAND, armR=[30, -10, 120], armL=[0, 20, 40]), "out"),
        (3, pose(pelvis=[0, 0, 7.9], lean=-4, **STAND, armR=[40, -12, 130], armL=[0, 25, 40]), "inout"),
        (5, pose(pelvis=[0, 0, 7.6], lean=18, **STAND, armR=[70, -14, 150], armL=[0, 25, 40]), "inout"),
        (6, pose(pelvis=[0, 0, 7.6], lean=20, **STAND, armR=[72, -14, 152], armL=[0, 25, 40]), "inout"),
        (7, pose(pelvis=[0, 0, 8.0], lean=-8, **STAND, armR=[40, -12, 130], armL=[0, 25, 40]), "snap"),
        (8, pose(pelvis=[0, 0, 7.8], lean=-12, **STAND, armR=[20, -12, 110], armL=[120, 40, 10]), "out"),
        (9, pose(pelvis=[0, 0, 7.8], lean=-14, **STAND, armR=[22, -12, 112], armL=[125, 40, 5]), "hold"),
    ]
    fr = interpolate(K, 10)
    fr[6]["glint"] = 1
    fr[8]["burst"] = [0.0, -4.0, 22.0, 4]
    write("cel_badge_kiss", fr, [90, 90, 90, 100, 140, 180, 120, 80, 120, 400], loop=False, holds=[6, 9],
          events={"grab": 2, "kiss": 5, "point": 8},
          atlas={"note": "badge kiss: grabs the shirt badge with the right hand (f2), pulls it up and kisses it "
                         "(f5-6), then thumps the chest and points the left hand to the sky (f8, small burst). Row = "
                         "facing the fans."})


# ------------------------------------------------------------------ referee: play on (advantage)
def ref_advantage():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, **STAND, armR=[0, 18, 40], armL=[0, 18, 40]), "inout"),
        (1, pose(pelvis=[-0.2, 0, 7.8], lean=2, **STAND, armR=[-30, 30, 60], armL=[-30, 30, 60]), "snap"),
        (3, pose(pelvis=[0.6, 0, 7.8], lean=10, R=dict(foot=[1.8, 2.2, A]), L=dict(foot=[0.2, -2.2, A + 0.6], foot_pitch=30),
                 armR=[80, 22, 5], armL=[80, 22, 5]), "out"),
        (4, pose(pelvis=[0.8, 0, 7.8], lean=10, R=dict(foot=[1.8, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[85, 25, 0], armL=[85, 25, 0]), "inout"),
        (6, pose(pelvis=[0.8, 0, 7.8], lean=8, R=dict(foot=[1.8, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[80, 24, 5], armL=[80, 24, 5]), "inout"),
        (7, pose(pelvis=[0.8, 0, 7.8], lean=6, R=dict(foot=[1.8, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[20, 20, 40], armL=[20, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    write("ref_advantage", fr, [90, 80, 70, 120, 160, 160, 120, 140], loop=False, holds=[5, 6, 7],
          events={"signal": 3},
          atlas={"note": "referee plays advantage: both arms swept forward in the direction of play (f3-6). Row = "
                         "direction of play. Dress with a referee look."})


if __name__ == "__main__":
    for fn in (freekick_setup, wall_jump, penalty_stutter_runup, gk_penalty_ready, miss_hands_on_head,
               kneel_dejected, cramp_down, hobble_up, cel_team_hug, cel_badge_kiss, ref_advantage):
        fn()
    print("batch L moves written:", " ".join(MOVES))
