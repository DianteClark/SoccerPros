#!/usr/bin/env python3
"""Batch T: per-build Ego signature moves (glow on the batch-P tint layers).

    python3 author_t.py && python3 build3.py <moves> && python3 qa3.py && python3 hitbox.py
"""
import copy
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys import pose, gait, write, ANKLE as A, ROOT  # noqa: E402
from author_l import interpolate  # noqa: E402
from author_e import gloves, READY_ARMS  # noqa: E402
from author_h import retarget_x  # noqa: E402
import author_c as C  # noqa: E402
import rig3 as R  # noqa: E402

MOVES = []
STAND = dict(R=dict(foot=[0.4, 2.4, A]), L=dict(foot=[0.4, -2.4, A]))


def W(name, *a, **k):
    MOVES.append(name)
    return write(name, *a, **k)


def toe(p, leg="legR"):
    return R.skeleton(p, 0.0)[leg]["toe"]


def load(name):
    return copy.deepcopy(json.load(open(os.path.join(ROOT, "moves", name + ".json"))))


# ------------------------------------------------------------------ 1. Poacher
def predator_snap():
    mv = load("run")
    fr = mv["frames"]
    for f, p in enumerate(fr):
        p["lean"] = p.get("lean", 0) + [0, 10, 18, 18, 10, 4, 0, 0][f]
        p["pelvis"][2] -= [0, 0.6, 1.2, 1.2, 0.6, 0.2, 0, 0][f]
        if f in (2, 3):
            p["eyes"] = 2
            p["crackle"] = 4
            p["armR"], p["armL"] = [-50, 30, 60], [-50, 30, 60]
        if f in (4, 5):
            p["armR"], p["armL"] = [40, 60, 30], [-30, 70, 30]
            p["eyes"] = 1
            p["aura_flare"] = 1
    fr[2]["glint"] = 2
    W("predator_snap", fr, mv["durations"], loop=False, cycle="distance",
      body_travel_px_per_frame=mv["body_travel_px_per_frame"], events={"crouch": 1, "flash": 2, "finish_pose": 4},
      atlas={"note": "Poacher ego (~0.5 s while running): exactly the run legs (stride_m as run); the body drops into a "
                     "predator crouch, eyes flash with a glint and sparks (f2-3), then snaps open into a one-touch "
                     "finishing shape (f4-5). Play once over a run cycle, chain run / a shot."})


# ------------------------------------------------------------------ 2. Playmaker
def tiki_one_two():
    P = C.PLANT
    K = [
        (0, pose(pelvis=[-0.6, 0, 7.9], lean=10, R=dict(foot=[-1.8, 2.2, A + 1.0], foot_pitch=30), L=dict(foot=[1.0, -2.2, A]),
                 armR=[-20, 20, 60], armL=[20, 20, 60]), "inout"),
        (1, pose(pelvis=[-0.2, 0, 7.5], lean=10, squash=0.08, R=dict(foot=[-2.6, 2.6, A + 1.6], foot_pitch=20, foot_yaw=-40),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[-30, 30, 50], armL=[120, 40, 10]), "snap"),
        (2, pose(pelvis=[0.4, 0, 7.4], lean=8, twist=6, R=dict(foot=[2.6, 1.6, A + 0.6], foot_yaw=-75),
                 L=dict(foot=[P[0] - 0.6, P[1], A]), armR=[15, 40, 40], armL=[125, 50, 5]), "out"),
        (3, pose(pelvis=[1.4, 0, 7.8], lean=14, R=dict(foot=[3.0, 2.0, A + 0.6]), L=dict(foot=[P[0] + 0.4, P[1], A + 1.2], foot_pitch=30),
                 armR=[0, 30, 50], armL=[150, 30, 5]), "inout"),
        (5, pose(pelvis=[4.4, 0, 8.3], lean=22, R=dict(foot=[6.4, 2.0, A]), L=dict(foot=[2.6, -2.2, A + 2.0], foot_pitch=45),
                 armR=[-55, 20, 85], armL=[55, 20, 85], speed=2), "inout"),
        (7, pose(pelvis=[8.2, 0, 8.4], lean=22, R=dict(foot=[6.4, 2.0, A + 2.2], foot_pitch=45), L=dict(foot=[10.2, -2.2, A]),
                 armR=[55, 20, 85], armL=[-55, 20, 85], speed=2), "hold"),
    ]
    fr = interpolate(K, 8)
    c = 2
    t = toe(fr[c])
    b = [round(t[0] + 0.6, 2), round(t[1] - 1.8, 2), 0.0]
    for f in range(8):
        if f <= c:
            fr[f]["ball"] = list(b)
        else:
            fr[f].pop("ball", None)
        fr[f]["eyes"] = 1
    for f in (3, 4, 5, 6, 7):
        fr[f]["aura_trail"] = 2
    fr[1]["glint"] = 2
    rl = retarget_x(fr, [0.0] * 8)
    W("tiki_one_two", fr, [70, 80, 50, 70, 70, 70, 70, 80], loop=False, cheat=True, ball_solve=True,
      ball_hidden_allow={"N": 3}, root_local_px=rl,
      events={"call": 1, "contact": c, "release": c, "go": 3},
      launch={"speed_mps": 13, "elev_deg": 0, "note": "wall pass to the team-mate the left arm points at"},
      atlas={"note": "Playmaker ego (~0.6 s): points and calls to a team-mate with the left arm (f1 glint), plays the "
                     "inside-foot wall pass (f2) and darts away for the return with an aura ribbon of afterimages "
                     "(f3-7, ~0.5 m root motion). Chain sprint / first_touch for the return.",
             "ball_owner": "anim until release"})


