"""v1.2 "full scale" run art, drawn at 1x: perk icons (24), boss signatures (24), camp icons (32), coin (16),
heat flames (16), daily / locker (32), legend star (16) and FX frames. Same palette + 1 px outline as icons.py."""
import math
from px import *  # noqa
from icons import ball, arrow_head, boot, sparkle, heart  # noqa

SKIN, SKIN_D = C("f2b886"), C("c07a4a")
SKIN2, SKIN2_D = C("9a5a32"), C("6a3a1e")


# ---------------------------------------------------------------- helpers
def xf(ox, oy, ang, sc=1.0, flip=False):
    """local -> global transform: optional mirror (x -> -x), scale, rotate by ang degrees (clockwise on screen)"""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    fx = -1 if flip else 1
    return lambda x, y: (ox + sc * (fx * x * ca - y * sa), oy + sc * (fx * x * sa + y * ca))


def rpoly(L, T, pts, c):
    L.poly([T(x, y) for x, y in pts], c)


def rrect(L, T, x0, y0, x1, y1, c):
    rpoly(L, T, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c)


def ellipse(L, cx, cy, rx, ry, c):
    for y in range(L.im.height):
        for x in range(L.im.width):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                L.px(x, y, c)


def flame(L, cx, by, h, w, c, lean=0.0):
    """teardrop flame: round base at y=by, tip h px above, max width w; lean shifts the tip sideways."""
    for y in range(L.im.height):
        for x in range(L.im.width):
            t = (by - (y + 0.5)) / h
            if t < 0 or t > 1:
                continue
            if t < 0.35:
                f = math.sqrt(max(0, 1 - ((0.35 - t) / 0.37) ** 2))
            else:
                f = 1 - ((t - 0.35) / 0.65) ** 1.4
            hw = w / 2 * f
            xc = cx + lean * t * t
            if abs(x + 0.5 - xc) <= hw:
                L.px(x, y, c)


def gear(L, cx, cy, r_out, r_in, teeth, c, hole=None, phase=0):
    for y in range(L.im.height):
        for x in range(L.im.width):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy)
            a = (math.degrees(math.atan2(dy, dx)) - phase) % (360 / teeth)
            tooth = a < 360 / teeth / 2
            if d <= r_in or (tooth and d <= r_out):
                L.px(x, y, c)
    if hole:
        L.disc(cx, cy, hole, CLEAR)


def hand(L, T, skin, dark, cuff=None):
    """open hand in local coords: wrist at y=0, fingers pointing to -y (2 px fingers, 1 px gaps)."""
    rrect(L, T, -5, -7, 5, 0.5, skin)            # palm
    for fx, fl in ((-5, 6.5), (-2, 8.5), (1, 8.5), (4, 6.5)):
        rrect(L, T, fx, -7 - fl, fx + 0.95, -6, skin)
    rpoly(L, T, [(-5, -5), (-8.5, -9), (-10, -7.5), (-5.5, -1)], skin)   # thumb (on -x)
    if cuff:
        rrect(L, T, -5.5, 0, 5.5, 3.5, cuff)


def glove(L, T, body, palm, cuff, trim):
    """keeper glove, local coords as hand(): padded, fingers 2 px with 1 px gaps, thumb on +x"""
    rrect(L, T, -5, -8, 6, 1, body)
    for fx, fl in ((-5, 5), (-2, 6.5), (1, 6.5), (4, 5)):
        rrect(L, T, fx, -8 - fl, fx + 0.95, -7, body)
    rpoly(L, T, [(6, -6), (9, -10), (10.9, -8.9), (7.5, -1)], body)
    rrect(L, T, -5.5, 1, 6.5, 5, cuff)
    rrect(L, T, -5.5, 2.5, 6.5, 3, trim)


def plate(c, accent, dark=INK2, light=None):
    """boss signature backplate: octagon, accent rim, dark field"""
    L = c.layer()
    L.poly([(4, 0.5), (19, 0.5), (23, 4.5), (23, 19), (19, 23), (4, 23), (0.5, 19), (0.5, 4.5)], accent)
    c.paste(L, outline=None)
    L = c.layer()
    L.poly([(4, 1), (19, 1), (22, 4), (22, 19), (19, 22), (4, 22), (1, 19), (1, 4)], accent)
    c.paste(L)
    L = c.layer()
    L.poly([(5, 3), (18, 3), (20, 5), (20, 18), (18, 20), (5, 20), (3, 18), (3, 5)], dark)
    if light:
        L.rect(5, 1, 18, 1, light)
        L.rect(1, 5, 1, 18, light)
    c.im.alpha_composite(L.im)


# ================================================================= perks (24x24)
def p_poacher(c):
    L = c.layer()
    L.poly([(2, 1), (10, 6), (4, 11)], ORANGE)
    L.poly([(21, 1), (13, 6), (19, 11)], ORANGE)
    L.poly([(1, 9), (4, 6), (19, 6), (22, 9), (22, 12), (13, 21), (10, 21), (1, 12)], ORANGE)
    c.paste(L)
    L = c.layer()
    L.poly([(3.5, 3), (7, 6), (4.5, 7.5)], OUT)          # dark ear insides
    L.poly([(19.5, 3), (16, 6), (18.5, 7.5)], OUT)
    L.poly([(1, 12), (6, 13), (10, 16), (11.5, 21), (10, 21)], CREAM)   # white cheeks / muzzle
    L.poly([(22, 12), (17, 13), (13, 16), (11.5, 21), (13, 21)], CREAM)
    L.poly([(1, 12), (10, 21), (13, 21), (22, 12), (17, 13), (13, 16), (10, 16), (6, 13)], CREAM)
    L.rect(4, 6, 19, 6, ORANGE_L)                         # forehead light
    L.rect(10, 7, 13, 9, ORANGE_L)
    L.rect(10, 19, 13, 21, OUT)                           # nose
    L.rect(11, 19, 11, 19, DGREY)
    L.rect(6, 10, 8, 11, OUT); L.rect(15, 10, 17, 11, OUT)  # sly eyes
    L.rect(5, 9, 6, 9, OUT); L.rect(17, 9, 18, 9, OUT)
    L.px(8, 10, YEL); L.px(15, 10, YEL)
    c.im.alpha_composite(L.im)


