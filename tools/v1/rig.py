"""Tiny pixel rig that draws NES-style soccer players matching the ChasersGaming pack.

Angles: degrees, 0 = up, 90 = forward (east), 180 = down, 270/-90 = back (west).
y grows downward. Every body part gets its own 1px black outline (4-neighbour),
composited back-to-front so overlapping limbs keep the pack's internal lines.
"""
import math
import numpy as np
from PIL import Image

PAL = {
    'K': (0, 0, 0),
    'B': (15, 99, 179),      # team A shirt/shorts
    'S': (159, 74, 0),       # skin (light-skin-tone sheet)
    'W': (252, 252, 252),
    'Y': (248, 184, 0),
    'O': (228, 92, 16),
    'R': (168, 16, 0),
    'L': (60, 188, 252),
    'G': (188, 188, 188),
    'D': (20, 12, 28),       # ball outline colour from the pack
    'r': (189, 60, 48),      # opponent shirt (team B red from the pack)
    'P': (167, 54, 169),     # team A goalkeeper kit (pack purple)
    'k': (0, 0, 0),          # ground shadow dither (black, tracked separately)
}

L_TORSO, L_HEAD = 7.0, 3.8
L_UARM, L_FARM = 2.8, 2.6
L_THIGH, L_SHIN, L_FOOT = 3.2, 3.0, 2.4


def vec(a):
    r = math.radians(a)
    return math.sin(r), -math.cos(r)


class Layer:
    def __init__(self, w, h):
        self.c = np.full((h, w), '.', dtype='<U1')

    def put(self, x, y, ch):
        h, w = self.c.shape
        if 0 <= x < w and 0 <= y < h:
            self.c[y, x] = ch


