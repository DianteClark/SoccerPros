#!/usr/bin/env python3
"""Batch O authoring (art agent's pick, part 2): rabona cross, backflip, shush, keeper roar, captain's rally,
corner signal, first-touch turn.

    python3 author_o.py && python3 build3.py <moves> && python3 qa3.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, write, ANKLE as A  # noqa: E402
from author_l import interpolate  # noqa: E402
from author_b import to_local, interp_world, wk  # noqa: E402
from author_d import rot  # noqa: E402
from author_e import gloves  # noqa: E402
from author_h import retarget_x  # noqa: E402
import author_c as C  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = ["rabona_cross", "cel_backflip", "cel_shush", "gk_save_roar", "rally_clap", "corner_signal", "first_touch_turn"]
STAND = dict(R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]))


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


# ------------------------------------------------------------------ rabona cross
def rabona_cross():
    P = (1.8, -1.4)
    K = C.approach(-2.6) + [
        (2, pose(pelvis=[-0.6, -0.6, 7.0], lean=6, roll=-8, squash=0.1, R=dict(foot=[-4.4, 1.8, A + 2.4], foot_pitch=45),
                 L=dict(foot=[P[0], P[1], A]), armR=[-40, 50, 50], armL=[50, 60, 50]), "inout"),
        (3, pose(pelvis=[-0.2, -0.6, 7.4], lean=0, twist=-20, roll=-12, R=dict(foot=[-3.0, -0.6, A + 3.6], foot_pitch=40,
                 knee=[1, -0.6, 0]), L=dict(foot=[P[0], P[1], A]), armR=[-70, 70, 30], armL=[80, 80, 30]), "snap"),
        (4, pose(pelvis=[0.0, -0.6, 7.4], lean=4, twist=-30, roll=-14, R=dict(foot=[-0.4, -3.4, A + 1.6], foot_pitch=20,
                 foot_yaw=60, knee=[1, -0.8, 0]), L=dict(foot=[P[0], P[1], A]), armR=[-60, 80, 30], armL=[70, 85, 30]), "snap"),
        (5, pose(pelvis=[0.2, -0.6, 7.4], lean=6, twist=-34, roll=-14, R=dict(foot=[2.0, -4.2, A + 1.0], foot_pitch=10,
                 foot_yaw=70, knee=[1, -0.8, 0.2]), L=dict(foot=[P[0], P[1], A]), armR=[-40, 85, 30], armL=[50, 85, 30]), "out"),
        (6, pose(pelvis=[0.6, -0.8, 7.6], lean=4, twist=-26, roll=-10, R=dict(foot=[4.0, -5.6, A + 3.6], foot_yaw=60),
                 L=dict(foot=[P[0], P[1], A + 0.6], foot_pitch=30), armR=[20, 70, 40], armL=[-20, 70, 40]), "inout"),
        (8, pose(pelvis=[1.4, -1.6, 7.6], lean=10, R=dict(foot=[2.6, -3.4, A]), L=dict(foot=[2.2, 0.6, A + 1.0], foot_pitch=30),
                 armR=[0, 30, 50], armL=[0, 30, 50]), "inout"),
        (9, pose(pelvis=[1.6, -1.6, 7.8], lean=10, R=dict(foot=[2.6, -3.2, A]), L=dict(foot=[1.2, 0.0, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    for f in range(3, 7):
        fr[f]["front"] = ["legR"]
    c = 5
    t = toe(fr[c])
    b = [round(t[0] + 1.0, 2), round(t[1] - 0.4, 2), 0.0]
    for f in range(10):
        if f <= c:
            fr[f]["ball"] = list(b)
        else:
            fr[f].pop("ball", None)
    fr[c]["burst"] = [b[0], b[1], 2.0, 4]
    write("rabona_cross", fr, [70, 70, 90, 100, 60, 50, 90, 100, 110, 130], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3, "NE": 2, "NW": 2}, holds=[9],
          events={"plant": 2, "wrap": 3, "contact": c, "release": c},
          launch={"speed_mps": 21, "elev_deg": 20, "curl": "outswinging"},
          atlas={"note": "rabona: plants the left foot past the ball, wraps the right leg BEHIND the standing leg "
                         "(f3-4) and whips the cross in from the 'wrong' side (f5, small burst). Use for crosses/"
                         "passes by flair players (backheel/trivela/rabona specials). Ball path ends at release.",
                 "ball_owner": "anim until release"})


# ------------------------------------------------------------------ celebration: standing backflip
def cel_backflip():
    leans = [0, 10, -20, -90, -180, -270, -330, -360, -360, -360]
    zs = [7.8, 6.2, 10.4, 13.6, 15.0, 13.4, 9.8, 6.4, 7.4, 7.8]
    xs = [0, 0, -0.4, -1.4, -2.4, -3.2, -3.6, -3.8, -3.8, -3.8]
    fr = []
    for f in range(10):
        L = math.radians(leans[f])
        tuck = 3 <= f <= 6
        p = pose(pelvis=[xs[f], 0, zs[f]], lean=(leans[f] + 180) % 360 - 180)
        for side, sg in (("R", 1), ("L", -1)):
            if tuck:
                vx, vz = 2.6, -3.6
                fx = xs[f] + vx * math.cos(L) + vz * math.sin(L)
                fz = zs[f] - vx * math.sin(L) + vz * math.cos(L)
                p[side] = dict(foot=[round(fx, 2), sg * 2.0, round(max(A, fz), 2)], knee=[math.cos(L), 0, -math.sin(L)])
            elif f in (1, 7):
                p[side] = dict(foot=[xs[f] + 0.4, sg * 2.4, A])
            elif f == 2:
                p[side] = dict(foot=[xs[f] + 0.6, sg * 2.2, A + 1.4], foot_pitch=50)
            else:
                p[side] = dict(foot=[xs[f] + 0.4, sg * 2.2, A])
        arms = {0: [0, 20, 40], 1: [-60, 25, 40], 2: [170, 20, 10], 3: [150, 30, 20], 4: [120, 30, 30], 5: [100, 30, 30],
                6: [120, 40, 20], 7: [90, 60, 20], 8: [170, 30, 5], 9: [175, 25, 0]}[f]
        p["armR"], p["armL"] = list(arms), list(arms)
        if f in (1, 7):
            p["squash"] = 0.16
        if abs(p["lean"]) > 120:
            p["head_flip"] = True
        fr.append(p)
    for f in (3, 4, 5):
        fr[f]["trail"] = 2
    fr[7]["dust"] = [[0.0, 2.6, 1.8], [0.0, -2.6, 1.8]]
    fr[8]["burst"] = [0.0, -3.0, 22.0, 5]
    fr[9]["glint"] = 2
    rl = retarget_x(fr, [0.0] * 10)
    write("cel_backflip", fr, [100, 110, 60, 55, 55, 55, 60, 90, 140, 400], loop=False, cheat=True, root_local_px=rl,
          holds=[9], events={"crouch": 1, "takeoff": 2, "inverted": 4, "land": 7, "salute": 8},
          atlas={"note": "standing backflip celebration: crouch, launch with the arms swinging up, tucked full "
                         "backward rotation with afterimages (head drawn inverted on f4), stuck landing with dust, "
                         "both arms up with a starburst (hold f9). ~0.24 m backwards root motion. Replaces the "
                         "cel_spin_point stand-in for 'backflip'."})


# ------------------------------------------------------------------ celebration: shush
def cel_shush():
    K = [
        (0, pose(pelvis=[0, 0, 8.2], lean=14, R=dict(foot=[-2.0, 2.2, A + 1.4], foot_pitch=40), L=dict(foot=[1.6, -2.2, A]),
                 armR=[40, 20, 85], armL=[-40, 20, 85]), "inout"),
        (2, pose(pelvis=[0.6, 0, 7.4], lean=4, squash=0.06, R=dict(foot=[1.2, 2.4, A]), L=dict(foot=[1.0, -2.4, A]),
                 armR=[60, -6, 120], armL=[-10, 30, 40]), "out"),
        (3, pose(pelvis=[0.6, 0, 7.8], lean=-8, R=dict(foot=[1.2, 2.4, A]), L=dict(foot=[1.0, -2.4, A]),
                 armR=[70, -14, 155], armL=[-20, 40, 30]), "inout"),
        (5, pose(pelvis=[0.6, 0, 7.8], lean=-10, twist=10, R=dict(foot=[1.2, 2.4, A]), L=dict(foot=[1.0, -2.4, A]),
                 armR=[72, -14, 156], armL=[-25, 45, 30]), "inout"),
        (7, pose(pelvis=[0.6, 0, 7.8], lean=-10, twist=-10, R=dict(foot=[1.2, 2.4, A]), L=dict(foot=[1.0, -2.4, A]),
                 armR=[72, -14, 156], armL=[-25, 45, 30]), "hold"),
    ]
    fr = interpolate(K, 8)
    fr[3]["glint"] = 1
    write("cel_shush", fr, [90, 90, 90, 120, 160, 200, 160, 400], loop=False, cheat=True, holds=[4, 5, 7],
          root_m=[0.3, 0.2, 0.05, 0, 0, 0, 0, 0],
          events={"stop": 2, "shush": 3, "turn_to_crowd": 5},
          atlas={"note": "'shush' celebration: runs in, stops and puts a finger to the lips, turning slowly to the "
                         "away fans (f3-7). Replaces the cel_fist_pump stand-in for 'shush'. Row = facing the fans."})


# ------------------------------------------------------------------ keeper roar after a big save
def gk_save_roar():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, **STAND, armR=[45, 30, 70], armL=[45, 30, 70]), "inout"),
        (1, pose(pelvis=[0, 0, 6.6], lean=24, squash=0.08, R=dict(foot=[0.4, 3.0, A]), L=dict(foot=[0.4, -3.0, A]),
                 armR=[10, 50, 120], armL=[10, 50, 120]), "snap"),
        (2, pose(pelvis=[0, 0, 7.6], lean=-16, R=dict(foot=[0.4, 3.4, A]), L=dict(foot=[0.4, -3.4, A]),
                 armR=[-30, 60, 130], armL=[-30, 60, 130]), "out"),
        (3, pose(pelvis=[0, 0, 7.4], lean=-20, roll=3, R=dict(foot=[0.4, 3.4, A]), L=dict(foot=[0.4, -3.4, A]),
                 armR=[-35, 65, 135], armL=[-35, 65, 135]), "linear"),
        (4, pose(pelvis=[0, 0, 7.6], lean=-18, roll=-3, R=dict(foot=[0.4, 3.4, A]), L=dict(foot=[0.4, -3.4, A]),
                 armR=[-30, 60, 130], armL=[-30, 60, 130]), "inout"),
        (6, pose(pelvis=[0, 0, 7.2], lean=10, R=dict(foot=[0.4, 2.8, A]), L=dict(foot=[0.4, -2.8, A]),
                 armR=[30, 20, 90], armL=[60, 50, 60]), "inout"),
        (7, pose(pelvis=[0, 0, 7.2], lean=14, **STAND, armR=[45, 30, 70], armL=[45, 30, 70]), "hold"),
    ]
    fr = gloves(interpolate(K, 8))
    fr[2]["glint"] = 2
    fr[3]["glint"] = 1
    fr[2]["dust"] = [[0.0, 4.4, 1.6], [0.0, -4.4, 1.6]]
    write("gk_save_roar", fr, [90, 90, 120, 120, 120, 120, 120, 160], loop=False, holds=[7],
          events={"coil": 1, "roar": 2, "clap_back": 6},
          atlas={"note": "keeper after a big save: coils, then a wide-legged roar with fists clenched and the eyes "
                         "glinting (f2-4), back to the set position. Play once the ball is dead or cleared."})


# ------------------------------------------------------------------ captain's rally (loop)
def rally_clap():
    fr = []
    for f in range(6):
        clap = f in (1, 4)
        open_ = f in (0, 3)
        abd = 8 if clap else (40 if open_ else 26)
        p = pose(pelvis=[0, 0, 7.8 + (0.3 if clap else 0)], lean=-4 if clap else 2, **STAND,
                 armR=[165, abd, 10], armL=[165, abd, 10])
        if f >= 3:
            p["twist"] = 12
            p["head_yaw"] = 22.5
        else:
            p["twist"] = -12
            p["head_yaw"] = -22.5
        if clap:
            p["burst"] = [1.0, 0.0, 22.0, 3]
        fr.append(p)
    write("rally_clap", fr, [140, 110, 140, 140, 110, 140], loop=True, events={"clap": 1},
          atlas={"note": "captain's rally (loop): claps above the head turning left then right to gee up the team "
                         "(small burst on each clap). After conceding, before kick-off, or in the last minutes."})


# ------------------------------------------------------------------ corner taker signals
def corner_signal():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=8, **STAND, armR=[0, 20, 40], armL=[0, 20, 40]), "inout"),
        (1, pose(pelvis=[0, 0, 8.0], lean=2, **STAND, armR=[120, 20, 30], armL=[0, 20, 40]), "out"),
        (2, pose(pelvis=[0, 0, 8.1], lean=0, **STAND, armR=[178, 10, 0], armL=[0, 20, 40]), "inout"),
        (3, pose(pelvis=[0, 0, 8.1], lean=0, **STAND, armR=[176, 14, 2], armL=[0, 20, 40]), "inout"),
        (4, pose(pelvis=[-0.6, 0, 7.9], lean=4, R=dict(foot=[-1.6, 2.2, A + 1.0], foot_pitch=-10), L=dict(foot=[0.4, -2.2, A]),
                 armR=[40, 20, 40], armL=[0, 20, 40]), "inout"),
        (5, pose(pelvis=[-1.8, 0, 7.8], lean=4, R=dict(foot=[-2.6, 2.2, A]), L=dict(foot=[-1.2, -2.2, A + 1.0], foot_pitch=-10),
                 armR=[0, 20, 40], armL=[10, 20, 40]), "inout"),
        (6, pose(pelvis=[-2.8, -0.4, 7.6], lean=10, R=dict(foot=[-2.6, 2.2, A]), L=dict(foot=[-3.2, -3.0, A]),
                 armR=[-10, 35, 60], armL=[-10, 35, 60]), "inout"),
        (7, pose(pelvis=[-2.8, -0.4, 7.4], lean=14, R=dict(foot=[-2.6, 2.2, A]), L=dict(foot=[-3.2, -3.0, A]),
                 armR=[-15, 40, 60], armL=[-15, 40, 60]), "hold"),
    ]
    fr = interpolate(K, 8)
    t = toe(fr[0])
    for p in fr:
        p["ball"] = [round(t[0] + 2.6, 2), round(t[1] - 1.6, 2), 0.0]
    rl = retarget_x(fr, [0.0] * 8)
    write("corner_signal", fr, [120, 100, 200, 260, 110, 110, 140, 400], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 4, "NE": 3, "NW": 3}, root_local_px=rl, holds=[2, 3, 7],
          events={"signal": 2, "step_back": 4, "ready": 7},
          atlas={"note": "corner / free-kick taker: raises an arm to signal the routine (f2-3), backs off two steps "
                         "and settles (hold f7), then cross / lofted_pass. The ball stays on the spot.",
                 "ball_owner": "anim (on the spot)"})


# ------------------------------------------------------------------ first-touch turn (receive and spin away)
def first_touch_turn():
    W = [
        wk(0, pel=[0, 0, 7.8], yaw=0, R=[0.6, 2.2, A], L=[0.4, -2.2, A], lean=10, armR=[-10, 25, 40], armL=[10, 25, 40]),
        wk(2, pel=[0.2, 0, 7.4], yaw=0, R=[0.8, 2.2, A + 0.8, 0, -20], L=[0.4, -2.2, A], lean=12, armR=[-20, 40, 40],
           armL=[20, 45, 40]),
        wk(3, pel=[0.4, 0, 7.3], yaw=-10, R=[2.6, 1.6, A + 1.0, -10, -60], L=[0.4, -2.2, A], lean=10, roll=-6,
           armR=[-20, 55, 40], armL=[20, 60, 40], front=["legR"]),
        wk(4, pel=[0.4, -0.4, 7.2], yaw=-60, R=[1.6, -0.6, A + 1.0, -10, -100], L=[0.4, -2.2, A], lean=12, roll=-10,
           armR=[0, 70, 40], armL=[0, 70, 40], front=["legR"]),
        wk(5, pel=[0.0, -0.8, 7.2], yaw=-120, R=[-0.6, -1.6, A + 0.6], L=[0.4, -2.2, A + 0.8, 30], lean=14, roll=-10,
           armR=[0, 60, 50], armL=[0, 60, 50], speed=1),
        wk(6, pel=[-1.0, -0.8, 7.8], yaw=-170, R=[-0.6, -1.6, A, 20], L=[-2.6, -0.2, A + 1.4, 40], lean=18,
           armR=[-40, 30, 80], armL=[40, 30, 80], speed=1),
        wk(7, pel=[-2.8, -0.6, 8.2], yaw=-180, R=[-4.6, 1.4, A + 1.4, 40], L=[-2.4, -1.6, A], lean=20,
           armR=[40, 22, 85], armL=[-40, 22, 85], speed=2),
        wk(9, pel=[-6.4, -0.4, 8.2], yaw=-180, R=[-8.2, 1.4, A], L=[-5.0, -1.6, A + 1.4, 40], lean=20,
           armR=[-40, 22, 85], armL=[40, 22, 85], speed=2),
    ]
    raw = interp_world(W, 10)
    fr, rl = to_local(raw)
    pels = [w["pel"] for w in raw]
    yaws = [w.get("yaw", 0) for w in raw]
    c = 3
    t = R.skeleton(fr[c], 0.0)["legR"]["toe"]
    tw = rot(t[0], t[1], yaws[c])
    bc = [pels[c][0] + tw[0] + 0.8, pels[c][1] + tw[1] - 0.4]
    bw = []
    for f in range(10):
        if f <= c:
            k = c - f
            bw.append([bc[0] + 3.6 * k, bc[1]])
        else:
            k = f - c                      # dragged round behind and away in the new direction
            bw.append([bc[0] - 1.0 * k - 0.35 * k * k, bc[1] - 1.4 * min(k, 3) + 0.3 * max(0, k - 3)])
    for p, pel, yaw, b in zip(fr, pels, yaws, bw):
        lx, ly = rot(b[0] - pel[0], b[1] - pel[1], -yaw)
        p["ball"] = [round(lx, 2), round(ly, 2), 0.0]
    write("first_touch_turn", fr, [80, 80, 80, 70, 60, 60, 60, 60, 70, 80], loop=False, ball_solve=True,
          ball_hidden_allow={d: 3 for d in R.DIRS}, root_local_px=rl,
          events={"touch_R": [c], "spin": 4, "away": 6},
          atlas={"end_turn": 4, "note": "receive-and-turn: the ball arrives from ahead, the inside of the right foot "
                                        "takes it round the body in one touch (f3) while the player spins 180 and "
                                        "accelerates away the other way (ends facing dirs[(i+4)%8]). For a "
                                        "carrier receiving with his back to goal under pressure.",
                 "ball_owner": "anim"})


if __name__ == "__main__":
    for fn in (rabona_cross, cel_backflip, cel_shush, gk_save_roar, rally_clap, corner_signal, first_touch_turn):
        fn()
    print("batch O moves written:", " ".join(MOVES))
