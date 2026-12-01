#!/usr/bin/env python3
"""NES3 previews: <move>_8dir GIFs (4x2 grid, 3x), moves_showcase.gif (SE, 2 kits, 4x), preview_ingame.png (2x).
The preview plays the engine's part too: blob shadow, root motion for one-shots, ball after contact."""
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import recolor3 as RC  # noqa: E402

DIRS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]
GRASS, GRASS2, LINE = (72, 152, 60), (64, 140, 54), (236, 240, 230)
SHADOW = Image.open(os.path.join(ROOT, "shadow.png")).convert("RGBA")
BALL = Image.open(os.path.join(ROOT, "ball.png")).convert("RGBA")

KIT_A = dict(jersey="#d8312c", jersey2="#ffffff", shorts="#ffffff", socks="#d8312c", boots="#24222c")
KIT_B = dict(jersey="#1f8a4c", jersey2="#f4f4f0", pattern="stripes", shorts="#1c2230", socks="#f4f4f0", boots="#f0f0f0")
LOOK_A = dict(KIT_A, skin="light", hair_shape="short", hair="dark", headband="#ffffff")
LOOK_B = dict(KIT_B, skin="dark", hair_shape="afro", hair="black", sleeves="long")
REF_Y = dict(jersey="#1c1c24", jersey2="#ffffff", shorts="#1c1c24", socks="#1c1c24", boots="#24222c", skin="light",
             hair_shape="bald", hair="dark", card="#ffd800")
REF_R = dict(REF_Y, card="#e02020", skin="brown", hair_shape="short", hair="black")
AR_A = dict(jersey="#f2c12e", jersey2="#1c1c24", shorts="#1c1c24", socks="#1c1c24", boots="#24222c", skin="tan",
            hair_shape="short", hair="dark", flag="#ffd800", flag2="#e02020")
GK_A = dict(jersey="#f2c12e", jersey2="#1c1c24", shorts="#1c1c24", socks="#f2c12e", boots="#24222c", sleeves="long",
            gloves="#3ad16a", skin="tan", hair_shape="short", hair="black")
GK_B = dict(jersey="#7a3fd1", jersey2="#ffffff", pattern="hoops", shorts="#7a3fd1", socks="#1c1c24", boots="#f0f0f0",
            sleeves="long", gloves="#ffffff", skin="pale", hair_shape="long", hair="ginger", headband="#1c1c24")


def draw_ball(canvas, x, y, h, roll, streak=0, ang=0.0):
    sh = SHADOW.resize((5, 2), Image.NEAREST)
    canvas.alpha_composite(sh, (int(x) - 2, int(y) - 1))
    cx, cy = x, y - h - 2
    if streak:
        d = ImageDraw.Draw(canvas)
        dx, dy = math.cos(ang), math.sin(ang) * 0.75
        n = math.hypot(dx, dy)
        dx, dy = dx / n, dy / n
        for i in range(int(streak)):
            t = i + 3
            a = int(220 * (1 - i / streak))
            px, py = cx - dx * t, cy - dy * t
            d.point((px, py), fill=(255, 255, 240, a))
            if i < streak * 0.5:
                d.point((px, py + 1), fill=(255, 255, 240, a))
    canvas.alpha_composite(BALL.crop(((roll % 2) * 5, 0, (roll % 2) * 5 + 5, 5)), (int(round(cx - 2)), int(round(cy - 2))))


