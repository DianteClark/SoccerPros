#!/usr/bin/env python3
"""Build the NES-remaster style-test source sheets (slot colours) + style_test.json.

usage: python3 build_sheets.py [anim ...]      (default: all)
Outputs under assets/sprites_nes/<anim>/ :
  body.png                 base body (bald, plain jersey) + blob shadow, rows = dirs E..NE, cols = frames
  pattern_<p>.png          jersey pattern overlay (jersey2 slots) for p in stripes/hoops/halves/sash
  hair_<h>.png             hair overlay for h in short/long/afro/spiky/mohawk   (bald = no overlay)
  headband_<h>.png         headband overlay for each hair shape (incl. bald)
  atlas.json               frame size / counts / durations / dirs / origin / sheets ...
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import nes_rig as R  # noqa: E402
import nes_anims as A  # noqa: E402

CW, CH, GX, GY = 60, 60, 30, 46  # work canvas + ground point
HAIRS = ["short", "long", "afro", "spiky", "mohawk"]
SHADOW = -2


def shadow_mask(info):
    pts = [info["pel"]] + [f[0] for f in info["feet"].values()] + [f[2] for f in info["feet"].values()] + \
          [info["head_c"]] + list(info["hands"].values())
    xs, ys = [], []
    for p in pts:
        q = np.array([p[0], p[1], 0.0])
        sx, sy = R.project(q, GX, GY)
        xs.append(sx)
        ys.append(sy)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2 + 0.3
    rx = max(4.5, (max(xs) - min(xs)) / 2 + 1.5)
    ry = max(2.0, (max(ys) - min(ys)) / 2 + 1.0)
    yy, xx = np.mgrid[0:CH, 0:CW] + 0.5
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0


def render_slots(pose, d, hair, band):
    parts, info = R.build(pose, R.DIR_ANGLE[d], hair=hair, band=band, ghosts=pose.get("_ghosts", ()))
    res = R.render(parts, info, CW, CH, GX, GY)
    s = R.cleanup(R.outline(res, info, GX, GY))
    return s, res, info


def job(args):
    anim, d = args
    poses = A.ANIMS[anim][0]()
    out = []
    for f, pose in enumerate(poses):
        base, res, info = render_slots(pose, d, "bald", False)
        sh = shadow_mask(info) & (base < 0)
        base_full = base.copy()
        base_full[sh] = SHADOW
        # patterns
        jer = np.isin(base, [R.SLOT_ID["jersey"], R.SLOT_ID["jersey_s"]])
        pats = {}
        for i, p in enumerate(R.PATTERNS):
            m = jer & res["pat"][:, :, i]
            ov = np.full(base.shape, -1)
            ov[m & (base == R.SLOT_ID["jersey"])] = R.SLOT_ID["jersey2"]
            ov[m & (base == R.SLOT_ID["jersey_s"])] = R.SLOT_ID["jersey2_s"]
            pats[p] = ov
        hairs, bands = {}, {}
        with_hair = {"bald": base}
        for h in HAIRS:
            s, _, _ = render_slots(pose, d, h, False)
            ov = np.where((s != base) & (s >= 0), s, -1)
            hairs[h] = ov
            with_hair[h] = s
        for h in HAIRS + ["bald"]:
            s, _, _ = render_slots(pose, d, h, True)
            ref = with_hair[h]
            bands[h] = np.where((s != ref) & (s >= 0), s, -1)
        out.append({"base": base_full, "pat": pats, "hair": hairs, "band": bands})
    return anim, d, out


def to_rgba(slot):
    H, W = slot.shape
    im = np.zeros((H, W, 4), np.uint8)
    for i, n in enumerate(R.SLOT_NAMES):
        im[slot == i] = tuple(R.SLOTS[n]) + (255,)
    im[slot == SHADOW] = R.SHADOW_RGBA
    return im


def build(anims):
    jobs = [(a, d) for a in anims for d in R.DIRS]
    with Pool(2) as pool:
        results = pool.map(job, jobs)
    data = {}
    for anim, d, out in results:
        data.setdefault(anim, {})[d] = out
    summary = {}
    for anim in anims:
        frames = len(A.ANIMS[anim][0]())
        # union bbox of every layer
        acc = np.zeros((CH, CW), bool)
        for d in R.DIRS:
            for fr in data[anim][d]:
                acc |= fr["base"] != -1
                for k in ("pat", "hair", "band"):
                    for ov in fr[k].values():
                        acc |= ov >= 0
        ys, xs = np.nonzero(acc)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        # even, symmetric-ish frame around the ground point
        half = max(GX - x0, x1 - GX)
        x0, x1 = GX - half, GX + half
        fw, fh = x1 - x0, y1 - y0
        odir = os.path.join(ROOT, anim)
        os.makedirs(odir, exist_ok=True)

        def sheet(get):
            im = np.zeros((fh * 8, fw * frames, 4), np.uint8)
            for r, d in enumerate(R.DIRS):
                for c, fr in enumerate(data[anim][d]):
                    sl = get(fr)[y0:y1, x0:x1]
                    im[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw] = to_rgba(sl)
            return Image.fromarray(im)
        sheets = {"body": "body.png"}
        sheet(lambda fr: fr["base"]).save(os.path.join(odir, "body.png"))
        for p in R.PATTERNS:
            sheet(lambda fr, p=p: fr["pat"][p]).save(os.path.join(odir, f"pattern_{p}.png"))
            sheets[f"pattern_{p}"] = f"pattern_{p}.png"
        for h in HAIRS:
            sheet(lambda fr, h=h: fr["hair"][h]).save(os.path.join(odir, f"hair_{h}.png"))
            sheets[f"hair_{h}"] = f"hair_{h}.png"
        for h in HAIRS + ["bald"]:
            sheet(lambda fr, h=h: fr["band"][h]).save(os.path.join(odir, f"headband_{h}.png"))
            sheets[f"headband_{h}"] = f"headband_{h}.png"
        origin = [int(GX - x0), int(GY - y0)]
        atlas = {
            "name": anim, "category": "nes", "style": "nes_remaster_v0",
            "frame_w": int(fw), "frame_h": int(fh), "frames": frames,
            "durations": A.ANIMS[anim][1], "dirs": R.DIRS,
            "origin": {d: origin for d in R.DIRS},
            "scale": 1, "layout": "rows = dirs (E,SE,S,SW,W,NW,N,NE), cols = frames",
            "sheets": sheets, "ball_in_sheet": False,
            "compose": "body -> hair_<shape> -> headband_<shape> (optional) -> pattern_<p> only over jersey/jersey_s pixels -> recolour slots",
        }
        if anim == "run":
            atlas["stride_m"] = round(8 * A.RUN_D / 16.0, 3)
            atlas["cycle"] = "distance"
            atlas["stride_note"] = ("frame = floor(dist / stride_m * frames) % frames; planted feet stay put at "
                                    "16 px/m across / 12 px/m deep (sprites drawn at 1x)")
        if anim == "idle":
            atlas["loop"] = True
        if anim == "kick":
            atlas["contact_frame"] = A.KICK_CONTACT
            atlas["note"] = "right-foot strike; ball contact on frame %d (0-based); ball sits ~%.1f px ahead of origin" % (
                A.KICK_CONTACT, 4.5)
        if anim == "slide_tackle":
            atlas["smear_frame"] = 2
            atlas["move_m"] = A.SLIDE_MOVE_M
            atlas["note"] = ("body stays on the origin; move the engine position forward by move_m[f] metres per frame "
                             "(sum %.2f m). frame 2 is a smear frame." % sum(A.SLIDE_MOVE_M))
        with open(os.path.join(odir, "atlas.json"), "w") as f:
            json.dump(atlas, f, indent=1)
        summary[anim] = {k: atlas[k] for k in ("frame_w", "frame_h", "frames", "durations", "origin")}
        for k in ("stride_m", "contact_frame", "smear_frame", "move_m"):
            if k in atlas:
                summary[anim][k] = atlas[k]
        print(anim, "frame", fw, "x", fh, "origin", origin)
    return summary


def write_style_json(summary):
    path = os.path.join(ROOT, "style_test.json")
    old = {}
    if os.path.exists(path):
        old = json.load(open(path)).get("anims", {})
    old.update(summary)
    order = ["idle", "run", "kick", "slide_tackle"]
    anims = {k: old[k] for k in order if k in old}
    slots = {n: list(v) for n, v in R.SLOTS.items()}
    doc = {
        "style": "nes_remaster_v0",
        "scale": "sprites are drawn 1:1 on the 16 px/m (x) / 12 px/m (y) pitch; show the canvas at 2x+ on phones",
        "character_px": "about 22 wide x 30 tall incl. outline (hair may add 2-3 px)",
        "dirs": R.DIRS,
        "layout": "every sheet: rows = dirs, cols = frames; frame_w x frame_h cells; origin = feet/ground anchor in the cell",
        "anims": anims,
        "slots": slots,
        "slot_groups": {
            "skin": ["skin", "skin_s"], "hair": ["hair", "hair_s"], "jersey": ["jersey", "jersey_s"],
            "jersey2": ["jersey2", "jersey2_s"], "sleeve": ["sleeve", "sleeve_s"], "forearm": ["forearm", "forearm_s"],
            "shorts": ["shorts", "shorts_s"], "socks": ["socks", "socks_s"], "boots": ["boots", "boots_s"],
            "headband": ["headband", "headband_s"], "outline": ["outline"],
        },
        "fixed": {"shadow_rgba": list(R.SHADOW_RGBA), "outline": "keep (or theme), also used for eyes"},
        "sleeves": "short sleeves: forearm := skin tones; long sleeves: forearm := sleeve tones",
        "patterns": ["plain"] + R.PATTERNS,
        "hair_shapes": ["short", "long", "afro", "spiky", "mohawk", "bald"],
        "light": "from the upper left (shade tones on the right/lower side)",
        "compose": "body -> hair_<shape> (none for bald) -> headband_<shape> (optional) -> pattern_<p> (only where the "
                   "composited pixel is a jersey/jersey_s slot) -> recolour every slot rgb",
    }
    with open(path, "w") as f:
        json.dump(doc, f, indent=1)


if __name__ == "__main__":
    anims = sys.argv[1:] or list(A.ANIMS)
    write_style_json(build(anims))
