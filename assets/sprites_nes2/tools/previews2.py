#!/usr/bin/env python3
"""NES2 previews: <anim>_8dir GIFs (4x2 grid, 3x), moves_showcase.gif (SE, 2 kits, 4x), preview_ingame.png (2x)."""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import recolor2 as RC  # noqa: E402

DIRS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]
GRASS, GRASS2, LINE = (72, 152, 60), (64, 140, 54), (236, 240, 230)

KIT_A = dict(jersey="#d8312c", jersey2="#ffffff", shorts="#ffffff", socks="#d8312c", boots="#24222c")
KIT_B = dict(jersey="#1f8a4c", jersey2="#f4f4f0", pattern="stripes", shorts="#1c2230", socks="#f4f4f0", boots="#f0f0f0")
LOOK_A = dict(KIT_A, skin="light", hair_shape="short", hair="dark", headband="#ffffff")
LOOK_B = dict(KIT_B, skin="dark", hair_shape="afro", hair="black", sleeves="long")


class Player:
    def __init__(self, look):
        self.look = look
        self.cache = {}

    def get(self, anim):
        if anim not in self.cache:
            at = RC.atlas(anim)
            body = RC.make(anim, self.look)
            fx = Image.open(os.path.join(ROOT, anim, at["fx"])) if "fx" in at else None
            ball = Image.open(os.path.join(ROOT, anim, at["ball_sheet"])).convert("RGBA") if "ball_sheet" in at else None
            self.cache[anim] = (at, body, fx, ball)
        return self.cache[anim]

    def draw(self, canvas, anim, d, f, gx, gy, ball=True):
        at, body, fx, bsheet = self.get(anim)
        fw, fh = at["frame_w"], at["frame_h"]
        r = at["dirs"].index(d)
        ox, oy = at["origin"][d]
        box = (f * fw, r * fh, (f + 1) * fw, (r + 1) * fh)
        if fx is not None:
            canvas.alpha_composite(fx.crop(box), (gx - ox, gy - oy))
        bcell = None
        if ball and bsheet is not None:
            bw, bh = at["ball_cell"]
            ax, ay = at["ball_anchor"]
            dx, dy, h, front = at["ball"][d][f]
            bcell = (bsheet.crop((f * bw, r * bh, (f + 1) * bw, (r + 1) * bh)),
                     (int(round(gx + dx - ax)), int(round(gy + dy - ay))), front)
        if bcell and not bcell[2]:
            canvas.alpha_composite(bcell[0], bcell[1])
        canvas.alpha_composite(body.crop(box), (gx - ox, gy - oy))
        if bcell and bcell[2]:
            canvas.alpha_composite(bcell[0], bcell[1])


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


# cell size + ground point per anim for the 8-dir grids
CELLS = {"run": (44, 44, 22, 32), "tackle": (60, 48, 30, 30), "crossover": (44, 44, 22, 32),
         "powershot": (96, 80, 48, 42)}
GIFNAME = {"run": "run_8dir.gif", "tackle": "tackle_8dir.gif", "crossover": "crossover_8dir.gif",
           "powershot": "powershot_8dir.gif"}


