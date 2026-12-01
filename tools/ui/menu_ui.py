"""Menu UI art: icons (24 + 48 px), SOCCERPROS wordmark (1x + 2x), 9-slice panel/button frames,
tiling menu background, dusk stadium splash.  -> assets/ui/*.png + assets/ui/ui.json"""
import os, json, math, random
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'ui')
OUTL = (16, 12, 24)
PAL = {'f': (240, 236, 222), 's': (170, 164, 156), 'a': (252, 204, 60), 'A': (206, 132, 26), 'r': (232, 64, 56), 'g': (84, 200, 110),
       'b': (90, 170, 250), 'w': (255, 255, 255), 'd': (70, 66, 84)}

# ---------------------------------------------------------------- icon primitives (24-unit space)
def circ(cx, cy, r, c='f'):
    return ('c', cx, cy, r, c)


def ring(cx, cy, r, w, c='f'):
    return ('ring', cx, cy, r, w, c)


def rect(x0, y0, x1, y1, c='f', rr=0):
    return ('r', x0, y0, x1, y1, rr, c)


def poly(pts, c='f'):
    return ('p', pts, c)


def line(x0, y0, x1, y1, w, c='f'):
    return ('l', x0, y0, x1, y1, w, c)


def erase(shape):
    return ('x', shape)


def _inside(sh, x, y):
    k = sh[0]
    if k == 'c':
        return math.hypot(x - sh[1], y - sh[2]) <= sh[3]
    if k == 'ring':
        d = math.hypot(x - sh[1], y - sh[2]); return sh[3] - sh[4] <= d <= sh[3]
    if k == 'r':
        _, x0, y0, x1, y1, rr, _ = sh
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return False
        if rr:
            cx = min(max(x, x0 + rr), x1 - rr); cy = min(max(y, y0 + rr), y1 - rr)
            return math.hypot(x - cx, y - cy) <= rr
        return True
    if k == 'p':
        pts = sh[1]; c = False
        for i in range(len(pts)):
            (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % len(pts)]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-9) + x1:
                c = not c
        return c
    if k == 'l':
        _, x0, y0, x1, y1, w, _ = sh
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1e-9
        t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / L2))
        return math.hypot(x - x0 - t * dx, y - y0 - t * dy) <= w / 2
    return False


def raster(shapes, size):
    sc = size / 24.0
    grid = np.full((size, size), '.', '<U1')
    for sh in shapes:
        erase_ = sh[0] == 'x'
        real = sh[1] if erase_ else sh
        col = real[-1]
        for y in range(size):
            for x in range(size):
                if _inside(real, (x + 0.5) / sc, (y + 0.5) / sc):
                    grid[y, x] = '.' if erase_ else col
    return grid


def finish_icon(grid):
    """bevel (top-left highlight, bottom-right shade) + dark outline -> RGBA."""
    H, W = grid.shape
    img = np.zeros((H, W, 4), np.uint8)
    m = grid != '.'
    for y, x in zip(*np.nonzero(m)):
        c = grid[y, x]
        rgb = PAL[c]
        below = y + 1 < H and grid[y + 1, x] == c
        right = x + 1 < W and grid[y, x + 1] == c
        above = y > 0 and grid[y - 1, x] == c
        left = x > 0 and grid[y, x - 1] == c
        if c in 'fabgr' and (not below or not right) and (above and left):
            rgb = tuple(int(v * 0.72) for v in rgb)
        elif c in 'fabgr' and (not above or not left) and below and right:
            rgb = tuple(min(255, int(v + (255 - v) * 0.45)) for v in rgb)
        img[y, x, :3] = rgb; img[y, x, 3] = 255
    o = np.zeros_like(m)
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    o[1:, 1:] |= m[:-1, :-1]
    for y, x in zip(*np.nonzero(o & ~m)):
        img[y, x, :3] = OUTL; img[y, x, 3] = 255
    return img


