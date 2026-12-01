"""Ability FX: tier auras (B/A/S), clash sparks, LOCKED DOWN chain-shield burst, BREAKTHROUGH shatter.

python3 tools/fx/fx.py  ->  assets/fx/*.png + assets/fx/fx.json (+ previews)

Colours: recolourable 'slot' pixels use the exact slot rgb of tone hi/mid/shade/deep (two slots: A = the
ability's type colour / attacker, B = defender). fx.json lists ready-made 4-tone ramps per ability type
(speed, power, technique, read). Pre-baked type-coloured copies are also written (<name>_<type>.png).
All other pixels (white cores, steel, glass) are final colours.
"""
import os, json, math, random
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'fx')
TONES = ('hi', 'mid', 'shade', 'deep')
SLOT_A = {'hi': (250, 12, 250), 'mid': (200, 12, 200), 'shade': (150, 12, 150), 'deep': (100, 12, 100)}
SLOT_B = {'hi': (12, 250, 250), 'mid': (12, 200, 200), 'shade': (12, 150, 150), 'deep': (12, 100, 100)}
TYPES = {
    'speed':     {'hi': (232, 255, 255), 'mid': (96, 228, 255), 'shade': (34, 150, 240), 'deep': (22, 68, 168)},
    'power':     {'hi': (255, 242, 172), 'mid': (255, 144, 40), 'shade': (222, 62, 22), 'deep': (128, 20, 22)},
    'technique': {'hi': (255, 214, 255), 'mid': (230, 96, 250), 'shade': (150, 42, 212), 'deep': (78, 20, 130)},
    'read':      {'hi': (222, 255, 224), 'mid': (72, 236, 142), 'shade': (22, 170, 100), 'deep': (10, 88, 72)},
}
WHITE = (255, 255, 255)
STEEL = [(236, 240, 248), (170, 180, 198), (108, 116, 140), (52, 56, 76)]
GLASS = [(250, 254, 255), (196, 236, 255), (120, 186, 236), (60, 104, 170)]
OUTL = (16, 12, 24)
N = 8


class Canvas:
    def __init__(s, w, h):
        s.w, s.h = w, h
        s.a = np.zeros((h, w, 4), np.uint8)

    def put(s, x, y, c, over=True):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < s.w and 0 <= y < s.h and (over or s.a[y, x, 3] == 0):
            s.a[y, x, :3] = c; s.a[y, x, 3] = 255

    def get(s, x, y):
        return s.a[y, x, 3] > 0

    def img(s):
        return Image.fromarray(s.a, 'RGBA')


def body_dist(x, y, ox, oy, scale=1.0):
    """signed-ish distance (px) from a player-shaped capsule standing on (ox, oy)."""
    top, bot = oy - 38 * scale, oy - 6 * scale
    yy = min(max(y, top), bot)
    r = 9.5 * scale if y > oy - 30 * scale else 8 * scale
    return math.hypot(x - ox, y - yy) - r


def wave(*terms):
    return sum(a * math.sin(f) for a, f in terms)


# ---------------------------------------------------------------- tier auras
AW, AH, AOX, AOY = 72, 88, 36, 76      # frame size and the player's ground origin inside it


