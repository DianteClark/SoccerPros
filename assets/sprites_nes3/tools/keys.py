"""Authoring helpers for NES3 moves: key-pose interpolation, gait cycles, mirroring.

A pose is a dict (see moves/*.json). Numeric fields (and lists of numbers, nested dicts) are interpolated;
everything else (front, ghosts, dust ...) is taken from the earlier key unless the key says otherwise.
"""
import copy
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANKLE = 1.0

EASE = {
    "linear": lambda t: t,
    "in": lambda t: t * t,
    "out": lambda t: 1 - (1 - t) * (1 - t),
    "inout": lambda t: t * t * (3 - 2 * t),
    "snap": lambda t: 1 - (1 - t) ** 3,       # fast start, soft landing (strikes)
    "hold": lambda t: 0.0,
}

BASE = dict(pelvis=[0, 0, 7.9], lean=0, twist=0, roll=0, squash=0.0, yaw=0,
            R=dict(foot=[0.3, 2.0, ANKLE]), L=dict(foot=[0.3, -2.0, ANKLE]),
            armR=[0, 14, 20], armL=[0, 14, 20])


def pose(**k):
    p = copy.deepcopy(BASE)
    for key, v in k.items():
        if isinstance(v, dict) and isinstance(p.get(key), dict):
            q = dict(p[key])
            q.update(v)
            p[key] = q
        else:
            p[key] = v
    return p


def lerp(a, b, t):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return a + (b - a) * t
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b) and all(
            isinstance(x, (int, float)) for x in a + b):
        return [x + (y - x) * t for x, y in zip(a, b)]
    if isinstance(a, dict) and isinstance(b, dict):
        out = dict(a)
        for k in b:
            out[k] = lerp(a[k], b[k], t) if k in a else (b[k] if t >= 0.5 else out.get(k))
        return out
    return a if t < 1.0 else b


INTERP_SKIP = {"front", "ghosts", "dust", "stars", "speed", "ball_front", "prop", "gloves", "glint", "burst", "trail", "head_flip", "aura_trail", "aura_flare", "eyes", "crackle", "ring", "vanish"}


def interpolate(keys, n):
    """keys: list of (frame, pose, ease_to_next). Returns n poses."""
    keys = sorted(keys, key=lambda k: k[0])
    out = []
    for f in range(n):
        prev = max([k for k in keys if k[0] <= f], key=lambda k: k[0])
        nxt = [k for k in keys if k[0] > f]
        if not nxt or prev[0] == f:
            p = copy.deepcopy(prev[1])
        else:
            nx = min(nxt, key=lambda k: k[0])
            t = (f - prev[0]) / (nx[0] - prev[0])
            t = EASE[prev[2] if len(prev) > 2 else "inout"](t)
            p = {}
            for k in set(prev[1]) | set(nx[1]):
                if k in INTERP_SKIP:
                    if k in prev[1]:
                        p[k] = copy.deepcopy(prev[1][k])
                    continue
                if k in prev[1] and k in nx[1]:
                    p[k] = lerp(prev[1][k], nx[1][k], t)
                else:
                    p[k] = copy.deepcopy(prev[1].get(k, nx[1].get(k)))
        out.append(p)
    return out