def gear(cx, cy, r, teeth=8):
    pts = []
    for k in range(teeth * 4):
        a = k / (teeth * 4) * 2 * math.pi
        rr = r if (k % 4) in (1, 2) else r * 0.74
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def star(cx, cy, r, n=5):
    return [(cx + (r if k % 2 == 0 else r * 0.45) * math.cos(-math.pi / 2 + k * math.pi / n),
             cy + (r if k % 2 == 0 else r * 0.45) * math.sin(-math.pi / 2 + k * math.pi / n)) for k in range(2 * n)]


def person(cx, cy, s=1.0, c='f'):
    return [circ(cx, cy - 4 * s, 3.0 * s, c), rect(cx - 5 * s, cy, cx + 5 * s, cy + 7 * s, c, rr=3 * s)]


ICONS = {
    'club': [poly([(3, 3), (21, 3), (21, 12), (12, 22), (3, 12)], 'b'), poly([(12, 3), (21, 3), (21, 12), (12, 22)], 'f'),
             poly(star(12, 11, 5.5), 'a')],
    'squad': person(5.5, 11, 0.8, 's') + person(18.5, 11, 0.8, 's') + person(12, 12, 1.05, 'f'),
    'tactics': [rect(2, 3, 22, 21, 'g', rr=1.5), rect(11.5, 3, 12.5, 21, 'f'), ring(12, 12, 4, 1.1, 'f'),
                line(4.5, 6, 7.5, 9, 1.5, 'w'), line(7.5, 6, 4.5, 9, 1.5, 'w'), ring(18, 16.5, 2.2, 1.2, 'a'),
                line(7, 16, 15, 9, 1.4, 'a'), poly([(16.5, 7), (16.5, 10.5), (13.5, 8)], 'a')],
    'league': [rect(3, 3, 21, 21, 'f', rr=1.5), rect(5, 5.5, 8, 8, 'a'), rect(9.5, 5.5, 19, 8, 's'), rect(5, 10.5, 8, 13, 'f'),
               rect(5, 10.5, 8, 13, 's'), rect(9.5, 10.5, 17, 13, 's'), rect(5, 15.5, 8, 18, 'A'), rect(9.5, 15.5, 15, 18, 's')],
    'cup': [poly([(5, 3), (19, 3), (18, 10), (12, 15), (6, 10)], 'a'), ring(4.5, 7, 3.4, 1.5, 'a'), ring(19.5, 7, 3.4, 1.5, 'a'),
            rect(10.5, 14, 13.5, 18, 'A'), rect(6.5, 18, 17.5, 21.5, 'd', rr=1), rect(9, 18.8, 15, 20.6, 'a')],
    'fixtures': [rect(3, 5, 21, 21, 'f', rr=1.5), rect(3, 5, 21, 9, 'r', rr=1.5), rect(7, 2.5, 9, 7, 'd'), rect(15, 2.5, 17, 7, 'd')]
                + [rect(5 + 4 * i, 11 + 3.4 * j, 7.6 + 4 * i, 13 + 3.4 * j, 'a' if (i, j) == (2, 1) else 's') for i in range(4) for j in range(3)],
    'training': [poly([(12, 2.5), (18.5, 19), (5.5, 19)], 'a'), poly([(9.4, 9), (14.6, 9), (16, 12.5), (8, 12.5)], 'f'),
                 rect(3, 19, 21, 21.5, 'A', rr=1)],
    'transfers': [poly([(3, 8), (9, 3), (9, 6), (20, 6), (20, 10), (9, 10), (9, 13)], 'g'),
                  poly([(21, 16), (15, 11), (15, 14), (4, 14), (4, 18), (15, 18), (15, 21)], 'r')],
    'kit': [poly([(8, 3), (16, 3), (22, 7), (19.5, 11), (17, 9.5), (17, 21), (7, 21), (7, 9.5), (4.5, 11), (2, 7)], 'r'),
            poly([(9.5, 3), (14.5, 3), (12, 6)], 'f'), rect(11, 8, 13, 21, 'f')],
    'moves': [circ(13, 13, 7.5, 'f'), poly([(13, 9.5), (16.4, 12), (15.1, 16), (10.9, 16), (9.6, 12)], 'd'),
              line(2, 6, 7, 6, 1.5, 'a'), line(1, 10, 5, 10, 1.5, 'a'), line(2, 14, 4.5, 14, 1.5, 'a')],
    'play': [poly([(6, 3), (20, 12), (6, 21)], 'g')],
    'settings': [poly(gear(12, 12, 9.5), 's'), erase(circ(12, 12, 3.2))],
    'back': [poly([(3, 12), (11, 4), (11, 9), (20, 9), (20, 15), (11, 15), (11, 20)], 'f')],
    'sound_on': [poly([(3, 9), (7, 9), (12, 4), (12, 20), (7, 15), (3, 15)], 'f'), ring(12, 12, 5.5, 1.5, 'b'), ring(12, 12, 9, 1.5, 'b'),
                 erase(rect(0, 0, 13.8, 24)), poly([(3, 9), (7, 9), (12, 4), (12, 20), (7, 15), (3, 15)], 'f')],
    'sound_off': [poly([(3, 9), (7, 9), (12, 4), (12, 20), (7, 15), (3, 15)], 'f'), line(15, 9, 21, 15, 2, 'r'), line(21, 9, 15, 15, 2, 'r')],
    'speed': [ring(12, 15, 9.5, 2.5, 'f'), erase(rect(0, 15.5, 24, 24)), line(12, 15, 17.5, 8.5, 2, 'r'), circ(12, 15, 2, 'd'),
              rect(3, 16, 21, 17.5, 's')],
    'drawer': [rect(2, 3, 22, 21, 'd', rr=1.5), rect(13, 5, 20, 19, 'f', rr=1), rect(4, 6, 10.5, 7.8, 's'), rect(4, 11, 10.5, 12.8, 's'),
               rect(4, 16, 10.5, 17.8, 's'), poly([(14.5, 12), (18, 9), (18, 15)], 'a')],
    'fullscreen': [poly([(3, 3), (10, 3), (10, 5.5), (5.5, 5.5), (5.5, 10), (3, 10)], 'f'), poly([(21, 3), (14, 3), (14, 5.5), (18.5, 5.5), (18.5, 10), (21, 10)], 'f'),
                   poly([(3, 21), (10, 21), (10, 18.5), (5.5, 18.5), (5.5, 14), (3, 14)], 'f'), poly([(21, 21), (14, 21), (14, 18.5), (18.5, 18.5), (18.5, 14), (21, 14)], 'f')],
    'skip': [poly([(3, 4), (12, 12), (3, 20)], 'f'), poly([(11, 4), (20, 12), (11, 20)], 'f'), rect(19.5, 4, 22, 20, 'f')],
}