# ------------------------------------------------------------------ 3. Box-to-Box (loop)
def engine_surge():
    n = 10
    fr = gait(n, 5.4, 2, 5.4, 8.2, 32, 80, 95, bob=1.2, sq=0.1, twist=14, push_pitch=45)
    for f, p in enumerate(fr):
        p["speed"] = 2
        p["eyes"] = 1
        if f % 5 == 0:                            # exhaust puffs behind on each push-off
            p["dust"] = [[-6.0, 1.2, 1.6], [-8.0, -0.4, 1.2]]
        if f % 5 == 1:
            p["dust"] = [[-9.0, 1.0, 2.0]]
        if f % 2 == 0:
            p["crackle"] = 2
    W("engine_surge", fr, [60] * n, loop=True, cycle="distance", body_travel_px_per_frame=5.4, events={"push": [0, 5]},
      atlas={"note": "Box-to-Box ego (loop): head-down steam-train sprint, big pumping arms, exhaust puffs of dust "
                     "behind each push-off (fx.png), eyes and sparks on the tint layers. stride_m like sprint."})


# ------------------------------------------------------------------ 4. Destroyer
def hunter_lunge():
    mv = load("ego_steal")
    fr = mv["frames"]
    for f, p in enumerate(fr):
        p["pelvis"][2] -= 0.8 if 1 <= f <= 5 else 0.3
        p["lean"] = p.get("lean", 0) + 8
        p["eyes"] = 2
        if 1 <= f <= 4:
            p["aura_flare"] = 2
            p["crackle"] = 3
    fr[4]["burst"] = [fr[4]["ball"][0], fr[4]["ball"][1], 2.0, 6]
    W("hunter_lunge", fr, mv["durations"], loop=False, cheat=True, ball_solve=True, ball_hidden_allow={"N": 3},
      root_local_px=mv["root_local_px"], holds=mv.get("holds", []),
      events={"stalk": 1, "lunge": 2, "contact": 4, "steal_window": [2, 5], "control": 8},
      atlas={"note": "Destroyer ego: an even lower, predatory press - stalks (f1), long lunge with a flaring aura "
                     "(f2-3), the toe snatches the ball (f4, big burst), drags it to his feet (f8).",
             "partner": {"anim": "tackled", "offset_local_m": [1.1, 0.0], "facing": "opposite", "start_on_frame": 4},
             "ball_owner": "anim (ends at the defender's feet)"})


# ------------------------------------------------------------------ 5. Overlapper
def overlap_whip():
    mv = load("cross")
    fr = mv["frames"]
    for f, p in enumerate(fr):
        p["eyes"] = 1
        if f <= 2:
            p["aura_trail"] = 2
            p["speed"] = 2
    c = mv["events"]["contact"]
    for f in (c, c + 1, c + 2):
        if f < len(fr):
            fr[f]["trail"] = 2
    fr[c]["burst"] = [fr[c]["ball"][0], fr[c]["ball"][1], 2.0, 5]
    fr[c]["crackle"] = 4
    W("overlap_whip", fr, mv["durations"], loop=False, cheat=mv.get("cheat", True), ball_solve=True,
      ball_hidden_allow=mv.get("ball_hidden_allow", {"N": 3}), events=mv["events"],
      launch={"speed_mps": 25, "elev_deg": 16, "curl": "whipped, inswinging", "trail": "whip"},
      atlas={"note": "Overlapper ego: arrives at full sprint with an aura trail (f0-2), whips the cross (contact as "
                     "`cross`) with a burst, the leg leaving a whip-trail of afterimages (fx.png). launch.trail = "
                     "'whip': draw a curved light streak behind the engine's ball.", "ball_owner": "anim until release"})