def p_iron_lungs(c):
    L = c.layer()
    L.poly([(9, 7), (10, 9), (10, 21), (4, 22), (1, 19), (1, 12), (4, 7)], RED_L)
    L.poly([(14, 7), (13, 9), (13, 21), (19, 22), (22, 19), (22, 12), (19, 7)], RED_L)
    c.paste(L)
    L = c.layer()
    L.rect(2, 18, 9, 21, RED); L.rect(14, 18, 21, 21, RED)            # lower shade
    L.rect(5, 18, 9, 20, RED); L.rect(14, 18, 18, 20, RED)
    L.rect(3, 9, 4, 12, WHITE); L.rect(15, 9, 16, 10, PINK_L)          # gloss
    for x, y in ((3, 15), (7, 19), (20, 15), (16, 19)):                # iron rivets
        L.px(x, y, SILVER_L)
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.rect(10, 0, 13, 9, SILVER)                         # steel windpipe
    L.line([(11, 9), (7, 14)], SILVER, 2)
    L.line([(12, 9), (16, 14)], SILVER, 2)
    c.paste(L)
    L = c.layer()
    L.rect(10, 0, 10, 8, SILVER_L)
    for y in (2, 5):
        L.rect(10, y, 13, y, SILVER_D)                   # pipe rings
    c.im.alpha_composite(L.im)


def p_tiki_taka(c):
    V = [(11.5, 3.5), (20, 18.5), (3, 18.5)]
    L = c.layer()
    cols = [GREEN, GREEN, GREEN]
    for i in range(3):
        (x0, y0), (x1, y1) = V[i], V[(i + 1) % 3]
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy)
        ux, uy = dx / n, dy / n
        a = (x0 + ux * 4, y0 + uy * 4)
        b = (x1 - ux * 7, y1 - uy * 7)
        L.line([a, b], cols[i], 2)
        arrow_head(L, (x1 - ux * 3.5, y1 - uy * 3.5), (ux, uy), 3.2, cols[i])
    c.paste(L)
    L = c.layer()
    for (x, y) in V:
        L.disc(x, y, 2.6, CREAM)
    c.paste(L)
    L = c.layer()
    for (x, y) in V:
        L.px(int(x) - 1 if x % 1 == 0 else int(x), int(y) - 1 if y % 1 == 0 else int(y), WHITE)
    c.im.alpha_composite(L.im)


def p_long_ranger(c):
    L = c.layer()
    L.ring(11.5, 11.5, 7.5, 10, RED, mask=lambda x, y: abs(x) > 1.6 and abs(y) > 1.6)
    c.paste(L)
    L = c.layer()
    for (a, b) in (((11, 0), (12, 6)), ((11, 17), (12, 23)), ((0, 11), (6, 12)), ((17, 11), (23, 12))):
        L.rect(a[0], a[1], b[0], b[1], CREAM)
    c.paste(L)
    L = c.layer()
    ball(L, 11.5, 11.5, 3.4)
    c.paste(L)
    L = c.layer()
    L.ring(11.5, 11.5, 8.5, 10, RED_L, mask=lambda x, y: x < -1.6 and y < -1.6)
    c.im.alpha_composite(L.im)


def p_hothead(c):
    L = c.layer()
    flame(L, 6, 12, 11, 7, ORANGE, -2)
    flame(L, 12, 11, 11, 8, ORANGE, 1)
    flame(L, 17.5, 12, 10, 7, ORANGE, 2.5)
    c.paste(L)
    L = c.layer()
    flame(L, 6, 12, 7, 4, YEL, -1)
    flame(L, 12, 11, 7, 4, YEL, 1)
    flame(L, 17.5, 12, 6, 4, YEL, 1.5)
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.disc(11.5, 15, 7.6, RED)
    c.paste(L)
    L = c.layer()
    L.ring(11.5, 15, 6.4, 7.7, RED_D, mask=lambda x, y: x + y > 3)
    L.rect(7, 9, 9, 9, RED_L)
    # angry brows (V) + eyes
    L.line([(6, 11), (10, 13)], OUT); L.line([(6, 12), (9, 13)], OUT)
    L.line([(17, 11), (13, 13)], OUT); L.line([(17, 12), (14, 13)], OUT)
    L.rect(8, 14, 9, 15, WHITE); L.rect(14, 14, 15, 15, WHITE)
    L.px(9, 15, OUT); L.px(14, 15, OUT)
    # gritted teeth
    L.rect(8, 18, 15, 20, OUT)
    L.rect(9, 19, 14, 19, WHITE)
    L.px(11, 19, OUT); L.px(13, 19, OUT)
    c.im.alpha_composite(L.im)


