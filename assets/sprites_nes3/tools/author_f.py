#!/usr/bin/env python3
"""Batch F authoring: celebrations, reactions, referee and assistant -> moves/*.json."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, gait, mirror, write, ANKLE as A  # noqa: E402

STAND = dict(R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]))


def kneel(px=0.0):
    return dict(R=dict(foot=[px - 3.6, 2.4, A + 0.3], foot_pitch=85, knee=[1, 0, -1]),
                L=dict(foot=[px - 3.4, -2.4, A + 0.3], foot_pitch=85, knee=[1, 0, -1]))


# ------------------------------------------------------------------ celebrations
def knee_slide():
    run = gait(8, 4.0, 2, 4.0, 8.4, 16, 50, 85, bob=0.9)
    K = [(0, run[0], "linear"), (1, run[1], "linear"), (2, run[2], "in"),
         (3, pose(pelvis=[0.6, 0, 6.2], lean=6, squash=0.1, R=dict(foot=[2.0, 2.2, A + 0.6], foot_pitch=-10),
                  L=dict(foot=[-2.6, -2.2, A + 1.2], foot_pitch=40), armR=[20, 60, 40], armL=[20, 60, 40]), "out"),
         (4, pose(pelvis=[0.4, 0, 4.4], lean=-14, squash=0.08, **kneel(0.4), armR=[0, 100, 60], armL=[0, 100, 60]), "inout"),
         (6, pose(pelvis=[0.4, 0, 4.4], lean=-26, **kneel(0.4), armR=[-10, 110, 70], armL=[-10, 110, 70]), "inout"),
         (8, pose(pelvis=[0.4, 0, 4.4], lean=-32, **kneel(0.4), armR=[-15, 125, 80], armL=[-15, 125, 80]), "inout"),
         (9, pose(pelvis=[0.4, 0, 4.6], lean=-30, **kneel(0.4), armR=[-10, 130, 90], armL=[-10, 130, 90]), "inout"),
         (11, pose(pelvis=[0.4, 0, 4.4], lean=-34, **kneel(0.4), armR=[-20, 120, 70], armL=[-20, 120, 70]), "hold")]
    fr = interpolate(K, 12)
    for f, d in {4: [[2.0, 3.4, 2.2], [2.0, -3.4, 2.2]], 5: [[0.0, 3.6, 2.6], [0.0, -3.6, 2.6], [-4.0, 0.0, 1.8]],
                 6: [[-2.0, 3.8, 2.6], [-2.0, -3.8, 2.6], [-6.0, 0.0, 2.2]], 7: [[-5.0, 3.6, 2.0], [-5.0, -3.6, 2.0]],
                 8: [[-8.0, 3.0, 1.6]]}.items():
        fr[f]["dust"] = d
    write("cel_knee_slide", fr, [60, 60, 60, 70, 80, 90, 100, 110, 130, 160, 180, 220], loop=False, cheat=True,
          root_m=[0.25, 0.25, 0.25, 0.3, 0.45, 0.4, 0.3, 0.2, 0.1, 0.0, 0.0, 0.0], holds=[10, 11],
          events={"drop": 3, "slide": 4, "roar": 9}, atlas={"note": "run, drop onto both knees, slide with dust, lean back roaring with arms wide"})


def fist_pump():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, **STAND, armR=[0, 18, 40], armL=[0, 18, 40]), "inout"),
        (1, pose(pelvis=[0, 0, 6.2], lean=16, squash=0.16, **STAND, armR=[-30, 20, 90], armL=[-30, 20, 90]), "snap"),
        (3, pose(pelvis=[0, 0, 11.4], lean=-6, R=dict(foot=[0.6, 2.2, A + 4.6], foot_pitch=30, knee=[1, 0, 0.3]),
                 L=dict(foot=[-0.6, -2.2, A + 3.4], foot_pitch=40), armR=[172, 30, 30], armL=[-20, 50, 100]), "out"),
        (4, pose(pelvis=[0, 0, 11.8], lean=-8, R=dict(foot=[0.8, 2.2, A + 5.0], foot_pitch=30, knee=[1, 0, 0.3]),
                 L=dict(foot=[-0.8, -2.2, A + 3.8], foot_pitch=40), armR=[172, 32, 10], armL=[-25, 55, 110]), "in"),
        (6, pose(pelvis=[0, 0, 6.4], lean=14, squash=0.16, **STAND, armR=[90, 20, 140], armL=[-20, 40, 90]), "out"),
        (7, pose(pelvis=[0, 0, 7.0], lean=10, **STAND, armR=[60, 10, 150], armL=[-20, 40, 90], twist=10), "snap"),
        (8, pose(pelvis=[0, 0, 6.8], lean=18, squash=0.06, **STAND, armR=[-10, 10, 150], armL=[-20, 40, 90], twist=-6), "inout"),
        (9, pose(pelvis=[0, 0, 7.4], lean=12, **STAND, armR=[20, 10, 150], armL=[-10, 30, 90]), "hold"),
    ]
    write("cel_fist_pump", interpolate(K, 10), [90, 100, 60, 70, 120, 70, 90, 60, 120, 200], loop=False, cheat=True,
          events={"takeoff": 2, "pump": 4, "land": 6, "pull_down": 8},
          atlas={"note": "crouch, leap with a fist punched at the sky, land, 'come on!' fist pulled down"})


def airplane():
    fr = gait(8, 3.4, 3, 3.0, 8.2, 8, 0, 5, bob=0.6, twist=0)
    for i, p in enumerate(fr):
        bank = 22 * math.sin(2 * math.pi * i / 8)
        p["roll"] = bank
        p["armR"] = [0, 92 - bank * 0.4, 0]
        p["armL"] = [0, 92 + bank * 0.4, 0]
    write("cel_airplane", fr, [80] * 8, loop=True, cycle="distance", body_travel_px_per_frame=3.4, events={},
          atlas={"note": "aeroplane run: arms out like wings, banking left and right (loop; 1.7 m per cycle)"})


def spin_point():
    n = 12
    fr = []
    for f in range(n):
        u = min(1.0, f / 6.0)
        yaw = 360 * (u * u * (3 - 2 * u))
        hop = 2.4 * math.sin(math.pi * min(1, f / 6.0)) if f <= 6 else 0.0
        if f <= 6:
            p = pose(pelvis=[0, 0, 7.6 + hop], yaw=yaw if f < 6 else 0, lean=6, roll=8 * math.sin(math.pi * u),
                     R=dict(foot=[0.3, 2.0, A + hop * 0.8], foot_pitch=20), L=dict(foot=[0.3, -2.0, A + hop * 0.5], foot_pitch=20),
                     armR=[0, 70, 40], armL=[0, 70, 40])
        else:
            k = (f - 7) / 4.0
            p = pose(pelvis=[0, 0, 7.8 - 0.4 * (f == 7)], lean=-10 - 4 * k, squash=0.08 if f == 7 else 0,
                     R=dict(foot=[0.6, 2.2, A]), L=dict(foot=[0.0, -2.2, A]),
                     armR=[170, 32, 0], armL=[-10, 25, 30 + 20 * k], twist=-6)
        fr.append(p)
    fr[6]["yaw"] = 0
    fr[7]["armR"] = [150, 32, 30]
    write("cel_spin_point", fr, [70, 60, 50, 50, 50, 60, 80, 90, 120, 140, 160, 240], loop=False, holds=[9, 10, 11],
          events={"spin": 1, "point": 8}, atlas={"note": "hop-spin 360, land and point to the sky"})


def huddle():
    fr = []
    for f in range(8):
        ph = 2 * math.pi * f / 8
        lift = max(0.0, math.sin(ph)) * 2.0
        fr.append(pose(pelvis=[0, 0, 7.6 + lift - 0.6 * max(0, -math.sin(ph))], lean=10,
                       R=dict(foot=[0.4, 2.4, A + lift * 0.8], foot_pitch=20 if lift > 0.5 else 0),
                       L=dict(foot=[0.4, -2.4, A + lift * 0.8], foot_pitch=20 if lift > 0.5 else 0),
                       armR=[30, 85, 75 + 10 * math.sin(ph)], armL=[30, 85, 75 + 10 * math.sin(ph)],
                       squash=0.08 if f == 6 else 0.0))
    write("cel_huddle", fr, [90] * 8, loop=True, events={},
          atlas={"note": "team-hug loop: arms out at shoulder height wrapping team-mates, jumping together. Place "
                         "players about 0.6 m apart side by side so the arms overlap the neighbours' shoulders"})


# ------------------------------------------------------------------ reactions
def dejected():
    fr = []
    for f in range(8):
        ph = 2 * math.pi * f / 8
        fr.append(pose(pelvis=[0, 0.3 * math.sin(ph), 7.6 - 0.3 * (0.5 + 0.5 * math.cos(ph))], lean=14 + 3 * math.cos(ph),
                       roll=3 * math.sin(ph), R=dict(foot=[0.2, 2.0, A]), L=dict(foot=[0.6, -2.0, A]),
                       armR=[150, 45, 145 - 4 * math.cos(ph)], armL=[150, 45, 145 - 4 * math.cos(ph)]))
    write("dejected", fr, [160] * 8, loop=True, events={},
          atlas={"note": "hands on the head, slumped, slow sway (loop)"})


def appeal():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, **STAND, armR=[0, 18, 40], armL=[0, 18, 40]), "inout"),
        (2, pose(pelvis=[0.8, 0, 7.6], lean=14, R=dict(foot=[2.2, 2.2, A]), L=dict(foot=[0.0, -2.2, A + 0.8], foot_pitch=30),
                 armR=[40, 70, 20], armL=[40, 70, 20]), "out"),
        (4, pose(pelvis=[1.4, 0, 7.4], lean=16, R=dict(foot=[2.2, 2.2, A]), L=dict(foot=[1.8, -2.2, A]),
                 armR=[50, 80, 15], armL=[50, 80, 15]), "inout"),
        (5, pose(pelvis=[1.4, 0, 8.2], lean=4, R=dict(foot=[2.2, 2.2, A]), L=dict(foot=[1.8, -2.2, A]),
                 armR=[30, 95, 30], armL=[30, 95, 30]), "inout"),
        (6, pose(pelvis=[1.4, 0, 7.6], lean=10, R=dict(foot=[2.2, 2.2, A]), L=dict(foot=[1.8, -2.2, A]),
                 armR=[45, 80, 15], armL=[45, 80, 15]), "inout"),
        (8, pose(pelvis=[1.4, 0, 7.6], lean=12, twist=14, R=dict(foot=[2.2, 2.2, A]), L=dict(foot=[1.8, -2.2, A]),
                 armR=[95, 10, 0], armL=[-10, 30, 60]), "inout"),
        (9, pose(pelvis=[1.4, 0, 7.6], lean=12, twist=14, R=dict(foot=[2.2, 2.2, A]), L=dict(foot=[1.8, -2.2, A]),
                 armR=[90, 12, 0], armL=[-10, 30, 60]), "hold"),
    ]
    write("appeal", interpolate(K, 10), [80, 80, 80, 90, 110, 120, 90, 80, 120, 200], loop=False, holds=[9],
          events={"plead": 4, "shrug": 5, "point": 8},
          atlas={"note": "appeal to the referee (row = direction to the ref): step in, palms up, shrug, point"})


# ------------------------------------------------------------------ referee
def referee():
    run = gait(8, 3.2, 3, 3.0, 8.2, 8, 36, 80, bob=0.7)
    write("ref_run", run, [80] * 8, loop=True, cycle="distance", body_travel_px_per_frame=3.2, events={},
          atlas={"note": "referee run (loop; 1.6 m per cycle). Dress with a referee look"})
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, **STAND, armR=[0, 18, 40], armL=[0, 18, 40]), "inout"),
        (2, pose(pelvis=[0, 0, 7.8], lean=2, **STAND, armR=[110, -5, 150], armL=[0, 18, 40]), "out"),
        (3, pose(pelvis=[0, 0, 7.5], lean=-6, squash=0.06, **STAND, armR=[118, -5, 155], armL=[0, 25, 40]), "inout"),
        (4, pose(pelvis=[0, 0, 7.8], lean=-4, **STAND, armR=[115, -5, 152], armL=[0, 25, 40]), "inout"),
        (6, pose(pelvis=[0, 0, 7.8], lean=4, twist=10, **STAND, armR=[40, 18, 60], armL=[95, 10, 0]), "inout"),
        (7, pose(pelvis=[0, 0, 7.8], lean=4, twist=12, **STAND, armR=[20, 18, 50], armL=[92, 10, 0]), "hold"),
    ]
    write("ref_whistle", interpolate(K, 8), [90, 80, 120, 160, 90, 90, 120, 200], loop=False,
          events={"blow": 3, "signal": 6}, atlas={"note": "whistle to the mouth, blow (f3), signal with the left arm"})
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, **STAND, armR=[0, 18, 40], armL=[0, 18, 40]), "inout"),
        (2, pose(pelvis=[0, 0, 7.6], lean=10, twist=-14, **STAND, armR=[-45, 30, 70], armL=[10, 20, 40]), "inout"),
        (4, pose(pelvis=[0, 0, 7.8], lean=4, twist=-4, **STAND, armR=[120, 15, 40], armL=[10, 20, 40],
                 prop={"kind": "card", "hand": "R"}), "snap"),
        (5, pose(pelvis=[0, 0, 8.0], lean=-2, **STAND, armR=[172, 12, 0], armL=[10, 20, 40],
                 prop={"kind": "card", "hand": "R"}), "out"),
        (7, pose(pelvis=[0, 0, 8.0], lean=-4, **STAND, armR=[176, 10, 0], armL=[20, 30, 30],
                 prop={"kind": "card", "hand": "R"}), "inout"),
        (9, pose(pelvis=[0, 0, 8.0], lean=-4, **STAND, armR=[178, 10, 0], armL=[30, 35, 20],
                 prop={"kind": "card", "hand": "R"}), "hold"),
    ]
    fr = interpolate(K, 10)
    for f in range(3, 10):
        fr[f]["prop"] = {"kind": "card", "hand": "R"}
    write("ref_card", fr, [90, 90, 90, 70, 60, 120, 120, 140, 160, 240], loop=False, holds=[6, 7, 8, 9],
          events={"reach": 2, "show": 5},
          atlas={"note": "hand to the pocket, card raised high (f5+). Card colour = look['card'] (yellow / red)"})
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=6, **STAND, armR=[0, 18, 40], armL=[0, 18, 40]), "inout"),
        (2, pose(pelvis=[0.4, 0, 7.6], lean=10, R=dict(foot=[1.6, 2.2, A]), L=dict(foot=[0.2, -2.2, A]),
                 armR=[60, 10, 30], armL=[-10, 20, 40]), "snap"),
        (4, pose(pelvis=[0.8, 0, 7.6], lean=12, R=dict(foot=[2.0, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[78, 6, 0], armL=[-15, 20, 40]), "out"),
        (7, pose(pelvis=[0.8, 0, 7.8], lean=10, R=dict(foot=[2.0, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[76, 6, 0], armL=[-15, 20, 40]), "inout"),
        (9, pose(pelvis=[0.8, 0, 7.8], lean=10, R=dict(foot=[2.0, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[74, 6, 0], armL=[-12, 20, 40]), "hold"),
    ]
    write("ref_point", interpolate(K, 10), [90, 80, 70, 70, 120, 120, 120, 140, 160, 240], loop=False,
          holds=[4, 5, 6, 7, 8, 9],
          events={"point": 4},
          atlas={"note": "decisive point with a straight arm along the row direction: use the row toward the penalty "
                         "spot or the centre circle"})


def assistant():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=4, **STAND, armR=[0, 18, 10], armL=[0, 18, 40],
                 prop={"kind": "flag", "hand": "R", "up": False}), "inout"),
        (2, pose(pelvis=[0, 0, 7.8], lean=0, **STAND, armR=[100, 10, 10], armL=[0, 18, 40],
                 prop={"kind": "flag", "hand": "R", "up": True}), "snap"),
        (3, pose(pelvis=[0, 0, 8.0], lean=-2, **STAND, armR=[176, 8, 0], armL=[0, 18, 40],
                 prop={"kind": "flag", "hand": "R", "up": True}), "out"),
        (5, pose(pelvis=[0, 0, 8.0], lean=-2, **STAND, armR=[178, 8, 0], armL=[0, 20, 40],
                 prop={"kind": "flag", "hand": "R", "up": True, "side": -1}), "inout"),
        (7, pose(pelvis=[0, 0, 8.0], lean=-2, **STAND, armR=[178, 8, 0], armL=[0, 20, 40],
                 prop={"kind": "flag", "hand": "R", "up": True}), "hold"),
    ]
    fr = interpolate(K, 8)
    sides = [1, 1, 1, 1, -1, 1, -1, 1]
    for f, p in enumerate(fr):
        p["prop"] = {"kind": "flag", "hand": "R", "up": f >= 2, "side": sides[f]}
    write("ar_flag_up", fr, [90, 80, 70, 100, 110, 110, 110, 200], loop=False, events={"raise": 3}, holds=[3, 7],
          atlas={"note": "assistant referee raises the flag (offside / foul); flag colours = look['flag'], "
                         "look['flag2']; the flag flutters on f4-5"})
    sh = gait(8, 2.6, 4, 1.8, 7.8, 6, 10, 60, axis="y", hip_y=2.4, bob=0.6, arm_abd=20, twist=2,
              contact_pitch=0, push_pitch=0)
    for p in sh:
        p["prop"] = {"kind": "flag", "hand": "R", "up": False}
        p["armR"] = [5, 18, 10]
    write("ar_run", sh, [80] * 8, loop=True, cycle="distance", body_travel_px_per_frame=2.6, travel_axis="y",
          row_mods={"E": {"roll_k": 2.0, "lean_add": 4}, "W": {"roll_k": 2.0, "lean_add": 4}}, events={},
          atlas={"note": "assistant side-steps along the touchline (to its right; row = facing the pitch) with the "
                         "flag down. For the other direction play the frames in reverse order."})


if __name__ == "__main__":
    knee_slide()
    fist_pump()
    airplane()
    spin_point()
    huddle()
    dejected()
    appeal()
    referee()
    assistant()
    print("batch F moves written")
