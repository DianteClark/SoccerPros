#!/usr/bin/env python3
"""Batch N authoring (art agent's pick): the last three from the list plus life details and showpieces.

    python3 author_n.py && python3 build3.py <moves> && python3 qa3.py
"""
import copy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, gait, write, ANKLE as A  # noqa: E402
from author_l import interpolate  # noqa: E402   (keys.interpolate minus stray None foot keys)
from author_e import gloves  # noqa: E402
from author_h import hand_off_pelvis, retarget_x  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = ["sim_dive", "gk_kick_post", "ref_card_sprint", "call_for_ball", "idle_look_around", "high_five",
         "gk_organise_wall", "sliding_block", "chest_volley", "goal_line_clear", "header_flick_on"]

STAND = dict(R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]))


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


def run_pose(f, px=0.0, lean=18, z=8.3, arm=1):
    s = 1 if f % 2 == 0 else -1
    return pose(pelvis=[px, 0, z], lean=lean, R=dict(foot=[px - 2.8 * s, 2.0, A + (1.8 if s > 0 else 0)], foot_pitch=45 if s > 0 else 0),
                L=dict(foot=[px + 2.8 * s, -2.2, A + (0 if s > 0 else 1.8)], foot_pitch=0 if s > 0 else 45),
                armR=[45 * s * arm, 20, 85], armL=[-45 * s * arm, 20, 85])


# ------------------------------------------------------------------ simulation dive
def sim_dive():
    K = [
        (0, run_pose(0), "inout"),
        (1, pose(pelvis=[0.8, 0, 8.0], lean=10, R=dict(foot=[2.4, 2.0, A]), L=dict(foot=[-1.4, -2.2, A + 2.0], foot_pitch=50),
                 armR=[-30, 30, 60], armL=[30, 30, 60]), "snap"),
        (2, pose(pelvis=[2.2, 0, 8.8], lean=-18, R=dict(foot=[2.0, 2.0, A + 1.2], foot_pitch=-20),
                 L=dict(foot=[-1.0, -2.2, A + 3.4], foot_pitch=40), armR=[150, 60, 10], armL=[160, 60, 10]), "out"),
        (3, pose(pelvis=[4.4, 0, 8.6], lean=50, R=dict(foot=[0.6, 2.0, A + 4.0], foot_pitch=60),
                 L=dict(foot=[-0.4, -2.2, A + 6.0], foot_pitch=60), armR=[175, 80, 10], armL=[175, 80, 10], speed=1), "in"),
        (4, pose(pelvis=[6.4, 0, 5.6], lean=80, R=dict(foot=[0.8, 2.0, A + 6.0], foot_pitch=70),
                 L=dict(foot=[0.0, -2.2, A + 7.0], foot_pitch=70), armR=[170, 70, 10], armL=[170, 70, 10]), "in"),
        (5, pose(pelvis=[7.6, 0, 3.0], lean=88, squash=0.12, R=dict(foot=[2.4, 2.2, A + 2.0], foot_pitch=80),
                 L=dict(foot=[2.0, -2.2, A + 3.0], foot_pitch=80), armR=[150, 55, 30], armL=[150, 55, 30],
                 dust=[[11.0, 0.0, 2.4], [6.0, 2.8, 1.8], [6.0, -2.8, 1.8]]), "out"),
        (6, pose(pelvis=[8.2, 0.6, 2.8], lean=60, roll=50, R=dict(foot=[3.0, 2.6, A + 1.6], foot_pitch=60),
                 L=dict(foot=[2.8, -1.6, A + 2.4], foot_pitch=60), armR=[120, 60, 40], armL=[140, 50, 30]), "inout"),
        (7, pose(pelvis=[8.4, 1.0, 2.6], lean=10, roll=80, R=dict(foot=[4.0, 3.0, A + 2.4], foot_pitch=30, knee=[1, 0, 0.6]),
                 L=dict(foot=[4.8, -1.0, A + 1.0], foot_pitch=30), armR=[90, 40, 70], armL=[110, 30, 60]), "inout"),
        (9, pose(pelvis=[8.4, 1.0, 2.4], lean=-30, roll=10, R=dict(foot=[12.0, 2.6, A + 1.4], foot_pitch=-20, knee=[1, 0, 1]),
                 L=dict(foot=[11.6, -1.0, A + 1.0], foot_pitch=-20, knee=[1, 0, 1]), armR=[175, 30, 10], armL=[-30, 30, 10]), "inout"),
        (11, pose(pelvis=[8.4, 1.0, 2.4], lean=-26, roll=10, R=dict(foot=[12.2, 2.6, A + 1.0], foot_pitch=-20, knee=[1, 0, 1]),
                  L=dict(foot=[11.8, -1.0, A + 0.8], foot_pitch=-20, knee=[1, 0, 1]), armR=[170, 40, 20], armL=[-30, 30, 10]), "hold"),
    ]
    fr = interpolate(K, 12)
    fr[9]["glint"] = 1
    rl = hand_off_pelvis(fr)
    write("sim_dive", fr, [70, 70, 60, 60, 70, 90, 90, 110, 130, 160, 200, 300], loop=False, cheat=True, root_local_px=rl,
          holds=[11], events={"clip": 1, "launch": 2, "land": 5, "roll": 6, "appeal": 9},
          atlas={"note": "theatrical dive: the faintest clip (f1), arms flung up and a launch forward (f2-3), belly "
                         "landing (f5), a roll onto the back and one arm raised to the referee (f9-11). For "
                         "'simulation' fouls / yellow cards for diving. ~0.55 m of root motion."})