def p_sweeper_keeper(c):
    L = c.layer()
    L.line([(20, 0), (4, 16)], BROWN, 2)              # broom handle
    c.paste(L)
    L = c.layer()
    L.line([(20, 0), (5, 15)], ORANGE_D)
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.poly([(3, 12), (10, 17), (6, 23), (0, 23), (0, 16)], YEL)   # bristles
    c.paste(L)
    L = c.layer()
    for (a, b) in (((1, 19), (0, 22)), ((3, 19), (2, 22)), ((5, 20), (4, 22)), ((6, 20), (6, 21))):
        L.line([a, b], YEL_D)
    L.line([(3, 13), (9, 17)], RED_D)
    L.line([(3, 14), (8, 17)], RED_D)
    c.im.alpha_composite(L.im)
    T = xf(16.5, 17.5, 0, 1.0, flip=True)
    L = c.layer()
    glove(L, T, GREEN, GREEN_L, CREAM, GREEN_D)
    c.paste(L)
    L = c.layer()
    rrect(L, T, -3.5, -6.5, 4.5, -2, GREEN_L)         # palm grip patch
    c.im.alpha_composite(L.im)


def p_second_wind(c):
    L = c.layer()
    # three gust lines, each ending in a curl drawn as explicit pixel runs
    for (y, x0, x1) in ((5, 2, 13), (11, 0, 17), (17, 3, 11)):
        L.rect(x0, y, x1, y + 1, CYAN_L)
        up = y != 17
        if up:   # curl up and back over the line
            L.rect(x1 + 1, y - 1, x1 + 2, y + 1, CYAN_L)
            L.rect(x1 + 3, y - 4, x1 + 4, y - 1, CYAN_L)
            L.rect(x1 - 1, y - 6, x1 + 3, y - 5, CYAN_L)
            L.rect(x1 - 2, y - 5, x1 - 1, y - 3, CYAN_L)
        else:    # curl down
            L.rect(x1 + 1, y, x1 + 2, y + 2, CYAN_L)
            L.rect(x1 + 3, y + 2, x1 + 4, y + 5, CYAN_L)
            L.rect(x1 - 1, y + 6, x1 + 3, y + 7, CYAN_L) if y + 7 < 24 else None
            L.rect(x1 - 1, y + 5, x1 + 3, y + 6, CYAN_L)
            L.rect(x1 - 2, y + 3, x1 - 1, y + 5, CYAN_L)
    c.paste(L)
    L = c.layer()
    L.rect(2, 11, 8, 11, WHITE)
    L.rect(3, 5, 7, 5, WHITE)
    L.rect(4, 17, 6, 17, WHITE)
    c.im.alpha_composite(L.im)


def p_glass_cannon(c):
    T = xf(12.5, 11.5, -22)
    L = c.layer()
    rpoly(L, T, [(-7, -4.5), (5, -3.2), (6, -4.2), (9, -4.2), (9, 4.2), (6, 4.2), (5, 3.2), (-7, 4.5),
                 (-9, 2.5), (-9, -2.5)], CYAN_L)
    rrect(L, T, -10.5, -1, -9, 1, CYAN)                                          # cascabel
    c.paste(L)
    L = c.layer()
    rpoly(L, T, [(-8, 2), (5, 1.5), (5, 3.2), (-7, 4.5), (-9, 2.5)], CYAN)        # under-shade
    rpoly(L, T, [(-6, -3.2), (4, -2.3), (4, -1.4), (-6, -1.8)], WHITE)           # glint
    rrect(L, T, 6, -4.2, 7, 4.2, CYAN)                                           # muzzle ring
    def P(x, y):
        a, b = T(x, y)
        return (round(a - 0.5), round(b - 0.5))
    L.line([P(0, -4), P(1.5, -1.5), P(-0.5, 0.5), P(1.5, 3)], OUT)   # the crack (clear of the wheel)
    L.line([P(1.5, -1.5), P(4, -2.2)], OUT)
    L.line([P(-0.5, 0.5), P(-3.5, 1)], OUT)
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.disc(8.5, 18.5, 4.6, BROWN)
    c.paste(L)
    L = c.layer()
    L.ring(8.5, 18.5, 1.6, 3.4, ORANGE_D)
    L.disc(8.5, 18.5, 1.2, GREY)
    c.im.alpha_composite(L.im)
    L = c.layer()                                     # flying shards
    L.poly([(21, 1), (23, 2), (21, 4)], CYAN_L)
    L.poly([(16, 1), (18, 1), (17, 3)], CYAN_L)
    c.paste(L)


def p_nutmeg_king(c):
    L = c.layer()
    L.poly([(7, 7), (16, 7), (17, 11), (6, 11)], BLUE)                     # shorts
    L.poly([(6, 11), (10, 11), (6, 20), (2, 20)], SKIN)                   # spread legs
    L.poly([(13, 11), (17, 11), (21, 20), (17, 20)], SKIN)
    L.rect(0, 20, 6, 22, OUT); L.rect(17, 20, 23, 22, OUT)                # boots, toes out
    c.paste(L)
    L = c.layer()
    L.rect(7, 7, 16, 7, BLUE_L)
    L.poly([(4.2, 15), (8.2, 15), (6, 20), (2, 20)], RED)                 # socks
    L.poly([(14.8, 15), (18.8, 15), (21, 20), (17, 20)], RED)
    L.rect(4, 15, 7, 15, WHITE); L.rect(16, 15, 19, 15, WHITE)
    L.px(1, 20, DGREY); L.px(22, 20, DGREY)
    c.im.alpha_composite(L.im)
    L = c.layer()
    ball(L, 11.5, 18.5, 3.4)
    c.paste(L)
    L = c.layer()
    L.rect(9, 22, 14, 22, LGREY)                                          # ball shadow/speed
    c.paste(L, outline=None)
    L = c.layer()                                     # crown
    L.poly([(6, 1), (8.5, 3.5), (11.5, -0.5), (14.5, 3.5), (17, 1), (17, 6), (6, 6)], GOLD)
    c.paste(L)
    L = c.layer()
    L.rect(6, 5, 17, 6, GOLD_D)
    L.px(11, 2, WHITE)
    L.px(8, 5, RED_L); L.px(11, 5, BLUE_L); L.px(15, 5, RED_L)
    c.im.alpha_composite(L.im)