def flame_layer(t, height, width, sl, core=False, seed=0):
    """back-layer flame aura around the body: scrolling periodic noise -> tongues that rise and loop. t in [0,1)."""
    cv = Canvas(AW, AH)
    T = 2 * math.pi * t
    Pv = 48.0                                   # vertical period of the scrolling noise (loops once per cycle)
    for y in range(AH):
        for x in range(AW):
            d = body_dist(x + 0.5, y + 0.5, AOX, AOY)
            if d < -1.5:
                continue
            up = max(0.0, min(1.0, (AOY - 2 - y) / 44.0))
            yy = y + t * Pv                     # noise scrolls upward
            n = (0.45 * math.sin(2 * math.pi * 3 * yy / Pv + x * 0.9 + seed)
                 + 0.30 * math.sin(2 * math.pi * 5 * yy / Pv - x * 0.55 + 1.7 * seed)
                 + 0.25 * math.sin(2 * math.pi * 2 * yy / Pv + x * 1.6 + 0.3))
            reach = width * (0.55 + 0.6 * up)
            if y < AOY - 38:                    # above the head: tall tongues
                reach += height * max(0.0, 1 - abs(x - AOX) / 16.0)
            I = 1.0 - max(d, 0.0) / reach + 0.42 * n * (0.4 + 0.6 * up)
            if I < 0.2:
                continue
            if core and I > 0.92:
                c = WHITE
            elif I > 0.74:
                c = sl['hi']
            elif I > 0.5:
                c = sl['mid']
            elif I > 0.32:
                c = sl['shade']
            else:
                if (x + y) % 2:
                    continue
                c = sl['deep']
            cv.put(x, y, c)
    # embers rising
    rng = random.Random(seed + 7)
    for k in range(12):
        bx = AOX + rng.uniform(-16, 16)
        ph = (t + k / 12.0) % 1.0
        by = AOY - 12 - ph * 64
        if ph < 0.85:
            c = sl['hi'] if ph < 0.4 else sl['mid']
            cv.put(bx + 2 * math.sin(T + k), by, c)
            if ph < 0.3:
                cv.put(bx + 2 * math.sin(T + k), by + 1, sl['shade'], over=False)
    return cv


def glints(t, sl, n=6, seed=3, big=False):
    """front-layer sparkle glints (4-point stars) twinkling around the body."""
    cv = Canvas(AW, AH)
    rng = random.Random(seed)
    pts = [(AOX + rng.uniform(-17, 17), AOY - rng.uniform(4, 50), rng.random()) for _ in range(n)]
    for (x, y, ph) in pts:
        s = math.sin(math.pi * ((t + ph) % 1.0))            # 0..1..0 over the loop
        r = int(round(s * (3.4 if big else 2.4)))
        if r <= 0:
            continue
        cv.put(x, y, WHITE)
        for k in range(1, r + 1):
            c = sl['hi'] if k < r else sl['mid']
            for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
                cv.put(x + dx, y + dy, c)
        if r >= 2:
            for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                cv.put(x + dx, y + dy, sl['shade'], over=False)
    # a soft dotted halo arc over the shoulders on the bright frames
    return cv


def ring(t, sl, front):
    """S-tier ground ring: an ellipse with rotating bright dashes and rune ticks.
    front=True draws only the half nearer the camera (in front of the feet)."""
    cv = Canvas(AW, AH)
    rx, ry = 22, 7
    T = 2 * math.pi * t
    for k in range(240):
        a = k / 240 * 2 * math.pi
        x, y = AOX + rx * math.cos(a), AOY - 1 + ry * math.sin(a)
        if (math.sin(a) > 0) != front:
            continue
        dash = (math.cos(3 * a - T) + 1) / 2
        c = WHITE if dash > 0.93 else (sl['hi'] if dash > 0.6 else (sl['mid'] if dash > 0.25 else sl['shade']))
        cv.put(x, y, c)
        # inner glow line
        x2, y2 = AOX + (rx - 3) * math.cos(a), AOY - 1 + (ry - 1.2) * math.sin(a)
        if k % 2 == 0:
            cv.put(x2, y2, sl['deep'] if dash < 0.6 else sl['shade'], over=False)
    for j in range(6):
        a = j / 6 * 2 * math.pi + T / 3
        if (math.sin(a) > 0) != front:
            continue
        x, y = AOX + (rx + 2.5) * math.cos(a), AOY - 1 + (ry + 1.2) * math.sin(a)
        cv.put(x, y, sl['hi']); cv.put(x, y - 1, sl['mid']); cv.put(x, y - 2, sl['shade'])
    return cv


def bolt(cv, x0, y0, x1, y1, rng, sl, segs=6, jitter=3.0):
    pts = [(x0, y0)]
    for i in range(1, segs):
        t = i / segs
        pts.append((x0 + (x1 - x0) * t + rng.uniform(-jitter, jitter), y0 + (y1 - y0) * t + rng.uniform(-jitter, jitter)))
    pts.append((x1, y1))
    glow = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = int(max(abs(bx - ax), abs(by - ay))) + 1
        for k in range(n + 1):
            x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
            cv.put(x, y, WHITE)
            glow.append((x, y))
    for x, y in glow:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            cv.put(x + dx, y + dy, sl['hi'], over=False)
    for x, y in glow[::2]:
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            cv.put(x + dx, y + dy, sl['shade'], over=False)


