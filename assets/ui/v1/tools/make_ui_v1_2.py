#!/usr/bin/env python3
"""SoccerPros v1.2 "full scale" run art (perks 2, camp, coins, heat, boss signatures, daily/locker/legend star,
FX strips, two more title cards) + previews/v1/ui_sheet2.png.

Called from make_ui_v1.py main(), so one command rebuilds everything and the single manifest:
    python3 assets/ui/v1/tools/make_ui_v1.py
(running this file directly does the same)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from px import *  # noqa
import icons2 as I2  # noqa
from PIL import Image, ImageDraw, ImageFont  # noqa

NEW_GROUPS = ("perks2", "camp", "coin", "heat", "signatures", "badges", "fx", "titles2")


def build(M):
    """M = the make_ui_v1 module (save(), title(), MANIFEST, OUTDIR)."""
    save = M.save
    for n, fn in I2.PERKS2.items():
        c = Canvas(24, 24); fn(c)
        save(c, f"perk_{n}", 2, "perks2", "perk icon (v1.2); 24 art px x2. Shown at 72 px (x1.5) on cards and 24 px "
             "(= 1 art px) in the HUD")
    for n, fn in I2.CAMPS.items():
        c = Canvas(32, 32); fn(c)
        save(c, f"camp_{n}", 2, "camp", "camp (between-rounds) choice icon; 32 art px x2")
    c = Canvas(16, 16); I2.coin(c)
    save(c, "coin_16", 1, "coin", "coin, 1:1 art (16 px). Use for 16 px HUD; for 24 px use coin_32 scaled 0.75 or "
         "this x1.5")
    save(c, "coin_32", 2, "coin", "same coin art x2")
    for i in range(5):
        c = Canvas(16, 16); I2.heat(c, i)
        save(c, f"heat_{i + 1}", 2, "heat", f"heat level {i + 1}/5 flame (yellow, orange, red, magenta, white-hot); "
             "16 art px x2; shown at 24 px")
    for n, fn in I2.SIGS.items():
        c = Canvas(24, 24); fn(c)
        save(c, f"sig_{n}", 2, "signatures", "boss signature emblem on an octagon plate (rim colour = boss accent); "
             "24 art px x2")
    c = Canvas(32, 32); I2.daily(c)
    save(c, "daily", 2, "badges", "Daily Run badge (calendar page + ball); 32 art px x2")
    c = Canvas(32, 32); I2.locker(c)
    save(c, "locker", 2, "badges", "locker (unlocks / collection) icon; 32 art px x2")
    c = Canvas(16, 16); I2.legend_star(c)
    save(c, "legend_star", 2, "badges", "legend star with laurel; 16 art px x2")
    # FX strips: drawn at 1x on the in-game sprite grid (scale 1)
    for name, fn, n, fw, fh in I2.FX:
        strip = Image.new("RGBA", (fw * n, fh), CLEAR)
        for i in range(n):
            strip.alpha_composite(fn(i).im, (i * fw, 0))
        strip.save(os.path.join(M.OUTDIR, name + ".png"))
        note = {"fx_power_trail": "fiery comet trail for a full-power shot. Head on the RIGHT (travel direction = +x): "
                                  "rotate to the ball's velocity, anchor the head (~x12,y8 in the frame) on the ball, "
                                  "loop frames at ~12-15 fps",
                "fx_impact": "tackle/shot impact starburst, play once at ~20 fps, centred on the contact point "
                             "(16,16); frame 0 is a white flash, 4-5 are sparks flying out",
                "fx_coin_pop": "coin hops up, spins (face/edge/face) and sparkles; play once ~12 fps, anchor bottom "
                               "centre (12,23) where the coin was earned"}[name]
        M.MANIFEST.append(dict(file=name + ".png", w=strip.width, h=fh, frames=n, frame_w=fw, frame_h=fh, scale=1,
                               group="fx", note=note + "; horizontal strip, 1x pixels (same grid as in-game sprites; "
                                                       "scale with the pitch)"))
    specs = [
        ("title_heat_up", "HEAT UP!", 320, 80, [YEL_L, YEL, ORANGE, ORANGE_D], RED_DD),
        ("title_daily", "DAILY RUN", 320, 80, [CYAN_L, CYAN, CYAN, CYAN_D], BLUE_DD),
    ]
    for name, text, w, h, ramp, sh in specs:
        im, k = M.title(text, w, h, ramp, OUT, sh)
        im.save(os.path.join(M.OUTDIR, name + ".png"))
        M.MANIFEST.append(dict(file=name + ".png", w=w, h=h, scale=k, group="titles2",
                               note=f"'{text}' in BoldPixels 16 px (font-pixel grid) x{k}, 1 font-px outline + "
                                    "drop shadow, centred on a transparent canvas. Font: BoldPixels by YukiPixels, "
                                    "CC BY-SA 4.0"))


def _checker(d, x, y, w, h, c1, c2, s=8):
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=c1)
    for cy in range(y, y + h, s):
        for cx in range(x, x + w, s):
            if ((cx - x) // s + (cy - y) // s) % 2:
                d.rectangle((cx, cy, min(cx + s - 1, x + w - 1), min(cy + s - 1, y + h - 1)), fill=c2)


def contact_sheet2(M):
    outdir, repo = M.OUTDIR, M.REPO
    font = ImageFont.truetype(M.FONT, 16)
    small = ImageFont.truetype(M.FONT, 8)
    W = 1400
    THEMES = [("dark", (36, 44, 60, 255), (44, 54, 72, 255), (220, 220, 210, 255)),
              ("light", (226, 222, 208, 255), (238, 234, 222, 255), (40, 36, 52, 255))]
    items = [m for m in M.MANIFEST if m["group"] in NEW_GROUPS]

    def layout(ms, fx_zoom=False):
        x, y, rh, placed = 16, 8, 0, []
        for m in ms:
            im = Image.open(os.path.join(outdir, m["file"])).convert("RGBA")
            if fx_zoom:
                im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
            if x + im.width > W // 2 - 16 and x > 16:
                x, y, rh = 16, y + rh + 20, 0
            placed.append((im, x, y, m["file"][:-4]))
            x += max(im.width, 80) + 12
            rh = max(rh, im.height)
        return placed, y + rh + 22

    blocks = []
    for g in NEW_GROUPS:
        ms = [m for m in items if m["group"] == g]
        blocks.append((g + (" (x3 zoom)" if g == "fx" else ""), *layout(ms, g == "fx")))
    # display-size check block: perks at 72 and 24, heat at 24, coin at 16 and 24
    chk = []
    x = 16
    for m in [m for m in items if m["group"] == "perks2"]:
        im = Image.open(os.path.join(outdir, m["file"])).convert("RGBA")
        chk.append((im.resize((72, 72), Image.NEAREST), x, 8, ""))
        chk.append((im.resize((24, 24), Image.NEAREST), x + 24, 84, ""))
        x += 82
        if x > W // 2 - 90:
            break
    chk2 = []
    x = 16
    for m in [m for m in items if m["group"] == "perks2"][len(chk) // 2:]:
        im = Image.open(os.path.join(outdir, m["file"])).convert("RGBA")
        chk2.append((im.resize((72, 72), Image.NEAREST), x, 122, ""))
        chk2.append((im.resize((24, 24), Image.NEAREST), x + 24, 198, ""))
        x += 82
    x = 16
    for f, s in [(f"heat_{i}", 24) for i in range(1, 6)] + [("coin_16", 16), ("coin_16", 24), ("coin_32", 24),
                                                           ("sig_sniper", 24), ("legend_star", 24)]:
        im = Image.open(os.path.join(outdir, f + ".png")).convert("RGBA")
        chk2.append((im.resize((s, s), Image.NEAREST), x, 236, f"{f}@{s}"))
        x += 62
    blocks.append(("display sizes (perks 72/24, heat 24, coin 16/24)", chk + chk2, 290))
    H = sum(b[2] + 24 for b in blocks) + 8
    sheet = Image.new("RGBA", (W, H), (24, 28, 40, 255))
    d = ImageDraw.Draw(sheet)
    d.fontmode = "1"
    oy = 0
    for g, placed, h in blocks:
        d.rectangle((0, oy, W, oy + 20), fill=(16, 12, 24, 255))
        d.text((10, oy + 2), g.upper(), font=font, fill=(252, 204, 60, 255))
        d.text((W // 2 + 10, oy + 2), "ON LIGHT", font=font, fill=(240, 236, 222, 255))
        oy += 22
        for k, (tn, bg, bg2, fg) in enumerate(THEMES):
            ox = k * (W // 2)
            d.rectangle((ox, oy, ox + W // 2 - 1, oy + h), fill=bg)
            for im, x, y, label in placed:
                _checker(d, ox + x, oy + y, im.width, im.height, bg, bg2)
                sheet.alpha_composite(im, (ox + x, oy + y))
                if label:
                    d.text((ox + x, oy + y + im.height + 2), label, font=small, fill=fg)
        oy += h + 2
    sheet.convert("RGB").save(os.path.join(repo, "previews", "v1", "ui_sheet2.png"))


if __name__ == "__main__":
    import make_ui_v1
    make_ui_v1.main()