def p_momentum(c):
    L = c.layer()
    for y, x0, x1 in ((9, 0, 4), (13, 1, 5), (17, 0, 4)):
        L.rect(x0, y, x1, y, CYAN_L)
    c.paste(L, outline=None)
    L = c.layer()
    L.disc(14, 14, 8.6, CREAM)
    c.paste(L)
    L = c.layer()
    L.ring(14, 14, 6.5, 8.7, CYAN_L, mask=lambda x, y: x + y > 2)
    L.disc(18, 17, 1.4, CYAN_L)
    L.disc(10, 10, 1.6, WHITE)
    L.px(11, 17, LGREY); L.px(16, 9, LGREY); L.px(13, 13, LGREY)
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.arc(14, 14, 11, 200, 290, ORANGE, 2)                 # rolling arrow over the top
    arrow_head(L, (22.5, 6), (1, 0.8), 3.4, ORANGE)
    c.paste(L)


def p_lucky_boots(c):
    L = c.layer()
    L.rect(11, 3, 16, 9, CREAM)
    boot(L, 6, 9, YEL, GOLD_D, sole=BROWN)
    c.paste(L)
    L = c.layer()
    L.rect(11, 3, 11, 8, LGREY); L.rect(11, 5, 16, 6, GREEN)
    L.rect(7, 10, 9, 18, YEL_L)
    c.im.alpha_composite(L.im)
    cx, cy = 5, 5.5                                   # clover: 4 separately outlined leaves
    for dx, dy in ((-2.4, -2.4), (2.4, -2.4), (-2.4, 2.4), (2.4, 2.4)):
        L = c.layer()
        L.disc(cx + dx, cy + dy, 2.7, GREEN)
        L.px(int(cx + dx - 1), int(cy + dy - 1), GREEN_L)
        c.paste(L)
    L = c.layer()
    L.line([(6, 10), (8, 14)], GREEN_D, 1)
    L.px(5, 5, GREEN_D)
    c.paste(L)


def p_wall_pass(c):
    L = c.layer()
    ball(L, 3.5, 19.5, 3.4)
    c.paste(L)
    L = c.layer()
    L.rect(18, 1, 22, 22, BRONZE)
    c.paste(L)
    L = c.layer()
    for r, y in enumerate(range(1, 22, 4)):
        L.rect(18, y + 3, 22, y + 3, BRONZE_DD)
        L.rect(18, y, 22, y, BRONZE_L)
        x = 20 if r % 2 == 0 else 22
        L.rect(x, y, x, y + 2, BRONZE_DD)
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.line([(7, 17), (14, 13)], YEL, 2)
    arrow_head(L, (17, 11.5), (1.4, -0.9), 3.4, YEL)
    c.paste(L)
    L = c.layer()
    L.line([(14, 9), (5, 3)], GREEN, 2)
    arrow_head(L, (2, 1.5), (-1.4, -0.9), 3.4, GREEN)
    c.paste(L)
    L = c.layer()
    sparkle(L, 17, 9, 2, WHITE, 0)
    c.paste(L, outline=None)


PERKS2 = dict(poacher=p_poacher, iron_lungs=p_iron_lungs, tiki_taka=p_tiki_taka, long_ranger=p_long_ranger,
              hothead=p_hothead, sweeper_keeper=p_sweeper_keeper, second_wind=p_second_wind,
              glass_cannon=p_glass_cannon, nutmeg_king=p_nutmeg_king, momentum=p_momentum, lucky_boots=p_lucky_boots,
              wall_pass=p_wall_pass)


# ================================================================= boss signatures (24x24 on an octagon plate)
def s_iron_curtain(c):
    plate(c, SILVER, SILVER_DD, SILVER_L)
    L = c.layer()
    L.rect(5, 6, 18, 18, SILVER)
    c.paste(L)
    L = c.layer()
    for x in (5, 9, 14):                       # corrugated steel panels
        L.rect(x, 6, x, 18, SILVER_L)
        L.rect(x + 3 if x != 14 else 18, 6, x + 3 if x != 14 else 18, 18, SILVER_D)
    for x, y in ((6, 7), (11, 7), (16, 7), (6, 17), (11, 17), (16, 17)):
        L.px(x, y, OUT)
    L.rect(5, 12, 18, 12, SILVER_D)
    c.im.alpha_composite(L.im)


def s_sniper(c):
    plate(c, RED, C("2a1420"), RED_L)
    L = c.layer()
    L.rect(4, 9, 19, 10, CREAM); L.rect(4, 9, 5, 19, CREAM); L.rect(18, 9, 19, 19, CREAM)   # goal
    c.paste(L)
    L = c.layer()
    for x in range(7, 18, 2):
        L.rect(x, 11, x, 19, DGREY)
    for y in (13, 16):
        L.rect(6, y, 17, y, DGREY)
    L.rect(4, 9, 19, 9, WHITE)
    c.im.alpha_composite(L.im)
    # crosshair on the top corner, no outline so it stays thin and sharp
    L = c.layer()
    L.ring(15, 12, 3.2, 4.4, RED_L, mask=lambda x, y: abs(x) > 1.2 and abs(y) > 1.2)
    L.rect(15, 5, 15, 9, RED_L); L.rect(15, 15, 15, 18, RED_L)
    L.rect(8, 12, 12, 12, RED_L); L.rect(18, 12, 20, 12, RED_L)
    L.px(15, 12, WHITE)
    c.im.alpha_composite(drop_shadow(L.im, OUT, 1, 1))


