#!/usr/bin/env python3
"""Build NES3 sheets + atlas.json from the keyframe files in ../moves/*.json.

    python3 build3.py [move ...]

Per move folder (assets/sprites_nes3/<move>/):
  body.png, hair_<short|long|afro|spiky>.png, headband_<shape>.png (incl. bald),
  patterns/<pattern>_<hair>.png (one per hair shape), fx.png (literal colours, under the body; tackle dust),
  atlas.json
Shared: ../shadow.png (engine draws it), ../ball.png (2 roll frames, 5x5), ../slots.json
Hand fixes: ../overrides/<move>/<dir>_<frame>.png (slot colours, frame-sized, origin as in atlas) replace the
generated body frame (hair/pattern overlays are still applied on top).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rig3 as R  # noqa: E402

CW, CH, GX, GY = 64, 56, 32, 40
DUST = (238, 230, 206)
DUST_S = (200, 186, 150)
DUST_RIM = (150, 136, 104)
PX_PER_M = (16.0, 12.0)


def load_move(name):
    return json.load(open(os.path.join(ROOT, "moves", name + ".json")))


def L2W(p, facing):
    a = math.radians(facing)
    x, y, z = p
    return np.array([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z])


def dust_layer(pose, facing):
    im = np.zeros((CH, CW, 4), np.uint8)
    yy, xx = np.mgrid[0:CH, 0:CW] + 0.5
    for (x, y, r) in pose.get("dust", ()):
        w = L2W((x, y, 0), facing)
        cx, cy = round(GX + w[0]) + 0.5, round(GY + w[1] * 0.75 - r * 0.6) + 0.5
        d2 = ((xx - cx) / r) ** 2 + ((yy - cy) / (r * 0.8)) ** 2
        inside = d2 <= 1.0
        shade = inside & ((xx - cx) * 0.6 + (yy - cy) * 0.8 > r * 0.25)
        rim = inside & (d2 > 0.5) & ((xx - cx) + (yy - cy) > 0)
        im[inside] = DUST + (255,)
        im[shade] = DUST_S + (255,)
        im[rim] = DUST_RIM + (255,)
    return im


def to_rgba(slot):
    H, W = slot.shape
    im = np.zeros((H, W, 4), np.uint8)
    for i, n in enumerate(R.NAMES):
        im[slot == i] = tuple(R.SLOTS[n]) + (255,)
    return im


def from_rgba(arr):
    s = np.full(arr.shape[:2], -1, int)
    for i, n in enumerate(R.NAMES):
        s[np.all(arr[:, :, :3] == R.SLOTS[n], axis=2) & (arr[:, :, 3] == 255)] = i
    return s


def render(mv):
    out = {}
    for d in R.DIRS:
        move_deg = R.DIR_ANGLE[d]
        face = R.body_facing(move_deg, mv.get("cheat", False))
        frs = []
        for f, pose in enumerate(mv["frames"]):
            base, sk = R.draw(pose, face, CW, CH, GX, GY)
            pats = {}
            for p in R.PATTERNS:
                for h in R.HAIRS + ["bald"]:  # per hair shape: hair outlines change which shirt pixels show
                    s, _ = R.draw(pose, face, CW, CH, GX, GY, hair=h, pattern=p)
                    pats[f"{p}_{h}"] = np.where(np.isin(s, [R.ID["jersey2"], R.ID["jersey2_s"]]), s, -1)
            hairs, bands, withh = {}, {}, {"bald": base}
            for h in R.HAIRS:
                s, _ = R.draw(pose, face, CW, CH, GX, GY, hair=h)
                hairs[h] = np.where((s != base) & (s >= 0), s, -1)
                withh[h] = s
            for h in R.HAIRS + ["bald"]:
                s, _ = R.draw(pose, face, CW, CH, GX, GY, hair=h, band=True)
                bands[h] = np.where((s != withh[h]) & (s >= 0), s, -1)
            fx = dust_layer(pose, face) if pose.get("dust") else None
            ball = None
            if pose.get("ball") is not None:
                w = L2W(pose["ball"], face)
                front = bool(mv.get("ball_on_top")) or w[1] > sk["pel"][1]  # readability cheat: ball never hidden
                ball = [int(round(w[0])), int(round(w[1] * 0.75)), int(round(pose["ball"][2])), bool(front)]
            # shadow hint: centre between pelvis and feet on the ground, width from the foot spread
            gpts = [sk["pel"], sk["legR"]["ank"], sk["legL"]["ank"]]
            xs = [p[0] for p in gpts]
            ys = [p[1] * 0.75 for p in gpts]
            shadow = [int(round(sum(xs) / 3)), int(round(sum(ys) / 3)),
                      int(max(9, round(max(xs) - min(xs) + 6)))]
            # toe positions for QA (ball contact)
            toes = {k: R.proj(sk[k]["toe"], GX, GY) for k in ("legR", "legL")}
            frs.append(dict(base=base, pat=pats, hair=hairs, band=bands, fx=fx, ball=ball, shadow=shadow,
                            toes=toes, face=face))
        out[d] = frs
    return out


def build(name):
    mv = load_move(name)
    data = render(mv)
    frames = len(mv["frames"])
    acc = np.zeros((CH, CW), bool)
    for d in R.DIRS:
        for fr in data[d]:
            acc |= fr["base"] >= 0
            for k in ("pat", "hair", "band"):
                for ov in fr[k].values():
                    acc |= ov >= 0
            if fr["fx"] is not None:
                acc |= fr["fx"][:, :, 3] > 0
    ys, xs = np.nonzero(acc)
    half = max(GX - xs.min(), xs.max() + 1 - GX) + 1
    x0, x1 = GX - half, GX + half
    y0, y1 = ys.min() - 1, ys.max() + 2
    fw, fh = int(x1 - x0), int(y1 - y0)
    odir = os.path.join(ROOT, name)
    os.makedirs(odir, exist_ok=True)
    # overrides
    ovdir = os.path.join(ROOT, "overrides", name)
    n_over = 0
    for r, d in enumerate(R.DIRS):
        for c, fr in enumerate(data[d]):
            p = os.path.join(ovdir, f"{d}_{c}.png")
            if os.path.exists(p):
                arr = np.array(Image.open(p).convert("RGBA"))
                full = np.full((CH, CW), -1, int)
                full[y0:y1, x0:x1] = from_rgba(arr)
                fr["base"] = full
                n_over += 1

    def sheet(get, rgba=False):
        im = np.zeros((fh * 8, fw * frames, 4), np.uint8)
        for r, d in enumerate(R.DIRS):
            for c, fr in enumerate(data[d]):
                g = get(fr)
                if g is None:
                    continue
                g = g[y0:y1, x0:x1]
                im[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw] = g if rgba else to_rgba(g)
        return Image.fromarray(im)
    sheets = {"body": "body.png"}
    sheet(lambda fr: fr["base"]).save(os.path.join(odir, "body.png"))
    os.makedirs(os.path.join(odir, "patterns"), exist_ok=True)
    for p in R.PATTERNS:
        for h in R.HAIRS + ["bald"]:
            sheet(lambda fr, k=f"{p}_{h}": fr["pat"][k]).save(os.path.join(odir, "patterns", f"{p}_{h}.png"))
            sheets[f"pattern_{p}_{h}"] = f"patterns/{p}_{h}.png"
    for h in R.HAIRS:
        sheet(lambda fr, h=h: fr["hair"][h]).save(os.path.join(odir, f"hair_{h}.png"))
        sheets[f"hair_{h}"] = f"hair_{h}.png"
    for h in R.HAIRS + ["bald"]:
        sheet(lambda fr, h=h: fr["band"][h]).save(os.path.join(odir, f"headband_{h}.png"))
        sheets[f"headband_{h}"] = f"headband_{h}.png"
    origin = [int(GX - x0), int(GY - y0)]
    atlas = {
        "name": name, "category": "nes3", "frame_w": fw, "frame_h": fh, "frames": frames,
        "durations": mv["durations"], "dirs": R.DIRS, "origin": {d: origin for d in R.DIRS},
        "scale": 1, "draw_scale": 2, "loop": mv.get("loop", False),
        "layout": "rows = dirs (E,SE,S,SW,W,NW,N,NE), cols = frames", "sheets": sheets,
        "ball_in_sheet": False, "footedness": "right (mirror horizontally + swap E<->W, SE<->SW, NE<->NW for left)",
        "events": mv.get("events", {}),
        "compose": "fx (under) -> body -> hair_<h> -> headband_<h> -> patterns/<p>_<h> (same hair shape; only over jersey/jersey_s) -> recolour",
        "shadow": {d: [fr["shadow"] for fr in data[d]] for d in R.DIRS},
        "shadow_note": "shadow[dir][f] = [dx, dy, width_px] relative to origin; draw ../shadow.png scaled to width",
        "body_facing_deg": {d: data[d][0]["face"] for d in R.DIRS},
    }
    if mv.get("cycle") == "distance":
        tr = mv["body_travel_px_per_frame"]
        atlas["cycle"] = "distance"
        atlas["stride_m"] = round(frames * tr / PX_PER_M[0], 3)
        atlas["stride_note"] = "frame = floor(dist / stride_m * frames) % frames (same metres in every direction)"
    if "root_m" in mv:
        atlas["root_m"] = mv["root_m"]
        atlas["root_px"] = {d: [[round(m * PX_PER_M[0] * math.cos(math.radians(R.DIR_ANGLE[d])), 2),
                                 round(m * PX_PER_M[1] * math.sin(math.radians(R.DIR_ANGLE[d])), 2)]
                                for m in mv["root_m"]] for d in R.DIRS}
        atlas["root_note"] = "per-frame engine displacement (metres along the move direction / screen px per dir)"
    if data["E"][0]["ball"] is not None or any(fr["ball"] for fr in data["E"]):
        atlas["ball"] = {d: [fr["ball"] for fr in data[d]] for d in R.DIRS}
        atlas["ball_note"] = ("ball[dir][f] = [dx, dy, h, front] or null: ball ground point relative to origin (px), "
                              "h = height px, front = draw after the body. Draw ../ball.png (5x5, roll frame f%2) "
                              "centred at (dx, dy - h - 2). null = engine owns the ball.")
    if "launch" in mv:
        atlas["launch"] = mv["launch"]
    if any(fr["fx"] is not None for fr in data["E"]):
        sheet(lambda fr: fr["fx"], rgba=True).save(os.path.join(odir, "fx.png"))
        atlas["fx"] = "fx.png"
    with open(os.path.join(odir, "atlas.json"), "w") as f:
        json.dump(atlas, f, indent=1)
    # QA sidecar (not for the game)
    qa = {"bbox": [int(x0), int(y0), fw, fh],
          "toes": {d: [[list(map(int, fr["toes"]["legR"])), list(map(int, fr["toes"]["legL"]))] for fr in data[d]]
                   for d in R.DIRS}}
    with open(os.path.join(odir, ".qa_meta.json"), "w") as f:
        json.dump(qa, f)
    print(f"{name}: {fw}x{fh} origin {origin} overrides {n_over}")


def shared():
    # shadow sprite (engine scales it to width): 13x5
    sh = Image.new("RGBA", (13, 5))
    for y in range(5):
        for x in range(13):
            if ((x + 0.5 - 6.5) / 6.5) ** 2 + ((y + 0.5 - 2.5) / 2.5) ** 2 <= 1:
                sh.putpixel((x, y), (0, 0, 0, 80))
    sh.save(os.path.join(ROOT, "shadow.png"))
    B = [[".XXX.", "XwwsX", "XwKsX", "XssSX", ".XXX."], [".XXX.", "XwKsX", "XwwsX", "XKsSX", ".XXX."]]
    C = {"X": (20, 16, 36, 255), "w": (250, 250, 246, 255), "s": (176, 182, 200, 255), "S": (120, 126, 150, 255),
         "K": (40, 40, 52, 255)}
    ball = Image.new("RGBA", (10, 5))
    for i, pat in enumerate(B):
        for y, row in enumerate(pat):
            for x, c in enumerate(row):
                if c in C:
                    ball.putpixel((i * 5 + x, y), C[c])
    ball.save(os.path.join(ROOT, "ball.png"))
    json.dump({"slots": {k: list(v) for k, v in R.SLOTS.items()},
               "shade_note": "*_s = shade tone; recolor3.shade() derives one from any main colour",
               "sleeves": "short: forearm := skin tones; long: forearm := sleeve tones",
               "hair_shapes": R.HAIRS + ["bald"], "patterns": ["plain"] + R.PATTERNS,
               "literal": {"ball.png": "final colours", "shadow.png": "black alpha 80", "fx.png": "dust, final colours"}},
              open(os.path.join(ROOT, "slots.json"), "w"), indent=1)


if __name__ == "__main__":
    shared()
    names = sys.argv[1:] or [n[:-5] for n in sorted(os.listdir(os.path.join(ROOT, "moves"))) if n.endswith(".json")]
    for n in names:
        build(n)