def icons():
    names = list(ICONS)
    meta = dict(names=names)
    for size in (24, 48):
        sheet = np.zeros((size + 2, (size + 2) * len(names), 4), np.uint8)
        for i, n in enumerate(names):
            g = raster(ICONS[n], size)
            # pad 1px for the outline
            gp = np.full((size + 2, size + 2), '.', '<U1'); gp[1:-1, 1:-1] = g
            sheet[:, i * (size + 2):(i + 1) * (size + 2)] = finish_icon(gp)
        Image.fromarray(sheet, 'RGBA').save(os.path.join(OUT, f'icons_{size}.png'))
        meta[str(size)] = dict(file=f'icons_{size}.png', cell=size + 2, icon=size, count=len(names),
                               note=f'cell i at x = i*{size + 2}; the {size}px icon sits at (1,1) inside the cell with a 1px outline margin')
    return meta


# ---------------------------------------------------------------- logo
FONT = {
    'S': [".######", "##.....", "##.....", ".#####.", "......#", "......#", "######."],
    'O': [".#####.", "##...##", "##...##", "##...##", "##...##", "##...##", ".#####."],
    'C': [".######", "##.....", "##.....", "##.....", "##.....", "##.....", ".######"],
    'E': ["#######", "##.....", "##.....", "######.", "##.....", "##.....", "#######"],
    'R': ["######.", "##...##", "##...##", "######.", "##.##..", "##..##.", "##...##"],
    'P': ["######.", "##...##", "##...##", "######.", "##.....", "##.....", "##....."],
}