def s_press_gang(c):
    plate(c, ORANGE, C("2e1a14"), ORANGE_L)
    L = c.layer()
    for ang in (45, 135, 225, 315):
        a = math.radians(ang)
        ux, uy = math.cos(a), math.sin(a)
        L.line([(11.5 + ux * 10 - 0.5, 11.5 + uy * 10 - 0.5), (11.5 + ux * 7.5 - 0.5, 11.5 + uy * 7.5 - 0.5)],
               ORANGE_L, 2)
        arrow_head(L, (11.5 + ux * 4.4, 11.5 + uy * 4.4), (-ux, -uy), 3.0, ORANGE_L)
    c.paste(L)
    L = c.layer()
    ball(L, 11.5, 11.5, 3.0)
    c.paste(L)


def s_fortress(c):
    plate(c, BLUE, BLUE_DD, BLUE_L)
    L = c.layer()
    L.rect(5, 7, 18, 20, GREY)
    for x in (5, 9, 13, 17):
        L.rect(x, 4, min(x + 1, 18), 7, GREY)         # battlements
    c.paste(L)
    L = c.layer()
    L.rect(17, 7, 18, 20, SILVER_D)
    L.rect(5, 7, 18, 7, LGREY)
    for y in (10, 13, 16, 19):
        L.rect(5, y, 18, y, SILVER_D)
    c.im.alpha_composite(L.im)
    L = c.layer()                                     # keeper glove on the tower face
    L.rect(8, 12, 14, 17, GREEN)
    for x, top in ((8, 9), (10, 8), (12, 8), (14, 9)):
        L.rect(x, top, x, 12, GREEN)
    L.rect(15, 13, 16, 14, GREEN); L.rect(16, 12, 16, 12, GREEN)
    L.rect(8, 18, 14, 19, CREAM)
    c.paste(L)
    L = c.layer()
    L.rect(9, 13, 12, 16, GREEN_L)
    L.rect(14, 12, 14, 17, GREEN_D)
    c.im.alpha_composite(L.im)


def s_flair(c):
    plate(c, PURPLE, PURPLE_DD, PURPLE_L)
    L = c.layer()
    L.rect(6, 3, 10, 9, WHITE)
    boot(L, 3, 9, PINK_L, WHITE, sole=PINK_D)
    c.paste(L)
    L = c.layer()
    L.rect(6, 5, 10, 6, PURPLE)
    L.rect(4, 10, 6, 19, PINK)
    c.im.alpha_composite(L.im)
    L = c.layer()
    sparkle(L, 17, 5, 3, YEL_L, 0)
    sparkle(L, 20, 13, 2, CYAN_L, 0)
    c.paste(L)


def s_engine_room(c):
    plate(c, YEL, INK2, YEL_L)
    L = c.layer()
    gear(L, 9, 9.5, 6.8, 4.9, 7, GOLD, hole=2.0)
    c.paste(L)
    L = c.layer()
    gear(L, 16, 16, 5.2, 3.6, 6, SILVER, hole=1.5, phase=15)
    c.paste(L)
    L = c.layer()
    L.ring(9, 9.5, 2.0, 3.6, GOLD_L, mask=lambda x, y: x + y < 0)
    L.ring(9, 9.5, 2.0, 3.6, GOLD_D, mask=lambda x, y: x + y > 2)
    L.ring(16, 16, 1.5, 2.8, SILVER_L, mask=lambda x, y: x + y < 0)
    c.im.alpha_composite(L.im)


SIGS = dict(iron_curtain=s_iron_curtain, sniper=s_sniper, press_gang=s_press_gang, fortress=s_fortress,
            flair=s_flair, engine_room=s_engine_room)


# ================================================================= camp (32x32)
def k_training(c):
    L = c.layer()
    for (x, h) in ((3, 13), (13, 10)):
        L.poly([(x + 4, 31 - h - 1), (x + 5, 31 - h - 1), (x + 8, 28), (x + 1, 28)], ORANGE)
        L.rect(x - 1, 28, x + 10, 30, ORANGE)
    c.paste(L)
    L = c.layer()
    for (x, h) in ((3, 13), (13, 10)):
        y = 31 - h + 5
        L.poly([(x + 2.6, y), (x + 6.4, y), (x + 6.9, y + 2), (x + 2.1, y + 2)], CREAM)
        L.rect(x - 1, 30, x + 10, 30, ORANGE_D)
        L.line([(x + 4, 31 - h), (x + 1, 28)], ORANGE_L)
    c.im.alpha_composite(L.im)
    # whistle with a short cord loop
    L = c.layer()
    L.disc(22, 13, 6.2, SILVER)
    L.rect(22, 7, 31, 12, SILVER)
    c.paste(L)
    L = c.layer()
    L.rect(22, 7, 30, 7, SILVER_L)
    L.disc(19.5, 11, 2, SILVER_L)
    L.ring(22, 13, 4.6, 6.3, SILVER_D, mask=lambda x, y: x + y > 2)
    L.rect(27, 10, 30, 10, OUT)
    L.disc(22, 13, 1.8, OUT)
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.ring(13, 6, 3, 4.2, RED)                     # cord ring
    L.line([(16, 8), (18, 9)], RED, 1)
    c.paste(L)