def grid_gif(anim, look=LOOK_A, k=3):
    p = Player(look)
    at = p.get(anim)[0]
    cw, ch, gx, gy = CELLS[anim]
    loops = 2 if anim in ("run", "crossover") else 1
    seq = [(f, at["durations"][f]) for _ in range(loops) for f in range(at["frames"])]
    if anim in ("tackle", "powershot"):
        seq[-1] = (seq[-1][0], 450)
    frames, durs = [], []
    for f, ms in seq:
        im = grass(cw * 4, ch * 2)
        for i, d in enumerate(DIRS):
            cell = Image.new("RGBA", (cw, ch))
            p.draw(cell, anim, d, f, gx, gy)
            im.alpha_composite(cell, ((i % 4) * cw, (i // 4) * ch))
        frames.append(up(im, k))
        durs.append(ms)
    save_gif(frames, durs, GIFNAME[anim])


def showcase_gif(k=4):
    ps = [Player(LOOK_A), Player(LOOK_B)]
    cw, ch, gx, gy = 84, 60, 30, 40
    seq = []
    for anim, reps in (("run", 2), ("crossover", 2), ("powershot", 1), ("tackle", 1)):
        at = ps[0].get(anim)[0]
        for _ in range(reps):
            for f in range(at["frames"]):
                seq.append((anim, f, at["durations"][f]))
        if anim in ("powershot", "tackle"):
            seq[-1] = (anim, seq[-1][1], 400)
    frames, durs = [], []
    for anim, f, ms in seq:
        im = grass(cw * 2, ch)
        for i, p in enumerate(ps):
            cell = Image.new("RGBA", (cw, ch))
            p.draw(cell, anim, "SE", f, gx, gy)
            im.alpha_composite(cell, (i * cw, 0))
        frames.append(up(im, k))
        durs.append(ms)
    save_gif(frames, durs, "moves_showcase.gif")


def ingame(k=2):
    """858x396 view, world (pitch + sprites) drawn at an integer 2x: 1 sprite px = 2 view px, 32 view px per metre."""
    W, H = 858 // k, 396 // k + 1  # build at 1x then scale the whole frame by k
    im = grass(W, H, band=27)
    dr = ImageDraw.Draw(im)
    cx, cy = W // 2, H // 2
    dr.line((cx, 0, cx, H), fill=LINE, width=1)
    rx, ry = int(9.15 * 16), int(9.15 * 12)
    dr.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=LINE, width=1)
    dr.rectangle((cx - 1, cy - 1, cx, cy), fill=LINE)
    A = [dict(KIT_A, skin=s, hair_shape=h, hair=c, headband=b) for s, h, c, b in [
        ("light", "short", "dark", "#ffffff"), ("dark", "afro", "black", None), ("tan", "spiky", "black", None),
        ("pale", "long", "ginger", None), ("brown", "bald", "black", None)]]
    B = [dict(KIT_B, skin=s, hair_shape=h, hair=c, headband=b, sleeves=sl) for s, h, c, b, sl in [
        ("dark", "afro", "black", None, "long"), ("light", "long", "blonde", "#1f8a4c", "short"),
        ("brown", "short", "black", None, "short"), ("tan", "spiky", "dark", "#ffffff", "short"),
        ("pale", "bald", "grey", None, "long")]]
    spots = [  # look, anim, dir, frame, x, y, ball
        (A[0], "crossover", "E", 1, 196, 104, True), (A[1], "run", "SE", 5, 150, 150, False),
        (A[2], "run", "E", 2, 70, 80, False), (A[3], "run", "NE", 6, 130, 46, False),
        (A[4], "run", "E", 4, 40, 170, False),
        (B[0], "tackle", "W", 4, 236, 112, False), (B[1], "run", "W", 3, 300, 60, False),
        (B[2], "run", "SW", 1, 330, 160, False), (B[3], "run", "W", 6, 380, 110, False),
        (B[4], "run", "S", 4, 262, 176, False),
    ]
    spots.sort(key=lambda s: s[5])
    for look, anim, d, f, x, y, ball in spots:
        Player(look).draw(im, anim, d, f, x, y, ball=ball)
    out = up(im, k).crop((0, 0, 858, 396))
    out.convert("RGB").save(os.path.join(ROOT, "preview_ingame.png"))
    print("preview_ingame.png", out.size)


if __name__ == "__main__":
    which = sys.argv[1:] or ["grids", "showcase", "ingame"]
    if "grids" in which:
        for a in ("run", "tackle", "crossover", "powershot"):
            grid_gif(a)
    if "showcase" in which:
        showcase_gif()
    if "ingame" in which:
        ingame()