def seg(layer, p0, p1, width, ch):
    """Fill pixels whose centre lies within a capsule-less box around p0->p1."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1e-6
    ux, uy = dx / L, dy / L
    h, w = layer.c.shape
    r = width / 2
    xs = range(int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2))
    ys = range(int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2))
    for y in ys:
        for x in xs:
            px, py = x + 0.5 - x0, y + 0.5 - y0
            along = px * ux + py * uy
            across = -px * uy + py * ux
            if -0.35 <= along <= L + 0.35 and abs(across) < r:
                layer.put(x, y, ch)


def outline(layer):
    m = layer.c != '.'
    o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]
    o[:-1, :] |= m[1:, :]
    o[:, 1:] |= m[:, :-1]
    o[:, :-1] |= m[:, 1:]
    o &= ~m
    layer.c[o] = 'K'
    return layer


def head(layer, c, up_ang, facing=1):
    """4x6 head; hair black, face skin on the front-lower diagonal."""
    ux, uy = vec(up_ang)              # head 'up'
    fx, fy = -uy * facing, ux * facing  # forward (perpendicular)
    if facing == 1:
        fx, fy = -uy, ux
        fx, fy = vec(up_ang + 90)
    else:
        fx, fy = vec(up_ang - 90)
    cx, cy = c
    for y in range(int(cy) - 5, int(cy) + 6):
        for x in range(int(cx) - 5, int(cx) + 6):
            px, py = x + 0.5 - cx, y + 0.5 - cy
            v = px * ux + py * uy       # along up
            u = px * fx + py * fy       # along forward
            if abs(u) < 2.05 and abs(v) < 3.05:
                layer.put(x, y, 'S' if (u - v) >= -0.3 else 'K')


def limb(w, h, a, b, ang1, ang2, l1, l2, ch1='S', ch2='S', width=2, end=None):
    lay = Layer(w, h)
    p0 = a
    v1 = vec(ang1)
    p1 = (p0[0] + v1[0] * l1, p0[1] + v1[1] * l1)
    v2 = vec(ang2)
    p2 = (p1[0] + v2[0] * l2, p1[1] + v2[1] * l2)
    seg(lay, p0, p1, width, ch1)
    seg(lay, p1, p2, width, ch2)
    return lay, p1, p2


class Pose(dict):
    """keys: hip(x,y), torso, head(rel), fa,fe (front arm shoulder/elbow),
    ba,be (back arm), fl,fk (front leg hip/knee), bl,bk (back leg), facing,
    ffoot/bfoot optional foot angle overrides."""


def render_player(pose, w=48, h=40, shirt='B'):
    P = dict(torso=0, head=0, fa=170, fe=160, ba=190, be=200,
             fl=175, fk=185, bl=185, bk=180, facing=1)
    P.update(pose)
    f = P['facing']
    # angles are authored for an east-facing player; mirror for west
    def A(a):
        return a if f == 1 else -a

    hip = P['hip']
    tv = vec(A(P['torso']))
    neck = (hip[0] + tv[0] * L_TORSO, hip[1] + tv[1] * L_TORSO)
    shoulder = (hip[0] + tv[0] * (L_TORSO - 1.6), hip[1] + tv[1] * (L_TORSO - 1.6))
    hv = vec(A(P['torso'] + P['head']))
    hc = (neck[0] + hv[0] * L_HEAD, neck[1] + hv[1] * L_HEAD)

    layers = []
    pv = vec(A(P['torso'] + 90))   # torso 'forward' perpendicular

    def leg(ang_h, ang_k, foot=None, side=0):
        hp = (hip[0] + pv[0] * 1.0 * side, hip[1] + pv[1] * 1.0 * side)
        lay, knee, ank = limb(w, h, hp, None, A(ang_h), A(ang_k), L_THIGH, L_SHIN)
        # shorts over the top of the thigh
        kv = vec(A(ang_h))
        seg(lay, hp, (hp[0] + kv[0] * 2.0, hp[1] + kv[1] * 2.0), 3, shirt)
        fa = ang_k - 90 if foot is None else foot
        fv = vec(A(fa))
        seg(lay, (ank[0] - fv[0] * 0.6, ank[1] - fv[1] * 0.6),
            (ank[0] + fv[0] * L_FOOT, ank[1] + fv[1] * L_FOOT), 2.2, 'K')
        return outline(lay), ank, fv

    def arm(ang_s, ang_e, side):
        sh = (shoulder[0] + pv[0] * 2.0 * side, shoulder[1] + pv[1] * 2.0 * side)
        lay, el, hand = limb(w, h, sh, None, A(ang_s), A(ang_e), L_UARM, L_FARM)
        sv = vec(A(ang_s))
        seg(lay, sh, (sh[0] + sv[0] * 1.2, sh[1] + sv[1] * 1.2), 2.6, shirt)
        return outline(lay), hand

    ba, _ = arm(P['ba'], P['be'], -1)
    bl, bank, bfv = leg(P['bl'], P['bk'], P.get('bfoot'), -1)
    tor = Layer(w, h)
    seg(tor, (hip[0] + tv[0] * 0.6, hip[1] + tv[1] * 0.6), neck, 5, shirt)
    seg(tor, (hip[0] - tv[0] * 0.2, hip[1] - tv[1] * 0.2), (hip[0] + tv[0] * 0.9, hip[1] + tv[1] * 0.9), 5, 'K')
    seg(tor, (hip[0] - tv[0] * 1.6, hip[1] - tv[1] * 1.6), (hip[0] - tv[0] * 0.2, hip[1] - tv[1] * 0.2), 5, shirt)
    outline(tor)
    hd = Layer(w, h)
    head(hd, hc, A(P['torso'] + P['head']), f)
    outline(hd)
    fl, fank, ffv = leg(P['fl'], P['fk'], P.get('ffoot'), 1)
    fa, fhand = arm(P['fa'], P['fe'], 1)

    out = Layer(w, h)
    for lay in (ba, bl, tor, hd, fl, fa):
        m = lay.c != '.'
        out.c[m] = lay.c[m]
    info = dict(front_foot=(fank[0] + ffv[0] * 2, fank[1] + ffv[1] * 2),
                back_foot=(bank[0] + bfv[0] * 2, bank[1] + bfv[1] * 2),
                head=hc, hip=hip)
    return out, info


# ---------- ball + effects ----------
_BALL = None


def ball_frames(path):
    global _BALL
    im = Image.open(path).convert('RGBA')
    frames = []
    for x0 in (8, 16, 24):
        L = Layer(8, 8)
        for y in range(8):
            for x in range(8):
                p = im.getpixel((x0 + x, 8 + y))
                if p[3]:
                    L.c[y, x] = 'W' if p[:3] == (255, 255, 255) else 'K'
        frames.append(L)
    _BALL = frames
    return frames


def stamp(dst, src, x, y):
    h, w = src.c.shape
    for j in range(h):
        for i in range(w):
            ch = src.c[j, i]
            if ch != '.':
                dst.put(int(x) + i, int(y) + j, ch)


def ball(dst, cx, cy, spin=0):
    stamp(dst, _BALL[spin % 3], round(cx - 4), round(cy - 4))


def shadow(dst, cx, gy, wdt=10):
    """Dithered ground shadow like the in-game one."""
    for y in (gy, gy + 1):
        for x in range(int(cx - wdt / 2), int(cx + wdt / 2)):
            if (x + y) % 2 == 0 and dst.c[y, x] == '.':
                dst.put(x, y, 'k')


def under(dst, lay):
    m = (lay.c != '.') & (dst.c == '.')
    dst.c[m] = lay.c[m]


def over(dst, lay):
    m = lay.c != '.'
    dst.c[m] = lay.c[m]


def aura(dst, colors=('Y', 'O'), phase=0):
    """Glow ring around everything already drawn."""
    m = dst.c != '.'
    out = []
    cur = m.copy()
    for i, col in enumerate(colors):
        d = cur.copy()
        d[1:, :] |= cur[:-1, :]
        d[:-1, :] |= cur[1:, :]
        d[:, 1:] |= cur[:, :-1]
        d[:, :-1] |= cur[:, 1:]
        ring = d & ~cur
        ys, xs = np.nonzero(ring)
        for y, x in zip(ys, xs):
            if i == 0 or (x + y + phase) % 2 == 0:
                if dst.c[y, x] == '.':
                    dst.c[y, x] = col
        cur = d


def speed_lines(dst, rows, x0, x1, col='W', phase=0):
    for k, y in enumerate(rows):
        s = x0 + ((k * 5 + phase * 3) % 7)
        for x in range(int(s), int(x1 - (k % 3) * 2)):
            if dst.c[y, x] == '.':
                dst.put(x, y, col)


def trail(dst, x0, y0, x1, y1, cols=('Y', 'O', 'R'), width=5):
    """Tapered comet tail from (x0,y0) [head] back to (x1,y1)."""
    L = max(1, math.hypot(x1 - x0, y1 - y0))
    n = int(L * 2)
    for i in range(n):
        t = i / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        r = (1 - t) * width / 2
        col = cols[min(len(cols) - 1, int(t * len(cols)))]
        for yy in range(int(y - r), int(y + r) + 1):
            for xx in range(int(x - r), int(x + r) + 1):
                if (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 <= r * r + 0.3:
                    h_, w_ = dst.c.shape
                    if 0 <= yy < h_ and 0 <= xx < w_ and dst.c[yy, xx] in '.YORLWGk':
                        dst.put(xx, yy, col)


def burst(dst, cx, cy, r=5, col='W', col2='Y'):
    cx, cy = int(cx), int(cy)
    for d in range(1, r + 1):
        c = col if d < r - 1 else col2
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            dst.put(cx + dx * d, cy + dy * d, c)
        if d <= r - 2:
            for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                dst.put(cx + dx * d, cy + dy * d, col2)


def dust(dst, cx, gy, size=1):
    pts = [(-4, 0), (-3, 0), (-4, -1), (3, 0), (4, 0), (4, -1)]
    if size > 1:
        pts += [(-6, -1), (-6, -2), (-5, -2), (6, -1), (6, -2), (5, -2)]
    for dx, dy in pts:
        x, y = int(cx + dx), int(gy + dy)
        if 0 <= y < dst.c.shape[0] and 0 <= x < dst.c.shape[1] and dst.c[y, x] == '.':
            dst.put(x, y, 'G')


def to_image(layer, scale=1, bg=None):
    h, w = layer.c.shape
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0) if bg is None else bg)
    px = im.load()
    for y in range(h):
        for x in range(w):
            ch = layer.c[y, x]
            if ch != '.':
                px[x, y] = PAL[ch] + (255,)
    if scale != 1:
        im = im.resize((w * scale, h * scale), Image.NEAREST)
    return im


def recolor(im, mapping):
    """Swap team colours, e.g. blue->red for team B."""
    im = im.copy()
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if p[3] and p[:3] in mapping:
                px[x, y] = mapping[p[:3]] + (255,)
    return im