def mirror(p):
    """left/right mirror of a pose (swap legs/arms, negate y, twist, roll, yaw)."""
    q = copy.deepcopy(p)
    q["R"], q["L"] = copy.deepcopy(p["L"]), copy.deepcopy(p["R"])
    for k in ("R", "L"):
        q[k]["foot"] = [q[k]["foot"][0], -q[k]["foot"][1], q[k]["foot"][2]]
        if "knee" in q[k]:
            q[k]["knee"] = [q[k]["knee"][0], -q[k]["knee"][1], q[k]["knee"][2]]
        if "foot_yaw" in q[k]:
            q[k]["foot_yaw"] = -q[k]["foot_yaw"]
    q["armR"], q["armL"] = list(p["armL"]), list(p["armR"])
    for k in ("twist", "roll", "yaw"):
        if k in q:
            q[k] = -q[k]
    if "ball" in q and q["ball"]:
        q["ball"] = [q["ball"][0], -q["ball"][1], q["ball"][2]]
    if "front" in q:
        q["front"] = [{"legR": "legL", "legL": "legR", "armR": "armL", "armL": "armR"}[x] for x in q["front"]]
    for k in ("dust",):
        if k in q:
            q[k] = [[a, -b, r] for a, b, r in q[k]]
    if q.get("burst"):
        q["burst"] = [q["burst"][0], -q["burst"][1]] + list(q["burst"][2:])
    if q.get("ring"):
        q["ring"] = [q["ring"][0], -q["ring"][1]] + list(q["ring"][2:])
    if q.get("prop"):
        q["prop"] = dict(q["prop"], hand={"R": "L", "L": "R"}[q["prop"].get("hand", "R")],
                         side=-q["prop"].get("side", 1))
    if "ghosts" in q:
        for g in q["ghosts"]:
            g["foot"] = [g["foot"][0], -g["foot"][1], g["foot"][2]]
    return q


def smooth(t):
    return t * t * (3 - 2 * t)


def gait(n, d, stance, lift, pel_z, lean, arm_amp, elbow, axis="x", hip_y=2.0, bob=0.6, sq=0.0,
         arm_abd=14, twist=8, contact_pitch=-8, push_pitch=30, swing_reach=1.0, cross=0.0):
    """Distance-driven locomotion cycle with exact foot planting.

    n frames, body travel d px per frame along +axis (x = forward, y = sideways right; negative d = backwards),
    `stance` planted frames per foot. Planted feet move exactly -d per frame (no sliding)."""
    frames = []
    S = stance
    x0 = (S - 1) * d / 2.0
    for f in range(n):
        p = pose()
        for side, sgn, off in (("R", 1, 0), ("L", -1, n // 2)):
            k = (f + off) % n
            if k < S:
                a = x0 - k * d
                z = ANKLE
                pitch = contact_pitch if k == 0 else (push_pitch if k == S - 1 and S > 1 else 0)
            else:
                u = (k - S + 1) / (n - S + 1)
                a0 = x0 - (S - 1) * d
                a = a0 + (x0 - a0) * smooth(u) * swing_reach + (x0 - a0) * (1 - swing_reach) * u
                z = ANKLE + lift * math.sin(math.pi * u) * (1.0 if axis == "x" else 0.6)
                pitch = push_pitch * (1 - u) + contact_pitch * u
                if d < 0:
                    pitch = -pitch * 0.3
            if axis == "x":
                foot = [a, sgn * hip_y + (-sgn * cross if k >= S else 0), z]
            else:  # sideways shuffle: feet stay apart, move along y
                foot = [0.4, sgn * (hip_y + 0.6) + a, z]
            p[side] = dict(foot=[round(v, 3) for v in foot], foot_pitch=round(pitch, 1))
        ph = 2 * math.pi * f / n
        p["pelvis"] = [0, 0, round(pel_z - bob * (0.5 + 0.5 * math.cos(2 * ph)), 3)]
        if sq:
            p["squash"] = round(sq * max(0, math.cos(2 * ph)), 3)
        p["lean"] = lean
        a = -math.cos(ph + math.pi / n)
        p["twist"] = round(-twist * a, 2)
        p["armR"] = [round(-arm_amp * a - 4, 1), arm_abd, elbow]
        p["armL"] = [round(arm_amp * a - 4, 1), arm_abd, elbow]
        frames.append(p)
    return frames


def write(name, frames, durations, **meta):
    d = dict(name=name, durations=durations, **meta)
    d["frames"] = frames
    with open(os.path.join(ROOT, "moves", name + ".json"), "w") as f:
        json.dump(d, f, indent=1)
    return d