def lightning(t, sl, seed=11):
    cv = Canvas(AW, AH)
    f = int(round(t * N)) % N
    rng = random.Random(seed * 100 + f)
    if f % 2 == 0 or f == 3:
        for _ in range(2 if f % 4 == 0 else 1):
            side = rng.choice((-1, 1))
            y0 = AOY - rng.uniform(14, 44)
            x0 = AOX + side * rng.uniform(10, 13)
            bolt(cv, x0, y0, x0 + side * rng.uniform(10, 18), y0 + rng.uniform(-14, 10), rng, sl, segs=5)
    # crackle over the head
    if f in (1, 5):
        bolt(cv, AOX - 6, AOY - 48, AOX + 6, AOY - 52, rng, sl, segs=4, jitter=2)
    return cv


def outline_soft(cv, col=None):
    """dark 1px outline on the outer edge so the aura reads on bright grass (only where empty)."""
    m = cv.a[..., 3] > 0
    o = np.zeros_like(m)
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    o &= ~m
    return o


def aura_frames(tier, sl):
    back, front = [], []
    for k in range(N):
        t = k / N
        if tier == 'B':
            b = Canvas(AW, AH)
            # faint shimmer: a thin dithered halo hugging the silhouette
            for y in range(AH):
                for x in range(AW):
                    d = body_dist(x + 0.5, y + 0.5, AOX, AOY)
                    if 0 <= d < 2.2 and (x + y + k) % 3 == 0 and y < AOY - 4:
                        b.put(x, y, sl['shade'] if d > 1 else sl['mid'])
            f = glints(t, sl, n=5)
        elif tier == 'A':
            b = flame_layer(t, height=10, width=6.5, sl=sl, seed=1)
            f = glints(t, sl, n=4, seed=8)
        else:
            b = flame_layer(t, height=18, width=9.0, sl=sl, core=True, seed=2)
            rb = ring(t, sl, front=False)
            m = rb.a[..., 3] > 0
            b.a[m] = rb.a[m]
            f = lightning(t, sl)
            rf = ring(t, sl, front=True)
            m = rf.a[..., 3] > 0
            f.a[m] = rf.a[m]
            g = glints(t, sl, n=5, seed=21, big=True)
            m = (g.a[..., 3] > 0) & (f.a[..., 3] == 0)
            f.a[m] = g.a[m]
        back.append(b.a); front.append(f.a)
    return back, front


# ---------------------------------------------------------------- clash sparks (attacker A vs defender B)
CW_, CH_ = 96, 72


def clash_frames():
    out = []
    cx, cy = CW_ // 2, CH_ // 2
    rng = random.Random(5)
    sparks = [(rng.uniform(-math.pi, math.pi), rng.uniform(0.7, 1.3), rng.random() < 0.5) for _ in range(26)]
    for k in range(N):
        cv = Canvas(CW_, CH_)
        t = k / (N - 1)
        # central flash: white core + split halo (A left, B right)
        R = [3, 9, 13, 11, 9, 7, 5, 3][k]
        for y in range(CH_):
            for x in range(CW_):
                dx, dy = x + 0.5 - cx, (y + 0.5 - cy) * 1.25
                d = math.hypot(dx, dy)
                if d < R:
                    q = d / R
                    sl = SLOT_A if dx < 0 else SLOT_B
                    if q < 0.45 and k < 6:
                        c = WHITE
                    elif q < 0.7:
                        c = sl['hi']
                    elif q < 0.88:
                        c = sl['mid']
                    else:
                        c = sl['shade']
                    if k >= 5 and (x + y) % 2 and q > 0.5:
                        continue
                    cv.put(x, y, c)
        # vertical clash seam (the two forces meeting)
        if k < 6:
            for y in range(cy - 2 * R, cy + 2 * R):
                jit = int(round(1.5 * math.sin(y * 1.3 + k)))
                cv.put(cx + jit, y, WHITE)
        # shock ring
        if 1 <= k <= 6:
            rr = 8 + k * 6
            for j in range(120):
                a = j / 120 * 2 * math.pi
                if (j // 4) % 3 == 2:
                    continue
                sl = SLOT_A if math.cos(a) < 0 else SLOT_B
                cv.put(cx + rr * math.cos(a), cy + rr * 0.72 * math.sin(a), sl['hi'] if k < 4 else sl['shade'])
        # sparks: streaks flying out (A to the left half, B to the right half)
        for ang, sp, a_side in sparks:
            sl = SLOT_A if math.cos(ang) < 0 else SLOT_B
            d0 = 4 + t * 40 * sp
            L = max(1.0, 7 * (1 - t) * sp)
            for s in np.arange(0, L, 0.5):
                d = d0 - s
                if d < 2:
                    continue
                c = WHITE if s < 1 else (sl['hi'] if s < L * 0.5 else sl['mid'])
                cv.put(cx + d * math.cos(ang), cy + d * 0.72 * math.sin(ang) + t * t * 6, c)
        out.append(cv.a)
    return out


# ---------------------------------------------------------------- LOCKED DOWN: hex shield + chains + padlock clamp
LW, LH = 96, 96


def hexagon(cx, cy, r):
    return [(cx + r * math.cos(math.pi / 6 + j * math.pi / 3), cy + r * math.sin(math.pi / 6 + j * math.pi / 3)) for j in range(6)]


def inside_poly(x, y, pts):
    c = False
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-9) + x1:
            c = not c
    return c


