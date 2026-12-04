"""24x24 1x icons: button glyphs (mono cream) and perk icons (full colour)."""
import math
from px import *  # noqa


def ball(L, cx, cy, r, body=CREAM, mark=OUT, shade=LGREY):
    """small football: white disc, lower-right shade, centre pentagon and three rim patches (clipped)."""
    inside = lambda x, y: (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r
    for y in range(L.im.height):
        for x in range(L.im.width):
            if not inside(x, y):
                continue
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            col = body
            if shade is not None and (dx + 0.9) ** 2 + (dy + 0.9) ** 2 > (r - 0.2) ** 2:
                col = shade
            pr = max(1.1, r * 0.34)
            ang = math.atan2(dy, dx)
            # pentagon radius along this angle
            k = math.cos(math.pi / 5) / math.cos(((ang + math.pi / 2) % (2 * math.pi / 5)) - math.pi / 5)
            if math.hypot(dx, dy) <= pr * k + 0.15:
                col = mark
            if r >= 3.5:
                for a in (-90, 30, 150):
                    ex, ey = (r + 0.2) * math.cos(math.radians(a)), (r + 0.2) * math.sin(math.radians(a))
                    if math.hypot(dx - ex, dy - ey) <= r * 0.36 + 0.1:
                        col = mark
            L.px(x, y, col)


def arrow_head(L, tip, direction, size, c):
    x, y = tip
    dx, dy = direction
    n = math.hypot(dx, dy)
    dx, dy = dx / n, dy / n
    px_, py_ = -dy, dx
    L.poly([(x, y), (x - dx * size + px_ * size, y - dy * size + py_ * size),
            (x - dx * size - px_ * size, y - dy * size - py_ * size)], c)


def boot(L, ox, oy, body, trim, studs=OUT, flip=False, sole=None):
    """side-view football boot pointing right, ~18x14: collar, sloped vamp, rounded toe, sole + studs."""
    fx = (lambda x: ox + (17 - x)) if flip else (lambda x: ox + x)
    pts = [(1, 0), (7, 0), (8, 4), (12, 6), (15, 7), (17, 9), (17, 11), (16, 12), (1, 12)]
    L.poly([(fx(x), oy + y) for x, y in pts], body)
    L.rect(min(fx(1), fx(7)), oy, max(fx(1), fx(7)), oy + 1, trim)              # collar
    L.rect(min(fx(1), fx(16)), oy + 11, max(fx(1), fx(16)), oy + 12, sole or trim)  # sole
    for x, y in ((9, 5), (11, 6), (13, 7)):                                     # laces
        L.px(fx(x), oy + y + 1, trim)
    for sx in (3, 9, 14):
        x = fx(sx)
        L.rect(x - 1, oy + 13, x, oy + 13, studs)


# ---------------------------------------------------------------- button glyphs (cream + one accent)
def g_pass(c, ox, oy, acc):
    L = c.layer()
    ball(L, ox + 5.5, oy + 12, 5.3)
    c.paste(L)
    L = c.layer()
    L.rect(ox + 12, oy + 10, ox + 17, oy + 13, CREAM)
    L.poly([(ox + 17, oy + 5), (ox + 23, oy + 11.5), (ox + 17, oy + 18)], CREAM)
    L.rect(ox + 12, oy + 13, ox + 17, oy + 13, LGREY)
    c.paste(L)


def g_shoot(c, ox, oy, acc):
    L = c.layer()
    for y, x0 in ((7, 1), (12, 0), (17, 2)):
        L.rect(ox + x0, oy + y - 1, ox + 9, oy + y, acc)
    c.paste(L)
    L = c.layer()
    ball(L, ox + 15.5, oy + 12, 7.4)
    c.paste(L)


def sparkle(L, cx, cy, r, c, w=1):
    L.poly([(cx, cy - r), (cx + w + 0.5, cy - w - 0.5), (cx + r, cy), (cx + w + 0.5, cy + w + 0.5), (cx, cy + r),
            (cx - w - 0.5, cy + w + 0.5), (cx - r, cy), (cx - w - 0.5, cy - w - 0.5)], c)


def g_skill(c, ox, oy, acc):
    L = c.layer()
    sparkle(L, ox + 10, oy + 13, 9, CREAM, 2)
    c.paste(L)
    L = c.layer()
    sparkle(L, ox + 19, oy + 5, 4, acc, 0)
    c.paste(L)
    L = c.layer()
    ball(L, ox + 10.5, oy + 13.5, 2.6, CREAM, acc)
    c.im.alpha_composite(L.im)


def g_tackle(c, ox, oy, acc):
    L = c.layer()
    L.rect(ox + 5, oy + 1, ox + 10, oy + 6, acc)          # sock
    boot(L, ox + 3, oy + 6, CREAM, LGREY)
    c.paste(L)
    L = c.layer()
    L.line([(ox + 21, oy + 9), (ox + 23, oy + 7)], acc)
    L.rect(ox + 21, oy + 13, ox + 23, oy + 13, acc)
    L.line([(ox + 21, oy + 17), (ox + 23, oy + 19)], acc)
    c.paste(L, outline=None)


def g_slide(c, ox, oy, acc):
    L = c.layer()
    L.line([(ox + 2, oy + 3), (ox + 9, oy + 12)], acc, 4)           # leg
    boot(L, ox + 7, oy + 9, CREAM, LGREY)
    c.paste(L)
    L = c.layer()
    for (x, y, r) in ((3, 20, 2.2), (6.5, 21, 1.8)):
        L.disc(ox + x, oy + y, r, LGREY)
    c.paste(L)


def g_switch(c, ox, oy, acc):
    L = c.layer()
    L.arc(ox + 12, oy + 12, 8.5, 200, 320, CREAM, 3)
    arrow_head(L, (ox + 21.5, oy + 9), (0.5, 1), 4, CREAM)
    L.arc(ox + 12, oy + 12, 8.5, 20, 140, CREAM, 3)
    arrow_head(L, (ox + 2.5, oy + 15), (-0.5, -1), 4, CREAM)
    c.paste(L)
    L = c.layer()
    L.disc(ox + 12, oy + 12, 2.6, acc)
    c.paste(L)


def shield_shape(L, ox, oy, w, h, c):
    L.poly([(ox, oy), (ox + w, oy), (ox + w, oy + h * 0.55), (ox + w / 2, oy + h), (ox, oy + h * 0.55)], c)


def g_contain(c, ox, oy, acc):
    L = c.layer()
    shield_shape(L, ox + 3, oy + 2, 18, 20, CREAM)
    c.paste(L)
    L = c.layer()
    shield_shape(L, ox + 6, oy + 5, 12, 13, acc)
    L.rect(ox + 6, oy + 9, ox + 18, oy + 11, CREAM)   # the 'hold' bar
    c.im.alpha_composite(L.im)


BUTTON_GLYPHS = dict(pass_=g_pass, shoot=g_shoot, skill=g_skill, tackle=g_tackle, slide=g_slide, switch=g_switch,
                     contain=g_contain)


# ---------------------------------------------------------------- perk icons (24x24, full colour)
def p_curl_merchant(c):
    L = c.layer()
    pts = []
    for i in range(0, 61):
        ang = math.radians(180 + 90 * i / 60)
        pts.append((round(20 + 13 * math.cos(ang)), round(19 + 13 * math.sin(ang))))
    for i in range(len(pts) - 1):
        if (i // 7) % 2 == 0 and i < 54:
            L.line([pts[i], pts[i + 1]], YEL, 2)
    arrow_head(L, (23, 7), (1, 0), 4, YEL)
    c.paste(L)
    L = c.layer()
    ball(L, 5.5, 18.5, 4.8)
    c.paste(L)


def p_rocket_boot(c):
    L = c.layer()
    L.poly([(1, 20), (6, 14), (8, 17), (4, 23)], ORANGE)
    L.poly([(0, 16), (5, 13), (6, 15), (2, 18)], YEL)
    L.poly([(3, 23), (7, 18), (8, 20), (6, 23)], RED)
    c.paste(L)
    L = c.layer()
    L.rect(9, 2, 14, 8, RED)
    boot(L, 6, 8, RED, WHITE)
    L.rect(7, 8, 13, 9, WHITE)
    c.paste(L)


def p_magnet_touch(c):
    L = c.layer()
    L.ring(12, 9.5, 4, 9, RED, mask=lambda x, y: y <= 0.5)
    L.rect(3, 9, 7, 13, RED)
    L.rect(16, 9, 20, 13, RED)
    L.rect(3, 12, 7, 14, LGREY)
    L.rect(16, 12, 20, 14, LGREY)
    c.paste(L)
    L = c.layer()
    for x, y in ((5, 17), (18, 17)):
        L.rect(x, y, x, y + 1, BLUE_L)
    ball(L, 11.5, 19, 4.1)
    c.paste(L)


def heart(L, ox, oy, s, col):
    # s = scale (1 -> 18x16)
    L.disc(ox + 5 * s, oy + 5 * s, 4.9 * s, col)
    L.disc(ox + 13 * s, oy + 5 * s, 4.9 * s, col)
    L.poly([(ox + 0.4 * s, oy + 6.5 * s), (ox + 17.6 * s, oy + 6.5 * s), (ox + 9 * s, oy + 16 * s)], col)


def p_engine(c):
    L = c.layer()
    L.rect(2, 5, 19, 18, GREY)
    L.rect(20, 9, 22, 14, GREY)
    c.paste(L)
    L = c.layer()
    L.rect(4, 7, 17, 16, GREEN)
    L.rect(4, 7, 17, 7, GREEN_L)
    L.rect(4, 16, 17, 16, GREEN_D)
    L.rect(2, 5, 19, 5, LGREY)
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.poly([(12, 3), (6, 12), (10, 12), (8, 20), (15, 10), (11, 10), (14, 3)], YEL)
    c.paste(L)


def p_ghost_runner(c):
    L = c.layer()
    for y, x0 in ((7, 0), (11, 1), (15, 0)):
        L.rect(x0, y, x0 + 4, y, CYAN_L)
    c.paste(L, outline=None)
    L = c.layer()
    L.disc(14, 10, 7.5, CREAM)
    L.rect(7, 10, 21, 18, CREAM)
    for i, x in enumerate((7, 12, 17)):
        L.poly([(x, 18), (x + 4.5, 18), (x + 2, 21)], CREAM)
    L.recolor_where(lambda x, y: x >= 19 and y > 4, LGREY)
    c.paste(L)
    L = c.layer()
    L.rect(11, 8, 12, 10, OUT)
    L.rect(16, 8, 17, 10, OUT)
    c.im.alpha_composite(L.im)


def p_wall(c):
    L = c.layer()
    L.rect(1, 4, 22, 20, BRONZE)
    c.paste(L)
    L = c.layer()
    for r, y in enumerate((4, 8, 12, 16)):
        L.rect(1, y + 3, 22, y + 3, BRONZE_DD)
        off = 0 if r % 2 == 0 else 4
        for x in range(1 + off, 23, 8):
            if x > 1:
                L.rect(x - 1, y, x - 1, y + 2, BRONZE_DD)
        L.rect(1, y, 22, y, BRONZE_L)
    c.im.alpha_composite(L.im)


def p_cat_keeper(c):
    L = c.layer()
    L.poly([(3, 2), (9, 7), (4, 10)], ORANGE)
    L.poly([(20, 2), (14, 7), (19, 10)], ORANGE)
    L.disc(11.5, 13, 8.6, ORANGE)
    c.paste(L)
    L = c.layer()
    L.poly([(4.5, 5), (7, 7), (5, 8)], PINK_L)
    L.poly([(18.5, 5), (16, 7), (18, 8)], PINK_L)
    for y in (6, 8):
        L.rect(9, y, 14, y, ORANGE_D)
    L.rect(6, 11, 8, 13, GREEN)
    L.rect(15, 11, 17, 13, GREEN)
    L.rect(7, 11, 7, 13, OUT)
    L.rect(16, 11, 16, 13, OUT)
    L.rect(10, 15, 13, 17, CREAM)
    L.rect(11, 15, 12, 15, PINK)
    for x0, x1 in ((0, 5), (18, 23)):
        L.rect(x0, 15, x1, 15, CREAM)
    c.im.alpha_composite(L.im)


def p_focus_plus(c):
    L = c.layer()
    L.poly([(0, 12), (6, 6), (17, 6), (23, 12), (17, 18), (6, 18)], CREAM)
    c.paste(L)
    L = c.layer()
    L.disc(11.5, 12, 4.6, CYAN)
    L.disc(11.5, 12, 2.2, OUT)
    L.rect(10, 9, 10, 10, WHITE)
    c.im.alpha_composite(L.im)
    L = c.layer()
    L.rect(17, 0, 19, 7, GREEN)
    L.rect(14, 2, 22, 4, GREEN)
    c.paste(L)


def p_showboat(c):
    L = c.layer()
    L.rect(1, 9, 22, 10, OUT)
    L.poly([(2, 9), (10, 9), (10, 13), (8, 15), (4, 15), (2, 13)], OUT)
    L.poly([(13, 9), (21, 9), (21, 13), (19, 15), (15, 15), (13, 13)], OUT)
    c.paste(L, outline=None)
    L = c.layer()
    L.rect(4, 11, 5, 11, PURPLE_L)
    L.rect(15, 11, 16, 11, PURPLE_L)
    L.rect(4, 12, 4, 12, PURPLE_L)
    L.rect(15, 12, 15, 12, PURPLE_L)
    c.im.alpha_composite(L.im)
    L = c.layer()
    sparkle(L, 19, 3, 3, YEL, 0)
    sparkle(L, 4, 19, 3, YEL, 0)
    c.paste(L)


def p_clutch(c):
    L = c.layer()
    L.rect(10, 0, 13, 2, GREY)
    L.rect(11, 2, 12, 4, GREY)
    L.disc(11.5, 13.5, 9.5, CREAM)
    c.paste(L)
    L = c.layer()
    # last-minute wedge
    for y in range(24):
        for x in range(24):
            dx, dy = x + 0.5 - 11.5, y + 0.5 - 13.5
            d = math.hypot(dx, dy)
            a = (math.degrees(math.atan2(dx, -dy)) + 360) % 360
            if d <= 7.5 and a >= 300:
                L.px(x, y, RED_L)
    L.line([(11, 13), (11, 6)], OUT)
    L.line([(12, 13), (12, 6)], OUT)
    L.line([(11, 13), (15, 13)], RED_D)
    for a in (0, 90, 180, 270):
        x = 11.5 + 7.6 * math.sin(math.radians(a))
        y = 13.5 - 7.6 * math.cos(math.radians(a))
        L.px(int(x), int(y), DGREY)
    c.im.alpha_composite(L.im)


def p_captain(c):
    L = c.layer()
    L.poly([(1, 7), (22, 4), (22, 17), (1, 20)], YEL)
    c.paste(L)
    L = c.layer()
    L.poly([(1, 7), (22, 4), (22, 6), (1, 9)], YEL_L)
    L.poly([(1, 18), (22, 15), (22, 17), (1, 20)], YEL_D)
    # C
    L.ring(11.5, 12, 2.6, 5.2, OUT, mask=lambda x, y: not (x > 1.5 and abs(y) < 2.5))
    c.im.alpha_composite(L.im)


def p_second_chance(c):
    L = c.layer()
    heart(L, 4.5, 6, 0.85, GREEN)
    L.disc(8, 9.5, 1.4, GREEN_L)
    c.paste(L)
    L = c.layer()
    L.rect(11, 8, 12, 15, CREAM)
    L.rect(8, 10, 15, 11, CREAM)
    c.paste(L)
    L = c.layer()
    L.arc(12, 12, 10.6, 160, 380, CREAM, 2)
    arrow_head(L, (19.5, 19.5), (-0.6, 0.9), 3.4, CREAM)
    c.paste(L)


PERKS = dict(curl_merchant=p_curl_merchant, rocket_boot=p_rocket_boot, magnet_touch=p_magnet_touch, engine=p_engine,
             ghost_runner=p_ghost_runner, wall=p_wall, cat_keeper=p_cat_keeper, focus_plus=p_focus_plus,
             showboat=p_showboat, clutch=p_clutch, captain=p_captain, second_chance=p_second_chance)