# ------------------------------------------------------------------ 6. GK Commander
def commander_roar():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (1, pose(pelvis=[0, 0, 6.6], lean=22, squash=0.08, R=dict(foot=[0.4, 3.2, A]), L=dict(foot=[0.4, -3.2, A]),
                 armR=[10, 40, 120], armL=[10, 40, 120]), "snap"),
        (2, pose(pelvis=[0, 0, 7.8], lean=-14, R=dict(foot=[0.4, 3.4, A]), L=dict(foot=[0.4, -3.4, A]),
                 armR=[165, 35, 10], armL=[165, 35, 10]), "out"),
        (3, pose(pelvis=[0, 0, 7.9], lean=-16, roll=2, R=dict(foot=[0.4, 3.4, A]), L=dict(foot=[0.4, -3.4, A]),
                 armR=[168, 38, 8], armL=[162, 32, 12]), "linear"),
        (4, pose(pelvis=[0, 0, 7.8], lean=-15, roll=-2, R=dict(foot=[0.4, 3.4, A]), L=dict(foot=[0.4, -3.4, A]),
                 armR=[162, 32, 12], armL=[168, 38, 8]), "linear"),
        (5, pose(pelvis=[0, 0, 7.9], lean=-16, roll=2, R=dict(foot=[0.4, 3.4, A]), L=dict(foot=[0.4, -3.4, A]),
                 armR=[168, 38, 8], armL=[162, 32, 12]), "hold"),
    ]
    fr = gloves(interpolate(K, 6))
    fr[2]["ring"] = [0, 0, 10]
    fr[3]["ring"] = [0, 0, 15]
    fr[4]["ring"] = [0, 0, 8]
    fr[5]["ring"] = [0, 0, 13]
    for f in range(1, 6):
        fr[f]["eyes"] = 2
        fr[f]["crackle"] = 3 if f > 1 else 1
    fr[2]["burst"] = [0, 0, 26, 6]
    fr[2]["dust"] = [[0, 4.0, 1.8], [0, -4.0, 1.8]]
    W("commander_roar", fr, [100, 120, 90, 120, 120, 120], loop=False, events={"coil": 1, "roar": 2, "loop_from": 3},
      atlas={"note": "GK Commander ego: coils, then both arms up roaring with a burst and expanding shockwave rings "
                     "(fx_tint_over), eyes blazing. Loop f3-5 (atlas.loop_from).", "loop_from": 3})


# ------------------------------------------------------------------ 7. GK Iron Wall
def fortress_set():
    K = [
        (0, pose(pelvis=[0, 0, 7.2], lean=14, R=dict(foot=[0.4, 2.6, A]), L=dict(foot=[0.4, -2.6, A]), **READY_ARMS), "inout"),
        (2, pose(pelvis=[0, 0, 7.6], lean=6, R=dict(foot=[0.4, 3.0, A + 1.2], foot_pitch=20), L=dict(foot=[0.4, -3.0, A]),
                 armR=[60, 60, 40], armL=[60, 60, 40]), "in"),
        (3, pose(pelvis=[0, 0, 5.8], lean=16, squash=0.14, R=dict(foot=[0.4, 4.4, A]), L=dict(foot=[0.4, -4.4, A]),
                 armR=[40, 80, 30], armL=[40, 80, 30]), "out"),
        (5, pose(pelvis=[0, 0, 6.0], lean=14, R=dict(foot=[0.4, 4.4, A]), L=dict(foot=[0.4, -4.4, A]),
                 armR=[50, 75, 30], armL=[50, 75, 30]), "inout"),
        (7, pose(pelvis=[0, 0, 6.0], lean=14, R=dict(foot=[0.4, 4.4, A]), L=dict(foot=[0.4, -4.4, A]),
                 armR=[50, 76, 30], armL=[50, 76, 30]), "hold"),
    ]
    fr = gloves(interpolate(K, 8))
    fr[3]["dust"] = [[0, 4.6, 2.4], [0, -4.6, 2.4], [2, 0, 1.6]]
    fr[3]["burst"] = [0, 4.4, 2, 4]
    for f in range(3, 8):
        fr[f]["aura_flare"] = 1
        fr[f]["eyes"] = 1
    fr[3]["crackle"] = 6
    fr[4]["crackle"] = 3
    W("fortress_set", fr, [80, 80, 70, 90, 120, 140, 160, 300], loop=False, holds=[5, 6, 7],
      events={"stamp": 3, "set": 5},
      atlas={"note": "GK Iron Wall ego (~0.6 s): lifts a boot and STAMPS into a very wide, low base (f3: dust, burst, "
                     "cracks of energy) with the gloves spread, a steady stone-like aura outline from f3 (tint it grey "
                     "/ granite for the 'iron wall' look). Hold f7."})