def chain_link(cv, x, y, horiz, col):
    """one 5x3 (or 3x5) chain link with a steel ramp."""
    # oval ring 7x5 (horizontal) or 3x7 seen edge-on (vertical), outlined
    if horiz:
        ring = [(dx, dy) for dx in range(-3, 4) for dy in range(-2, 3) if 2.2 <= math.hypot(dx / 3.4 * 2.4, dy) <= 2.95 or (abs(dy) == 2 and abs(dx) <= 2)]
    else:
        ring = [(dx, dy) for dx in (-1, 0, 1) for dy in range(-3, 4) if not (dx == 0 and abs(dy) < 3)]
    for (dx, dy) in ring:
        for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            cv.put(x + dx + ox, y + dy + oy, OUTL, over=False)
    for (dx, dy) in ring:
        cv.put(x + dx, y + dy, col[0] if (dy < 0 or dx < 0) else (col[1] if dy == 0 else col[2]), over=True)


def locked_frames():
    out = []
    cx, cy = LW // 2, LH // 2 - 2
    for k in range(10):
        cv = Canvas(LW, LH)
        # 1) shield materialises (k 0-3), 2) chains wrap (k 2-6), 3) padlock slams + flash (k 6-9)
        grow = min(1.0, (k + 1) / 4)
        R = 26 * (0.6 + 0.4 * grow) if k < 4 else 26 + (1 if k == 6 else 0)
        pts = hexagon(cx, cy, R)
        inner = hexagon(cx, cy, R - 4)
        for y in range(LH):
            for x in range(LW):
                if inside_poly(x + 0.5, y + 0.5, pts):
                    if not inside_poly(x + 0.5, y + 0.5, inner):
                        lit = (x - cx) * -0.6 + (y - cy) * -0.8
                        c = SLOT_B['hi'] if lit > 6 else (SLOT_B['mid'] if lit > -8 else SLOT_B['shade'])
                        cv.put(x, y, c)
                    else:
                        # translucent honeycomb face: dithered
                        hx = (x - cx) / 6.0; hy = (y - cy) / 5.2
                        edge = (abs(math.sin(hx * math.pi + (y // 5) * math.pi / 2)) < 0.18) or ((y - cy) % 5 == 0)
                        if edge and (x + y) % 2 == 0:
                            cv.put(x, y, SLOT_B['shade'])
                        elif (x + 2 * y + k) % 5 == 0:
                            cv.put(x, y, SLOT_B['deep'])
        # shine sweep across the shield
        if 3 <= k <= 5:
            sx = cx - 30 + (k - 3) * 26
            for y in range(LH):
                for x in range(LW):
                    if inside_poly(x + 0.5, y + 0.5, pts) and 0 <= (x + y * 0.5) - (sx + cy * 0.5) < 4:
                        cv.put(x, y, WHITE)
        # chains: two diagonals + a horizontal band, links appear progressively
        if k >= 2:
            prog = min(1.0, (k - 1) / 4)
            for (x0, y0, x1, y1) in ((cx - 40, cy - 30, cx + 40, cy + 30), (cx + 40, cy - 30, cx - 40, cy + 30), (cx - 44, cy + 2, cx + 44, cy + 2)):
                L = math.hypot(x1 - x0, y1 - y0)
                n = int(L / 6.5)
                for j in range(int(n * prog) + 1):
                    t = j / n
                    x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                    chain_link(cv, x, y, j % 2 == 0, STEEL)
        # padlock slams in at the centre
        if k >= 6:
            drop = [6, 0, 0, 0][k - 6]
            px, py = cx, cy + 4 - drop
            for y in range(-5, 6):
                for x in range(-6, 7):
                    c = STEEL[1] if y < 0 else STEEL[2]
                    if x in (-6, 6) or y in (-5, 5):
                        c = OUTL
                    cv.put(px + x, py + y, c)
            for a in range(0, 181, 12):          # shackle
                r = 4.5
                xx, yy = px + r * math.cos(math.radians(a)), py - 5 - r * math.sin(math.radians(a))
                cv.put(xx, yy, STEEL[0]); cv.put(xx, yy - 1, OUTL, over=False)
            cv.put(px, py - 1, OUTL); cv.put(px, py, OUTL); cv.put(px, py + 1, OUTL)       # keyhole
            if k == 6:
                for j in range(16):
                    a = j / 16 * 2 * math.pi
                    for s in range(16, 26):
                        if j % 2 == 0 or s < 21:
                            cv.put(px + s * math.cos(a), py + s * 0.8 * math.sin(a), WHITE if s < 20 else SLOT_B['hi'], over=False)
        if k >= 8:   # fade: dither out
            m = cv.a[..., 3] > 0
            yy, xx = np.nonzero(m)
            for y, x in zip(yy, xx):
                if (k == 8 and (x + y) % 2) or (k == 9 and (x % 2 or y % 2)):
                    cv.a[y, x, 3] = 0
        out.append(cv.a)
    return out


# ---------------------------------------------------------------- BREAKTHROUGH: glass panel cracks and shatters
def breakthrough_frames():
    out = []
    cx, cy = LW // 2, LH // 2
    rng = random.Random(9)
    # shards: triangles from a radial fracture of the panel
    rays = sorted(rng.uniform(0, 2 * math.pi) for _ in range(11))
    shards = []
    for i in range(len(rays)):
        a0, a1 = rays[i], rays[(i + 1) % len(rays)] + (2 * math.pi if i == len(rays) - 1 else 0)
        r = rng.uniform(18, 26)
        shards.append((a0, a1, r, rng.uniform(0.8, 1.4), rng.uniform(-0.5, 0.5)))
    panel = [(cx - 22, cy - 26), (cx + 22, cy - 26), (cx + 22, cy + 26), (cx - 22, cy + 26)]
    for k in range(10):
        cv = Canvas(LW, LH)
        if k <= 2:
            # intact panel cracking (cracks grow from the impact point)
            for y in range(LH):
                for x in range(LW):
                    if inside_poly(x + 0.5, y + 0.5, panel):
                        edge = x in (cx - 22, cx + 21) or y in (cy - 26, cy + 25)
                        st = (x - y - cx + cy) % 26
                        if edge:
                            cv.put(x, y, GLASS[1] if x == cx - 22 or y == cy - 26 else GLASS[2])
                        elif st in (3, 4, 5) or st == 9:
                            cv.put(x, y, GLASS[1] if st != 9 else GLASS[2])
                        elif (x * 7 + y * 3) % 11 == 0:
                            cv.put(x, y, GLASS[3])
            for a in rays:
                L = [6, 16, 30][k]
                for s in range(L):
                    x, y = cx + s * math.cos(a), cy + s * math.sin(a)
                    if inside_poly(x, y, panel):
                        cv.put(x, y, WHITE)
                        cv.put(x + 1, y, GLASS[3], over=False)
            # impact flash in the attacker colour
            for j in range(12):
                a = j / 12 * 2 * math.pi
                for s in range(2, 4 + 3 * k):
                    cv.put(cx + s * math.cos(a), cy + s * math.sin(a), SLOT_A['hi'] if s < 4 + 2 * k else SLOT_A['mid'])
            cv.put(cx, cy, WHITE)
        else:
            t = (k - 3) / 6
            # burst ring in the attacker colour
            rr = 10 + t * 40
            for j in range(140):
                a = j / 140 * 2 * math.pi
                if (j // 5) % 4 == 3:
                    continue
                cv.put(cx + rr * math.cos(a), cy + rr * 0.8 * math.sin(a), SLOT_A['hi'] if t < 0.5 else SLOT_A['shade'])
            if k in (3, 4):
                Rf = 12 if k == 3 else 7
                for j in range(16):
                    a = j / 16 * 2 * math.pi
                    L = Rf * (1.0 if j % 2 == 0 else 0.55)
                    for s_ in np.arange(0, L, 0.5):
                        cv.put(cx + s_ * math.cos(a), cy + s_ * math.sin(a), WHITE if s_ < L * 0.5 else SLOT_A['hi'])
            # shards fly outward and spin
            for i, (a0, a1, r, sp, spin) in enumerate(shards):
                am = (a0 + a1) / 2
                dist = t * 34 * sp
                ox, oy = dist * math.cos(am), dist * math.sin(am) + t * t * 10
                rot = spin * t * 4
                tri = [(0, 0), (r * math.cos(a0), r * math.sin(a0)), (r * math.cos(a1), r * math.sin(a1))]
                # clip shard to the panel (rough) and shrink as it flies
                sc = 0.75 * (1 - 0.3 * t)
                pts = []
                for (px, py) in tri:
                    px, py = px * sc, py * sc
                    qx = px * math.cos(rot) - py * math.sin(rot)
                    qy = px * math.sin(rot) + py * math.cos(rot)
                    pts.append((cx + ox + qx, cy + oy + qy))
                xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
                for y in range(int(min(ys)) - 1, int(max(ys)) + 2):
                    for x in range(int(min(xs)) - 1, int(max(xs)) + 2):
                        if inside_poly(x + 0.5, y + 0.5, pts):
                            lit = ((x - cx - ox) * -0.6 + (y - cy - oy) * -0.8)
                            c = GLASS[0] if lit > 2 else (GLASS[1] if lit > -2 else GLASS[2])
                            if k >= 8 and (x + y) % 2:
                                continue
                            cv.put(x, y, c)
                # sparkle trail
                if k < 8:
                    cv.put(cx + ox * 0.6, cy + oy * 0.6, SLOT_A['hi'], over=False)
            # outline the shards for readability
            m = cv.a[..., 3] > 0
            o = np.zeros_like(m)
            o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
            for y, x in zip(*np.nonzero(o & ~m)):
                if k < 8:
                    cv.a[y, x] = (*GLASS[3], 255)
        out.append(cv.a)
    return out


# ---------------------------------------------------------------- output
def recolour(arr, ramp_a, ramp_b=None):
    a = arr.copy()
    for slot, ramp in ((SLOT_A, ramp_a), (SLOT_B, ramp_b or ramp_a)):
        for tone in TONES:
            m = np.all(a[..., :3] == slot[tone], axis=-1) & (a[..., 3] > 0)
            a[m, :3] = ramp[tone]
    return a


def strip(frames):
    return np.concatenate(frames, axis=1)


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = dict(version=1, slots={'A': {t: list(c) for t, c in SLOT_A.items()}, 'B': {t: list(c) for t, c in SLOT_B.items()}},
                types={k: {t: list(c) for t, c in v.items()} for k, v in TYPES.items()},
                note='Recolour: pixels equal to a slot rgb -> the same tone of the chosen type ramp (types) or any 4-tone ramp. '
                     'Slot A = the ability / attacker colour, slot B = the defender colour. Other pixels are final. '
                     'Pre-baked copies: <file stem>_<type>.png (both slots = that type).',
                auras={}, effects={})
    prevs = []
    for tier in ('B', 'A', 'S'):
        back, front = aura_frames(tier, SLOT_A)
        for layer, fr in (('back', back), ('front', front)):
            fn = f'aura_{tier.lower()}_{layer}.png'
            arr = strip(fr)
            Image.fromarray(arr, 'RGBA').save(os.path.join(OUT, fn))
            for ty, ramp in TYPES.items():
                Image.fromarray(recolour(arr, ramp), 'RGBA').save(os.path.join(OUT, f'aura_{tier.lower()}_{layer}_{ty}.png'))
        meta['auras'][tier] = dict(back=f'aura_{tier.lower()}_back.png', front=f'aura_{tier.lower()}_front.png', frame_w=AW, frame_h=AH,
                                   frames=N, durations=[90] * N, loop=True, origin=[AOX, AOY],
                                   draw='back layer before the player sprite, front layer after it; origin = the player\'s ground point '
                                        '(same as the sprite atlas origin target). Works for all 8 directions.')
        prevs.append((tier, back, front))
    fx_list = [('clash', clash_frames(), [60, 60, 60, 70, 70, 80, 90, 100], 'Clash sparks: slot A (left half) = attacker, slot B (right half) = defender. '
                                                                          'Centre the frame on the meeting point.'),
               ('locked_down', locked_frames(), [60, 60, 60, 70, 70, 70, 140, 120, 90, 90], 'LOCKED DOWN: hex shield (slot B = defender colour) wrapped in steel chains, padlock slams on frame 6. '
                                                                                            'Centre on the attacker (or between the players).'),
               ('breakthrough', breakthrough_frames(), [60, 70, 80, 60, 60, 60, 70, 80, 90, 100], 'BREAKTHROUGH: glass shield cracks (impact in slot A = attacker colour) and shatters on frame 3.')]
    for name, fr, durs, note in fx_list:
        arr = strip(fr)
        Image.fromarray(arr, 'RGBA').save(os.path.join(OUT, f'{name}.png'))
        for ty, ramp in TYPES.items():
            Image.fromarray(recolour(arr, ramp, TYPES['read'] if name != 'breakthrough' and ty != 'read' else TYPES['power']), 'RGBA').save(
                os.path.join(OUT, f'{name}_{ty}.png'))
        meta['effects'][name] = dict(file=f'{name}.png', frame_w=fr[0].shape[1], frame_h=fr[0].shape[0], frames=len(fr), durations=durs,
                                     anchor=[fr[0].shape[1] // 2, fr[0].shape[0] // 2], note=note)
    meta['effects']['clash']['prebaked_note'] = 'clash_<type>.png: A = <type>, B = read (green) (B = power for read).'
    with open(os.path.join(OUT, 'fx.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    # preview: auras over a stand-in grey player, each type
    prev = Image.new('RGBA', ((AW + 4) * N, (AH + 4) * 12), (70, 150, 55, 255))
    stand = Image.new('RGBA', (AW, AH), (0, 0, 0, 0))
    sp = stand.load()
    for y in range(AH):
        for x in range(AW):
            if body_dist(x + 0.5, y + 0.5, AOX, AOY) < -0.5:
                sp[x, y] = (60, 60, 70, 255)
    row = 0
    for tier, back, front in prevs:
        for ty in ('speed', 'power', 'technique', 'read'):
            for k in range(N):
                b = Image.fromarray(recolour(back[k], TYPES[ty]), 'RGBA')
                fr_ = Image.fromarray(recolour(front[k], TYPES[ty]), 'RGBA')
                cell = Image.new('RGBA', (AW, AH), (0, 0, 0, 0))
                cell.alpha_composite(b); cell.alpha_composite(stand); cell.alpha_composite(fr_)
                prev.alpha_composite(cell, (k * (AW + 4) + 2, row * (AH + 4) + 2))
            row += 1
    prev.save(os.path.join(OUT, 'aura_preview.png'))
    p2 = Image.new('RGBA', (LW * 10 + 40, (LH + 4) * 3), (40, 44, 60, 255))
    for r, (name, fr, _, _) in enumerate(fx_list):
        for k, a in enumerate(fr):
            p2.alpha_composite(Image.fromarray(recolour(a, TYPES['power'], TYPES['speed']), 'RGBA'), (k * (LW + 4) + 2, r * (LH + 4) + 2))
    p2.save(os.path.join(OUT, 'effects_preview.png'))


if __name__ == '__main__':
    main()
