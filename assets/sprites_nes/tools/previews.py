#!/usr/bin/env python3
"""Preview images for the NES-remaster style test (nearest-neighbour upscaled).

    python3 previews.py            -> preview_sheet.png, preview_ingame.png, run_8dir.gif, kick_slide.gif
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import recolor as RC  # noqa: E402

ANIMS = ["idle", "run", "kick", "slide_tackle"]
DIRS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]
GRASS = (70, 150, 60)
GRASS2 = (62, 138, 54)
LINE = (236, 240, 230)

KIT_A = dict(jersey="#d8312c", jersey2="#ffffff", pattern="plain", shorts="#ffffff", socks="#d8312c", boots="#24222c")
KIT_B = dict(jersey="#1f8a4c", jersey2="#f4f4f0", pattern="stripes", shorts="#1c2230", socks="#f4f4f0",
             boots="#f0f0f0")
PLAYERS = [
    ("Kit A / light / short dark + white headband", dict(KIT_A, skin="light", hair_shape="short", hair="dark", headband="#ffffff")),
    ("Kit A / dark / afro black", dict(KIT_A, skin="dark", hair_shape="afro", hair="black")),
    ("Kit B stripes, long sleeves / tan / long blonde", dict(KIT_B, sleeves="long", skin="tan", hair_shape="long", hair="blonde",
                                                             headband="#1f8a4c")),
    ("Kit B stripes / brown / mohawk ginger", dict(KIT_B, skin="brown", hair_shape="mohawk", hair="ginger")),
]

BALL = ["..XXX..", ".XwwwX.", "XwwKwwX", "XwKKKsX", "XwwKwsX", ".XwssX.", "..XXX.."]
BALL_C = {"X": (20, 16, 36, 255), "w": (250, 250, 246, 255), "s": (170, 176, 196, 255), "K": (40, 40, 52, 255)}


def ball_img():
    im = Image.new("RGBA", (7, 7))
    for y, row in enumerate(BALL):
        for x, c in enumerate(row):
            if c in BALL_C:
                im.putpixel((x, y), BALL_C[c])
    return im


def draw_ball(canvas, x, y, h=0):
    """x, y = ground point on canvas"""
    d = ImageDraw.Draw(canvas)
    d.ellipse((x - 3, y - 1, x + 3, y + 1), fill=(0, 0, 0, 80))
    canvas.alpha_composite(ball_img(), (int(round(x - 3)), int(round(y - 6 - h))))


def font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def up(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def sheets_for(look):
    return {a: RC.make(a, look) for a in ANIMS}


# ------------------------------------------------------------------ preview_sheet.png
def preview_sheet():
    atl = {a: RC.atlas(a) for a in ANIMS}
    gap = 6
    bw = sum(atl[a]["frame_w"] * atl[a]["frames"] for a in ANIMS) + gap * (len(ANIMS) - 1)
    bh = max(atl[a]["frame_h"] for a in ANIMS) * 8
    lab = 12
    K = 2
    cols = 2
    rows = (len(PLAYERS) + 1) // 2
    pad = 8
    W = cols * (bw + pad) + pad
    H = rows * (bh + lab + pad) + pad + 14
    canvas = Image.new("RGBA", (W, H), GRASS + (255,))
    d = ImageDraw.Draw(canvas)
    for i in range(0, W, 16):
        if (i // 16) % 2:
            d.rectangle((i, 0, i + 15, H), fill=GRASS2 + (255,))
    big = up(canvas, K)
    bd = ImageDraw.Draw(big)
    f = font(16)
    bd.text((pad * K, 4), "SoccerPros NES-remaster style test - idle(4) run(8) kick(7) slide(6) x 8 dirs (E SE S SW W NW N NE)  "
            "[1 sprite px = 2 screen px]", fill=(255, 255, 255), font=f)
    for n, (name, look) in enumerate(PLAYERS):
        sh = sheets_for(look)
        ox = pad + (n % cols) * (bw + pad)
        oy = 14 + pad + (n // cols) * (bh + lab + pad)
        layer = Image.new("RGBA", (bw, bh))
        x = 0
        for a in ANIMS:
            at = atl[a]
            layer.alpha_composite(sh[a], (x, 0))
            x += at["frame_w"] * at["frames"] + gap
        big.alpha_composite(up(layer, K), (ox * K, (oy + lab) * K))
        bd.text((ox * K, oy * K), name, fill=(255, 255, 255), font=f)
    big.convert("RGB").save(os.path.join(ROOT, "preview_sheet.png"))
    print("preview_sheet.png", big.size)


# ------------------------------------------------------------------ preview_ingame.png
def pitch(W=858, H=396):
    im = Image.new("RGBA", (W, H), GRASS + (255,))
    d = ImageDraw.Draw(im)
    # stripes like the current game (vertical bands)
    bw = 54
    for i in range(0, W, bw):
        if (i // bw) % 2:
            d.rectangle((i, 0, i + bw - 1, H), fill=GRASS2 + (255,))
    cx, cy = W // 2, H // 2
    d.line((cx, 0, cx, H), fill=LINE, width=2)
    rx, ry = int(9.15 * 12.25), int(9.15 * 9.2)  # same zoom as the current game screenshot
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=LINE, width=2)
    d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=LINE)
    # touchline + penalty area arc hints at the edges
    d.line((0, 8, W, 8), fill=LINE, width=2)
    d.line((0, H - 9, W, H - 9), fill=LINE, width=2)
    return im


def preview_ingame():
    W, H = 858, 396
    im = pitch(W, H)
    looksA = [dict(KIT_A, skin=s, hair_shape=h, hair=c, headband=b) for s, h, c, b in [
        ("light", "short", "brown", None), ("dark", "afro", "black", None), ("tan", "spiky", "black", None),
        ("pale", "long", "ginger", "#ffd23c"), ("brown", "bald", "black", None)]]
    looksB = [dict(KIT_B, skin=s, hair_shape=h, hair=c, headband=b, sleeves=sl) for s, h, c, b, sl in [
        ("brown", "mohawk", "black", None, "short"), ("light", "long", "blonde", "#1f8a4c", "long"),
        ("dark", "short", "black", None, "short"), ("tan", "afro", "dark", "#ffffff", "short"),
        ("pale", "spiky", "blonde", None, "long")]]
    cache = {}

    def sheet(look, anim):
        key = (repr(sorted(look.items())), anim)
        if key not in cache:
            cache[key] = RC.make(anim, look)
        return cache[key]
    # (look, anim, dir, frame, x, y)
    spots = [
        (looksA[0], "run", "E", 2, 330, 180), (looksA[1], "run", "SE", 5, 250, 260), (looksA[2], "idle", "E", 0, 140, 200),
        (looksA[3], "run", "NE", 1, 300, 110), (looksA[4], "kick", "E", 3, 400, 214),
        (looksB[0], "slide_tackle", "W", 3, 452, 222), (looksB[1], "run", "W", 6, 560, 150), (looksB[2], "run", "SW", 3, 610, 300),
        (looksB[3], "idle", "W", 1, 720, 200), (looksB[4], "run", "S", 4, 520, 340),
    ]
    spots.sort(key=lambda s: s[5])
    for look, anim, d, f, x, y in spots:
        at = RC.atlas(anim)
        fr = RC.frame(sheet(look, anim), at, d, f)
        o = at["origin"][d]
        im.alpha_composite(fr, (x - o[0], y - o[1]))
        if anim == "kick":
            draw_ball(im, x + 9, y + 1, h=2)
    out = up(im, 2)
    dr = ImageDraw.Draw(out)
    f = font(22)
    dr.text((14, 24), "NEW: NES-remaster sprites (1x on the 858x396 view, shown at 2x)", fill=(255, 255, 255), font=f)
    shot = "/tmp/shots/P8_mid.png"
    if os.path.exists(shot):
        cur = Image.open(shot).convert("RGBA")
        cur = cur.crop((0, 0, min(cur.width, out.width), min(cur.height, out.height)))
        both = Image.new("RGBA", (out.width, out.height + cur.height + 40), (16, 16, 24, 255))
        both.alpha_composite(out, (0, 0))
        both.alpha_composite(cur, (0, out.height + 40))
        ImageDraw.Draw(both).text((14, out.height + 8), "CURRENT look (same 2x screen scale)", fill=(255, 255, 0), font=f)
        out = both
    out.convert("RGB").save(os.path.join(ROOT, "preview_ingame.png"))
    print("preview_ingame.png", out.size)


# ------------------------------------------------------------------ GIFs
def gif(frames, durations, path):
    pal_frames = [fr.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT) for fr in frames]
    pal_frames[0].save(path, save_all=True, append_images=pal_frames[1:], duration=durations, loop=0, disposal=1)
    print(os.path.basename(path), frames[0].size, len(frames))


def run_gif():
    look = PLAYERS[0][1]
    at = RC.atlas("run")
    sh = RC.make("run", look)
    sh2 = RC.make("run", PLAYERS[3][1])
    K = 3
    cw = 40
    W, H = cw * 8 + 8, at["frame_h"] * 2 + 16
    frames, durs = [], []
    for f in range(at["frames"]):
        im = Image.new("RGBA", (W, H), GRASS + (255,))
        for row, s in enumerate((sh, sh2)):
            for i, d in enumerate(DIRS):
                fr = RC.frame(s, at, d, f)
                o = at["origin"][d]
                gx, gy = 4 + i * cw + cw // 2, 6 + row * (at["frame_h"] + 4) + o[1]
                im.alpha_composite(fr, (gx - o[0], gy - o[1]))
        frames.append(up(im, K))
        durs.append(at["durations"][f] * 1.4)
    gif(frames, [int(x) for x in durs], os.path.join(ROOT, "run_8dir.gif"))


def kick_slide_gif():
    looks = [PLAYERS[1][1], PLAYERS[2][1]]
    dirs = ["E", "SE", "S", "SW", "W", "N"]
    K = 3
    cw, ch = 46, 50
    W, H = cw * len(dirs) + 8, ch * 2 + 8
    seq = []  # (anim, frame, dur)
    ai = RC.atlas("idle")
    for f in range(4):
        seq.append(("idle", f, ai["durations"][f]))
    ak = RC.atlas("kick")
    for f in range(ak["frames"]):
        seq.append(("kick", f, int(ak["durations"][f] * 1.5)))
    for f in range(4):
        seq.append(("idle", f, ai["durations"][f]))
    asl = RC.atlas("slide_tackle")
    for f in range(asl["frames"]):
        seq.append(("slide_tackle", f, int(asl["durations"][f] * 1.5)))
    seq.append(("idle", 0, 400))
    sheets = {(i, a): RC.make(a, lk) for i, lk in enumerate(looks) for a in ("idle", "kick", "slide_tackle")}
    frames, durs = [], []
    for step, (a, f, dur) in enumerate(seq):
        im = Image.new("RGBA", (W, H), GRASS + (255,))
        at = RC.atlas(a)
        kick_start = 4
        for row in range(2):
            for i, d in enumerate(dirs):
                ang = math.radians(DIRS.index(d) * 45)
                gx, gy = 4 + i * cw + cw // 2, 4 + row * ch + 38
                # ball for the kick
                ball = None
                if a == "kick" or (a == "idle" and step < kick_start):
                    k = 0 if a == "idle" else f
                    t = max(0, k - ak["contact_frame"]) if a == "kick" else 0
                    dist = 8.5 + t * 10
                    bx = gx + dist * math.cos(ang) + 1.4 * -math.sin(ang)
                    by = gy + (dist * math.sin(ang) + 1.4 * math.cos(ang)) * 0.75
                    ball = (bx, by, 3 * t if t else 0)
                fr = RC.frame(sheets[(row, a)], at, d, f)
                o = at["origin"][d]
                behind = ball and ball[1] < gy
                if ball and behind:
                    draw_ball(im, *ball)
                im.alpha_composite(fr, (gx - o[0], gy - o[1]))
                if ball and not behind:
                    draw_ball(im, *ball)
        frames.append(up(im, K))
        durs.append(dur)
    gif(frames, durs, os.path.join(ROOT, "kick_slide.gif"))


if __name__ == "__main__":
    which = sys.argv[1:] or ["sheet", "ingame", "gifs"]
    if "sheet" in which:
        preview_sheet()
    if "ingame" in which:
        preview_ingame()
    if "gifs" in which:
        run_gif()
        kick_slide_gif()