def k_bonding(c):
    T1 = xf(7.5, 27, 17, flip=True)
    T2 = xf(24.5, 27, -17)
    L = c.layer()
    hand(L, T1, SKIN, SKIN_D, BLUE)
    c.paste(L)
    L = c.layer()
    hand(L, T2, SKIN2, SKIN2_D, RED)
    c.paste(L)
    L = c.layer()
    rrect(L, T1, 3.5, -6.5, 5, 0, SKIN_D)
    rrect(L, T2, 3.5, -6.5, 5, 0, SKIN2_D)
    rrect(L, T1, -5.5, 0, 5.5, 0.9, BLUE_L)
    rrect(L, T2, -5.5, 0, 5.5, 0.9, RED_L)
    c.im.alpha_composite(L.im)
    L = c.layer()                                     # the slap
    for a in (-90, -45, -135):
        r = math.radians(a)
        L.line([(16 + 4 * math.cos(r), 8 + 4 * math.sin(r)), (16 + 7 * math.cos(r), 8 + 7 * math.sin(r))],
               YEL, 2)
    c.paste(L)


def k_scout(c):
    L = c.layer()
    L.rect(4, 8, 13, 26, DGREY)
    L.rect(18, 8, 27, 26, DGREY)
    L.rect(5, 4, 12, 8, DGREY); L.rect(19, 4, 26, 8, DGREY)       # eyepieces
    L.rect(13, 11, 18, 17, DGREY)                                  # bridge
    c.paste(L)
    L = c.layer()
    L.rect(4, 8, 13, 9, GREY); L.rect(18, 8, 27, 9, GREY)
    L.rect(4, 8, 4, 26, GREY); L.rect(18, 8, 18, 26, GREY)
    L.rect(13, 11, 18, 11, GREY)
    L.rect(15, 12, 16, 16, SILVER_L)
    L.rect(5, 6, 12, 6, GREY); L.rect(19, 6, 26, 6, GREY)
    L.rect(13, 21, 13, 26, OUT)
    for x0 in (4, 18):
        L.rect(x0, 20, x0 + 9, 20, OUT)
        L.rect(x0 + 1, 21, x0 + 8, 27, BLUE_D)                 # lenses
        L.rect(x0 + 2, 22, x0 + 7, 26, BLUE)
        L.rect(x0 + 2, 22, x0 + 3, 23, BLUE_L)
        L.px(x0 + 4, 22, WHITE)
    c.im.alpha_composite(L.im)


def k_market(c):
    L = c.layer()
    L.poly([(3, 2), (20, 2), (24, 6), (24, 29), (3, 29)], CREAM)    # contract
    c.paste(L)
    L = c.layer()
    L.poly([(20, 2), (24, 6), (20, 6)], LGREY)
    L.rect(6, 5, 15, 6, OUT)                                   # heading
    for y in (10, 13, 16):
        L.rect(6, y, 21, y, GREY)
    L.rect(6, 19, 14, 19, GREY)
    L.rect(3, 29, 24, 29, LGREY); L.rect(24, 6, 24, 29, LGREY)
    # signature squiggle
    L.line([(6, 25), (8, 23), (9, 26), (11, 23), (12, 26), (14, 24)], BLUE_D)
    L.rect(6, 27, 17, 27, GREY)
    c.im.alpha_composite(L.im)
    L = c.layer()                                     # pen
    T = xf(23, 20, -55)
    rrect(L, T, -2, -12, 2, 4, BLUE)
    rpoly(L, T, [(-2, 4), (2, 4), (0, 8.5)], GOLD)
    c.paste(L)
    L = c.layer()
    rrect(L, T, -2, -12, -1, 4, BLUE_L)
    rrect(L, T, -2, -8, 2, -7, GOLD)
    c.im.alpha_composite(L.im)


def k_rest(c):
    L = c.layer()
    L.poly([(15.5, 4), (30, 27), (1, 27)], ORANGE)
    L.rect(0, 27, 31, 29, GREEN_D)
    c.paste(L)
    L = c.layer()
    L.poly([(15.5, 4), (30, 27), (21, 27)], ORANGE_D)          # shaded side
    L.poly([(15.5, 12), (21, 27), (10, 27)], OUT)              # doorway
    L.poly([(15.5, 15), (19, 27), (15.5, 27)], INK2)
    L.line([(15, 4), (2, 26)], ORANGE_L)
    L.rect(0, 27, 31, 27, GREEN)
    L.rect(14, 1, 15, 4, BROWN)                                # pole
    c.im.alpha_composite(L.im)
    L = c.layer()                                     # zZ
    for (x, y, s) in ((22, 2, 4), (27, 7, 3)):
        L.rect(x, y, x + s, y, CYAN_L)
        L.line([(x + s, y), (x, y + s)], CYAN_L)
        L.rect(x, y + s, x + s, y + s, CYAN_L)
    c.paste(L)


CAMPS = dict(training=k_training, bonding=k_bonding, scout=k_scout, market=k_market, rest=k_rest)


# ================================================================= coin (16x16)
def coin(c, ox=0, oy=0, w=7.5):
    """gold coin with an embossed ball; w = horizontal radius (for the spin frames)"""
    cx, cy = ox + 8, oy + 8
    L = c.layer()
    ellipse(L, cx, cy, max(0.8, w - 0.0), 7.4, GOLD_D)
    c.paste(L)
    L = c.layer()
    ellipse(L, cx - (0.5 if w > 3 else 0), cy - 0.5, max(0.6, w - 1), 6.4, GOLD)
    if w > 5:
        ball(L, cx - 0.5, cy - 0.5, 4.0, GOLD_L, GOLD_DD, None)
        L.rect(int(cx) - 5, int(cy) - 5, int(cx) - 5, int(cy) - 4, WHITE)
        L.px(int(cx) - 4, int(cy) - 6, WHITE)
    elif w > 2:
        L.rect(int(cx) - 1, int(cy) - 4, int(cx) - 1, int(cy) + 2, GOLD_L)
    c.im.alpha_composite(L.im)