# ------------------------------------------------------------------ 8. GK Sweeper (loop)
def sweeper_charge():
    mv = load("gk_rush_out")
    fr = mv["frames"]
    for f, p in enumerate(fr):
        p["lean"] = p.get("lean", 0) + 6
        p["speed"] = 2
        p["eyes"] = 2
        p["aura_trail"] = 2
        if f % 5 == 0:
            p["dust"] = [[-5.0, 1.0, 1.8]]
    W("sweeper_charge", fr, [60] * len(fr), loop=True, cycle="distance",
      body_travel_px_per_frame=mv["body_travel_px_per_frame"], events={},
      atlas={"note": "GK Sweeper ego (loop): the explosive rush off the line - gk_rush_out stride, lower lean, gloves "
                     "spread, aura afterimages, eyes, speed lines and dust."})


# ------------------------------------------------------------------ 9. GK Endurance (loop)
def endurance_breath():
    fr = []
    for f in range(8):
        ph = 2 * math.pi * f / 8
        p = pose(pelvis=[0, 0.5 * math.cos(ph), 7.2 + 0.8 * math.sin(ph)], lean=14 - 5 * math.sin(ph), roll=3 * math.cos(ph),
                 R=dict(foot=[0.4, 2.8, A]), L=dict(foot=[0.4, -2.8, A]),
                 armR=[45 + 8 * math.sin(ph), 30 + 10 * math.sin(ph), 70], armL=[45 + 8 * math.sin(ph), 30 + 10 * math.sin(ph), 70])
        p["eyes"] = 1
        p["aura_flare"] = 1 if f % 4 < 2 else 0
        fr.append(p)
    fr[3]["glint"] = 1
    W("endurance_breath", gloves(fr), [170] * 8, loop=True, events={"inhale": 0, "exhale": 4},
      atlas={"note": "GK Endurance ego (loop): calm set position, a slow deep breath (chest rises f0-3, falls f4-7), "
                     "steady glowing eyes and a gently pulsing aura. Pair with fx_weather/breath.png in the cold."})


