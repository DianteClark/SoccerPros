#!/usr/bin/env python3
"""Per-move hitboxes for collisions -> ../hitboxes.json (one global table).

    python3 hitbox.py            (after build3.py; reads each move's atlas.json, body.png and .qa_meta.json)

Coordinates are SPRITE PIXELS relative to the move's origin (the ground point under the player), x right, y down
(screen), as drawn at 1x; the game draws at 2x. Conversions: ground x: m = px / 16; ground y (depth): m = px / 12;
heights (screen-up from the origin when the point is on/above the player): m = px / 16 (1 sprite px = 1/16 m up).
Per frame (rows E,SE,S,SW,W,NW,N,NE):
  box  [x0, y0, x1, y1]   opaque body bounding box (hair/headband/pattern overlays included in the body silhouette
                         as they never stick out more than 1 px)
  head [x, y]             head centre
  toe  [[xR, yR], [xL, yL]] right / left toe (contact point for kicks)
  hand [[xR, yR], [xL, yL]] right / left wrist (glove centre for keepers)
Per move summary (metres): head_height_m (max, standing ~1.1), foot_reach_m (max toe distance from the origin,
horizontal, E/W rows), contact_point[event][dir] = [x, y, dist_px] of the toe/head/glove that touches the ball
(dist = ball centre to that point at 1x; all <= 5.1 px), body_half_width_m (max half width of the box on the E/W rows), airborne_frames (frames where
both toes are clearly off the ground).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIRS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]


def move(name):
    at = json.load(open(os.path.join(ROOT, name, "atlas.json")))
    meta = json.load(open(os.path.join(ROOT, name, ".qa_meta.json")))
    body = np.array(Image.open(os.path.join(ROOT, name, "body.png")).convert("RGBA"))[:, :, 3] > 0
    fw, fh, n = at["frame_w"], at["frame_h"], at["frames"]
    x0b, y0b = meta["bbox"][:2]
    if len(meta["toes"]["E"][0]) < 5:      # old-format sidecar: recompute the rig points in memory (nothing written)
        import build3
        data = build3.render(build3.load_move(name))
        data.pop("_solved", None)
        meta = {"toes": {d: [[list(map(int, fr["toes"][k])) for k in ("legR", "legL", "head", "wrR", "wrL")]
                             for fr in data[d]] for d in DIRS}}
    out = {"frames": n, "dirs": {}}
    heads, reach, halfw, air = [], [], [], set()
    for r, d in enumerate(DIRS):
        ox, oy = at["origin"][d]
        rows = []
        for f in range(n):
            cell = body[r * fh:(r + 1) * fh, f * fw:(f + 1) * fw]
            ys, xs = np.nonzero(cell)
            box = [int(xs.min() - ox), int(ys.min() - oy), int(xs.max() + 1 - ox), int(ys.max() + 1 - oy)] if len(ys) else None
            t = meta["toes"][d][f]
            rel = lambda p: [int(p[0] - x0b - ox), int(p[1] - y0b - oy)]  # noqa: E731
            fr = {"box": box, "toe": [rel(t[0]), rel(t[1])]}
            if len(t) >= 5:
                fr["head"] = rel(t[2])
                fr["hand"] = [rel(t[3]), rel(t[4])]
                heads.append(-fr["head"][1])
            rows.append(fr)
            if d in ("E", "W"):
                reach.append(max(abs(fr["toe"][0][0]), abs(fr["toe"][1][0])))
                if box:
                    halfw.append(max(abs(box[0]), abs(box[2])))
            if min(-fr["toe"][0][1], -fr["toe"][1][1]) > 3:
                air.add(f)
        out["dirs"][d] = rows
    out["head_height_m"] = round(max(heads) / 16.0, 2) if heads else None
    out["foot_reach_m"] = round(max(reach) / 16.0, 2) if reach else None
    out["body_half_width_m"] = round(max(halfw) / 16.0, 2) if halfw else None
    out["airborne_frames"] = sorted(air)
    ev = at.get("events", {})
    out["contact"] = {k: v for k, v in ev.items() if k in ("contact", "head_contact", "hand_contact", "block_contact",
                                                         "heel_contact", "thigh_contact", "chest_contact", "touch_R",
                                                         "touch_L", "release")}
    # the body point that actually touches the ball on each contact frame (nearest toe / head / glove to the ball
    # centre; on mirrored rows that is the LEFT foot even for touch_R) - batch U
    KIND = {"contact": "toe", "touch_R": "toe", "touch_L": "toe", "receive_R": "toe", "receive_L": "toe",
            "heel_contact": "toe", "thigh_contact": "toe", "chest_contact": "head", "head_contact": "head",
            "hand_contact": "hand", "block_contact": "toe"}
    if "ball" in at:
        out["contact_point"] = {}
        for k, v in out["contact"].items():
            if k not in KIND:
                continue
            fs = v if isinstance(v, list) else [v]
            per = {}
            for d in DIRS:
                pts = []
                for f in fs:
                    b, fr = (at["ball"][d][f] if f < n else None), out["dirs"][d][f]
                    if b is None or KIND[k] not in ("toe", "head", "hand") or (KIND[k] != "toe" and KIND[k] not in fr):
                        pts.append(None)
                        continue
                    cand = [fr["head"]] if KIND[k] == "head" else fr[KIND[k]]
                    bc = (b[0], b[1] - b[2] - 2)
                    best = min(cand, key=lambda q: (q[0] - bc[0]) ** 2 + (q[1] - bc[1]) ** 2)
                    pts.append([best[0], best[1], round(((best[0] - bc[0]) ** 2 + (best[1] - bc[1]) ** 2) ** 0.5, 1)])
                per[d] = pts
            out["contact_point"][k] = per
    if "ball" in at:
        out["contact_ball"] = {}
        for k, v in out["contact"].items():
            fs = v if isinstance(v, list) else [v]
            out["contact_ball"][k] = {d: [at["ball"][d][f] if f < n else None for f in fs] for d in DIRS}
    return out


def main():
    names = sys.argv[1:] or sorted(n[:-5] for n in os.listdir(os.path.join(ROOT, "moves")) if n.endswith(".json"))
    table = {"note": __doc__.split("Coordinates", 1)[1].strip(), "moves": {}}
    for nm in names:
        if os.path.exists(os.path.join(ROOT, nm, "atlas.json")):
            table["moves"][nm] = move(nm)
    json.dump(table, open(os.path.join(ROOT, "hitboxes.json"), "w"), separators=(",", ":"))
    print("hitboxes.json:", len(table["moves"]), "moves")


if __name__ == "__main__":
    main()