class Player:
    def __init__(self, look):
        self.look = look
        self.cache = {}

    def get(self, anim):
        if anim not in self.cache:
            at = RC.atlas(anim)
            body = RC.make(anim, self.look)
            fx = Image.open(os.path.join(ROOT, anim, at["fx"])) if "fx" in at else None
            fxo = Image.open(os.path.join(ROOT, anim, at["fx_over"])) if "fx_over" in at else None
            self.cache[anim] = (at, body, fx, fxo)
        return self.cache[anim]

    def draw(self, canvas, anim, d, f, gx, gy, ball=True, flight=None):
        at, body, fx, fxo = self.get(anim)
        fw, fh = at["frame_w"], at["frame_h"]
        r = at["dirs"].index(d)
        ox, oy = at["origin"][d]
        box = (f * fw, r * fh, (f + 1) * fw, (r + 1) * fh)
        sx, sy, sw = at["shadow"][d][f]
        canvas.alpha_composite(SHADOW.resize((sw, 4), Image.NEAREST), (gx + sx - sw // 2, gy + sy - 2))
        if fx is not None:
            canvas.alpha_composite(fx.crop(box), (gx - ox, gy - oy))
        b = at.get("ball", {}).get(d, [None] * at["frames"])[f] if ball else None
        if b and not b[3]:
            draw_ball(canvas, gx + b[0], gy + b[1], b[2], f)
        canvas.alpha_composite(body.crop(box), (gx - ox, gy - oy))
        if b and b[3]:
            draw_ball(canvas, gx + b[0], gy + b[1], b[2], f)
        if fxo is not None:
            canvas.alpha_composite(fxo.crop(box), (gx - ox, gy - oy))
        if flight:  # engine-owned ball after contact
            draw_ball(canvas, *flight)


def grass(W, H, band=16):
    im = Image.new("RGBA", (W, H), GRASS + (255,))
    d = ImageDraw.Draw(im)
    for x in range(0, W, band):
        if (x // band) % 2:
            d.rectangle((x, 0, x + band - 1, H), fill=GRASS2 + (255,))
    return im


def up(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def save_gif(frames, durs, name):
    pal = [f.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
           for f in frames]
    pal[0].save(os.path.join(ROOT, name), save_all=True, append_images=pal[1:], duration=durs, loop=0, disposal=1)
    print(name, frames[0].size, len(frames))


def timeline(at, d, f):
    """cumulative root motion (px) before frame f, and the engine-owned ball after release"""
    rx = ry = 0.0
    if "root_px" in at:
        for i in range(f):
            rx += at["root_px"][d][i][0]
            ry += at["root_px"][d][i][1]
    flight = None
    ev = at.get("events", {})
    c = ev.get("release", ev.get("contact"))
    if c is not None and "ball" in at and f > c and at["ball"][d][f] is None and at["ball"][d][c] is not None:
        bx, by, bh = at["ball"][d][c][:3]
        ang = math.radians(DIRS.index(d) * 45)
        ln = at.get("launch", {})
        v = ln.get("speed_mps", 20) * 16 * 0.06
        el = math.radians(ln.get("elev_deg", 5))
        k = f - c
        dist = v * math.cos(el) * k
        h = max(0.0, bh + v * math.sin(el) * k * 1.25 - 1.2 * k * k)
        flight = (bx + dist * math.cos(ang), by + dist * math.sin(ang) * 0.75, h, f, min(18, 6 + v * 0.5), ang)
    return rx, ry, flight


def root_span(at, d):
    xs, ys, x, y = [0], [0], 0.0, 0.0
    for f in range(at["frames"]):
        if "root_px" in at:
            x += at["root_px"][d][f][0]
            y += at["root_px"][d][f][1]
        xs.append(x)
        ys.append(y)
    return min(xs), max(xs), min(ys), max(ys)


def grid_gif(anim, look=LOOK_A, k=3):
    p = Player(look)
    at = p.get(anim)[0]
    fw, fh = at["frame_w"], at["frame_h"]
    ox, oy = at["origin"]["E"]
    spans = [root_span(at, d) for d in DIRS]
    rx = max(max(abs(s[0]), abs(s[1])) for s in spans)
    ry = max(max(abs(s[2]), abs(s[3])) for s in spans)
    extra = 60 if at.get("launch") else (34 if (at.get("defender") or at.get("partner")) else 0)
    cw = int(max(fw, 24) + 2 * rx + 12 + extra)
    ch = int(fh + 2 * ry + 10 + extra * 0.6)
    if "ball" in at and not at.get("launch"):
        bs = [b for d in DIRS for b in at["ball"][d] if b]
        cw = max(cw, int(2 * max(abs(b[0]) for b in bs) + 14))
        ch = max(ch, int(fh + 2 * max(abs(b[1]) for b in bs) - 10))
    loops = 2 if at.get("loop") else 1
    seq = [(f, at["durations"][f]) for _ in range(loops) for f in range(at["frames"])]
    if not at.get("loop"):
        seq.append((at["frames"] - 1, 500))
    frames, durs = [], []
    for f, ms in seq:
        im = grass(cw * 4, ch * 2)
        for i, d in enumerate(DIRS):
            cell = Image.new("RGBA", (cw, ch))
            s0 = spans[i]
            gx = int(cw / 2 - (s0[0] + s0[1]) / 2)
            gy = int(5 + oy + ry - (s0[2] + s0[3]) / 2 + extra * 0.3)
            if at.get("launch"):
                ang = math.radians(i * 45)
                gx = int(cw / 2 - math.cos(ang) * 26)
                gy = int(ch * 0.62 - math.sin(ang) * 16)
            rx_, ry_, fl = timeline(at, d, f)
            if fl:
                fl = (gx + int(rx_) + fl[0], gy + int(ry_) + fl[1]) + fl[2:]
            dfd = at.get("defender") or at.get("partner")
            if dfd:  # second actor (suggested reaction) - drawn in depth order with the main actor
                ang = math.radians(i * 45)
                ox_, oy_ = dfd["offset_local_m"][0] * 16, dfd["offset_local_m"][1] * 16
                wx_ = ox_ * math.cos(ang) - oy_ * math.sin(ang)
                wy_ = ox_ * math.sin(ang) + oy_ * math.cos(ang)
                dx_, dy_ = int(round(gx + wx_)), int(round(gy + wy_ * 0.75))
                dd = DIRS[i] if str(dfd.get("facing", "")).startswith("same") else DIRS[(i + 4) % 8]
                dat = DEF.get(dfd["anim"])[0]
                st = dfd.get("start_on_attacker_frame", dfd.get("start_on_frame", 0))
                df = max(0, min(dat["frames"] - 1, f - st))
                prx, pry, _ = timeline(dat, dd, df) if df > 0 else (0, 0, None)
                if str(dfd.get("facing", "")).startswith("same"):
                    prx, pry = prx + rx_, pry + ry_  # running alongside
                dx_, dy_ = dx_ + int(round(prx)), dy_ + int(round(pry))
                if dy_ < gy:
                    DEF.draw(cell, dfd["anim"], dd, df, dx_, dy_)
                p.draw(cell, anim, d, f, gx + int(round(rx_)), gy + int(round(ry_)), flight=fl)
                if dy_ >= gy:
                    DEF.draw(cell, dfd["anim"], dd, df, dx_, dy_)
            else:
                p.draw(cell, anim, d, f, gx + int(round(rx_)), gy + int(round(ry_)), flight=fl)
            im.alpha_composite(cell, ((i % 4) * cw, (i // 4) * ch))
        frames.append(up(im, k))
        durs.append(ms)
    save_gif(frames, durs, f"{anim}_8dir.gif")


def batch_showcase(name, moves, k=4, d="SE", looks=None, looks_for=None):
    ps0 = [Player(l) for l in (looks or (LOOK_A, LOOK_B))]
    alt = {}
    cw, ch = 72, 64
    frames, durs = [], []
    for anim in moves:
        lk = looks_for(anim) if looks_for else None
        if lk:
            key = repr(lk)
            if key not in alt:
                alt[key] = [Player(l) for l in lk]
            ps = alt[key]
        else:
            ps = ps0
        at = ps[0].get(anim)[0]
        reps = 2 if at.get("loop") else 1
        seq = [(f, at["durations"][f]) for _ in range(reps) for f in range(at["frames"])]
        if not at.get("loop"):
            seq.append((at["frames"] - 1, 350))
        for f, ms in seq:
            im = grass(cw * 2, ch)
            for i, p in enumerate(ps):
                cell = Image.new("RGBA", (cw, ch))
                rx_, ry_, fl = timeline(at, d, f)
                gx, gy = 30, 40
                if fl:
                    fl = (gx + int(rx_) + fl[0], gy + int(ry_) + fl[1]) + fl[2:]
                p.draw(cell, anim, d, f, gx + int(round(rx_ * 0.6)), gy + int(round(ry_ * 0.6)), flight=fl)
                im.alpha_composite(cell, (i * cw, 0))
            ImageDraw.Draw(im).text((3, 2), anim, fill=(255, 255, 255))
            frames.append(up(im, k))
            durs.append(ms)
    save_gif(frames, durs, name)


def showcase_gif(k=4):
    ps = [Player(LOOK_A), Player(LOOK_B)]
    cw, ch = 96, 64
    seq = []
    for anim, reps in (("run", 2), ("crossover", 2), ("powershot", 1), ("tackle", 1)):
        at = ps[0].get(anim)[0]
        for _ in range(reps):
            for f in range(at["frames"]):
                seq.append((anim, f, at["durations"][f]))
        if not at.get("loop"):
            seq.append((anim, at["frames"] - 1, 450))
    frames, durs = [], []
    for anim, f, ms in seq:
        im = grass(cw * 2, ch)
        at = ps[0].get(anim)[0]
        for i, p in enumerate(ps):
            cell = Image.new("RGBA", (cw, ch))
            gx, gy = 30, 30
            rx, ry, fl = timeline(at, "SE", f)
            if fl:
                fl = (gx + int(rx) + fl[0], gy + int(ry) + fl[1]) + fl[2:]
            p.draw(cell, anim, "SE", f, gx + int(round(rx)), gy + int(round(ry)), flight=fl)
            im.alpha_composite(cell, (i * cw, 0))
        frames.append(up(im, k))
        durs.append(ms)
    save_gif(frames, durs, "moves_showcase.gif")


def ingame(k=2):
    W, H = 858 // k, 396 // k
    im = grass(W, H, band=27)
    dr = ImageDraw.Draw(im)
    cx, cy = W // 2, H // 2
    dr.line((cx, 0, cx, H), fill=LINE)
    rx, ry = int(9.15 * 16), int(9.15 * 12)
    dr.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=LINE)
    dr.rectangle((cx - 1, cy - 1, cx, cy), fill=LINE)
    A = [dict(KIT_A, skin=s, hair_shape=h, hair=c, headband=b) for s, h, c, b in [
        ("light", "short", "dark", "#ffffff"), ("dark", "afro", "black", None), ("tan", "spiky", "black", None),
        ("pale", "long", "ginger", None), ("brown", "bald", "black", None)]]
    B = [dict(KIT_B, skin=s, hair_shape=h, hair=c, headband=b, sleeves=sl) for s, h, c, b, sl in [
        ("dark", "afro", "black", None, "long"), ("light", "long", "blonde", "#1f8a4c", "short"),
        ("brown", "short", "black", None, "short"), ("tan", "spiky", "dark", "#ffffff", "short"),
        ("pale", "bald", "grey", None, "long")]]
    spots = [
        (A[0], "crossover", "E", 1, 196, 104, True), (A[1], "run", "SE", 5, 150, 150, False),
        (A[2], "run", "E", 2, 70, 80, False), (A[3], "run", "NE", 6, 130, 46, False),
        (A[4], "powershot", "W", 3, 96, 176, True),
        (B[0], "tackle", "W", 4, 238, 114, False), (B[1], "run", "W", 3, 300, 60, False),
        (B[2], "run", "SW", 1, 330, 160, False), (B[3], "run", "W", 6, 380, 110, False),
        (B[4], "run", "S", 4, 262, 176, False),
    ]
    spots.sort(key=lambda s: s[5])
    for look, anim, d, f, x, y, ball in spots:
        Player(look).draw(im, anim, d, f, x, y, ball=ball)
    up(im, k).convert("RGB").save(os.path.join(ROOT, "preview_ingame.png"))
    print("preview_ingame.png", (W * k, H * k))


DEF = None
BATCH_D = ["poke_steal", "tackle", "intercept", "block", "shoulder_charge", "clear_header", "tackled"]
BATCH_C = ["short_pass", "driven_pass", "through_ball", "lofted_pass", "cross", "chip", "powershot", "placed_shot",
           "volley", "header", "throw_in"]
BATCH_B = ["dribble", "crossover", "stepover", "drag_back", "cruyff", "nutmeg", "elastico", "burst_cut", "shield"]
BATCH_A = ["idle", "walk", "jog", "sprint", "backpedal", "jockey_R", "jockey_L", "turn_R", "turn_L", "first_touch",
           "crossed_stumble", "stunned", "fall", "get_up", "beaten_spin"]

if __name__ == "__main__":
    if sys.argv[1:2] == ["batchA"]:
        for a in BATCH_A:
            grid_gif(a)
        batch_showcase("batchA_showcase.gif", BATCH_A)
        sys.exit(0)
    DEF = Player(LOOK_B)
    if sys.argv[1:2] == ["batchB"]:
        for a in BATCH_B:
            grid_gif(a)
        batch_showcase("batchB_showcase.gif", BATCH_B)
        sys.exit(0)
    if sys.argv[1:2] == ["batchC"]:
        for a in BATCH_C:
            grid_gif(a)
        batch_showcase("batchC_showcase.gif", BATCH_C)
        sys.exit(0)
    if sys.argv[1:2] == ["batchD"]:
        for a in BATCH_D:
            grid_gif(a)
        batch_showcase("batchD_showcase.gif", BATCH_D)
        sys.exit(0)
    if sys.argv[1:2] == ["batchE"]:
        BATCH_E = ["gk_ready", "gk_shuffle_R", "gk_shuffle_L", "gk_catch_low", "gk_catch_chest", "gk_catch_high",
                   "gk_dive_low_R", "gk_dive_low_L", "gk_dive_low_R_parry", "gk_dive_low_L_parry", "gk_dive_high_R",
                   "gk_dive_high_L", "gk_dive_high_R_parry", "gk_dive_high_L_parry", "gk_get_up_R", "gk_get_up_L",
                   "gk_punch", "gk_tip_over", "gk_throw", "gk_roll_out", "gk_goal_kick", "gk_smother"]
        for a in BATCH_E:
            grid_gif(a, look=GK_A)
        batch_showcase("batchE_showcase.gif", ["gk_ready", "gk_catch_low", "gk_catch_chest", "gk_catch_high",
                                               "gk_dive_low_R", "gk_get_up_R", "gk_dive_high_L_parry", "gk_punch",
                                               "gk_tip_over", "gk_throw", "gk_roll_out", "gk_goal_kick", "gk_smother"],
                       looks=(GK_A, GK_B))
        sys.exit(0)
    if sys.argv[1:2] == ["batchF"]:
        BATCH_F = ["cel_knee_slide", "cel_fist_pump", "cel_airplane", "cel_spin_point", "cel_huddle", "dejected",
                   "appeal", "ref_run", "ref_whistle", "ref_card", "ref_point", "ar_flag_up", "ar_run"]
        for a in BATCH_F:
            grid_gif(a, look=(REF_Y if a.startswith("ref_") else AR_A if a.startswith("ar_") else LOOK_A))
        batch_showcase("batchF_showcase.gif", BATCH_F,
                       looks_for=lambda a: (REF_Y, REF_R) if a.startswith("ref_") else (AR_A, dict(AR_A, skin="dark",
                       hair_shape="afro", hair="black")) if a.startswith("ar_") else None)
        sys.exit(0)
    if sys.argv[1:2] == ["grid"]:
        for a in sys.argv[2:]:
            grid_gif(a)
        sys.exit(0)
    which = sys.argv[1:] or ["grids", "showcase", "ingame"]
    if "grids" in which:
        for a in ("run", "tackle", "crossover", "powershot"):
            grid_gif(a)
    if "showcase" in which:
        showcase_gif()
    if "ingame" in which:
        ingame()