# ------------------------------------------------------------------ UI build emblems (16x16, slot colours)
def emblems():
    from PIL import Image
    import numpy as np
    out = os.path.join(ROOT, "ui_builds")
    os.makedirs(out, exist_ok=True)
    SL = R.SLOTS
    J, JS, J2, OUTC = SL["jersey"], SL["jersey_s"], SL["jersey2"], SL["outline"]
    WHITE = (250, 250, 246)
    G = {  # 12x12 glyphs (# = jersey2 accent, w = white)
        "gk_iron": ["..########..", ".##########.", ".##w##w##w#.", ".##########.", ".#w##w##w##.", ".##########.",
                    ".##w##w##w#.", ".##########.", "..########..", "...######...", "....####....", "............"],
        "gk_endure": ["............", "...######...", "..#......#..", ".#..w..w..#.", ".#........#.", ".#.######.#.",
                      ".#........#.", "..#......#..", "...######...", "....#..#....", "...##..##...", "............"],
        "gk_sweeper": ["............", "..#.........", "..##........", "..###.......", "..####..www.", "..#####.....",
                       "..####..www.", "..###.......", "..##........", "..#.........", "............", "............"],
        "gk_commander": ["............", ".#...##...#.", ".##.####.##.", ".##########.", ".##########.", "..########..",
                         "..#w#w#w#...", "..########..", "............", "..w......w..", "...w....w...", "............"],
        "df_iron": ["............", ".##########.", ".#........#.", ".#.######.#.", ".#.#....#.#.", ".#.#.##.#.#.",
                    ".#.#.##.#.#.", ".#.#....#.#.", ".#.######.#.", ".#........#.", ".##########.", "............"],
        "df_ballplayer": ["............", "....####....", "...#w##w#...", "..##wwww##..", "..#w#ww#w#..", "..#ww##ww#..",
                          "..#w#ww#w#..", "..##wwww##..", "...#w##w#...", "....####....", "............", "............"],
        "df_wingback": ["............", "#...........", "##..........", "###.........", "####........", "##########..",
                        "##########..", "####........", "###.........", "##..........", "#...........", "............"],
        "mf_playmaker": ["............", "...####.....", "..#....#....", ".#..##..#...", ".#.#..#.#...", ".#..##..#...",
                         "..#....#.##.", "...####.#..#", "........#..#", ".........##.", "............", "............"],
        "mf_visionary": ["............", "............", "...######...", "..#......#..", ".#..####..#.", "#..#wwww#..#",
                         ".#..####..#.", "..#......#..", "...######...", "............", "............", "............"],
        "mf_box": ["............", "....##......", "...####.....", "..##..##....", ".##....##...", ".#......#...",
                   ".#..##..#.##", ".#.####.####", ".##....##..#", "..##..##....", "...####.....", "....##......"],
        "mf_destroyer": ["............", ".#........#.", ".##......##.", "..##....##..", "...##..##...", "....####....",
                         "....####....", "...##..##...", "..##....##..", ".##......##.", ".#........#.", "............"],
        "fw_poacher": ["............", ".....##.....", ".....##.....", "...######...", "..#..##..#..", ".##########.",
                       ".##########.", "..#..##..#..", "...######...", ".....##.....", ".....##.....", "............"],
        "fw_dribbler": ["............", "..##........", ".#..#.......", ".#..#.......", "..##.#......", ".....#......",
                        "......#.....", ".......#.##.", "........#..#", "........#..#", ".........##.", "............"],
        "fw_sniper": ["............", ".....#......", ".....#......", "...#####....", "..#..#..#...", ".####w####..",
                      "..#..#..#...", "...#####....", ".....#......", ".....#......", "............", "............"],
        "fw_speedster": ["............", "......###...", ".....###....", "....###.....", "...######...", "....####....",
                         "...###......", "..###.......", ".###........", "............", "............", "............"]}
    sheet = Image.new("RGBA", (16 * len(G), 16))
    meta = {}
    for i, (k, g) in enumerate(G.items()):
        a = np.zeros((16, 16, 4), np.uint8)
        # badge: rounded square in jersey colour, right column shaded, 1px outline
        for y in range(1, 15):
            for x in range(1, 15):
                if (x in (1, 14) and y in (1, 14)):
                    continue
                a[y, x] = (JS if x >= 13 or y >= 13 else J) + (255,)
        for y in range(16):
            for x in range(16):
                if a[y, x, 3] == 0 and any(0 <= y + dy < 16 and 0 <= x + dx < 16 and a[y + dy, x + dx, 3] and
                                           tuple(a[y + dy, x + dx, :3]) != tuple(OUTC) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    a[y, x] = tuple(OUTC) + (255,)
        for y, row in enumerate(g):
            for x, ch in enumerate(row):
                if ch == "#":
                    a[y + 2, x + 2] = tuple(J2) + (255,)
                elif ch == "w":
                    a[y + 2, x + 2] = WHITE + (255,)
        Image.fromarray(a).save(os.path.join(out, f"{k}.png"))
        sheet.paste(Image.fromarray(a), (16 * i, 0))
        meta[k] = {"file": f"{k}.png", "sheet_index": i}
    sheet.save(os.path.join(out, "builds_16.png"))
    json.dump({"note": "16x16 build emblems; badge = slot 'jersey'/'jersey_s', symbol = 'jersey2', outline + white are "
                       "final. Recolour with assets/sprites_nes3/slots.json like the players (or the team kit). "
                       "builds_16.png = all 15 in a row (sheet_index).", "size": 16, "builds": meta},
              open(os.path.join(out, "ui_builds.json"), "w"), indent=1)
    print("ui_builds:", len(G))


if __name__ == "__main__":
    for fn in (predator_snap, tiki_one_two, engine_surge, hunter_lunge, overlap_whip, commander_roar, fortress_set,
               sweeper_charge, endurance_breath):
        fn()
    emblems()
    print(len(MOVES), "batch T moves:", " ".join(MOVES))