def logo(B):
    word = 'SOCCERPROS'
    gl = [FONT[c] for c in word]
    gap = 1
    wcells = sum(len(g[0]) for g in gl) + gap * (len(gl) - 1) + 2
    hcells = 7
    shear = 0.28
    W = int(wcells * B + hcells * B * shear + 6 * B // 3 + 8)
    H = hcells * B + 2 * B + 8
    img = np.zeros((H, W, 4), np.uint8)
    face = {}
    x = 0
    for ci, g in enumerate(gl):
        pro = ci >= 6
        for gy, row in enumerate(g):
            for gx, ch in enumerate(row):
                if ch == '#':
                    face[(x + gx, gy)] = pro
        x += len(g[0]) + gap
        if ci == 5:
            x += 1
    ox, oy = 4 + int(hcells * B * shear), 3
    ext = max(2, B // 2 + 1)
    green = [(170, 255, 170), (70, 212, 100), (30, 150, 70), (16, 90, 50)]
    gold = [(255, 246, 180), (252, 204, 60), (214, 130, 26), (130, 64, 18)]
    white = [(255, 255, 255), (232, 236, 244), (176, 184, 204), (96, 100, 130)]

    def P(cx, cy, ix, iy):
        X = ox + cx * B + ix - int((cy * B + iy) * shear)
        Y = oy + cy * B + iy
        return X, Y
    # extrusion
    for (cx, cy), pro in face.items():
        for iy in range(B):
            for ix in range(B):
                X, Y = P(cx, cy, ix, iy)
                for k in range(1, ext + 1):
                    if 0 <= X + k < W and 0 <= Y + k < H:
                        img[Y + k, X + k, :3] = (green if not pro else gold)[3] if k > ext // 2 else (green if not pro else gold)[2]
                        img[Y + k, X + k, 3] = 255
    for (cx, cy), pro in face.items():
        ramp = gold if pro else white
        for iy in range(B):
            for ix in range(B):
                X, Y = P(cx, cy, ix, iy)
                up = (cx, cy - 1) not in face; dn = (cx, cy + 1) not in face
                t = (cy * B + iy) / (hcells * B)
                c = ramp[0] if (iy == 0 and up) else (ramp[1] if t < 0.55 else ramp[2])
                if not pro and t >= 0.55:
                    c = green[1] if t < 0.8 else green[2]
                if iy == B - 1 and dn:
                    c = (green if not pro else gold)[3]
                if 0 <= X < W and 0 <= Y < H:
                    img[Y, X, :3] = c; img[Y, X, 3] = 255
    # shine streak
    for (cx, cy), pro in face.items():
        for iy in range(B):
            for ix in range(B):
                X, Y = P(cx, cy, ix, iy)
                if 0 <= X < W and 0 <= Y < H and 0 <= (X + Y * 0.9) - (W * 0.32) < max(2, B // 2):
                    img[Y, X, :3] = (255, 255, 255)
    m = img[..., 3] > 0
    o = np.zeros_like(m)
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    for y, x_ in zip(*np.nonzero(o & ~m)):
        img[y, x_, :3] = OUTL; img[y, x_, 3] = 255
    # ball dot over the second O's centre (the O in SOCCER)
    ys, xs = np.nonzero(m)
    img = img[:, :xs.max() + 3]
    return img


# ---------------------------------------------------------------- 9-slice frames
def frame9(w, h, fill, rim_hi, rim_lo, border=OUTL, inset=3, rivets=None, pressed=False, radius=2, glow=None):
    img = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            # rounded corners
            cxr = min(max(x, radius), w - 1 - radius); cyr = min(max(y, radius), h - 1 - radius)
            if math.hypot(x - cxr, y - cyr) > radius + 0.3:
                continue
            edge = x == 0 or y == 0 or x == w - 1 or y == h - 1 or math.hypot(x - cxr, y - cyr) > radius - 0.7
            if edge:
                c = border
            elif (y == 1 or x == 1) and not pressed:
                c = rim_hi
            elif (y == h - 2 or x == w - 2) and not pressed:
                c = rim_lo
            elif pressed and (y == 1 or x == 1):
                c = rim_lo
            elif y == h - 3 and not pressed:
                c = tuple(int(v * 0.85) for v in fill)
            else:
                t = y / h
                c = tuple(int(v * (1.06 - 0.16 * t)) for v in fill)
                c = tuple(min(255, v) for v in c)
            img[y, x, :3] = c; img[y, x, 3] = 255
    if glow:
        for x in range(2, w - 2):
            img[2, x, :3] = glow
    if rivets:
        for (rx, ry) in ((4, 4), (w - 5, 4), (4, h - 5), (w - 5, h - 5)):
            img[ry, rx, :3] = rivets[0]; img[ry + 1, rx, :3] = rivets[1]; img[ry, rx + 1, :3] = rivets[1]; img[ry + 1, rx + 1, :3] = rivets[2]
    return img


def frames9():
    meta = {}
    items = {
        'panel': (frame9(48, 48, (34, 40, 62), (70, 82, 120), (20, 22, 36), rivets=[(255, 230, 140), (214, 150, 40), (120, 70, 20)], radius=3), 10),
        'panel_dark': (frame9(48, 48, (20, 24, 38), (46, 54, 80), (10, 10, 20), radius=3), 8),
        'button': (frame9(48, 24, (64, 76, 108), (130, 146, 186), (34, 38, 58)), 6),
        'button_hover': (frame9(48, 24, (82, 98, 140), (180, 196, 236), (40, 46, 70), glow=(220, 230, 255)), 6),
        'button_pressed': (frame9(48, 24, (46, 54, 80), (130, 146, 186), (26, 28, 44), pressed=True), 6),
        'button_primary': (frame9(48, 24, (40, 160, 80), (150, 240, 160), (18, 90, 46), glow=(220, 255, 200)), 6),
        'button_primary_hover': (frame9(48, 24, (56, 190, 96), (190, 255, 196), (22, 110, 56), glow=(255, 255, 230)), 6),
        'button_primary_pressed': (frame9(48, 24, (30, 130, 64), (150, 240, 160), (14, 70, 36), pressed=True), 6),
        'button_gold': (frame9(48, 24, (226, 170, 40), (255, 238, 150), (150, 90, 20), glow=(255, 255, 220)), 6),
        'tab': (frame9(32, 20, (50, 60, 88), (110, 124, 160), (30, 34, 52)), 5),
        'tab_active': (frame9(32, 20, (90, 108, 156), (200, 214, 250), (44, 50, 78), glow=(255, 255, 255)), 5),
    }
    for name, (img, inset) in items.items():
        Image.fromarray(img, 'RGBA').save(os.path.join(OUT, f'{name}.png'))
        meta[name] = dict(file=f'{name}.png', w=img.shape[1], h=img.shape[0], slice=[inset, inset, inset, inset],
                          note='slice = [top, right, bottom, left] insets in px (CSS border-image-slice); stretch or repeat the middle')
    return meta


# ---------------------------------------------------------------- background tile
def bg_tile():
    S = 64
    img = np.zeros((S, S, 4), np.uint8)
    base = np.array((18, 22, 36))
    for y in range(S):
        for x in range(S):
            c = base.copy()
            if (x + y) % 16 == 0 or (x + y) % 16 == 1:          # faint pinstripes
                c = c + (6, 7, 10)
            # tiny hex-dot pattern (like a stadium seat grid)
            if (y % 8 == 3 and x % 8 == 3) or (y % 8 == 7 and x % 8 == 7):
                c = c + (14, 16, 26)
            img[y, x, :3] = np.clip(c, 0, 255); img[y, x, 3] = 255
    # a ghost of a pitch centre-circle arc crossing the tile seams (tiles seamlessly)
    for k in range(400):
        a = k / 400 * 2 * math.pi
        for (cx, cy) in ((0, 0), (64, 0), (0, 64), (64, 64)):
            x, y = int(cx + 22 * math.cos(a)), int(cy + 22 * math.sin(a))
            if 0 <= x < S and 0 <= y < S:
                img[y, x, :3] = np.clip(base + (10, 12, 18), 0, 255)
    Image.fromarray(img, 'RGBA').save(os.path.join(OUT, 'menu_bg.png'))
    return dict(file='menu_bg.png', w=S, h=S, tile=True, note='seamless tile, very subtle; draw at 1x or 2x behind menus')


# ---------------------------------------------------------------- dusk stadium splash
def splash():
    W, H = 480, 270
    rng = random.Random(4)
    img = np.zeros((H, W, 3), np.int32)
    sky = [(28, 20, 58), (60, 30, 92), (124, 46, 110), (204, 76, 96), (246, 136, 84), (254, 196, 110)]
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    horizon = 150
    for y in range(H):
        t = min(0.999, y / horizon) * (len(sky) - 1)
        for x in range(W):
            i = int(t); f = t - i
            # sun glow toward the centre-left
            g = math.exp(-((x - 300) ** 2 / 9000 + (y - 132) ** 2 / 1600))
            f2 = min(1.0, f + g * 0.6)
            idx = i + (1 if f2 > bayer[y % 4, x % 4] else 0)
            img[y, x] = sky[min(idx, len(sky) - 1)]
    # sun
    for y in range(110, 150):
        for x in range(280, 322):
            if math.hypot(x - 300, y - 134) < 15:
                img[y, x] = (255, 236, 170) if (y < 128 or (y - 128) % 4 > 1) else img[y, x]
    # stars
    for _ in range(60):
        x, y = rng.randrange(W), rng.randrange(0, 60)
        img[y, x] = (236, 220, 255) if rng.random() < 0.3 else (150, 130, 200)
    # stadium bowl silhouette: back stand (far), side stands
    for x in range(W):
        top = 118 + int(8 * math.cos((x - 240) / 240 * math.pi)) - (12 if 40 < x < 440 else 0)
        for y in range(top, 160):
            img[y, x] = (22, 16, 40) if y > top + 1 else (60, 40, 80)
        # roof edge highlight
        img[top, x] = (120, 80, 120)
        # crowd rows with phone lights
        for y in range(top + 5, 158, 3):
            if rng.random() < 0.55:
                img[y, x] = (44, 34, 66) if rng.random() < 0.7 else (70, 52, 92)
            if rng.random() < 0.012:
                img[y, x] = (255, 250, 220)
    # floodlight towers
    for fx in (60, 170, 310, 420):
        top = 52 if fx in (60, 420) else 70
        for y in range(top, 140):
            img[y, fx] = (16, 12, 30); img[y, fx + 1] = (30, 22, 46)
        for y in range(top - 8, top):
            for x in range(fx - 9, fx + 11):
                img[y, x] = (250, 250, 230) if (x + y) % 3 else (255, 220, 140)
        for y in range(top - 9, top + 1):
            img[y, fx - 10] = (16, 12, 30); img[y, fx + 11] = (16, 12, 30)
        img[top - 9, fx - 10:fx + 12] = (16, 12, 30); img[top, fx - 10:fx + 12] = (16, 12, 30)
        for y in range(top - 26, top + 18):
            for x in range(fx - 30, fx + 32):
                d = math.hypot(x - fx, (y - top + 4) * 1.4)
                if 0 <= x < W and 0 <= y < H and 12 < d < 30 and bayer[y % 4, x % 4] < 0.55 * (1 - (d - 12) / 18):
                    img[y, x] = np.minimum(255, img[y, x] + (70, 62, 40))
        # light cones (dithered)
        for y in range(top, 230):
            spread = (y - top) * 0.45
            for x in range(int(fx - spread), int(fx + spread + 2)):
                if 0 <= x < W and (x * 3 + y * 5) % 7 == 0 and rng.random() < 0.6 * (1 - (y - top) / 180):
                    img[y, x] = np.minimum(255, img[y, x] + (40, 36, 24))
    # pitch in perspective with mowing stripes
    for y in range(158, H):
        d = (y - 158) / (H - 158)
        for x in range(W):
            z = 1.0 / (0.08 + d)
            stripe = int((x - 240) / (6 + 60 * d) + 50) % 2
            base = (56, 132, 52) if stripe else (48, 118, 46)
            light = 0.62 + 0.3 * d + 0.18 * math.exp(-((x - 240) / 200.0) ** 2)
            c = tuple(int(v * light) for v in base)
            img[y, x] = c
    # pitch lines: halfway line + centre circle (perspective ellipse) + touchline
    for y in range(158, H):
        img[y, 240] = (220, 230, 220)
    for k in range(800):
        a = k / 800 * 2 * math.pi
        x, y = 240 + 70 * math.cos(a), 214 + 30 * math.sin(a)
        img[int(y), int(x)] = (220, 230, 220)
    img[159, :] = (200, 210, 200)
    # goal on the left
    for y in range(150, 176):
        img[y, 28] = (240, 240, 240); img[y, 74] = (240, 240, 240)
    img[150, 28:75] = (240, 240, 240)
    for y in range(152, 176, 3):
        for x in range(30, 74, 3):
            img[y, x] = (170, 170, 190)
    # a player silhouette mid-strike + ball (generic, original)
    def disc(cx, cy, r, c):
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if math.hypot(x - cx, y - cy) <= r:
                    img[y, x] = c
    sil = (14, 10, 26)
    rim = (250, 170, 110)

    def limb(p0, p1, r0, r1, c=sil):
        for t_ in np.arange(0, 1.001, 0.04):
            disc(p0[0] + (p1[0] - p0[0]) * t_, p0[1] + (p1[1] - p0[1]) * t_, r0 + (r1 - r0) * t_, c)
    hip, neck = (326, 212), (334, 190)
    limb(hip, (318, 228), 4.2, 3.6); limb((318, 228), (306, 246), 3.4, 2.6); limb((306, 246), (300, 247), 2.6, 2.4)     # standing leg
    limb(hip, (344, 218), 4.2, 3.6); limb((344, 218), (356, 206), 3.4, 2.6); limb((356, 206), (360, 204), 2.6, 2.3)     # kicking leg
    limb(hip, neck, 6.0, 7.0)                                                                                          # torso
    disc(337, 180, 6.2, sil)                                                                                           # head
    limb((338, 189), (350, 182), 2.8, 2.4); limb((350, 182), (360, 174), 2.4, 2.0)                                    # lead arm
    limb((330, 192), (318, 200), 2.8, 2.4); limb((318, 200), (310, 210), 2.4, 2.0)                                    # back arm
    # warm rim light on the side facing the sunset
    ms = np.all(img == np.array(sil), axis=-1)
    for y in range(170, 250):
        for x in range(296, 368):
            if ms[y, x] and (not ms[y, x + 1] or not ms[y - 1, x]) and y < 222:
                img[y, x] = rim
    disc(368, 200, 5, (250, 250, 250)); disc(369, 201, 2, (40, 40, 50))
    for k in range(28):
        img[200 + (k % 3) - 1, 374 + k] = (255, 236, 170) if k < 14 else (246, 136, 84)
    img = np.clip(img, 0, 255).astype(np.uint8)
    Image.fromarray(img, 'RGB').save(os.path.join(OUT, 'splash.png'))
    Image.fromarray(img, 'RGB').resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, 'splash_2x.png'))
    return dict(file='splash.png', file_2x='splash_2x.png', w=W, h=H, note='title screen illustration (dusk stadium), opaque')


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = dict(icons=icons())
    for B, nm in ((4, 'logo.png'), (8, 'logo_2x.png')):
        Image.fromarray(logo(B), 'RGBA').save(os.path.join(OUT, nm))
    lg = Image.open(os.path.join(OUT, 'logo.png'))
    meta['logo'] = dict(file='logo.png', file_2x='logo_2x.png', w=lg.width, h=lg.height, note='SOCCERPROS wordmark; final colours')
    meta['frames'] = frames9()
    meta['background'] = bg_tile()
    meta['splash'] = splash()
    with open(os.path.join(OUT, 'ui.json'), 'w') as f:
        json.dump(meta, f, indent=1)


if __name__ == '__main__':
    main()
