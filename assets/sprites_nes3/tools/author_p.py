#!/usr/bin/env python3
"""Batch P authoring: Ego / awakening moments, the SSS tier and gauntlet reactions.

    python3 author_p.py && python3 build3.py <moves> && python3 qa3.py
Uses the batch-P tint keys (build3): aura_trail (afterimages), aura_flare (flickering aura outline), eyes (glowing
eyes), crackle (energy sparks), ring (ground shockwave), vanish (body hidden for near-teleport frames). Tint layers are
white + alpha; the engine fills them with the ego / tier colour.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, gait, write, ANKLE as A  # noqa: E402
from author_l import interpolate  # noqa: E402
from author_b import to_local, interp_world, wk  # noqa: E402
from author_d import rot  # noqa: E402
from author_h import hand_off_pelvis, retarget_x  # noqa: E402
import author_c as C  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = ["ego_awaken", "ego_aura_run", "ego_gauntlet_cut", "ego_long_strike", "ego_cross_field_pass", "metavision",
         "sss_flash_step", "sss_field_shot", "defender_spun", "defender_left_behind"]
STAND = dict(R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]))
READY = dict(pelvis=[0, 0, 6.8], lean=26, R=dict(foot=[0.8, 2.8, A]), L=dict(foot=[-0.8, -2.6, A]),
             armR=[-30, 30, 70], armL=[-30, 30, 70])


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


def sprint_frames(n=10, d=5.6):
    fr = gait(n, d, 2, 5.8, 8.6, 24, 72, 92, bob=1.1, sq=0.1, twist=12, push_pitch=45)
    for p in fr:
        p["speed"] = 3
    return fr


# ------------------------------------------------------------------ 1. ego awaken
def ego_awaken():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, **STAND, armR=[0, 20, 40], armL=[0, 20, 40]), "inout"),
        (2, pose(pelvis=[0, 0, 7.4], lean=34, **STAND, armR=[10, 10, 10], armL=[10, 10, 10]), "inout"),
        (4, pose(pelvis=[0, 0, 7.3], lean=38, **STAND, armR=[12, 8, 8], armL=[12, 8, 8]), "linear"),
        (5, pose(pelvis=[0, 0, 7.2], lean=40, **STAND, armR=[14, 8, 30], armL=[14, 8, 30]), "snap"),
        (6, pose(pelvis=[0, 0, 8.2], lean=-14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]),
                 armR=[-30, 45, 110], armL=[-30, 45, 110]), "out"),
        (7, pose(pelvis=[0, 0, 8.2], lean=-18, R=dict(foot=[0.4, 2.8, A]), L=dict(foot=[0.4, -2.8, A]),
                 armR=[-35, 55, 120], armL=[-35, 55, 120]), "linear"),
        (8, pose(pelvis=[0, 0, 8.1], lean=-16, roll=2, R=dict(foot=[0.4, 2.8, A]), L=dict(foot=[0.4, -2.8, A]),
                 armR=[-33, 52, 118], armL=[-37, 56, 122]), "linear"),
        (9, pose(pelvis=[0, 0, 8.2], lean=-18, roll=-2, R=dict(foot=[0.4, 2.8, A]), L=dict(foot=[0.4, -2.8, A]),
                 armR=[-37, 56, 122], armL=[-33, 52, 118]), "inout"),
        (11, pose(**READY), "inout"),
        (13, pose(**dict(READY, lean=28, pelvis=[0, 0, 6.7])), "hold"),
    ]
    fr = interpolate(K, 14)
    for f in range(5, 14):
        fr[f]["crackle"] = {5: 2, 6: 6, 7: 6, 8: 5, 9: 5, 10: 4, 11: 3, 12: 2, 13: 2}[f]
    for f in range(6, 14):
        fr[f]["eyes"] = 2 if f < 11 else 1
        fr[f]["aura_flare"] = 2 if f < 11 else 1
    fr[6]["dust"] = [[0.0, 3.6, 2.0], [0.0, -3.6, 2.0], [3.0, 0.0, 1.6], [-3.0, 0.0, 1.6]]
    fr[6]["burst"] = [0.0, 0.0, 26.0, 5]
    write("ego_awaken", fr, [90, 80, 90, 120, 120, 80, 50, 90, 80, 80, 80, 90, 110, 140], loop=False, holds=[3, 4, 5, 12, 13],
          events={"head_down": 2, "still": 4, "snap": 6, "glow": 7, "ready": 11},
          atlas={"note": "EGO awakening (~1.2 s): stops, head drops and the body goes still (f2-5, first sparks), "
                         "snaps upright chest-out (f6: dust ring + burst) with glowing eyes and a flaring aura "
                         "(fx_tint / fx_tint_over, tint with the ego colour), crackling energy, then sinks into a "
                         "forward-lean predator ready pose (hold f13). Chain ego_aura_run / ego_gauntlet_cut."})


# ------------------------------------------------------------------ 2. ego aura run (loop)
def ego_aura_run():
    fr = sprint_frames()
    for f, p in enumerate(fr):
        p["aura_trail"] = 2
        p["eyes"] = 2
        if f % 2 == 0:
            p["crackle"] = 2
    write("ego_aura_run", fr, [55] * 10, loop=True, cycle="distance", body_travel_px_per_frame=5.6, events={},
          atlas={"note": "awakened sprint (loop): the sprint cycle with a trailing aura afterimage (2 ghosts, "
                         "fx_tint), glowing eyes and sparks (fx_tint_over). Ghost spacing follows the stride, so "
                         "it reads at any speed. For the dribbler's gauntlet and speedster bursts."})


# ------------------------------------------------------------------ 3. ego gauntlet cut (ball, chains into the run)
def ego_gauntlet_cut():
    W = [
        wk(0, pel=[0, 0, 8.6], yaw=0, R=[-3.0, 2.0, A + 2.2, 45], L=[2.6, -2.0, A], lean=24, armR=[70, 20, 90], armL=[-70, 20, 90]),
        wk(1, pel=[3.2, 0, 7.4], yaw=0, R=[5.6, 2.0, A + 0.8, -10], L=[2.6, -2.0, A + 1.0, 40], lean=20, squash=0.1,
           armR=[-30, 50, 60], armL=[40, 60, 60]),
        wk(2, pel=[4.6, -0.4, 6.0], yaw=-15, R=[7.0, 1.0, A + 0.6, -10, -60], L=[5.4, -3.2, A], lean=18, roll=-24,
           squash=0.12, armR=[20, 80, 40], armL=[-40, 80, 30], front=["legR"]),
        wk(3, pel=[5.4, -1.6, 6.2], yaw=-40, R=[7.0, 1.0, A + 1.6, 40], L=[5.4, -3.2, A], lean=22, roll=-20,
           armR=[50, 50, 70], armL=[-50, 60, 70], dust=[[0.0, -3.0, 2.2], [1.0, 0.0, 1.6]]),
        wk(4, pel=[6.8, -3.4, 8.2], yaw=-45, R=[9.2, -3.4, A, 0], L=[5.4, -3.2, A + 2.0, 45], lean=26, roll=-6,
           armR=[-70, 20, 90], armL=[70, 20, 90]),
        wk(5, pel=[8.8, -5.4, 8.6], yaw=-45, R=[9.2, -3.4, A + 2.2, 45], L=[11.2, -7.4, A], lean=24,
           armR=[70, 20, 90], armL=[-70, 20, 90]),
        wk(6, pel=[11.4, -8.0, 8.4], yaw=-45, R=[13.8, -9.8, A], L=[10.8, -6.6, A + 2.2, 45], lean=24,
           armR=[-70, 20, 90], armL=[70, 20, 90]),
    ]
    raw = interp_world(W, 7)
    fr, rl = to_local(raw)
    pels = [w["pel"] for w in raw]
    yaws = [w.get("yaw", 0) for w in raw]
    c = 2
    t = toe(fr[c])
    tw = rot(t[0], t[1], yaws[c])
    bc = [pels[c][0] + tw[0] + 0.8, pels[c][1] + tw[1] - 0.6]
    bw = [[bc[0] - 4.0 + 2.0 * f, bc[1] + 0.3 * (c - f)] if f < c else None for f in range(7)]
    bw[c] = bc
    for f in range(c + 1, 7):
        k = f - c
        bw[f] = [bc[0] + 3.2 * k * 0.71, bc[1] - 3.2 * k * 0.71]
    for p, pel, yaw, b in zip(fr, pels, yaws, bw):
        lx, ly = rot(b[0] - pel[0], b[1] - pel[1], -yaw)
        p["ball"] = [round(lx, 2), round(ly, 2), 0.0]
    for f, p in enumerate(fr):
        p["aura_trail"] = 2 if f != 2 else 3
        p["eyes"] = 2
        p["speed"] = 2 if f >= 4 else 0
    fr[2]["crackle"] = 5
    fr[2]["burst"] = [fr[2]["ball"][0], fr[2]["ball"][1], 2.0, 4]
    write("ego_gauntlet_cut", fr, [55, 55, 45, 55, 55, 55, 55], loop=False, ball_solve=True, cheat=True,
          ball_hidden_allow={"N": 3}, root_local_px=rl,
          events={"plant": 1, "touch_R": [c], "cut": 2, "burst": 4},
          atlas={"end_turn": -1, "note": "awakened cut: from full sprint, a low hard plant, the inside of the right "
                                         "foot snaps the ball 45 degrees left (f2, sparks + burst) and the body "
                                         "explodes after it, leaving aura afterimages. Ends in the ego_aura_run "
                                         "stride facing dirs[(i-1)%8]; chain ego_aura_run. One cut per defender in "
                                         "the gauntlet; play defender_spun / defender_left_behind on the man beaten "
                                         "from f2.", "ball_owner": "anim"})


# ------------------------------------------------------------------ 4. ego long strike
def ego_long_strike():
    P = C.PLANT
    K = C.approach(-3.0) + [
        (1, pose(pelvis=[-2.0, 0, 8.2], lean=14, twist=4, R=dict(foot=[-5.6, 2.0, A + 2.6], foot_pitch=50),
                 L=dict(foot=[P[0] - 0.4, P[1], A + 0.5]), armR=[-55, 30, 70], armL=[60, 30, 70]), "in"),
        (2, pose(pelvis=[-1.2, 0, 6.8], lean=10, twist=-10, squash=0.16, R=dict(foot=[-6.0, 2.0, A + 3.6], foot_pitch=55),
                 L=dict(foot=[P[0], P[1], A]), armR=[-65, 45, 50], armL=[75, 55, 60]), "out"),
        (3, pose(pelvis=[-0.8, 0, 7.6], lean=-12, twist=-34, roll=-8, R=dict(foot=[-7.4, 1.9, A + 6.0], foot_pitch=65,
                 knee=[1, 0, -0.5]), L=dict(foot=[P[0], P[1], A]), armR=[-100, 55, 25], armL=[120, 45, 40]), "inout"),
        (4, pose(pelvis=[-0.8, 0, 7.8], lean=-18, twist=-40, roll=-10, R=dict(foot=[-7.6, 1.9, A + 7.6], foot_pitch=70,
                 knee=[1, 0, -0.5]), L=dict(foot=[P[0], P[1], A]), armR=[-110, 60, 20], armL=[130, 45, 40]), "snap"),
        (5, pose(pelvis=[-0.2, 0, 7.4], lean=-4, twist=-10, R=dict(foot=[-2.0, 1.9, A + 2.8], foot_pitch=40),
                 L=dict(foot=[P[0], P[1], A]), armR=[-40, 60, 35], armL=[50, 60, 35],
                 ghosts=[dict(foot=[-6.4, 1.9, A + 5.6], foot_pitch=55, knee=[1, 0, -0.4]),
                         dict(foot=[-4.2, 1.9, A + 4.0], foot_pitch=45)]), "snap"),
        (6, pose(pelvis=[0.2, 0, 7.3], lean=4, twist=6, R=dict(foot=[0.6, 1.9, A + 1.8], foot_pitch=20),
                 L=dict(foot=[P[0], P[1], A]), armR=[-10, 65, 35], armL=[20, 65, 35]), "snap"),
        (7, pose(pelvis=[0.8, 0, 7.4], lean=8, twist=18, R=dict(foot=[4.6, 1.2, A + 1.2], foot_pitch=40),
                 L=dict(foot=[P[0], P[1], A]), armR=[50, 55, 35], armL=[-55, 65, 30]), "out"),
        (8, pose(pelvis=[1.6, 0, 9.0], lean=-18, twist=26, R=dict(foot=[6.0, 0.8, A + 11.6], foot_pitch=0),
                 L=dict(foot=[P[0] + 0.6, P[1], A + 2.0], foot_pitch=30), armR=[70, 55, 25], armL=[-70, 65, 25]), "inout"),
        (9, pose(pelvis=[2.6, 0, 8.4], lean=-6, twist=16, R=dict(foot=[6.0, 1.4, A + 6.0], foot_pitch=10),
                 L=dict(foot=[P[0] + 1.2, P[1], A + 1.2], foot_pitch=30), armR=[40, 45, 35], armL=[-40, 50, 35]), "in"),
        (10, pose(pelvis=[3.4, 0, 6.6], lean=14, twist=6, squash=0.16, R=dict(foot=[5.0, 2.2, A]),
                  L=dict(foot=[2.0, -2.4, A + 1.0], foot_pitch=20), armR=[15, 35, 50], armL=[-15, 40, 50]), "out"),
        (11, pose(pelvis=[3.4, 0, 7.6], lean=10, R=dict(foot=[5.0, 2.2, A]), L=dict(foot=[2.4, -2.4, A]),
                  armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 12)
    for f in range(1, 10):
        fr[f].setdefault("front", ["legR"])
    c = 6
    fr = C.place_ball(fr, c)
    b = fr[c]["ball"]
    fr[c]["ring"] = [b[0], b[1], 7]
    fr[c + 1]["ring"] = [b[0] + 2, b[1], 11]
    fr[c]["burst"] = [b[0], b[1], 3.0, 7]
    for f in (3, 4, 5, 6):
        fr[f]["eyes"] = 2
        fr[f]["aura_flare"] = 1
    fr[4]["crackle"] = 3
    fr[2]["dust"] = [[-1.0, -2.6, 1.8]]
    fr[c]["dust"] = [[1.0, -2.4, 2.4], [-2.0, 2.0, 1.6]]
    C.write("ego_long_strike", fr, [70, 70, 90, 120, 200, 40, 40, 70, 110, 110, 120, 160], loop=False, cheat=True,
            ball_solve=True, ball_hidden_allow={"N": 3}, holds=[11],
            events={"plant": 2, "windup_peak": 4, "smear": 5, "contact": c, "release": c, "land": 10},
            launch={"speed_mps": 30, "elev_deg": 8},
            atlas={"note": "ego long-range strike: longer run-in, a back-lift far higher than powershot held for a "
                           "beat (f4, eyes + aura), smear, laces through the ball (f6) with a burst and a ground "
                           "shockwave ring (fx_tint_over, f6-7), full follow-through above the head with a hop.",
                   "ball_owner": "anim until release"})


# ------------------------------------------------------------------ 5. ego cross-field pass
def ego_cross_field_pass():
    P = C.PLANT
    K = C.approach(-2.6) + [
        (2, pose(pelvis=[-1.0, 0, 7.0], lean=6, twist=10, squash=0.12, R=dict(foot=[-5.2, 2.0, A + 2.8], foot_pitch=50),
                 L=dict(foot=[P[0] - 0.8, P[1] - 0.6, A]), armR=[-40, 45, 50], armL=[10, 110, 10]), "inout"),
        (4, pose(pelvis=[-0.8, 0, 7.4], lean=-10, twist=-38, roll=-6, R=dict(foot=[-6.4, 2.4, A + 4.6], foot_pitch=55,
                 knee=[1, 0, -0.4]), L=dict(foot=[P[0] - 0.8, P[1] - 0.6, A]), armR=[-90, 50, 30], armL=[20, 120, 5]), "snap"),
        (5, pose(pelvis=[-0.2, 0, 7.2], lean=-14, twist=10, R=dict(foot=[3.0, 1.4, A + 0.6], foot_pitch=15, foot_yaw=-30),
                 L=dict(foot=[P[0] - 0.8, P[1] - 0.6, A]), armR=[40, 60, 30], armL=[-10, 115, 5]), "out"),
        (6, pose(pelvis=[0.4, -0.4, 7.8], lean=-16, twist=34, roll=-10, R=dict(foot=[4.6, -1.6, A + 8.0], foot_pitch=-10),
                 L=dict(foot=[P[0] - 0.8, P[1] - 0.6, A + 0.8], foot_pitch=30), armR=[70, 60, 20], armL=[-30, 100, 10]), "inout"),
        (8, pose(pelvis=[1.2, -0.8, 7.6], lean=0, twist=30, R=dict(foot=[3.6, -2.0, A + 1.6], foot_pitch=10),
                 L=dict(foot=[P[0] - 0.4, P[1], A]), armR=[30, 40, 40], armL=[-20, 60, 40]), "inout"),
        (9, pose(pelvis=[1.6, -0.8, 7.8], lean=8, twist=14, R=dict(foot=[3.4, 0.6, A]), L=dict(foot=[1.4, -2.6, A]),
                 armR=[5, 25, 50], armL=[-5, 25, 50]), "hold"),
    ]
    fr = interpolate(K, 10)
    for f in range(1, 9):
        fr[f].setdefault("front", ["legR"])
    c = 5
    fr = C.place_ball(fr, c)
    b = fr[c]["ball"]
    fr[c]["burst"] = [b[0], b[1], 2.0, 5]
    for f in (4, 5, 6):
        fr[f]["eyes"] = 1
    fr[6]["trail"] = 1
    C.write("ego_cross_field_pass", fr, [70, 70, 90, 100, 150, 50, 110, 100, 110, 140], loop=False, cheat=True,
            ball_solve=True, ball_hidden_allow={"N": 3}, holds=[9],
            events={"plant": 2, "windup_peak": 4, "contact": c, "release": c},
            launch={"speed_mps": 24, "elev_deg": 24, "trail": "light", "direction": "long diagonal, across the body"},
            atlas={"note": "ego cross-field pass: the left arm thrown out wide for balance, the whole body winds "
                           "and unwinds (twist -38 to +34), contact under the ball (f5, burst) and the hips "
                           "follow round. launch.trail = 'light': draw a short light streak behind the engine's "
                           "ball for ~0.4 s.", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ 6. metavision (loop)
def metavision():
    n = 15
    looks = [0, -22.5, -45, -67.5, -67.5, -45, -22.5, 0, 22.5, 45, 67.5, 67.5, 45, 22.5, 0]
    fr = []
    for f in range(n):
        lk = looks[f]
        point = [95, 30 + lk * 0.4, 5]
        p = pose(pelvis=[0, 0.3 * math.sin(2 * math.pi * f / n), 7.9], lean=4, twist=lk * 0.35, head_yaw=lk, **STAND,
                 armR=point if lk >= -10 else [80, 60, 10], armL=[0, 20, 40] if lk >= -10 else [95, 40 - lk * 0.4, 5])
        p["eyes"] = 1
        if f in (3, 10):
            p["glint"] = 2
        fr.append(p)
    write("metavision", fr, [90, 70, 70, 140, 120, 70, 70, 90, 70, 70, 140, 120, 70, 70, 90], loop=True,
          holds=[4, 11], events={"lock_L": 3, "lock_R": 10},
          atlas={"note": "metavision (loop, ~1.3 s): head sweeps left and right with glowing eyes, the arm on the "
                         "looking side points and directs team-mates, a glint when a runner is 'locked' (f3 left, "
                         "f10 right). Standing or walking pace."})


# ------------------------------------------------------------------ 7. SSS flash step (near-teleport)
def sss_flash_step():
    sp = sprint_frames()
    base0, base1 = sp[0], sp[5]
    load = pose(pelvis=[0, 0, 6.2], lean=40, squash=0.16, R=dict(foot=[-1.6, 2.2, A + 0.6], foot_pitch=40),
                L=dict(foot=[1.4, -2.2, A]), armR=[-80, 25, 90], armL=[60, 25, 90])
    stretch = pose(pelvis=[0, 0, 8.6], lean=50, R=dict(foot=[-5.0, 2.0, A + 2.0], foot_pitch=60),
                   L=dict(foot=[4.0, -2.0, A + 3.0], foot_pitch=10, knee=[1, 0, 0.6]), armR=[100, 20, 60], armL=[-90, 20, 60])
    land = pose(pelvis=[0, 0, 7.0], lean=30, squash=0.12, R=dict(foot=[2.6, 2.2, A]), L=dict(foot=[-3.4, -2.2, A + 1.6], foot_pitch=50),
                armR=[-60, 30, 80], armL=[60, 30, 80])
    fr = [dict(base0), dict(base1), load, dict(stretch), dict(stretch), dict(stretch), land, dict(sp[2]), dict(sp[4]), dict(sp[6])]
    import copy
    fr = [copy.deepcopy(p) for p in fr]
    for f in (3, 4, 5):
        fr[f]["vanish"] = True
        fr[f]["speed"] = 3
        fr[f]["aura_trail"] = 3
    fr[2]["crackle"] = 6
    fr[2]["eyes"] = 2
    fr[2]["dust"] = [[-1.0, 2.0, 2.2], [-1.0, -2.0, 2.2]]
    fr[3]["burst"] = [-1.0, 0.0, 10.0, 6]
    fr[6]["aura_trail"] = 3
    fr[6]["aura_flare"] = 2
    fr[6]["eyes"] = 2
    fr[6]["dust"] = [[1.0, 2.6, 2.4], [1.0, -2.6, 2.4], [-3.0, 0.0, 1.8]]
    fr[6]["speed"] = 3
    fr[7]["aura_trail"] = 2
    fr[7]["eyes"] = 2
    fr[8]["aura_trail"] = 1
    for f in (0, 1, 7, 8, 9):
        fr[f]["speed"] = fr[f].get("speed", 3)
    root = [0.35, 0.35, 0.1, 0.55, 0.55, 0.55, 0.4, 0.35, 0.35, 0.35]
    write("sss_flash_step", fr, [55, 55, 70, 30, 30, 30, 70, 55, 55, 55], loop=False, root_m=root, holds=[4, 5],
          events={"load": 2, "vanish": 3, "reappear": 6, "run": 7},
          atlas={"note": "SSS flash step: sprint, a coiled load with sparks (f2), the body VANISHES for three frames "
                         "(f3-5: only speed lines and a line of aura afterimages along the path remain) and "
                         "reappears ~2 m further on (f3-6 root_m) in a landed sprint pose with a flaring aura (f6), then "
                         "sprints on (chain ego_aura_run / sprint). root_m carries the teleport distance; the "
                         "engine should also hide the player's shadow on f3-5.", "shadow_hidden": [3, 4, 5]})


# ------------------------------------------------------------------ 8. SSS field shot (halfway-line shot)
def sss_field_shot():
    P = C.PLANT
    K = C.approach(-3.0) + [
        (1, pose(pelvis=[-2.4, 0, 8.0], lean=12, R=dict(foot=[-5.4, 2.0, A + 2.4], foot_pitch=50),
                 L=dict(foot=[P[0] - 1.0, P[1], A + 0.8]), armR=[-50, 40, 70], armL=[60, 40, 70]), "in"),
        (2, pose(pelvis=[-1.6, 0, 6.4], lean=14, twist=-20, squash=0.2, R=dict(foot=[-6.0, 2.2, A + 3.0], foot_pitch=55),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[-70, 60, 50], armL=[90, 70, 50]), "out"),
        (3, pose(pelvis=[-1.2, 0, 7.8], lean=-16, twist=-55, roll=-12, R=dict(foot=[-7.2, 2.4, A + 8.4], foot_pitch=70,
                 knee=[1, 0, -0.6]), L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[-120, 70, 20], armL=[140, 60, 20]), "linear"),
        (4, pose(pelvis=[-1.2, 0, 8.0], lean=-22, twist=-62, roll=-14, R=dict(foot=[-7.0, 2.4, A + 9.6], foot_pitch=75,
                 knee=[1, 0, -0.6]), L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[-130, 75, 15], armL=[150, 65, 15]), "linear"),
        (5, pose(pelvis=[-1.2, 0, 8.0], lean=-24, twist=-64, roll=-15, R=dict(foot=[-6.8, 2.4, A + 10.0], foot_pitch=75,
                 knee=[1, 0, -0.6]), L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[-132, 76, 14], armL=[152, 66, 14]), "snap"),
        (6, pose(pelvis=[-0.2, 0, 7.4], lean=0, twist=-14, R=dict(foot=[-1.6, 2.0, A + 3.0], foot_pitch=40),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[-40, 70, 30], armL=[50, 70, 30],
                 ghosts=[dict(foot=[-6.0, 2.2, A + 8.0], foot_pitch=60, knee=[1, 0, -0.5]),
                         dict(foot=[-4.0, 2.0, A + 5.0], foot_pitch=50)]), "snap"),
        (7, pose(pelvis=[0.2, 0, 7.2], lean=6, twist=8, R=dict(foot=[0.6, 1.9, A + 1.6], foot_pitch=20),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[0, 75, 30], armL=[10, 75, 30]), "snap"),
        (8, pose(pelvis=[1.0, 0, 7.6], lean=6, twist=22, R=dict(foot=[5.0, 1.0, A + 2.4], foot_pitch=30),
                 L=dict(foot=[P[0] - 0.2, P[1], A + 0.6], foot_pitch=20), armR=[70, 60, 30], armL=[-70, 70, 30]), "out"),
        (9, pose(pelvis=[2.0, 0, 10.6], lean=-22, twist=30, R=dict(foot=[6.2, 0.6, A + 13.0], foot_pitch=0),
                 L=dict(foot=[P[0] + 0.6, P[1], A + 3.4], foot_pitch=30), armR=[80, 60, 20], armL=[-80, 70, 20]), "inout"),
        (11, pose(pelvis=[3.4, 0, 6.4], lean=16, twist=8, squash=0.18, R=dict(foot=[5.2, 2.4, A]),
                  L=dict(foot=[2.2, -2.4, A + 1.0], foot_pitch=20), armR=[20, 40, 50], armL=[-20, 40, 50]), "out"),
        (13, pose(pelvis=[3.4, 0, 7.8], lean=-6, R=dict(foot=[5.2, 2.4, A]), L=dict(foot=[3.0, -2.4, A]),
                  armR=[160, 30, 10], armL=[-10, 30, 40]), "hold"),
    ]
    fr = interpolate(K, 14)
    for f in range(1, 10):
        fr[f].setdefault("front", ["legR"])
    c = 7
    fr = C.place_ball(fr, c)
    b = fr[c]["ball"]
    for f in range(2, 9):
        fr[f]["aura_flare"] = 2
        fr[f]["eyes"] = 2
        fr[f]["crackle"] = 4 if f < 7 else 6
    fr[c]["burst"] = [b[0], b[1], 3.0, 10]
    fr[c]["ring"] = [b[0], b[1], 9]
    fr[c + 1]["ring"] = [b[0] + 2, b[1], 14]
    fr[c + 1]["burst"] = [b[0] + 6, b[1], 5.0, 6]
    fr[c]["dust"] = [[0.0, -3.0, 2.6], [-2.0, 2.4, 2.0], [2.0, 2.6, 1.8]]
    fr[3]["trail"] = 1
    fr[4]["trail"] = 1
    fr[13]["glint"] = 2
    C.write("sss_field_shot", fr, [70, 70, 90, 120, 160, 260, 40, 40, 80, 110, 110, 120, 160, 300], loop=False,
            cheat=True, ball_solve=True, ball_hidden_allow={"N": 3}, holds=[13],
            events={"plant": 2, "coil": 3, "windup_peak": 5, "smear": 6, "contact": c, "release": c, "land": 11,
                    "pose": 13},
            launch={"speed_mps": 38, "elev_deg": 10, "fire_trail": "fx_sss/ball_fire.png (see fx_sss/fx_sss.json)"},
            atlas={"note": "SSS halfway-line shot: a huge coiled wind-up, the body twisting away from the ball with "
                           "the aura flaring and crackling (f3-5, hold f5 for the drama), smear, contact (f7) with a "
                           "giant burst and a double ground shockwave, follow-through above the head, land and point "
                           "to the sky (f13). After release attach fx_sss/ball_fire.png to the engine's ball (row = "
                           "the ball's direction of travel).", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ 9/10. gauntlet reactions
def defender_spun():
    yaws = [0, -10, -50, -110, -170, -220, -250, -260, -260, -260, -260, -260]
    K = [
        (0, pose(pelvis=[0, 0, 6.9], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.2, -2.6, A]), armR=[0, 50, 40],
                 armL=[0, 50, 40]), "inout"),
        (1, pose(pelvis=[0.2, 0.6, 6.6], lean=14, roll=10, R=dict(foot=[0.6, 3.6, A]), L=dict(foot=[0.0, -1.8, A + 0.8], foot_pitch=30),
                 armR=[20, 60, 30], armL=[-20, 60, 40]), "snap"),
        (3, pose(pelvis=[0.0, 0.6, 6.4], lean=10, roll=18, R=dict(foot=[0.4, 2.8, A + 1.4], foot_pitch=30),
                 L=dict(foot=[0.0, -1.6, A]), armR=[60, 90, 20], armL=[-50, 90, 20], speed=1), "linear"),
        (5, pose(pelvis=[-0.4, 0.4, 5.6], lean=-6, roll=20, R=dict(foot=[1.0, 2.6, A + 1.8], foot_pitch=-20),
                 L=dict(foot=[-0.6, -1.8, A + 0.6]), armR=[90, 100, 20], armL=[-60, 100, 20]), "in"),
        (6, pose(pelvis=[-1.0, 0.4, 3.4], lean=-24, roll=6, R=dict(foot=[2.8, 2.6, A + 2.4], foot_pitch=-30),
                 L=dict(foot=[1.6, -1.6, A + 1.4], foot_pitch=-20), armR=[-20, 60, 20], armL=[-30, 60, 20]), "in"),
        (7, pose(pelvis=[-1.2, 0.4, 2.2], lean=-32, squash=0.12, R=dict(foot=[3.6, 2.6, A + 0.6], foot_pitch=-20, knee=[1, 0.2, 0.8]),
                 L=dict(foot=[2.8, -1.4, A], foot_pitch=-20, knee=[1, -0.2, 0.8]), armR=[-45, 30, 10], armL=[-45, 30, 10]), "out"),
        (9, pose(pelvis=[-1.2, 0.4, 2.4], lean=-18, R=dict(foot=[3.6, 2.6, A + 0.6], foot_pitch=-20, knee=[1, 0.2, 0.8]),
                 L=dict(foot=[2.8, -1.4, A], foot_pitch=-20, knee=[1, -0.2, 0.8]), armR=[-35, 30, 20], armL=[-35, 30, 20]), "inout"),
        (11, pose(pelvis=[-1.2, 0.4, 2.4], lean=-14, roll=3, R=dict(foot=[3.6, 2.6, A + 0.6], foot_pitch=-20, knee=[1, 0.2, 0.8]),
                  L=dict(foot=[2.8, -1.4, A], foot_pitch=-20, knee=[1, -0.2, 0.8]), armR=[-33, 30, 20], armL=[-37, 30, 20]), "hold"),
    ]
    fr = interpolate(K, 12)
    for p, y in zip(fr, yaws):
        p["yaw"] = y
    fr[7]["dust"] = [[-1.4, 0.0, 2.6], [2.0, 2.4, 1.6], [2.0, -2.4, 1.6]]
    for f in (8, 9, 10, 11):
        fr[f]["stars"] = f * 0.9
    fr[2]["trail"] = 1
    fr[3]["trail"] = 2
    fr[4]["trail"] = 2
    rl = hand_off_pelvis(fr)
    write("defender_spun", fr, [60, 50, 45, 45, 45, 50, 60, 90, 140, 140, 140, 160], loop=False, root_local_px=rl, holds=[10, 11],
          events={"turned": 1, "spin": 3, "down": 7, "stun_until": 11},
          atlas={"end_turn": -3, "note": "gauntlet victim, TURNED: the cut spins him round 260 degrees with "
                                         "afterimages (f2-5), his legs go and he lands sat on the turf (f7, dust) "
                                         "with stars (f8-11). Ends facing dirs[(i-3)%8]; get up with hobble_up's "
                                         "second half or just play get_up / chase_recover after a beat."})


def defender_left_behind():
    yaws = [0, 0, -10, -30, -55, -75, -85, -90, -90, -90]
    K = [
        (0, pose(pelvis=[0, 0, 6.9], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.2, -2.6, A]), armR=[0, 50, 40],
                 armL=[0, 50, 40]), "inout"),
        (1, pose(pelvis=[0.4, 0, 6.6], lean=18, R=dict(foot=[2.4, 2.4, A + 1.0], foot_pitch=20), L=dict(foot=[0.2, -2.6, A]),
                 armR=[-10, 50, 40], armL=[10, 50, 40]), "inout"),
        (2, pose(pelvis=[1.0, 0, 6.4], lean=22, R=dict(foot=[3.2, 2.4, A]), L=dict(foot=[0.2, -2.6, A + 0.8], foot_pitch=30),
                 armR=[-10, 50, 40], armL=[10, 50, 40]), "inout"),
        (4, pose(pelvis=[1.2, -0.4, 6.6], lean=20, roll=-10, R=dict(foot=[3.2, 2.4, A]), L=dict(foot=[0.6, -3.4, A]),
                 armR=[20, 40, 50], armL=[80, 70, 5]), "out"),
        (6, pose(pelvis=[1.0, -1.2, 6.2], lean=26, roll=-16, R=dict(foot=[3.0, 2.0, A + 1.0], foot_pitch=30),
                 L=dict(foot=[0.6, -3.4, A]), armR=[20, 40, 50], armL=[95, 85, 0]), "inout"),
        (7, pose(pelvis=[0.8, -1.6, 6.4], lean=24, roll=-8, R=dict(foot=[1.0, 0.0, A]), L=dict(foot=[0.6, -3.4, A]),
                 armR=[10, 30, 50], armL=[70, 70, 20]), "inout"),
        (9, pose(pelvis=[0.8, -1.6, 6.8], lean=24, R=dict(foot=[1.0, 0.0, A]), L=dict(foot=[0.6, -3.4, A]),
                 armR=[0, 25, 40], armL=[20, 40, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    for p, y in zip(fr, yaws):
        p["yaw"] = y
    fr[3]["dust"] = [[0.6, -3.4, 1.6]]
    rl = hand_off_pelvis(fr)
    write("defender_left_behind", fr, [60, 70, 70, 80, 90, 100, 110, 110, 130, 160], loop=False, root_local_px=rl,
          holds=[9], cheat=True, events={"bite": 2, "late_turn": 3, "reach": 6, "stun_until": 8},
          row_mods={"E": {"roll_k": 1.4}, "W": {"roll_k": 1.4}},
          atlas={"end_turn": -2, "note": "gauntlet victim, LEFT BEHIND: bites forward (f2), turns far too late "
                                         "(f3-6) and reaches out a hopeless arm after the attacker going past on "
                                         "his left (f6), ends half-turned and hunched facing dirs[(i-2)%8]. Chain "
                                         "chase_recover or let the next defender take over."})


if __name__ == "__main__":
    for fn in (ego_awaken, ego_aura_run, ego_gauntlet_cut, ego_long_strike, ego_cross_field_pass, metavision,
               sss_flash_step, sss_field_shot, defender_spun, defender_left_behind):
        fn()
    print("batch P moves written:", " ".join(MOVES))