# ------------------------------------------------------------------ keeper kicks the post (frustration)
def gk_kick_post():
    K = [
        (0, pose(pelvis=[0, 0, 7.6], lean=14, **STAND, armR=[0, 25, 40], armL=[0, 25, 40]), "inout"),
        (1, pose(pelvis=[0, 0, 7.8], lean=-6, **STAND, armR=[170, 40, 30], armL=[170, 40, 30]), "out"),
        (3, pose(pelvis=[0, 0, 7.8], lean=0, R=dict(foot=[-2.6, 2.4, A + 2.6], foot_pitch=40, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.4, -2.2, A]), armR=[-40, 40, 60], armL=[30, 50, 60]), "snap"),
        (4, pose(pelvis=[0.4, 0, 7.6], lean=-4, R=dict(foot=[4.6, 1.8, A + 3.0], foot_pitch=10),
                 L=dict(foot=[0.4, -2.2, A]), armR=[40, 50, 40], armL=[-40, 60, 40], front=["legR"]), "out"),
        (5, pose(pelvis=[0.2, 0, 7.4], lean=6, R=dict(foot=[2.4, 2.2, A + 1.4], foot_pitch=10),
                 L=dict(foot=[0.4, -2.2, A]), armR=[10, 40, 50], armL=[-10, 50, 50]), "inout"),
        (7, pose(pelvis=[0, 0, 7.6], lean=16, R=dict(foot=[0.8, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                 armR=[-20, 35, 120], armL=[-20, 35, 120]), "inout"),
        (9, pose(pelvis=[0, 0, 7.6], lean=20, roll=3, R=dict(foot=[0.8, 2.6, A]), L=dict(foot=[0.2, -2.6, A]),
                 armR=[-22, 35, 122], armL=[-18, 35, 118]), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    fr[4]["burst"] = [6.0, 1.6, 4.0, 4]
    write("gk_kick_post", fr, [100, 120, 90, 60, 50, 110, 120, 140, 180, 300], loop=False, holds=[8, 9],
          events={"despair": 1, "kick": 4, "hands_on_hips": 7},
          atlas={"note": "keeper after conceding: arms up in despair (f1), boots the post (f4, small burst at the "
                         "foot; play with the row facing the post), hands on hips, head down (hold f9)."})


# ------------------------------------------------------------------ referee sprints in and shows the card
def ref_card_sprint():
    K = [
        (0, run_pose(0, lean=16, z=8.2), "inout"),
        (1, run_pose(1, lean=16, z=8.4), "inout"),
        (2, run_pose(0, lean=14, z=8.2), "inout"),
        (3, pose(pelvis=[0, 0, 7.6], lean=6, R=dict(foot=[1.6, 2.2, A]), L=dict(foot=[-0.8, -2.2, A + 1.0], foot_pitch=30),
                 armR=[30, 20, 110], armL=[0, 25, 40]), "out"),
        (4, pose(pelvis=[0, 0, 7.8], lean=2, R=dict(foot=[1.6, 2.2, A]), L=dict(foot=[0.6, -2.2, A]),
                 armR=[10, 10, 150], armL=[0, 25, 40], prop={"kind": "card", "hand": "R"}), "snap"),
        (5, pose(pelvis=[0, 0, 8.0], lean=-6, R=dict(foot=[1.6, 2.2, A]), L=dict(foot=[0.6, -2.2, A]),
                 armR=[175, 6, 0], armL=[-10, 30, 40], prop={"kind": "card", "hand": "R"}), "out"),
        (6, pose(pelvis=[0, 0, 8.0], lean=-8, R=dict(foot=[1.6, 2.2, A]), L=dict(foot=[0.6, -2.2, A]),
                 armR=[178, 4, 0], armL=[-14, 30, 40], prop={"kind": "card", "hand": "R"}), "linear"),
        (7, pose(pelvis=[0, 0, 8.0], lean=-7, R=dict(foot=[1.6, 2.2, A]), L=dict(foot=[0.6, -2.2, A]),
                 armR=[176, 5, 0], armL=[-12, 30, 40], prop={"kind": "card", "hand": "R"}), "hold"),
    ]
    fr = interpolate(K, 8)
    for f in range(4, 8):
        fr[f]["prop"] = {"kind": "card", "hand": "R"}
    write("ref_card_sprint", fr, [80, 80, 80, 90, 70, 120, 200, 400], loop=False, holds=[6, 7],
          root_m=[0.0, 0.4, 0.4, 0.3, 0.05, 0.0, 0.0, 0.0],
          events={"arrive": 3, "reach": 4, "show": 5},
          atlas={"note": "referee races in (1.15 m), pulls the card from the pocket (f4) and thrusts it high (f5, "
                         "hold f7). Card colour = slot `card` (yellow/red), as ref_card. Row = facing the player."})


# ------------------------------------------------------------------ call for the ball
def call_for_ball():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, **STAND, armR=[0, 20, 40], armL=[0, 20, 40]), "inout"),
        (1, pose(pelvis=[0, 0, 8.0], lean=4, **STAND, armR=[150, 30, 20], armL=[0, 20, 40]), "out"),
        (2, pose(pelvis=[0, 0, 8.2], lean=0, R=dict(foot=[0.4, 2.2, A + 0.6], foot_pitch=30), L=dict(foot=[0.4, -2.2, A]),
                 armR=[175, 25, 5], armL=[0, 20, 40]), "inout"),
        (3, pose(pelvis=[0, 0, 8.0], lean=2, **STAND, armR=[165, 45, 20], armL=[0, 20, 40]), "inout"),
        (4, pose(pelvis=[0, 0, 8.2], lean=0, **STAND, armR=[175, 15, 5], armL=[0, 20, 40]), "inout"),
        (5, pose(pelvis=[0, 0, 7.8], lean=14, **STAND, armR=[40, 10, 20], armL=[0, 20, 40]), "out"),
        (6, pose(pelvis=[0, 0, 7.8], lean=18, **STAND, armR=[30, 5, 10], armL=[0, 20, 40]), "inout"),
        (7, pose(pelvis=[0, 0, 7.8], lean=12, **STAND, armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    fr[2]["glint"] = 1
    write("call_for_ball", fr, [90, 80, 110, 100, 110, 100, 140, 160], loop=False,
          events={"raise": 1, "wave": 3, "point_feet": 5},
          atlas={"note": "calling for the ball: arm shoots up and waves (f1-4), then points down at the feet "
                         "(f5-6). For an open team-mate the carrier should look at. Play while standing or "
                         "drifting; row = facing the carrier."})


# ------------------------------------------------------------------ idle variation (loop)
def idle_look_around():
    fr = []
    for f in range(12):
        ph = 2 * math.pi * f / 12
        s, c = math.sin(ph), math.cos(ph)
        look = [0, -22.5, -45, -45, -22.5, 0, 0, 22.5, 45, 45, 22.5, 0][f]
        hips = f in (3, 4, 5, 6, 7, 8)
        fr.append(pose(pelvis=[0, 0.5 * s, 7.8 - 0.2 * abs(c)], lean=6 + 2 * c, roll=2.5 * s, twist=look * 0.25,
                       head_yaw=look, R=dict(foot=[0.6, 2.6, A]), L=dict(foot=[0.0, -2.4, A]),
                       armR=[-25, 30, 120] if hips else [0, 18, 30 + 4 * (f % 3)],
                       armL=[-25, 30, 120] if hips else [0, 18, 30]))
    write("idle_look_around", fr, [200, 160, 160, 260, 160, 160, 200, 160, 160, 260, 160, 160], loop=True, events={},
          holds=[1, 4, 6],
          atlas={"note": "idle variation (loop): weight shifts, hands to the hips, looks round over each shoulder. "
                         "Mix with idle for players waiting at stoppages so the pitch never freezes."})


# ------------------------------------------------------------------ high five (two actors)
def high_five():
    K = [
        (0, run_pose(0, lean=12, z=8.2), "inout"),
        (1, run_pose(1, lean=12, z=8.2), "inout"),
        (2, pose(pelvis=[0, 0, 6.8], lean=8, squash=0.12, **STAND, armR=[60, 30, 60], armL=[0, 20, 40]), "snap"),
        (3, pose(pelvis=[0, 0, 10.6], lean=-4, R=dict(foot=[0.0, 2.2, A + 2.8], foot_pitch=40),
                 L=dict(foot=[0.0, -2.2, A + 2.8], foot_pitch=40), armR=[165, 20, 10], armL=[-10, 30, 40]), "out"),
        (4, pose(pelvis=[0, 0, 11.0], lean=-6, R=dict(foot=[-0.2, 2.2, A + 3.0], foot_pitch=40),
                 L=dict(foot=[-0.2, -2.2, A + 3.0], foot_pitch=40), armR=[150, 10, 0], armL=[-10, 30, 40]), "in"),
        (5, pose(pelvis=[0, 0, 6.8], lean=12, squash=0.12, **STAND, armR=[60, 30, 40], armL=[0, 20, 40]), "out"),
        (7, pose(pelvis=[0, 0, 7.8], lean=8, **STAND, armR=[10, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    w = R.skeleton(fr[4], 0.0)["armR"]["wr"]
    fr[4]["burst"] = [round(w[0] + 2.0, 2), round(w[1], 2), round(w[2] + 1.0, 2), 5]
    write("high_five", fr, [80, 80, 90, 80, 100, 90, 120, 160], loop=False, holds=[7],
          root_m=[0.25, 0.25, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0],
          events={"jump": 3, "slap": 4, "land": 5},
          atlas={"note": "jumping high five: two team-mates jog in, leap and slap hands (f4, burst between the "
                         "hands). Both play this move facing each other 0.7 m apart. After a near miss, a big save "
                         "or a goal.",
                 "partner": {"anim": "high_five", "offset_local_m": [0.7, 0.0], "facing": "opposite", "start_on_frame": 0}})


# ------------------------------------------------------------------ keeper organises the wall
def gk_organise_wall():
    K = [
        (0, pose(pelvis=[0, 0, 7.4], lean=10, **STAND, armR=[0, 25, 40], armL=[0, 25, 40]), "inout"),
        (1, pose(pelvis=[0, 0, 7.6], lean=6, R=dict(foot=[0.4, 2.4, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[85, 30, 5], armL=[0, 25, 40]), "out"),
        (2, pose(pelvis=[0, 0, 7.6], lean=6, R=dict(foot=[0.4, 2.4, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[80, 70, 5], armL=[0, 25, 40]), "inout"),
        (3, pose(pelvis=[0, 0, 7.6], lean=6, R=dict(foot=[0.4, 2.4, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[85, 30, 5], armL=[0, 25, 40]), "inout"),
        (4, pose(pelvis=[0, 0, 7.6], lean=6, R=dict(foot=[0.4, 2.4, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[80, 70, 5], armL=[0, 25, 40]), "inout"),
        (5, pose(pelvis=[0, 0, 7.4], lean=10, **STAND, armR=[20, 25, 40], armL=[0, 25, 40]), "inout"),
        (6, pose(pelvis=[0, 0, 7.6], lean=4, R=dict(foot=[0.4, 2.4, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[0, 25, 40], armL=[170, 30, 10]), "out"),
        (7, pose(pelvis=[0, 0, 7.6], lean=4, R=dict(foot=[0.4, 2.4, A]), L=dict(foot=[0.4, -2.4, A]),
                 armR=[0, 25, 40], armL=[160, 60, 30]), "inout"),
        (9, pose(pelvis=[0, 0, 7.2], lean=14, **STAND, armR=[45, 30, 70], armL=[45, 30, 70]), "hold"),
    ]
    fr = gloves(interpolate(K, 10))
    write("gk_organise_wall", fr, [100, 90, 110, 110, 110, 100, 110, 140, 120, 200], loop=False, holds=[9],
          events={"point": 1, "wave_over": 2, "count": 6, "set": 9},
          atlas={"note": "keeper organising the wall: points at it and waves it across ('one more step!', f1-4), "
                         "raises a hand to count (f6-7), drops into the set position (f9). Row = facing the wall."})


# ------------------------------------------------------------------ sliding block of a shot
def sliding_block():
    K = [
        (0, run_pose(0, lean=20, z=8.2), "inout"),
        (1, pose(pelvis=[0.6, 0, 6.4], lean=26, squash=0.12, R=dict(foot=[-1.6, 2.2, A + 1.6], foot_pitch=40),
                 L=dict(foot=[1.6, -2.2, A]), armR=[-40, 40, 60], armL=[40, 40, 60]), "snap"),
        (2, pose(pelvis=[2.6, 0, 4.0], lean=-40, roll=-8, R=dict(foot=[8.0, 2.6, A + 1.0], foot_pitch=-20),
                 L=dict(foot=[3.0, -1.6, A + 0.6], knee=[1, -0.3, 1]), armR=[60, 80, 30], armL=[-50, 70, 30],
                 front=["legR"]), "out"),
        (3, pose(pelvis=[4.4, 0, 2.0], lean=-72, roll=-12, R=dict(foot=[11.4, 3.2, A + 1.6], foot_pitch=-10),
                 L=dict(foot=[5.8, -1.2, A + 0.4], knee=[1, -0.3, 1]), armR=[40, 100, 10], armL=[-60, 90, 10],
                 front=["legR"]), "out"),
        (5, pose(pelvis=[5.6, 0, 1.9], lean=-76, roll=-12, R=dict(foot=[12.8, 3.2, A + 1.4], foot_pitch=-10),
                 L=dict(foot=[7.2, -1.2, A + 0.4], knee=[1, -0.3, 1]), armR=[40, 100, 10], armL=[-60, 90, 10],
                 front=["legR"]), "inout"),
        (7, pose(pelvis=[6.0, 0, 4.4], lean=-24, roll=-6, R=dict(foot=[11.4, 2.8, A + 0.4]),
                 L=dict(foot=[7.4, -1.6, A], knee=[1, -0.2, 0.6]), armR=[20, 50, 40], armL=[-20, 50, 40]), "inout"),
        (9, pose(pelvis=[6.6, 0, 7.6], lean=10, R=dict(foot=[8.2, 2.2, A]), L=dict(foot=[6.8, -2.2, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    for f, d in ((2, [[0.0, 0.0, 2.0]]), (3, [[2.0, 2.4, 2.4], [-1.0, 0.0, 2.0]]), (4, [[0.0, 2.6, 2.6], [-3.0, 0.0, 2.2]]),
                 (5, [[-2.0, 2.4, 2.2]])):
        fr[f]["dust"] = d
    c = 4
    # the shot (from ahead, at shin height) hits the outstretched shin/boot and deflects up and wide
    t = toe(fr[c])
    hit = [t[0] - 1.6, t[1] + 1.0, 2.0]
    for f in range(10):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(hit[0] + 7.0 * k, 2), round(hit[1], 2), round(hit[2] + 0.3 * k, 2)]
        else:
            fr[f].pop("ball", None)
    rl = retarget_x(fr, [0.0] * 10)
    fr[c]["burst"] = [fr[c]["ball"][0], fr[c]["ball"][1], fr[c]["ball"][2] + 2, 5]
    write("sliding_block", fr, [70, 70, 60, 60, 60, 90, 100, 100, 110, 140], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[9],
          events={"drop": 1, "slide": 2, "block_contact": c, "release": c + 1, "recover": 7},
          launch={"speed_mps": 11, "elev_deg": 40, "direction": "deflects up and wide"},
          atlas={"note": "defender's sliding block: drops into a side-on slide with the leg up as a barrier (f2-5, "
                         "dust), the shot cannons off the shin (f4, burst) and loops up and wide, back on the feet "
                         "(f9). Align the engine's shot with ball[0..4]. ~0.4 m root motion.",
                 "ball_owner": "anim until release"})


# ------------------------------------------------------------------ chest and volley combo
def chest_volley():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=4, **STAND, armR=[10, 40, 40], armL=[10, 40, 40]), "inout"),
        (2, pose(pelvis=[-0.2, 0, 8.0], lean=-18, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[-0.4, -2.4, A]),
                 armR=[20, 80, 30], armL=[20, 80, 30]), "out"),
        (3, pose(pelvis=[-0.6, 0, 7.6], lean=-26, squash=0.06, R=dict(foot=[0.6, 2.4, A]), L=dict(foot=[-0.4, -2.4, A]),
                 armR=[20, 90, 20], armL=[20, 90, 20]), "inout"),
        (5, pose(pelvis=[-0.2, 0, 7.8], lean=0, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.8, -2.4, A]),
                 armR=[-20, 40, 50], armL=[20, 50, 50]), "inout"),
        (6, pose(pelvis=[0.0, 0, 7.6], lean=-6, twist=-24, R=dict(foot=[-3.6, 2.6, A + 3.2], foot_pitch=50, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.8, -2.4, A]), armR=[-70, 50, 30], armL=[90, 50, 40]), "snap"),
        (7, pose(pelvis=[0.4, 0, 7.6], lean=-12, roll=-10, twist=8, R=dict(foot=[4.4, 1.6, A + 3.2], foot_pitch=10),
                 L=dict(foot=[0.8, -2.4, A + 0.2]), armR=[40, 70, 25], armL=[-40, 80, 25], front=["legR"]), "out"),
        (8, pose(pelvis=[0.8, 0, 7.8], lean=-16, roll=-12, twist=18, R=dict(foot=[5.6, 0.6, A + 6.0], foot_pitch=0),
                 L=dict(foot=[0.8, -2.4, A + 0.8], foot_pitch=30), armR=[50, 70, 25], armL=[-50, 80, 25], front=["legR"]), "inout"),
        (10, pose(pelvis=[1.4, 0, 7.6], lean=8, R=dict(foot=[3.0, 2.2, A]), L=dict(foot=[1.0, -2.2, A]),
                  armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 11)
    sk3 = R.skeleton(fr[3], 0.0)
    chest = sk3["pel"] + sk3["Mt"] @ R.v3(1.6, 0, 4.8)
    cc = [round(chest[0] + 2.6, 2), 0.0, round(max(0.0, chest[2] - 2.0), 2)]
    c = 7
    tc = toe(fr[c])
    hit = [round(tc[0] + 1.0, 2), round(tc[1] - 0.2, 2), round(max(0.0, tc[2] - 1.0), 2)]
    path = {}
    for f in range(4):
        k = 3 - f
        path[f] = [cc[0] + 4.5 * k, 0.0, cc[2] + 1.6 * k]
    for f in range(4, c + 1):                     # pops off the chest, loops up a little and drops onto the volley
        u = (f - 3) / (c - 3)
        path[f] = [cc[0] + (hit[0] - cc[0]) * u, hit[1] * u, cc[2] * (1 - u) + hit[2] * u + 10 * u * (1 - u)]
    for f in range(11):
        if f in path:
            fr[f]["ball"] = [round(v, 2) for v in path[f]]
        else:
            fr[f].pop("ball", None)
    fr[3]["burst"] = [cc[0] - 0.6, 0.0, cc[2] + 2, 3]
    fr[c]["burst"] = [hit[0], hit[1], hit[2] + 2, 6]
    write("chest_volley", fr, [80, 80, 90, 110, 80, 80, 100, 40, 100, 110, 140], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 4, "NE": 2, "NW": 2}, holds=[10],
          events={"chest_contact": 3, "windup_peak": 6, "contact": c, "release": c},
          launch={"speed_mps": 27, "elev_deg": 4},
          atlas={"note": "chest-and-volley: leans back and cushions the dropping ball on the chest (f3, small burst), "
                         "it pops up in front, the right leg cocks (f6) and volleys it before it lands (f7, burst). "
                         "Align the engine's incoming ball with ball[0..3].", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ goal-line clearance
def goal_line_clear():
    K = [
        (0, run_pose(0, lean=24, z=8.4), "inout"),
        (1, run_pose(1, lean=24, z=8.4), "inout"),
        (2, pose(pelvis=[0.8, 0, 7.2], lean=16, squash=0.08, R=dict(foot=[-1.6, 2.2, A + 1.6], foot_pitch=40),
                 L=dict(foot=[2.4, -2.2, A]), armR=[-50, 40, 60], armL=[50, 40, 60], speed=2), "snap"),
        (3, pose(pelvis=[2.6, 0, 5.8], lean=-24, roll=-18, R=dict(foot=[8.6, 3.0, A + 1.4], foot_pitch=-10, foot_yaw=-40),
                 L=dict(foot=[2.4, -2.2, A]), armR=[60, 90, 20], armL=[-60, 90, 20], front=["legR"]), "out"),
        (4, pose(pelvis=[3.4, 0, 4.6], lean=-36, roll=-26, R=dict(foot=[10.0, 3.6, A + 2.4], foot_pitch=-10, foot_yaw=-60),
                 L=dict(foot=[3.0, -2.2, A + 0.4]), armR=[80, 100, 10], armL=[-70, 90, 10], front=["legR"]), "out"),
        (5, pose(pelvis=[4.0, 0, 3.0], lean=-50, roll=-20, squash=0.1, R=dict(foot=[9.2, 3.4, A + 1.6], foot_pitch=-10),
                 L=dict(foot=[4.4, -2.2, A + 0.4], knee=[1, -0.3, 1]), armR=[60, 90, 20], armL=[-60, 90, 20],
                 dust=[[2.0, 0.0, 2.6], [4.0, 3.0, 1.8]]), "inout"),
        (7, pose(pelvis=[4.2, 0, 2.6], lean=-30, R=dict(foot=[9.0, 3.0, A + 0.6], knee=[1, 0, 1]),
                 L=dict(foot=[6.4, -2.0, A], knee=[1, -0.2, 1]), armR=[-30, 30, 10], armL=[-30, 30, 10]), "inout"),
        (9, pose(pelvis=[4.2, 0, 2.6], lean=-26, R=dict(foot=[9.0, 3.0, A + 0.4], knee=[1, 0, 1]),
                 L=dict(foot=[6.4, -2.0, A], knee=[1, -0.2, 1]), armR=[175, 30, 10], armL=[175, 30, 10]), "hold"),
    ]
    fr = interpolate(K, 10)
    c = 4
    t = toe(fr[c])
    hit = [round(t[0] + 0.4, 2), round(t[1] + 1.4, 2), 0.0]
    for f in range(10):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(hit[0] - 0.6 * k, 2), round(hit[1] - 2.6 * k, 2), 0.0]   # rolling across towards the line
        else:
            fr[f].pop("ball", None)
    fr[3]["trail"] = 1
    rl = hand_off_pelvis(fr, axes=(0,))
    fr[c]["burst"] = [fr[c]["ball"][0], fr[c]["ball"][1], 3.0, 5]
    write("goal_line_clear", fr, [60, 60, 60, 50, 50, 90, 120, 140, 200, 300], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, root_local_px=rl, holds=[9],
          events={"lunge": 3, "contact": c, "release": c, "fall": 5, "relief": 9},
          launch={"speed_mps": 15, "elev_deg": 30, "direction": "hooked away to the defender's right"},
          atlas={"note": "goal-line clearance: sprinting back, a desperate stretch hooks the ball off the line with "
                         "the right boot (f4, burst) and he ends sitting in the goalmouth, both arms up in relief "
                         "(f9). Ball comes in from the defender's left; align with ball[0..4].",
                 "ball_owner": "anim until release"})


# ------------------------------------------------------------------ header flick-on
def header_flick_on():
    K = [
        (0, pose(pelvis=[0, 0, 8.6], lean=18, R=dict(foot=[-3.4, 2.1, A + 2.2], foot_pitch=50),
                 L=dict(foot=[3.6, -2.2, A + 1.0], foot_pitch=-15), armR=[45, 20, 85], armL=[-45, 20, 85], speed=1), "inout"),
        (1, pose(pelvis=[0, 0, 6.4], lean=16, squash=0.14, **STAND, armR=[-40, 30, 70], armL=[-40, 30, 70]), "snap"),
        (3, pose(pelvis=[0, 0, 11.0], lean=-4, R=dict(foot=[-0.4, 2.0, A + 3.4], foot_pitch=45),
                 L=dict(foot=[0.2, -2.0, A + 3.0], foot_pitch=40), armR=[60, 50, 60], armL=[60, 50, 60]), "out"),
        (4, pose(pelvis=[-0.2, 0, 11.4], lean=-24, R=dict(foot=[0.4, 2.0, A + 3.6], foot_pitch=45),
                 L=dict(foot=[0.8, -2.0, A + 3.2], foot_pitch=40), armR=[70, 60, 50], armL=[70, 60, 50]), "out"),
        (5, pose(pelvis=[-0.2, 0, 10.0], lean=-14, R=dict(foot=[0.4, 2.0, A + 2.4], foot_pitch=30),
                 L=dict(foot=[0.6, -2.0, A + 2.0], foot_pitch=30), armR=[40, 50, 50], armL=[40, 50, 50]), "in"),
        (6, pose(pelvis=[0, 0, 6.6], lean=14, squash=0.16, **STAND, armR=[-20, 35, 60], armL=[-20, 35, 60]), "out"),
        (7, pose(pelvis=[0, 0, 7.8], lean=8, **STAND, armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    c = 4
    h = R.skeleton(fr[c], 0.0)["head"]
    tgt = [round(h[0] + 1.6, 2), 0.0, round(h[2] + 1.0, 2)]
    for f in range(8):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(tgt[0] + 4.0 * k, 2), 0.0, round(tgt[2] + 0.6 * k - 0.05 * k * k, 2)]
        else:
            fr[f].pop("ball", None)
    write("header_flick_on", fr, [80, 90, 70, 70, 80, 90, 100, 130], loop=False, cheat=True, ball_solve=True,
          root_local_px=[[0, 0], [5.0, 0], [3.0, 0], [1.0, 0]] + [[0, 0]] * 4,
          ball_hidden_allow={"N": 3}, holds=[7],
          events={"crouch": 1, "takeoff": 2, "head_contact": c, "release": c, "land": 6},
          launch={"speed_mps": 13, "elev_deg": 20, "direction": "BACKWARDS over the head (opposite to the row)"},
          atlas={"note": "flick-on header: jumps and glances the ball off the top of the head, arching back (f4) so "
                         "it carries on BEHIND him to a team-mate or the far post. For long balls and near-post "
                         "corners.", "ball_owner": "anim until release"})


if __name__ == "__main__":
    for fn in (sim_dive, gk_kick_post, ref_card_sprint, call_for_ball, idle_look_around, high_five, gk_organise_wall,
               sliding_block, chest_volley, goal_line_clear, header_flick_on):
        fn()
    print("batch N moves written:", " ".join(MOVES))
