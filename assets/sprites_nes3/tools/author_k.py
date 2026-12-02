#!/usr/bin/env python3
"""Batch K authoring: chase recovery, clash face-off set, aerial duel, keeper air denial, keeper rush-out.

    python3 author_k.py && python3 build3.py <moves> && python3 qa3.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, interpolate, gait, mirror, write, ANKLE as A  # noqa: E402
from author_b import to_local, interp_world, wk  # noqa: E402
from author_e import gloves, dive  # noqa: E402
from author_h import hand_off_pelvis  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = ["chase_recover", "clash_brace", "clash_win_shove", "clash_lose_knockback", "aerial_win", "aerial_lose",
         "gk_air_denial_R", "gk_air_denial_L", "gk_rush_out"]


# ------------------------------------------------------------------ chase recover (beaten defender turns and chases)
def chase_recover():
    W = [
        wk(0, pel=[0, 0, 6.9], yaw=0, R=[0.8, 2.8, A], L=[-0.6, -2.6, A], lean=24, armR=[10, 20, 30], armL=[0, 20, 30]),
        wk(1, pel=[0.2, 0, 6.4], yaw=10, R=[0.8, 2.8, A], L=[-0.6, -2.6, A + 1.0, 30], lean=20, squash=0.08, roll=8,
           armR=[-30, 40, 50], armL=[30, 40, 50]),
        wk(2, pel=[0.0, 0.4, 7.0], yaw=60, R=[0.8, 2.8, A, 20], L=[-1.4, 0.6, A + 2.0, 20], lean=22, roll=14,
           armR=[40, 50, 60], armL=[-40, 50, 60]),
        wk(3, pel=[-0.8, 0.6, 7.4], yaw=120, R=[0.8, 2.8, A + 1.4, 40], L=[-2.8, 0.4, A], lean=26, roll=10,
           armR=[-50, 30, 80], armL=[50, 30, 80], dust=[[0.0, 2.0, 1.8]]),
        wk(4, pel=[-2.6, 0.4, 8.2], yaw=170, R=[-5.4, 1.4, A + 2.0, 10], L=[-2.8, 0.4, A, 40], lean=26,
           armR=[60, 25, 85], armL=[-60, 25, 85], speed=1),
        wk(5, pel=[-5.4, 0.2, 8.4], yaw=180, R=[-5.6, 2.2, A, 0], L=[-2.4, -2.0, A + 2.4, 45], lean=24,
           armR=[-60, 22, 88], armL=[60, 22, 88], speed=2),
        wk(6, pel=[-8.6, 0.0, 8.3], yaw=180, R=[-6.2, 2.2, A + 2.6, 45], L=[-10.4, -2.0, A], lean=24,
           armR=[60, 22, 88], armL=[-60, 22, 88], speed=2),
        wk(7, pel=[-12.0, 0.0, 8.4], yaw=180, R=[-14.6, 2.2, A], L=[-10.6, -2.0, A + 2.6, 45], lean=24,
           armR=[-60, 22, 88], armL=[60, 22, 88], speed=2),
    ]
    fr, rl = to_local(interp_world(W, 8))
    write("chase_recover", fr, [80, 70, 60, 60, 60, 60, 60, 60], loop=False, root_local_px=rl,
          events={"plant": 1, "pivot": 2, "drive": 4},
          atlas={"end_turn": 4, "note": "beaten defender recovers: from the hunched end of crossed_stumble / "
                                        "beaten_spin it plants, pivots 180 and drives into a sprint after the "
                                        "carrier (ends facing dirs[(i+4)%8], chain run/sprint)."})


# ------------------------------------------------------------------ clash set (face-off, shoulder to shoulder)
BRACE = dict(pelvis=[0, 0, 6.6], lean=30, twist=-24, roll=6)


def clash_brace():
    fr = []
    steps = [(0.0, 0.0), (0.6, 0.0), (0.6, 0.6), (0.0, 0.6), (0.0, 0.0), (0.4, 0.2)]
    for f in range(6):
        sr, sl = steps[f]
        tremble = [0, 1, -1, 1, 0, -1][f]
        p = pose(pelvis=[0, 0.2 * tremble, 6.6 - 0.2 * abs(tremble)], lean=30 + 2 * tremble, twist=-24, roll=6 + 2 * tremble,
                 R=dict(foot=[-2.4, 3.0, A + sr], foot_pitch=40 if sr else 25),
                 L=dict(foot=[1.4, -2.8, A + sl], foot_pitch=20 if sl else 0),
                 armR=[30, 40, 100 - 6 * tremble], armL=[-30, 50, 80 + 6 * tremble])
        if f in (1, 4):
            p["dust"] = [[-3.4, 3.4, 1.4]]
        fr.append(p)
    write("clash_brace", fr, [110, 110, 110, 110, 110, 110], loop=True, events={},
          atlas={"note": "clash face-off (loop): driving shoulder-first into the opponent, feet churning, body "
                         "trembling. Pair two players facing each other.",
                 "partner": {"anim": "clash_brace", "offset_local_m": [0.85, 0.0], "facing": "opposite",
                             "start_on_frame": 0}})


def clash_win_shove():
    K = [
        (0, pose(**BRACE, R=dict(foot=[-2.4, 3.0, A], foot_pitch=25), L=dict(foot=[1.4, -2.8, A]),
                 armR=[30, 40, 100], armL=[-30, 50, 80]), "snap"),
        (1, pose(pelvis=[-0.6, 0, 6.2], lean=26, twist=-30, roll=4, squash=0.1, R=dict(foot=[-2.4, 3.0, A], foot_pitch=25),
                 L=dict(foot=[1.0, -2.8, A]), armR=[-20, 40, 120], armL=[-20, 40, 120]), "snap"),
        (2, pose(pelvis=[2.6, 0, 7.6], lean=34, twist=10, R=dict(foot=[-2.4, 3.0, A + 1.4], foot_pitch=50),
                 L=dict(foot=[3.4, -2.4, A]), armR=[85, 25, 5], armL=[85, 25, 5], speed=2), "out"),
        (3, pose(pelvis=[4.0, 0, 7.8], lean=28, twist=8, R=dict(foot=[5.4, 2.4, A + 1.0]),
                 L=dict(foot=[3.4, -2.4, A]), armR=[80, 25, 10], armL=[80, 25, 10], speed=1), "inout"),
        (5, pose(pelvis=[5.6, 0, 8.0], lean=16, R=dict(foot=[6.6, 2.4, A]), L=dict(foot=[5.4, -2.4, A + 1.2], foot_pitch=30),
                 armR=[-20, 30, 70], armL=[20, 30, 70]), "inout"),
        (7, pose(pelvis=[6.6, 0, 7.9], lean=12, R=dict(foot=[6.8, 2.4, A]), L=dict(foot=[6.8, -2.4, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 8)
    fr[2]["burst"] = [7.0, 0.0, 12.0, 6]
    fr[3]["burst"] = [8.0, 0.0, 12.0, 3]
    fr[2]["dust"] = [[-2.4, 3.0, 2.0], [1.0, -2.6, 1.6]]
    fr[2]["trail"] = 1
    rl = hand_off_pelvis(fr, axes=(0,))
    write("clash_win_shove", fr, [110, 70, 50, 70, 90, 100, 110, 140], loop=False, root_local_px=rl, holds=[7],
          events={"load": 1, "shove": 2, "through": 3},
          atlas={"note": "clash won: from clash_brace, sink (f1) and explode into a two-handed shove (f2, impact burst) "
                         "and drive through. Play clash_lose_knockback on the opponent from f2.",
                 "partner": {"anim": "clash_lose_knockback", "offset_local_m": [0.85, 0.0], "facing": "opposite",
                             "start_on_frame": 2}})


def clash_lose_knockback():
    K = [
        (0, pose(**BRACE, R=dict(foot=[-2.4, 3.0, A], foot_pitch=25), L=dict(foot=[1.4, -2.8, A]),
                 armR=[30, 40, 100], armL=[-30, 50, 80]), "snap"),
        (1, pose(pelvis=[-2.4, 0, 7.6], lean=-20, roll=10, R=dict(foot=[-2.4, 3.0, A]), L=dict(foot=[0.6, -2.6, A + 2.0], foot_pitch=-20),
                 armR=[80, 70, 20], armL=[90, 80, 20], speed=1), "out"),
        (2, pose(pelvis=[-5.2, 0.4, 7.4], lean=-26, roll=14, R=dict(foot=[-4.0, 3.2, A + 1.6], foot_pitch=-20),
                 L=dict(foot=[-6.6, -2.4, A]), armR=[120, 80, 20], armL=[60, 90, 20], speed=1), "inout"),
        (3, pose(pelvis=[-7.4, 0.6, 6.8], lean=-18, roll=6, R=dict(foot=[-9.2, 3.2, A]), L=dict(foot=[-6.6, -2.4, A + 1.4], foot_pitch=-20),
                 armR=[80, 90, 20], armL=[100, 70, 20]), "inout"),
        (4, pose(pelvis=[-8.6, 0.6, 6.0], lean=-6, roll=-6, squash=0.1, R=dict(foot=[-9.2, 3.2, A]), L=dict(foot=[-10.2, -2.4, A]),
                 armR=[40, 70, 40], armL=[50, 80, 40], dust=[[-10.0, 0.0, 2.2]]), "inout"),
        (6, pose(pelvis=[-8.8, 0.6, 6.4], lean=24, roll=-4, R=dict(foot=[-9.0, 3.2, A]), L=dict(foot=[-10.0, -2.4, A]),
                 armR=[5, 25, 40], armL=[0, 25, 40]), "inout"),
        (9, pose(pelvis=[-8.8, 0.6, 7.2], lean=18, R=dict(foot=[-9.0, 3.0, A]), L=dict(foot=[-9.6, -2.4, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    fr[1]["trail"] = 1
    fr[2]["trail"] = 2
    rl = hand_off_pelvis(fr)
    write("clash_lose_knockback", fr, [60, 60, 70, 80, 90, 100, 110, 120, 130, 150], loop=False, root_local_px=rl,
          holds=[9], events={"impact": 1, "stagger": 3, "stun_until": 7},
          row_mods={"E": {"roll_k": 1.4}, "W": {"roll_k": 1.4}},
          atlas={"note": "clash lost: blasted backwards out of clash_brace (f1, afterimages), staggers ~0.55 m back, "
                         "plants, recovers hunched. Play from the winner's f2."})


# ------------------------------------------------------------------ aerial duel (two one-actor moves)
def aerial_win():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (1, pose(pelvis=[0.2, 0, 6.2], lean=18, squash=0.18, R=dict(foot=[0.4, 2.3, A]), L=dict(foot=[0.6, -2.3, A]),
                 armR=[-40, 30, 70], armL=[-40, 30, 70]), "snap"),
        (3, pose(pelvis=[0.4, 0, 12.4], lean=-10, R=dict(foot=[-0.4, 2.0, A + 4.4], foot_pitch=45),
                 L=dict(foot=[0.8, -2.0, A + 6.0], foot_pitch=20, knee=[1, 0, 0.4]), armR=[40, 60, 70], armL=[100, 80, 40]), "out"),
        (4, pose(pelvis=[0.6, 0, 13.4], lean=-20, R=dict(foot=[-1.2, 2.0, A + 5.2], foot_pitch=55, knee=[1, 0, -0.4]),
                 L=dict(foot=[0.4, -2.0, A + 6.4], foot_pitch=30, knee=[1, 0, 0.4]), armR=[60, 70, 50], armL=[110, 95, 20]), "snap"),
        (5, pose(pelvis=[0.8, 0, 13.2], lean=16, R=dict(foot=[-0.6, 2.0, A + 4.6], foot_pitch=45),
                 L=dict(foot=[0.6, -2.0, A + 5.8], foot_pitch=20), armR=[-30, 50, 30], armL=[90, 100, 20]), "out"),
        (6, pose(pelvis=[1.0, 0, 11.0], lean=24, R=dict(foot=[0.4, 2.0, A + 2.6], foot_pitch=30),
                 L=dict(foot=[0.8, -2.0, A + 3.0], foot_pitch=30), armR=[-50, 40, 40], armL=[30, 60, 40]), "in"),
        (7, pose(pelvis=[1.2, 0, 6.6], lean=16, squash=0.16, R=dict(foot=[1.4, 2.4, A]), L=dict(foot=[1.4, -2.4, A]),
                 armR=[-20, 35, 60], armL=[-20, 35, 60], dust=[[1.4, 0.0, 2.2]]), "out"),
        (9, pose(pelvis=[1.2, 0, 7.8], lean=8, R=dict(foot=[1.6, 2.2, A]), L=dict(foot=[1.2, -2.2, A]),
                 armR=[0, 20, 40], armL=[0, 20, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    c = 5
    h = R.skeleton(fr[c], 0.0)["head"]
    tgt = [h[0] + 4.6, h[1], max(0.0, h[2] - 2.0)]
    for f in range(10):
        if f <= c:
            k = c - f
            fr[f]["ball"] = [round(tgt[0] + 3.6 * k, 2), round(tgt[1], 2), round(tgt[2] + 0.9 * k - 0.05 * k * k, 2)]
        else:
            fr[f].pop("ball", None)
    fr[c]["burst"] = [tgt[0] - 1.0, tgt[1], tgt[2] + 3, 4]
    write("aerial_win", fr, [80, 100, 70, 70, 90, 60, 80, 90, 100, 120], loop=False, cheat=True, ball_solve=True,
          ball_hidden_allow={"N": 3}, holds=[9],
          events={"crouch": 1, "takeoff": 2, "bump": 4, "head_contact": c, "release": c, "land": 7},
          launch={"speed_mps": 15, "elev_deg": -8, "clearance": {"speed_mps": 17, "elev_deg": 45}},
          atlas={"note": "aerial duel WON: big leap, the left arm/shoulder rides the opponent (f4), the forehead meets "
                         "the ball above it (f5, small burst). Play aerial_lose on the opponent at the same moment, "
                         "0.6 m to this player's left, same facing.",
                 "partner": {"anim": "aerial_lose", "offset_local_m": [0.0, -0.6], "facing": "same",
                             "start_on_frame": 0}, "ball_owner": "anim until release"})


def aerial_lose():
    K = [
        (0, pose(pelvis=[0, 0, 7.8], lean=10, R=dict(foot=[0.4, 2.2, A]), L=dict(foot=[0.4, -2.2, A]),
                 armR=[-10, 25, 50], armL=[10, 25, 50]), "inout"),
        (1, pose(pelvis=[0.2, 0, 6.4], lean=18, squash=0.16, R=dict(foot=[0.4, 2.3, A]), L=dict(foot=[0.6, -2.3, A]),
                 armR=[-40, 30, 70], armL=[-40, 30, 70]), "snap"),
        (3, pose(pelvis=[0.4, 0, 10.8], lean=-8, R=dict(foot=[-0.2, 2.0, A + 3.4], foot_pitch=45),
                 L=dict(foot=[0.2, -2.0, A + 3.0], foot_pitch=40), armR=[90, 60, 40], armL=[60, 50, 60]), "out"),
        (4, pose(pelvis=[0.4, -0.8, 11.0], lean=-4, roll=-24, R=dict(foot=[0.0, 1.0, A + 3.6], foot_pitch=40),
                 L=dict(foot=[0.2, -3.0, A + 2.6], foot_pitch=30), armR=[110, 80, 30], armL=[40, 90, 30]), "snap"),
        (5, pose(pelvis=[0.2, -2.0, 9.4], lean=-10, roll=-30, R=dict(foot=[0.2, 0.2, A + 2.8], foot_pitch=30),
                 L=dict(foot=[0.0, -4.2, A + 1.4], foot_pitch=20), armR=[120, 90, 20], armL=[30, 100, 20]), "in"),
        (6, pose(pelvis=[0.0, -3.0, 6.2], lean=6, roll=-20, squash=0.14, R=dict(foot=[0.2, -0.6, A + 1.2], foot_pitch=30),
                 L=dict(foot=[-0.2, -5.4, A]), armR=[60, 90, 30], armL=[0, 80, 30], dust=[[0.0, -5.4, 2.0]]), "out"),
        (7, pose(pelvis=[-0.2, -3.8, 6.6], lean=14, roll=-8, R=dict(foot=[0.0, -1.8, A]), L=dict(foot=[-0.4, -6.2, A + 1.0], foot_pitch=30),
                 armR=[20, 60, 40], armL=[-10, 70, 40]), "inout"),
        (9, pose(pelvis=[-0.2, -4.2, 7.4], lean=14, R=dict(foot=[0.0, -2.0, A]), L=dict(foot=[-0.2, -6.4, A]),
                 armR=[0, 25, 40], armL=[0, 25, 40]), "hold"),
    ]
    fr = interpolate(K, 10)
    rl = hand_off_pelvis(fr, axes=(1,))
    write("aerial_lose", fr, [80, 100, 70, 70, 60, 70, 80, 100, 110, 130], loop=False, cheat=True, root_local_px=rl,
          holds=[9], events={"crouch": 1, "takeoff": 2, "bumped": 4, "land": 6, "stun_until": 8},
          row_mods={"E": {"roll_k": 1.3}, "W": {"roll_k": 1.3}},
          atlas={"note": "aerial duel LOST: jumps lower, gets shouldered off the ball (f4) and knocked to its left, "
                         "lands off balance (f6) and staggers 0.26 m sideways. Play alongside aerial_win.",
                 "partner": {"anim": "aerial_win", "offset_local_m": [0.0, 0.6], "facing": "same", "start_on_frame": 0}})


# ------------------------------------------------------------------ keeper air denial (flying save with afterimages)
def gk_air_denial():
    fr, rl, c = dive(True, "parry")
    for f in (3, 4):
        fr[f]["trail"] = 2
    fr[5]["trail"] = 1
    for f in (2, 3, 4):
        fr[f]["speed"] = 2
    w = R.skeleton(fr[c], 0.0)["armR"]["wr"]
    fr[c]["burst"] = [round(w[0] + 0.6, 2), round(w[1] + 0.8, 2), round(w[2], 2), 7]
    fr[c + 1]["burst"] = [round(w[0] + 0.6, 2), round(w[1] + 2.4, 2), round(w[2] + 1, 2), 4]
    ms = [70, 70, 50, 40, 40, 60, 90, 60, 90, 100, 110, 140]
    meta = dict(loop=False, ball_solve=True, solver_no_mirror=True, ball_hidden_allow={"N": 3}, cheat="side",
                holds=[11], events={"push": 2, "hand_contact": c, "release": c, "land": 7},
                launch={"speed_mps": 11, "elev_deg": 20, "direction": "palmed up and wide (away from goal)"})
    note = ("flying save: explosive push, flies flat with afterimages and speed lines (f3-4), top glove slaps the "
            "ball away at full stretch with an impact burst (f5), lands on the side. Chain %s.")
    write("gk_air_denial_R", fr, ms, root_local_px=rl,
          atlas={"note": "to the keeper's RIGHT. " + note % "gk_get_up_R", "chain": "gk_get_up_R",
                 "ball_owner": "anim until release"}, **meta)
    write("gk_air_denial_L", [mirror(p) for p in fr], ms, root_local_px=[[a, -b] for a, b in rl],
          atlas={"note": "to the keeper's LEFT. " + note % "gk_get_up_L", "chain": "gk_get_up_L",
                 "ball_owner": "anim until release"}, **meta)


# ------------------------------------------------------------------ keeper rush out (loop)
def gk_rush_out():
    n = 10
    fr = gait(n, 4.6, 3, 4.4, 8.0, 20, 30, 60, bob=0.9, sq=0.06, arm_abd=55, twist=6, push_pitch=40)
    for p in fr:
        p["armR"][1] = 60
        p["armL"][1] = 60
    gloves(fr)
    write("gk_rush_out", fr, [65] * n, loop=True, cycle="distance", body_travel_px_per_frame=4.6, events={},
          atlas={"note": "keeper charging off the line (loop): low, big strides, gloves spread wide to make "
                         "himself big. Chain gk_smother / gk_star_block at the attacker."})


if __name__ == "__main__":
    for fn in (chase_recover, clash_brace, clash_win_shove, clash_lose_knockback, aerial_win, aerial_lose,
               gk_air_denial, gk_rush_out):
        fn()
    print("batch K moves written:", " ".join(MOVES))
