#!/usr/bin/env python3
"""SoccerPros v1 UI art. Everything is drawn at 1x on a pixel grid and exported with nearest-neighbour.

    python3 assets/ui/v1/tools/make_ui_v1.py      (writes assets/ui/v1/*.png, manifest.json, previews/v1/ui_sheet.png,
                                                   + v1.2 art via make_ui_v1_2.py and previews/v1/ui_sheet2.png)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from px import *  # noqa
import icons as IC  # noqa
from PIL import Image, ImageDraw, ImageFont  # noqa

OUTDIR = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(OUTDIR)))
FONT = os.path.join(REPO, "assets", "fonts", "boldpixels.woff")
MANIFEST = []


def save(canvas_or_img, name, scale, group, note=""):
    im = canvas_or_img.im if isinstance(canvas_or_img, Canvas) else canvas_or_img
    big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    big.save(os.path.join(OUTDIR, name + ".png"))
    MANIFEST.append(dict(file=name + ".png", w=big.width, h=big.height, art_px=[im.width, im.height], scale=scale,
                         group=group, **({"note": note} if note else {})))
    return big


# ------------------------------------------------------------------ control buttons (48x48 art -> 96x96)
BTN = {
    "pass": (GREEN, GREEN_L, GREEN_D, GREEN_DD, YEL, "pass_"),
    "shoot": (RED, RED_L, RED_D, RED_DD, YEL, "shoot"),
    "skill": (PURPLE, PURPLE_L, PURPLE_D, PURPLE_DD, YEL, "skill"),
    "tackle": (BLUE, BLUE_L, BLUE_D, BLUE_DD, YEL, "tackle"),
    "slide": (ORANGE, ORANGE_L, ORANGE_D, BROWN, BLUE_L, "slide"),
    "switch": (YEL, YEL_L, YEL_D, BROWN, BLUE, "switch"),
    "contain": (CYAN, CYAN_L, CYAN_D, BLUE_DD, BLUE_D, "contain"),
}


def button(name, down):
    face, light, dark, deep, acc, glyph = BTN[name]
    c = Canvas(48, 48)
    cy = 24.5 if down else 22.5
    L = c.layer()
    if not down:  # the button's side (thickness), visible under the face when up
        L.disc(24, 25.0, 21.5, deep)
    L.disc(24, cy, 21.5, dark)
    c.paste(L)
    L = c.layer()
    # rim bevel: light top-left, dark bottom-right (inverted when pressed)
    hi, lo = (dark, light) if down else (light, dark)
    L.ring(24, cy, 18.5, 21.5, hi, mask=lambda x, y: x + y < -3)
    L.ring(24, cy, 18.5, 21.5, face, mask=lambda x, y: -3 <= x + y <= 3)
    L.ring(24, cy, 18.5, 21.5, lo, mask=lambda x, y: x + y > 3)
    L.ring(24, cy, 17.5, 18.5, OUT)
    L.disc(24, cy, 17.5, dark if down else face)
    # face gloss: a light crescent top-left (not when pressed)
    if not down:
        L.ring(24, cy, 14.5, 16.5, light, mask=lambda x, y: x < -2 and y < -2 and x + y < -14)
    c.im.alpha_composite(L.im)
    g = Canvas(24, 24)
    getattr(IC, "g_" + glyph.rstrip("_"))(g, 0, 0, acc)
    gi = drop_shadow(g.im, deep, 0, 1)
    c.im.alpha_composite(gi, (12, int(cy - 12.5) + (1 if down else 0)))
    return c


def buttons():
    for n in BTN:
        for down in (False, True):
            save(button(n, down), f"btn_{n}" + ("_down" if down else ""), 2, "buttons",
                 "round control button; '_down' = pressed (face sunk 2 art px, bevel inverted)" if not down else "")


# ------------------------------------------------------------------ joystick
def joystick():
    c = Canvas(64, 64)
    L = c.layer()
    L.disc(32, 32, 31, (16, 12, 24, 120))           # translucent well
    L.ring(32, 32, 28, 31, DGREY)
    L.ring(32, 32, 29, 30.2, GREY, mask=lambda x, y: x + y < -6)
    L.ring(32, 32, 27, 28, (16, 12, 24, 200))
    L.ring(32, 32, 14, 15, (240, 236, 222, 60))     # inner guide ring
    c.paste(L)
    L = c.layer()
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        tip = (32 + 25 * math.cos(a), 32 + 25 * math.sin(a))
        IC.arrow_head(L, tip, (math.cos(a), math.sin(a)), 3.6, CREAM)
    c.paste(L)
    save(c, "joy_base", 2, "joystick", "semi-transparent well (alpha 120) with a solid rim and 4 direction chevrons; "
         "centre the knob on it; max knob travel ~36 px from centre at 128 px")
    k = Canvas(28, 28)
    L = k.layer()
    L.disc(14, 15, 12.5, DGREY)
    L.disc(14, 13.5, 12.5, LGREY)
    k.paste(L)
    L = k.layer()
    L.disc(14, 13.5, 12.5, CREAM)
    L.ring(14, 13.5, 10.5, 12.6, GREY, mask=lambda x, y: x + y > 4)
    L.ring(14, 13.5, 10.5, 12.6, WHITE, mask=lambda x, y: x + y < -6)
    L.ring(14, 13.5, 6.5, 7.6, GREY)                    # grip ring
    L.ring(14, 13.5, 3.5, 4.5, LGREY)
    L.rect(7, 6, 8, 7, WHITE)
    k.im.alpha_composite(L.im)
    save(k, "joy_knob", 2, "joystick", "thumb knob")


# ------------------------------------------------------------------ Focus meter (80x10 -> 160x20, fill 78x8 -> 156x16)
def focus_meter():
    f = Canvas(80, 10)
    L = f.layer()
    L.rect(0, 0, 79, 9, OUT)
    L.rect(1, 1, 78, 8, INK2)
    L.rect(1, 1, 78, 1, (16, 12, 24, 255))
    for x in range(1, 79):
        if x % 13 == 0:
            L.rect(x, 2, x, 7, DGREY)        # segment ticks (under the fill)
    f.im.alpha_composite(L.im)
    save(f, "focus_frame", 2, "focus", "draw first; then focus_fill at (2,2) in 160x20 space, cropped to "
         "round(156 * focus) px wide")
    g = Canvas(78, 8)
    L = g.layer()
    L.rect(0, 0, 77, 7, CYAN)
    L.rect(0, 0, 77, 1, CYAN_L)
    L.rect(0, 2, 77, 2, WHITE)
    L.rect(0, 6, 77, 7, CYAN_D)
    for x in range(0, 78, 6):                # diagonal energy stripes
        for y in range(2, 6):
            xx = x + (5 - y)
            if xx < 78:
                L.px(xx, y, CYAN_L)
    for x in range(12, 78, 13):
        L.rect(x, 3, x, 5, CYAN_D)          # ticks stay readable over the fill
    L.rect(77, 0, 77, 7, WHITE)             # bright leading edge
    g.im.alpha_composite(L.im)
    save(g, "focus_fill", 2, "focus", "the charge bar; crop from the left. The rightmost column is a bright edge: "
         "if you crop, re-draw a 2 px white edge at the cut or accept the plain bar")


# ------------------------------------------------------------------ perk icons (24 -> 48)
def perks():
    for n, fn in IC.PERKS.items():
        c = Canvas(24, 24)
        fn(c)
        save(c, f"perk_{n}", 2, "perks")


# ------------------------------------------------------------------ card frames (60x84 -> 120x168)
TRIM = {"common": (BRONZE, BRONZE_L, BRONZE_D, BRONZE_DD), "rare": (SILVER, SILVER_L, SILVER_D, SILVER_DD),
        "legend": (GOLD, GOLD_L, GOLD_D, GOLD_DD)}
INNER = {"common": (C("2e2a3a"), C("3a3548")), "rare": (C("26304a"), C("31405e")), "legend": (C("3a2440"), C("4a2e52"))}


def card(tier):
    base, light, dark, deep = TRIM[tier]
    c = Canvas(60, 84)
    L = c.layer()
    # rounded outer body
    L.rect(1, 0, 58, 83, base)
    L.rect(0, 1, 59, 82, base)
    c.paste(L, outline=None)
    L = c.layer()
    # bevel on the trim
    L.rect(1, 0, 58, 0, OUT); L.rect(1, 83, 58, 83, OUT); L.rect(0, 1, 0, 82, OUT); L.rect(59, 1, 59, 82, OUT)
    L.rect(1, 1, 58, 1, light); L.rect(1, 1, 1, 82, light)
    L.rect(1, 82, 58, 82, dark); L.rect(58, 2, 58, 82, dark)
    # inner panel
    bg, bg2 = INNER[tier]
    L.rect(4, 4, 55, 79, OUT)
    L.rect(5, 5, 54, 78, bg)
    L.rect(5, 5, 54, 5, deep)
    # icon window (rounded square, 32x32 at (14,10)) -> 48x48 icon at (36,28) in 120x168 space
    L.rect(15, 10, 44, 41, OUT); L.rect(14, 11, 45, 40, OUT)
    L.rect(16, 11, 43, 40, bg2); L.rect(15, 12, 44, 39, bg2)
    L.rect(16, 11, 43, 11, deep)
    # name plate band
    L.rect(5, 46, 54, 56, OUT)
    L.rect(5, 47, 54, 55, base)
    L.rect(5, 47, 54, 47, light)
    L.rect(5, 55, 54, 55, dark)
    # text area lines (decor) for the description
    for y in (62, 68, 74):
        pass
    c.im.alpha_composite(L.im)
    L = c.layer()
    # corner studs
    for x, y in ((2, 2), (55, 2), (2, 79), (55, 79)):
        L.rect(x, y, x + 2, y + 2, light if tier != "common" else dark)
        L.px(x + 2, y + 2, deep)
    if tier == "rare":
        for x in (8, 49):
            L.rect(x, 50, x + 2, 52, CYAN); L.px(x, 50, WHITE)
    if tier == "legend":
        IC.sparkle(L, 29.5, 79.5, 4, GOLD_L, 0) if False else None
        for x in (8, 49):
            L.rect(x, 50, x + 2, 52, PINK_L); L.px(x, 50, WHITE)
        # crest on the top edge
        L.poly([(25, 0), (34, 0), (34, 3), (29.5, 6), (25, 3)], GOLD)
        L.rect(26, 1, 33, 1, GOLD_L)
    c.im.alpha_composite(L.im)
    if tier == "legend":
        L = c.layer()
        L.poly([(26, 0), (33, 0), (33, 3), (29.5, 5.5), (26, 3)], GOLD)
        L.rect(27, 1, 32, 1, GOLD_L)
        L.rect(29, 2, 30, 3, PINK_L)
        c.im.alpha_composite(L.im)
        L = c.layer()
        for (x, y) in ((50, 15), (9, 36)):
            IC.sparkle(L, x, y, 3, GOLD_L, 0)
        c.paste(L)
    return c


def cards():
    for t, name in (("common", "card_common"), ("rare", "card_rare"), ("legend", "card_legend")):
        save(card(t), name, 2, "cards", "perk card frame. Layout (120x168 px): icon slot 48x48 at (36,28); name "
             "plate (12,96)-(108,110), text on the trim colour; description area (12,116)-(108,154) on the dark panel")


# ------------------------------------------------------------------ round badges (32 -> 64)
ROUND = {
    "park": (GREEN, GREEN_L, GREEN_D, C("bfe8ff")),
    "street_cup": (GREY, LGREY, SILVER_D, C("bfe8ff")),
    "district": (BLUE, BLUE_L, BLUE_D, C("ffd8a0")),
    "city": (PURPLE, PURPLE_L, PURPLE_D, C("2a2450")),
    "regional": (RED, RED_L, RED_D, C("bfe8ff")),
    "final": (GOLD, GOLD_L, GOLD_D, C("4a2e52")),
}


def badge_scene(name, L, sky):
    # all drawn inside the disc (centre 16,15.5, r 11.5), clipped later
    if name == "park":
        L.rect(0, 20, 31, 31, GREEN_D)
        L.rect(0, 20, 31, 20, GREEN)
        L.rect(15, 15, 17, 22, BROWN)
        L.disc(16, 11.5, 6.2, GREEN)
        L.disc(14.5, 10, 2.5, GREEN_L)
        L.disc(18, 14, 2.8, GREEN_D)
        L.rect(6, 19, 7, 20, CREAM); L.rect(24, 18, 25, 20, CREAM)   # goal posts in the distance
        L.rect(6, 18, 25, 18, CREAM) if False else None
    elif name == "street_cup":
        L.rect(0, 18, 31, 31, DGREY)
        L.rect(0, 18, 31, 18, GREY)
        for x in (5, 13, 21, 29):
            L.rect(x, 23, x + 3, 23, YEL)
        L.rect(9, 6, 10, 18, DGREY)                   # street lamp
        L.rect(9, 6, 14, 7, DGREY)
        L.rect(13, 8, 15, 8, YEL_L)
        tmp = Layer(L.im.width, L.im.height)
        IC.ball(tmp, 21, 17, 3.6)
        L.im.alpha_composite(add_outline(tmp.im))
    elif name == "district":
        L.rect(0, 22, 31, 31, GREEN_D)
        for (x, w, h, roof) in ((4, 8, 7, RED), (12, 8, 9, ORANGE_D), (20, 8, 6, RED_D)):
            L.rect(x, 22 - h, x + w - 1, 22, CREAM)
            L.poly([(x - 1, 22 - h), (x + w / 2 - 0.5, 22 - h - 4), (x + w, 22 - h)], roof)
            L.rect(x + 2, 22 - h + 2, x + 3, 22 - h + 3, BLUE_D)
            L.rect(x + w - 3, 20, x + w - 2, 22, BROWN)
    elif name == "city":
        for (x, w, h, col) in ((4, 6, 13, DGREY), (10, 7, 18, SILVER_D), (17, 5, 10, DGREY), (22, 6, 15, SILVER_D)):
            L.rect(x, 26 - h, x + w - 1, 26, col)
            for yy in range(26 - h + 2, 25, 3):
                for xx in range(x + 1, x + w - 1, 2):
                    if (xx * 7 + yy * 3) % 5 != 0:
                        L.px(xx, yy, YEL)
        L.rect(0, 25, 31, 31, OUT)
        L.disc(24, 6, 2.2, YEL_L)                     # moon
    elif name == "regional":
        L.poly([(0, 24), (10, 8), (19, 24)], SILVER_D)
        L.poly([(10, 24), (21, 5), (32, 24)], DGREY)
        L.poly([(21, 5), (17.5, 11), (19.5, 10), (21, 12), (23, 10), (24.5, 11)], WHITE)
        L.poly([(10, 8), (7.5, 12), (9, 11.5), (10.5, 13), (12.5, 12)], LGREY)
        L.rect(0, 23, 31, 31, GREEN_D)
    elif name == "final":
        L.disc(16, 15.5, 11, PURPLE_DD)
        for a in range(0, 360, 30):                    # rays
            r = math.radians(a)
            L.line([(16, 15), (16 + 12 * math.cos(r), 15 + 12 * math.sin(r))], PURPLE_D)


def trophy(L, ox, oy):
    # 20x22 trophy
    L.ring(ox + 3.5, oy + 6, 2.2, 4.0, GOLD, mask=lambda x, y: x < 0.5)
    L.ring(ox + 16.5, oy + 6, 2.2, 4.0, GOLD, mask=lambda x, y: x > -0.5)
    L.poly([(ox + 3, oy + 1), (ox + 17, oy + 1), (ox + 16, oy + 8), (ox + 12, oy + 12), (ox + 8, oy + 12),
            (ox + 4, oy + 8)], GOLD)
    L.rect(ox + 9, oy + 12, ox + 11, oy + 15, GOLD_D)
    L.rect(ox + 6, oy + 16, ox + 14, oy + 18, GOLD)
    L.rect(ox + 5, oy + 19, ox + 15, oy + 21, BROWN)


def badge(name, idx):
    base, light, dark, sky = ROUND[name]
    c = Canvas(32, 32)
    L = c.layer()
    L.disc(16, 16, 15.5, dark)
    c.paste(L, outline=None)
    L = c.layer()
    L.ring(16, 16, 14.5, 15.5, OUT)
    L.ring(16, 16, 12.5, 14.5, light, mask=lambda x, y: x + y < -2)
    L.ring(16, 16, 12.5, 14.5, base, mask=lambda x, y: -2 <= x + y <= 4)
    L.ring(16, 16, 12.5, 14.5, dark, mask=lambda x, y: x + y > 4)
    L.ring(16, 16, 11.5, 12.5, OUT)
    L.disc(16, 16, 11.5, sky)
    c.im.alpha_composite(L.im)
    S = Layer(32, 32)
    badge_scene(name, S, sky)
    # clip the scene to the inner disc
    import numpy as np
    a = np.array(S.im)
    yy, xx = np.mgrid[0:32, 0:32] + 0.5
    a[(xx - 16) ** 2 + (yy - 16) ** 2 > 11.5 ** 2] = 0
    c.im.alpha_composite(Image.fromarray(a))
    if name == "final":
        T = Layer(32, 32)
        trophy(T, 6, 5)
        T.rect(9, 3, 9, 3, GOLD) if False else None
        T.im = add_outline(T.im)
        tl = Layer(32, 32)
        tl.im = T.im
        tl.rect(10, 7, 11, 11, GOLD_L)             # shine
        tl.rect(15, 21, 21, 21, GOLD_D) if False else None
        c.im.alpha_composite(tl.im)
    # round pips on the bottom of the rim (1..6)
    P = Layer(32, 32)
    n = idx + 1
    for i in range(n):
        a = math.radians(90 + (i - (n - 1) / 2) * 13)
        x, y = 16 + 13.5 * math.cos(a), 16 + 13.5 * math.sin(a)
        P.rect(round(x - 1), round(y - 1), round(x), round(y), YEL_L if name != "final" else WHITE)
    c.im.alpha_composite(add_outline(P.im))
    return c


def badges():
    for i, n in enumerate(ROUND):
        save(badge(n, i), f"round_{n}", 2, "rounds", f"tournament round {i + 1}/6; pips on the rim = round number")


# ------------------------------------------------------------------ title cards (BoldPixels, chunky outline)
def title(text, w, h, ramp, outline=OUT, shadow=None):
    font = ImageFont.truetype(FONT, 16)
    x0, y0, x1, y1 = font.getbbox(text)
    tw, th = x1 - x0, y1 - y0
    pad = 3
    m = Image.new("L", (tw + 2 * pad, th + 2 * pad + 1), 0)
    d = ImageDraw.Draw(m)
    d.fontmode = "1"
    d.text((pad - x0, pad - y0), text, font=font, fill=255)
    import numpy as np
    g = np.array(m) > 127
    H, W = g.shape
    img = np.zeros((H, W, 4), np.uint8)
    # gradient fill by row (font-pixel grid)
    rows = [y for y in range(H) if g[y].any()]
    top, bot = rows[0], rows[-1]
    for y in range(H):
        t = (y - top) / max(1, bot - top)
        col = ramp[min(len(ramp) - 1, int(t * len(ramp)))]
        img[y][g[y]] = col
    # top-left highlight on each glyph pixel whose upper neighbour is empty
    for y in range(1, H):
        for x in range(W):
            if g[y, x] and not g[y - 1, x] and y - top < 2:
                img[y, x] = WHITE
    im = Image.fromarray(img)
    im = add_outline(im, outline, eight=True)          # chunky 8-way outline
    if shadow is not None:
        im = drop_shadow(im, shadow, 1, 1)
        im = drop_shadow(im, shadow, 0, 1)
    # trim and pick the largest whole scale that fits
    bb = im.getbbox()
    im = im.crop(bb)
    k = max(1, min(w // im.width, h // im.height))
    big = im.resize((im.width * k, im.height * k), Image.NEAREST)
    out = Image.new("RGBA", (w, h), CLEAR)
    out.alpha_composite(big, ((w - big.width) // 2, (h - big.height) // 2))
    return out, k


def titles():
    specs = [
        ("title_eliminated", "ELIMINATED", 320, 80, [RED_L, RED, RED, RED_D], RED_DD),
        ("title_champions", "CHAMPIONS", 320, 80, [GOLD_L, GOLD, GOLD, GOLD_D], GOLD_DD),
        ("title_focus", "FOCUS", 160, 40, [CYAN_L, CYAN, CYAN, CYAN_D], BLUE_DD),
    ]
    for name, text, w, h, ramp, sh in specs:
        im, k = title(text, w, h, ramp, OUT, sh)
        im.save(os.path.join(OUTDIR, name + ".png"))
        MANIFEST.append(dict(file=name + ".png", w=w, h=h, scale=k, group="titles",
                             note=f"'{text}' in BoldPixels 16 px (font-pixel grid) x{k}, 1 font-px outline + "
                                  "drop shadow, centred on a transparent canvas. Font: BoldPixels by YukiPixels, "
                                  "CC BY-SA 4.0"))


# ------------------------------------------------------------------ contact sheet
def contact_sheet():
    items = [m for m in MANIFEST]
    groups = []
    for g in ("buttons", "joystick", "focus", "perks", "cards", "rounds", "titles"):
        groups.append((g, [m for m in items if m["group"] == g]))
    font = ImageFont.truetype(FONT, 16)
    W = 1200
    rows = []
    for g, ms in groups:
        x, y, rh = 16, 28, 0
        placed = []
        for m in ms:
            im = Image.open(os.path.join(OUTDIR, m["file"])).convert("RGBA")
            if x + im.width > W - 16:
                x, y = 16, y + rh + 26
                rh = 0
            placed.append((im, x, y, m["file"][:-4]))
            x += max(im.width, 70) + 14
            rh = max(rh, im.height)
        rows.append((g, placed, y + rh + 30))
    H = sum(r[2] for r in rows) + 10
    sheet = Image.new("RGBA", (W, H), (36, 44, 60, 255))
    d = ImageDraw.Draw(sheet)
    d.fontmode = "1"
    oy = 0
    for g, placed, h in rows:
        d.rectangle((0, oy, W, oy + 20), fill=(24, 28, 40, 255))
        d.text((10, oy + 2), g.upper(), font=font, fill=(252, 204, 60, 255))
        # checker under the art so transparency reads
        for im, x, y, label in placed:
            for cy_ in range(oy + y, oy + y + im.height, 8):
                for cx_ in range(x, x + im.width, 8):
                    if ((cx_ - x) // 8 + (cy_ - oy - y) // 8) % 2:
                        d.rectangle((cx_, cy_, min(cx_ + 7, x + im.width - 1), min(cy_ + 7, oy + y + im.height - 1)),
                                    fill=(44, 54, 72, 255))
            sheet.alpha_composite(im, (x, oy + y))
            d.text((x, oy + y + im.height + 2), label, font=ImageFont.truetype(FONT, 8), fill=(220, 220, 210, 255))
        oy += h
    # phone-size check: the buttons at 64 px on a pitch-green strip
    os.makedirs(os.path.join(REPO, "previews", "v1"), exist_ok=True)
    sheet.convert("RGB").save(os.path.join(REPO, "previews", "v1", "ui_sheet.png"))


def main():
    buttons()
    joystick()
    focus_meter()
    perks()
    cards()
    badges()
    titles()
    import make_ui_v1_2 as V12          # v1.2 "full scale" run art (same manifest)
    V12.build(sys.modules[__name__])
    man = dict(
        name="SoccerPros v1 UI", version=1,
        note="Pixel art drawn at 1x and exported with nearest-neighbour (scale = export factor). Transparent "
             "backgrounds. Palette matches assets/ui (outline #100c18, cream #f0ecde). Rebuild: python3 "
             "assets/ui/v1/tools/make_ui_v1.py",
        credits={"font": "Title cards use BoldPixels by YukiPixels (yukipixels.itch.io/boldpixels), CC BY-SA 4.0 "
                         "(https://creativecommons.org/licenses/by-sa/4.0/); rendered to images and outlined."},
        files=MANIFEST)
    json.dump(man, open(os.path.join(OUTDIR, "manifest.json"), "w"), indent=1)
    contact_sheet()
    V12.contact_sheet2(sys.modules[__name__])
    print(len(MANIFEST), "files")


if __name__ == "__main__":
    main()