# ================================================================= heat flames (16x16)
HEAT = [  # (outer, mid, core, height, width)
    (YEL_D, YEL, YEL_L, 8, 7),
    (ORANGE_D, ORANGE, YEL, 10, 9),
    (RED_D, RED, ORANGE, 12, 11),
    (PURPLE_D, PINK, PINK_L, 14, 12),
    (BLUE_L, WHITE, WHITE, 15, 12),
]


def heat(c, lvl):
    outer, mid, core, h, w = HEAT[lvl]
    by = 15.2
    L = c.layer()
    flame(L, 8, by, h, w, outer, 0.8)
    if lvl >= 2:
        sx = 3.0 if lvl >= 3 else 4.0
        flame(L, sx, by - 0.5, h * 0.55, max(4, w * 0.38), outer, -1.5)
        flame(L, 16 - sx + 0.2, by - 0.5, h * 0.62, max(4, w * 0.38), outer, 1.5)
    c.paste(L)
    L = c.layer()
    flame(L, 8, by - 0.5, h * 0.8, w - 3, mid, 0.6)
    if lvl >= 2:
        flame(L, 4.2, by - 1, h * 0.4, max(1.5, w * 0.2), mid, -1)
        flame(L, 12.0, by - 1, h * 0.45, max(1.5, w * 0.2), mid, 1)
    flame(L, 8, by - 0.8, h * 0.5, max(2.5, w - 6.5), core, 0.3)
    c.im.alpha_composite(L.im)
    if lvl >= 3:
        L = c.layer()
        for (x, y) in (((1, 4), (14, 2)) if lvl == 4 else ((14, 3),)):
            L.px(x, y, WHITE if lvl == 4 else PINK_L)
        c.paste(L, outline=None)


# ================================================================= daily / locker (32) and legend star (16)
def daily(c):
    L = c.layer()
    L.rect(3, 5, 28, 29, CREAM)
    c.paste(L)
    L = c.layer()
    L.rect(3, 5, 28, 11, CYAN)
    L.rect(3, 5, 28, 5, CYAN_L)
    L.rect(3, 11, 28, 11, CYAN_D)
    L.rect(3, 29, 28, 29, LGREY); L.rect(28, 12, 28, 29, LGREY)
    for x in range(6, 27, 5):                     # grid of days
        for y in (14, 18, 22, 26):
            if not (10 <= x <= 21 and 14 <= y <= 26):
                L.rect(x, y, x + 1, y + 1, LGREY)
    L.poly([(24, 29), (28, 25), (28, 29)], CLEAR)     # dog-ear
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.poly([(24, 29), (24, 25), (28, 25)], LGREY)
    c.paste(L)
    L = c.layer()
    for x in (8, 22):                             # binder rings
        L.rect(x, 2, x + 1, 7, SILVER)
    c.paste(L)
    L = c.layer()
    for x in (8, 22):
        L.px(x, 2, SILVER_L)
    c.im.alpha_composite(L.im)
    L = c.layer()
    ball(L, 16, 20.5, 5.4)
    c.paste(L)


def locker(c):
    L = c.layer()
    L.rect(6, 1, 25, 30, BLUE_D)
    c.paste(L)
    L = c.layer()
    L.rect(8, 3, 23, 28, BLUE)
    L.rect(8, 3, 23, 3, BLUE_L); L.rect(8, 3, 8, 28, BLUE_L)
    L.rect(23, 4, 23, 28, BLUE_D); L.rect(9, 28, 23, 28, BLUE_D)
    for y in (6, 8, 10):                          # vents
        L.rect(11, y, 20, y, BLUE_DD)
    L.rect(11, 14, 17, 18, CREAM)                # name / number plate
    L.rect(11, 18, 17, 18, LGREY)
    L.rect(13, 15, 15, 15, OUT); L.rect(15, 15, 15, 17, OUT)   # "7"
    L.rect(20, 15, 21, 21, SILVER); L.rect(20, 15, 21, 15, SILVER_L)  # handle
    L.rect(20, 21, 21, 21, SILVER_D)
    L.rect(6, 6, 7, 7, SILVER); L.rect(6, 24, 7, 25, SILVER)   # hinges
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.disc(20.5, 24.5, 1.6, GOLD)                # padlock-ish
    c.paste(L)


