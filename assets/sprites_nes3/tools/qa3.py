#!/usr/bin/env python3
"""Automated QA for NES3 sheets. Writes ../qa_report.txt and exits 1 on hard failures.

Checks every frame of every direction, for the bare body and for every hair / headband / pattern combination:
  gap      a colour pixel touching transparency (silhouette outline must be closed)        HARD
  border   any pixel on the outer row/column of the frame (clipping risk)                   HARD
  stray    a colour pixel with no 4-neighbour of the same colour family (hands, boot tips
           and hair-spike tips are allowed)                                                 HARD if > 0
  sliver   1-px colour runs squeezed between two outline pixels (muddy cluster metric)      reported
  static   two consecutive frames with identical silhouette AND ball (dead frame), except
           frames listed in the move's 'holds' (intentional pauses)                         HARD
  contact  ball centre within 3.6 px of the touching toe (7 px of the head centre, 5 px of a glove) on contact/touch frames                     HARD
  slide    planted toe drift vs body travel on distance cycles (rows E, S, SE)             HARD if > 1.5 px (rounding + heel-toe roll)
  ball_hidden  ball fully covered by the body (when drawn behind it) 2+ frames in a row   HARD
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rig3 as R  # noqa: E402

RGB2ID = {tuple(v): i for i, v in enumerate(R.SLOTS.values())}
ALLOW_LONE = {"skin", "boots", "hair", "headband", "forearm", "sleeve", "gloves", "card", "flag"}


def slots(img):
    a = np.array(img)
    s = np.full(a.shape[:2], -1, int)
    for rgb, i in RGB2ID.items():
        s[np.all(a[:, :, :3] == rgb, axis=2) & (a[:, :, 3] == 255)] = i
    return s


def over(base, ov):
    o = base.copy()
    o[ov >= 0] = ov[ov >= 0]
    return o


def check_frame(s):
    H, W = s.shape
    f = s >= 0
    col = f & (s != R.OUT)
    pad = np.pad(f, 1)
    nb_empty = ~pad[:-2, 1:-1] | ~pad[2:, 1:-1] | ~pad[1:-1, :-2] | ~pad[1:-1, 2:]
    gap = int((col & nb_empty).sum())
    border = int(f[0, :].sum() + f[-1, :].sum() + f[:, 0].sum() + f[:, -1].sum())
    stray = 0
    sliver = 0
    for y in range(H):
        for x in range(W):
            v = s[y, x]
            if v < 0 or v == R.OUT:
                continue
            nb = [s[y + dy, x + dx] if 0 <= y + dy < H and 0 <= x + dx < W else -1
                  for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if not any(n >= 0 and R.FAM[n] == R.FAM[v] for n in nb) and R.FAM[v] not in ALLOW_LONE:
                stray += 1
            if (nb[0] == R.OUT and nb[1] == R.OUT) and (nb[2] == R.OUT and nb[3] == R.OUT):
                sliver += 1
    return gap, border, stray, sliver


def qa_move(name, lines):
    at = json.load(open(os.path.join(ROOT, name, "atlas.json")))
    meta = json.load(open(os.path.join(ROOT, name, ".qa_meta.json")))
    fw, fh, n = at["frame_w"], at["frame_h"], at["frames"]
    load = lambda k: slots(Image.open(os.path.join(ROOT, name, at["sheets"][k])).convert("RGBA"))  # noqa: E731
    body = load("body")
    layers = {k: load(k) for k in at["sheets"] if k != "body"}
    hard = 0
    holds = set(json.load(open(os.path.join(ROOT, "moves", name + ".json"))).get("holds", []))
    tot = dict(gap=0, border=0, stray=0, sliver=0, static=0, contact=0, slide=0, ball_hidden=0)
    combos = [("bald", None, None)] + [(h, None, None) for h in R.HAIRS] + [(h, "band", None) for h in R.HAIRS + ["bald"]] \
        + [(h, None, p) for p in R.PATTERNS for h in R.HAIRS + ["bald"]]
    for r, d in enumerate(R.DIRS):
        prev = None
        for c in range(n):
            box = (slice(r * fh, (r + 1) * fh), slice(c * fw, (c + 1) * fw))
            b = body[box]
            for h, band, pat in combos:
                s = b
                if h != "bald":
                    s = over(s, layers["hair_" + h][box])
                if band:
                    s = over(s, layers["headband_" + h][box])
                if pat:
                    p = layers[f"pattern_{pat}_{h}"][box]
                    m = (p >= 0) & np.isin(s, [R.ID["jersey"], R.ID["jersey_s"]])
                    s = s.copy()
                    s[m] = p[m]
                g, bo, st, sl = check_frame(s)
                tot["gap"] += g
                tot["border"] += bo
                tot["stray"] += st
                tot["sliver"] += sl
                if g or bo or st:
                    lines.append(f"  {name} {d} f{c} hair={h} band={bool(band)} pat={pat}: gap={g} border={bo} stray={st}")
            sil = b >= 0
            bl = at.get("ball", {}).get(d, [None] * n)[c] if "ball" in at else None
            sil = (sil.tobytes(), tuple(bl) if bl else None)
            if prev is not None and sil == prev and c not in holds:
                tot["static"] += 1
                lines.append(f"  {name} {d} f{c}: identical silhouette to f{c - 1}")
            prev = sil
    # ball contact
    ev = at.get("events", {})
    checks = []
    if "contact" in ev:
        checks.append((ev["contact"], None))  # either foot (mirrored rows use the left)
    if "head_contact" in ev:
        checks.append((ev["head_contact"], 2))
    for hf in ([ev["hand_contact"]] if isinstance(ev.get("hand_contact"), int) else ev.get("hand_contact", [])):
        checks.append((hf, "hands"))
    for k, leg in (("touch_R", None), ("receive_R", None), ("touch_L", None), ("receive_L", None)):  # mirrored rows swap feet
        for f in ev.get(k, []):
            checks.append((f, leg))
    if "ball" in at:
        x0, y0 = meta["bbox"][:2]
        ox, oy = at["origin"]["E"]
        for d in R.DIRS:
            for f, leg in checks:
                bl = at["ball"][d][f]
                if bl is None:
                    continue
                dist = 1e9
                for lg in ((0, 1) if leg is None else ((3, 4) if leg == "hands" else (leg,))):
                    toe = meta["toes"][d][f][lg]
                    tx, ty = toe[0] - x0 - ox, toe[1] - y0 - oy
                    dist = min(dist, ((bl[0] - tx) ** 2 + (bl[1] - bl[2] - 2 - ty) ** 2) ** 0.5)  # ball centre vs toe
                if dist > (7.0 if leg == 2 else (5.0 if leg == "hands" else 3.6)):  # head / gloves / toe
                    tot["contact"] += 1
                    lines.append(f"  {name} {d} f{f}: ball {dist:.1f}px from the toe")
    # foot slide on distance cycles: planted toe + body travel must stay constant (rows E and S)
    if at.get("cycle") == "distance":
        import math
        mv = json.load(open(os.path.join(ROOT, "moves", name + ".json")))
        tr = mv["body_travel_px_per_frame"]
        axis = mv.get("travel_axis", "x")
        for d in ("E", "S", "SE"):
            fa = math.radians(R.DIR_ANGLE[d])
            lx, ly = (tr, 0.0) if axis == "x" else (0.0, tr)
            wx, wy = lx * math.cos(fa) - ly * math.sin(fa), lx * math.sin(fa) + ly * math.cos(fa)
            sx, sy = wx, wy * 0.75
            n = len(mv["frames"])
            for leg, key in ((0, "R"), (1, "L")):
                planted = [f for f, p in enumerate(mv["frames"]) if abs(p[key]["foot"][2] - R.ANKLE_Z) < 0.05]
                for a in planted:
                    b = (a + 1) % n
                    if b not in planted or b == 0:
                        continue
                    ta, tb = meta["toes"][d][a][leg], meta["toes"][d][b][leg]
                    ex = (ta[0] + a * sx) - (tb[0] + b * sx)
                    ey = (ta[1] + a * sy) - (tb[1] + b * sy)
                    if abs(ex) > 1.51 or abs(ey) > 1.51:  # 1 px rounding + heel-to-toe roll
                        tot["slide"] += 1
                        lines.append(f"  {name} {d} {key} f{a}->f{b}: planted toe drifts ({-ex:+.1f},{-ey:+.1f})px")
    # ball visibility: never fully hidden behind the body for more than 1 frame in a row
    if "ball" in at:
        hid = 0
        allow = json.load(open(os.path.join(ROOT, "moves", name + ".json"))).get("ball_hidden_allow", {})
        for r, d in enumerate(R.DIRS):
            run = 0
            ox, oy = at["origin"][d]
            for c in range(n):
                bl = at["ball"][d][c]
                hidden = False
                if bl is not None and not bl[3]:
                    cx, cy = ox + bl[0], oy + bl[1] - bl[2] - 2
                    sub = body[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw]
                    cov = tot_px = 0
                    for yy in range(int(cy) - 2, int(cy) + 3):
                        for xx in range(int(cx) - 2, int(cx) + 3):
                            tot_px += 1
                            if 0 <= yy < fh and 0 <= xx < fw and sub[yy, xx] >= 0:
                                cov += 1
                    hidden = cov >= tot_px - 1
                run = run + 1 if hidden else 0
                if run > allow.get(d, 1):
                    hid += 1
                    lines.append(f"  {name} {d} f{c}: ball hidden {run} frames in a row")
        tot["ball_hidden"] = hid
    for k in ("gap", "border", "stray", "static", "contact", "slide", "ball_hidden"):
        if tot[k]:
            hard += 1
    return tot, hard


def main():
    names = sys.argv[1:] or [n[:-5] for n in sorted(os.listdir(os.path.join(ROOT, "moves"))) if n.endswith(".json")]
    lines, summary, hard = [], [], 0
    for nm in names:
        detail = []
        tot, h = qa_move(nm, detail)
        hard += h
        summary.append(f"{nm:10s} " + " ".join(f"{k}={v}" for k, v in tot.items()) + ("  OK" if not h else "  FAIL"))
        lines += detail[:60]
    txt = "NES3 QA (every dir x frame x 30 hair/headband/pattern combos)\n" + "\n".join(summary) + "\n\n" + "\n".join(lines)
    open(os.path.join(ROOT, "qa_report.txt"), "w").write(txt + "\n")
    print(txt[:3000])
    sys.exit(1 if hard else 0)


if __name__ == "__main__":
    main()