def star_pts(cx, cy, r, ri, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        a = math.radians(rot + i * 180 / n)
        rr = r if i % 2 == 0 else ri
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def legend_star(c):
    for side in (-1, 1):                          # laurel: leaves on an arc hugging the star's lower half
        L = c.layer()
        for a in (95, 125, 155, 185):
            ang = math.radians(a)
            ex = 8 + side * 6.3 * math.sin(ang)
            ey = 8.5 - 6.3 * math.cos(ang)
            L.rect(round(ex - 1), round(ey - 1), round(ex), round(ey - 1) + 1, GREEN)
        c.paste(L)
    L = c.layer()
    L.poly(star_pts(8, 7.2, 6.4, 2.8), GOLD)
    c.paste(L)
    L = c.layer()
    L.rect(7, 4, 7, 6, GOLD_L); L.px(6, 6, GOLD_L)
    L.px(9, 9, GOLD_D); L.px(10, 9, GOLD_D); L.px(8, 10, GOLD_D)
    c.im.alpha_composite(L.im)


# ================================================================= FX frames (1x, in-game pixel grid)
def fx_power_trail(i):
    """16x16 frame: comet heading RIGHT (head at x~12), tail licks left; frames flicker."""
    c = Canvas(16, 16)
    rnd = [((i * 7 + k * 5) % 6) for k in range(8)]
    L = c.layer()
    # tail as tapered wedge with wobble
    for x in range(0, 13):
        t = (12 - x) / 12
        hw = 3.6 * (1 - t) + 0.6
        wob = math.sin(x * 0.9 + i * 1.3) * 1.0 * t
        for y in range(16):
            if abs(y + 0.5 - (8 + wob)) <= hw:
                L.px(x, y, RED if t > 0.45 else ORANGE)
    L.disc(12.5, 8, 3.6, ORANGE)
    c.paste(L, outline=RED_D)
    L = c.layer()
    for x in range(3, 13):
        t = (12 - x) / 12
        hw = 1.8 * (1 - t)
        wob = math.sin(x * 0.9 + i * 1.3) * 1.0 * t
        for y in range(16):
            if abs(y + 0.5 - (8 + wob)) <= hw:
                L.px(x, y, YEL)
    L.disc(12.5, 8, 2.4, YEL_L)
    L.disc(13, 7.5, 1.2, WHITE)
    c.im.alpha_composite(L.im)
    L = c.layer()                                   # embers
    for k in range(3):
        ex = (i * 3 + k * 5) % 9
        ey = 3 + (k * 5 + i * 2) % 10
        L.px(ex, ey, YEL if (i + k) % 2 else ORANGE_L)
    c.im.alpha_composite(L.im)
    return c


def fx_impact(i):
    c = Canvas(32, 32)
    cx = cy = 16
    if i == 0:
        L = c.layer(); L.disc(cx, cy, 3.5, WHITE); c.paste(L, outline=YEL)
        return c
    R = [0, 9, 13, 14.5, 15, 15][i]
    ri = [0, 3.5, 5, 6.5, 9, 12][i]
    L = c.layer()
    col = [None, YEL, YEL, ORANGE, ORANGE_D, RED_D][i]
    if i <= 3:
        L.poly(star_pts(cx, cy, R, ri, 8, -90 + i * 6), col)
        c.paste(L)
        L = c.layer()
        L.poly(star_pts(cx, cy, R * 0.62, ri * 0.6, 8, -90 + i * 6), YEL_L if i < 3 else YEL)
        L.disc(cx, cy, [0, 3, 3.5, 2.5][i], WHITE)
        c.im.alpha_composite(L.im)
        if i == 3:
            L = c.layer(); L.disc(cx, cy, 4.5, CLEAR);
            a = __import__("numpy").array(c.im)
            yy, xx = __import__("numpy").mgrid[0:32, 0:32] + 0.5
            a[(xx - cx) ** 2 + (yy - cy) ** 2 < 4.2 ** 2] = 0
            c.im = Image.fromarray(a)
    else:
        # broken ring of sparks flying out
        L = c.layer()
        for k in range(8):
            a = math.radians(k * 45 + 22 - 90)
            r0 = ri
            x, y = cx + r0 * math.cos(a), cy + r0 * math.sin(a)
            x2, y2 = cx + (r0 + (3 if i == 4 else 1.5)) * math.cos(a), cy + (r0 + (3 if i == 4 else 1.5)) * math.sin(a)
            L.line([(x - 0.5, y - 0.5), (x2 - 0.5, y2 - 0.5)], YEL if i == 4 else ORANGE_L, 2 if i == 4 else 1)
        c.paste(L, outline=OUT if i == 4 else None)
    return c


def fx_coin_pop(i):
    """24x24 frame: coin hops up and spins (face -> edge -> face), then sparkles."""
    c = Canvas(24, 24)
    oy = [12, 8, 5, 3, 2, 2][i]
    w = [5.5, 3.5, 1.0, 3.5, 5.5, 5.5][i]
    S = Canvas(12, 12)
    # small 10px coin drawn locally
    L = S.layer()
    ellipse(L, 6, 6, max(0.7, w), 5.2, GOLD_D)
    S.paste(L)
    L = S.layer()
    ellipse(L, 6 - (0.4 if w > 2 else 0), 5.6, max(0.5, w - 0.9), 4.4, GOLD)
    if w > 4:
        ball(L, 5.6, 5.6, 2.4, GOLD_L, GOLD_D, None)
        L.px(3, 3, WHITE)
    elif w > 2:
        L.rect(5, 3, 5, 8, GOLD_L)
    S.im.alpha_composite(L.im)
    c.im.alpha_composite(S.im, (6, oy))
    L = c.layer()
    if i >= 3:
        for (x, y, r, col) in [((3, 6, 2, YEL_L), (20, 4, 2, WHITE), (19, 14, 1, YEL_L)),
                               ((2, 4, 2, WHITE), (21, 7, 2, YEL_L), (4, 14, 1, WHITE)),
                               ((1, 2, 1, YEL_L), (21, 2, 2, WHITE), (20, 12, 1, WHITE), (3, 10, 2, YEL_L))][i - 3]:
            sparkle(L, x, y, r, col, 0)
    if i == 0:
        for x, y in ((4, 21), (19, 21)):
            L.px(x, y, YEL_L)
    c.paste(L, outline=None)
    return c


FX = [  # name, fn, frames, frame w, h
    ("fx_power_trail", fx_power_trail, 6, 16, 16),
    ("fx_impact", fx_impact, 6, 32, 32),
    ("fx_coin_pop", fx_coin_pop, 6, 24, 24),
]
