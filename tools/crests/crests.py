"""Procedural team crests (32x32, slot colours -> recolourable).

Slots (each with 4 tones hi/mid/shade/deep, see crests.json):
  primary   - main field colour
  secondary - second field colour (stripes, halves...), rim
  emblem    - the charge (animal / object)
  metal     - stars, trims (default gold)
  outline   - fixed dark
A crest = shape x division x charge x extras (stars, ring).
"""
import os, json, math, random
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'crests')
N = 32

TONES = ('hi', 'mid', 'shade', 'deep')
BASES = ('primary', 'secondary', 'emblem', 'metal')
SLOT_RGB = {}
for i, b in enumerate(BASES):
    for j, t in enumerate(TONES):
        # unique export colours: base i -> hue, tone j -> value
        v = (250, 200, 150, 100)[j]
        c = [[v, 0, 0], [0, v, 0], [0, 0, v], [v, 0, v]][i]
        SLOT_RGB[(b, t)] = tuple(c)
SLOT_RGB[('outline', 'fixed')] = (20, 12, 28)


def tone_rgb(c, tone):
    r, g, b = c
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    if tone == 'mid':
        return (r, g, b)
    if tone == 'hi':
        k = 0.34 if lum > 60 else 0.24
        return (min(255, int(r + (255 - r) * k + 6)), min(255, int(g + (255 - g) * k + 4)), min(255, int(b + (255 - b) * k)))
    if tone == 'shade':
        return (int(r * 0.70), int(g * 0.70), int(b * 0.76 + 14))
    return (int(r * 0.42 + 4), int(g * 0.38 + 2), int(b * 0.46 + 18))


# ---------------------------------------------------------------- charges (16x16 hand-drawn masks)
GLYPHS = {
    'eagle': """
................
#......##......#
##....####....##
###...####...###
####..####..####
#####.####.#####
################
.##############.
..############..
....########....
.....######.....
......####......
.....##..##.....
....##....##....
""",
    'lion': """
....########....
..############..
.##############.
.####......####.
###..##..##..###
###..........###
###....##....###
.##...####...##.
.###..#..#..###.
..###......###..
...####..####...
....########....
.....######.....
""",
    'bull': """
#..............#
##............##
.##..........##.
..###......###..
...##########...
...##########...
....#.####.#....
....########....
.....######.....
.....##..##.....
.....######.....
......####......
""",
    'wolf': """
...#......#.....
...##....##.....
...########.....
..##########....
..###.######....
.############...
#############...
...##########...
.....########...
.....########...
......######....
.......####.....
""",
    'castle': """
##.##.##.##.##.#
################
.##############.
.##############.
.######..######.
.#####....#####.
.####......####.
.####......####.
.####......####.
################
""",
    'anchor': """
.......##.......
......#..#......
......#..#......
.......##.......
....########....
.......##.......
.......##.......
.......##.......
.#.....##.....#.
.##....##....##.
..##...##...##..
...####..####...
.....######.....
""",
    'crown': """
#......#.......#
##....###.....##
###..#####...###
################
################
#..##..##..##..#
################
""",
    'bolt': """
.........####...
........####....
.......####.....
......####......
.....########...
.........####...
........####....
.......####.....
......###.......
.....##.........
....#...........
""",
    'flame': """
......#.........
.....##.........
.....###....#...
....####...##...
...######.###...
...##########...
..############..
..####.#######..
..###...######..
..##.....####...
...##...####....
....########....
.....######.....
""",
    'tree': """
.......##.......
......####......
.....######.....
......####......
....########....
...##########...
.....######.....
...##########...
..############..
.......##.......
.......##.......
""",
    'ship': """
.......#........
.......##.......
.......###......
.......####.....
.......#####....
.......######...
.......#######..
.......#........
################
.##############.
..############..
""",
    'key': """
....####........
...######.......
...##..##.......
...######.......
....####........
.....##.........
.....##.........
.....####.......
.....##.........
.....###........
.....##.........
""",
}


GLYPHS.update({
    'horse': """
......##........
.....####.......
....######......
...#######......
..#####.###.....
.######..##.....
#######..###....
.##.###...##....
.....###..##....
.....####.##....
......########..
.......######...
""",
    'bird': """
##............##
.###........###.
..####....####..
...####..####...
....########....
.....######.....
......####......
.....######.....
....##....##....
""",
    'rose': """
.....######.....
....##....##....
...##.####.##...
...#.##..##.#...
...#.#.##.#.#...
...##.####.##...
....##....##....
.....######.....
.......##.......
....##.##.......
.....####.......
.......##.......
""",
    'tower': """
...##.##.##.##..
...###########..
....#########...
....####.####...
....###...###...
....####.####...
....#########...
....####.####...
....###...###...
...###########..
..#############.
""",
    'hammers': """
##..........##..
###........###..
.###......###...
..###....###....
...###..###.....
....######......
.....####.......
....######......
...###..###.....
..###....###....
.###......###...
""",
    'wheel': """
.....######.....
...##..##..##...
..#....##....#..
.#.#...##...#.#.
.#..#..##..#..#.
#....######....#
##############..
#....######....#
.#..#..##..#..#.
.#.#...##...#.#.
..#....##....#..
...##..##..##...
.....######.....
""",
    'mountain': """
.......#........
......###.......
.....##.##......
....##...##..#..
...##.....####..
..##.......####.
.##.........###.
################
""",
    'heart': """
..####....####..
.######..######.
################
################
.##############.
..############..
...##########...
....########....
.....######.....
......####......
.......##.......
""",
})


def glyph(name):
    if name == 'star':
        return star_mask(16, 7.6, 3.2)
    if name == 'ball':
        m = np.zeros((16, 16), bool)
        yy, xx = np.mgrid[0:16, 0:16]
        m[((xx - 7.5) ** 2 + (yy - 7.5) ** 2) < 42] = True
        # pentagon holes
        for cx, cy in ((7.5, 7.5),):
            m[((xx - cx) ** 2 + (yy - cy) ** 2) < 3.2] = False
        for k in range(5):
            a = math.radians(-90 + 72 * k)
            cx, cy = 7.5 + 5.6 * math.cos(a), 7.5 + 5.6 * math.sin(a)
            m[((xx - cx) ** 2 + (yy - cy) ** 2) < 1.6] = False
        return m
    if name == 'sun':
        m = np.zeros((16, 16), bool)
        yy, xx = np.mgrid[0:16, 0:16]
        r = np.hypot(xx - 7.5, yy - 7.5); a = np.arctan2(yy - 7.5, xx - 7.5)
        m[r < 4.2] = True
        m[(r < 7.6) & (np.cos(a * 8) > 0.55)] = True
        return m
    rows = [r for r in GLYPHS[name].strip('\n').split('\n')]
    m = np.zeros((16, 16), bool)
    oy = (16 - len(rows)) // 2
    for y, r in enumerate(rows):
        for x, ch in enumerate(r[:16]):
            if ch == '#':
                m[oy + y, x] = True
    return m


def star_mask(n, R, r, cx=None, cy=None):
    cx = (n - 1) / 2 if cx is None else cx
    cy = (n - 1) / 2 + 0.5 if cy is None else cy
    pts = []
    for k in range(10):
        a = math.radians(-90 + 36 * k)
        rr = R if k % 2 == 0 else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    yy, xx = np.mgrid[0:n, 0:n]
    return _poly(pts, xx + 0.5, yy + 0.5)


def _poly(pts, X, Y):
    inside = np.zeros(X.shape, bool)
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        cond = ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0 + 1e-12) + x0)
        inside ^= cond
    return inside


CHARGES = ['eagle', 'lion', 'bull', 'wolf', 'castle', 'anchor', 'crown', 'bolt', 'flame', 'tree', 'ship', 'key', 'star', 'ball', 'sun']
CHARGES2 = CHARGES + ['horse', 'bird', 'rose', 'tower', 'hammers', 'wheel', 'mountain', 'heart']

# ---------------------------------------------------------------- shapes (32x32)
yy, xx = np.mgrid[0:N, 0:N]
X, Y = xx + 0.5, yy + 0.5


def shape(name):
    if name == 'heater':
        top = (Y > 2) & (X > 4) & (X < 28)
        body = top & ((Y < 15) | (((X - 16) / 12) ** 2 + ((Y - 15) / 15) ** 2 < 1))
        return body
    if name == 'round':
        return (Y > 2) & (X > 5) & (X < 27) & ((Y < 18) | (((X - 16) / 11) ** 2 + ((Y - 18) / 12) ** 2 < 1))
    if name == 'roundel':
        return (X - 16) ** 2 + (Y - 16) ** 2 < 14.2 ** 2
    if name == 'oval':
        return ((X - 16) / 11.5) ** 2 + ((Y - 16) / 14.2) ** 2 < 1
    if name == 'modern':
        topc = Y > 4 + 2.2 * np.abs(np.sin((X - 16) / 12 * math.pi))
        return topc & (X > 4) & (X < 28) & ((Y < 17) | (((X - 16) / 12) ** 2 + ((Y - 17) / 13) ** 2 < 1))
    if name == 'peaked':
        top = Y > 1.5 + np.abs(X - 16) * 0.28
        return top & (X > 4) & (X < 28) & ((Y < 16) | (((X - 16) / 12) ** 2 + ((Y - 16) / 14) ** 2 < 1))
    if name == 'hex':
        return _poly([(16, 1.5), (29, 8.5), (29, 23.5), (16, 30.5), (3, 23.5), (3, 8.5)], X, Y)
    if name == 'banner':
        return (X > 5) & (X < 27) & (Y > 2) & (Y < 30 - np.where(np.abs(X - 16) < 11, 6 - np.abs(X - 16) * 0.55, 0))
    if name == 'diamond':
        return np.abs(X - 16) / 14 + np.abs(Y - 16) / 15 < 1
    raise KeyError(name)


SHAPES = ['heater', 'round', 'roundel', 'oval', 'modern', 'peaked', 'hex', 'banner', 'diamond']


def division(name, k=0):
    u, v = X / N, Y / N
    if name == 'plain':
        return np.zeros((N, N), bool)
    if name == 'stripes':
        w = (4, 5, 6)[k % 3]
        return (np.floor((X - 16 + w / 2) / w).astype(int) % 2) == 1
    if name == 'hoops':
        return (np.floor((Y - 2) / 5).astype(int) % 2) == 1
    if name == 'halves':
        return X > 16
    if name == 'bend':
        return (X - Y) > 0
    if name == 'sash':
        return np.abs((X - 16) + (Y - 16)) < 4.5
    if name == 'quarters':
        return (X > 16) != (Y > 16)
    if name == 'chevron':
        return np.abs(Y - 20 + np.abs(X - 16) * 0.9) < 3
    if name == 'cross':
        return (np.abs(X - 16) < 3) | (np.abs(Y - 15) < 3)
    if name == 'saltire':
        return (np.abs(X - Y) < 3) | (np.abs(X + Y - 32) < 3)
    if name == 'chief':
        return Y < 10
    if name == 'pale':
        return np.abs(X - 16) < 4.5
    raise KeyError(name)


DIVISIONS = ['plain', 'stripes', 'hoops', 'halves', 'bend', 'sash', 'quarters', 'chevron', 'cross', 'saltire', 'chief', 'pale']


def edge_dist(mask, maxd=4):
    """chebyshev-ish distance (in px) from the outside, capped."""
    d = np.zeros(mask.shape, int)
    cur = mask.copy()
    for k in range(1, maxd + 1):
        er = cur.copy()
        er[1:, :] &= cur[:-1, :]; er[:-1, :] &= cur[1:, :]; er[:, 1:] &= cur[:, :-1]; er[:, :-1] &= cur[:, 1:]
        er[0, :] = er[-1, :] = False; er[:, 0] = er[:, -1] = False
        d[cur & ~er] = k
        cur = er
    d[cur] = maxd + 1
    return d


def outline_of(mask):
    o = np.zeros_like(mask)
    o[1:, :] |= mask[:-1, :]; o[:-1, :] |= mask[1:, :]; o[:, 1:] |= mask[:, :-1]; o[:, :-1] |= mask[:, 1:]
    return o & ~mask


def make_crest(spec):
    """-> HxW array of (base, tone) labels (None = transparent)."""
    lab = np.full((N, N), None, dtype=object)
    sm = shape(spec['shape'])
    ed = edge_dist(sm, 6)
    # pillow shading of the field: light from upper left
    nx = (X - 16) / 16; ny = (Y - 16) / 16
    lit = -(nx * 0.6 + ny * 0.8)
    div = division(spec['division'], spec.get('k', 0))
    for y, x in zip(*np.nonzero(sm)):
        base = 'secondary' if div[y, x] else 'primary'
        if ed[y, x] <= 2:                      # rim: 2px band
            base = spec.get('rim', 'secondary') if ed[y, x] == 2 else 'metal'
            if base == 'secondary' and not div[y, x] and spec['division'] != 'plain':
                base = 'metal'
        t = 'mid'
        if ed[y, x] == 1:
            t = 'hi' if lit[y, x] > 0.15 else ('shade' if lit[y, x] < -0.35 else 'mid')
        elif ed[y, x] >= 3:
            t = 'hi' if (ed[y, x] == 3 and lit[y, x] > 0.35) else ('shade' if lit[y, x] < -0.45 else 'mid')
        lab[y, x] = (base, t)
    # ring with stars (roundels)
    if spec['shape'] == 'roundel' and spec.get('ring', True):
        r = np.hypot(X - 16, Y - 16)
        ring = sm & (r > 9.6) & (r < 12.2)
        for y, x in zip(*np.nonzero(ring)):
            lab[y, x] = ('secondary', 'shade' if lit[y, x] < -0.3 else 'mid')
        for y, x in zip(*np.nonzero(sm & (np.abs(r - 9.4) < 0.5))):
            lab[y, x] = ('metal', 'mid')
        for k in range(spec.get('ring_dots', 8)):
            a = math.radians(-90 + 360 / spec.get('ring_dots', 8) * k + 22.5)
            px, py = int(16 + 10.9 * math.cos(a)), int(16 + 10.9 * math.sin(a))
            lab[py, px] = ('metal', 'hi')
    # charge
    g = glyph(spec['charge'])
    cx0, cy0 = 8, spec.get('charge_y', 8)
    if spec['shape'] in ('heater', 'round', 'modern', 'peaked', 'banner'):
        cy0 = 9
    gm = np.zeros((N, N), bool)
    gm[cy0:cy0 + 16, cx0:cx0 + 16] = g
    gm &= ed >= 3
    cbase = spec.get('charge_slot', 'emblem')
    # charge outline (deep tone of the field under it -> reads on any field colour)
    for y, x in zip(*np.nonzero(outline_of(gm) & sm & (ed >= 2))):
        lab[y, x] = ('outline', 'fixed')
    gd = edge_dist(gm, 3)
    for y, x in zip(*np.nonzero(gm)):
        # light from upper left: pixel whose upper-left neighbour is outside -> hi; lower-right -> shade
        t = 'mid'
        if gd[y, x] == 1:
            up = y == 0 or not gm[y - 1, x]
            lf = x == 0 or not gm[y, x - 1]
            dn = y == N - 1 or not gm[y + 1, x]
            rt = x == N - 1 or not gm[y, x + 1]
            if (up or lf) and not (dn or rt):
                t = 'hi'
            elif (dn or rt) and not (up or lf):
                t = 'shade'
        lab[y, x] = (cbase, t)
    # stars above the shield
    ns = spec.get('stars', 0)
    if ns:
        for k in range(ns):
            sx = 16 + (k - (ns - 1) / 2) * 7
            m = star_mask(N, 3.2, 1.4, sx - 0.5, 0.0)
            # stars sit at the very top; push shape down handled by y offset
            for y, x in zip(*np.nonzero(m)):
                if lab[y, x] is None or ed[y, x] <= 2:
                    lab[y, x] = ('metal', 'hi' if y < 1 else 'mid')
    # outer outline
    filled = np.vectorize(lambda v: v is not None)(lab)
    for y, x in zip(*np.nonzero(outline_of(filled))):
        lab[y, x] = ('outline', 'fixed')
    return lab


def to_png(lab, pal=None):
    img = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    px = img.load()
    for y in range(N):
        for x in range(N):
            v = lab[y, x]
            if v is None:
                continue
            if pal is None:
                c = SLOT_RGB[v]
            else:
                c = (20, 12, 28) if v[0] == 'outline' else tone_rgb(pal[v[0]], v[1])
            px[x, y] = tuple(int(t) for t in c) + (255,)
    return img


def specs(n=128, seed=11, charges=None, seen=None):
    rng = random.Random(seed)
    out = []
    seen = set() if seen is None else seen
    charges = charges or CHARGES
    while len(out) < n:
        sp = dict(shape=rng.choice(SHAPES), division=rng.choice(DIVISIONS), charge=rng.choice(charges), k=rng.randrange(3))
        if sp['shape'] == 'roundel':
            sp['ring_dots'] = rng.choice([0, 6, 8, 10])
        if rng.random() < 0.18 and sp['shape'] not in ('roundel', 'diamond', 'hex'):
            sp['stars'] = rng.choice([1, 2, 3])
        if rng.random() < 0.3:
            sp['charge_slot'] = 'metal'
        key = (sp['shape'], sp['division'], sp['charge'])
        if key in seen:
            continue
        seen.add(key)
        out.append(sp)
    return out


PALS = [((200, 30, 40), (250, 250, 250), (250, 250, 250), (240, 190, 40)), ((30, 80, 190), (250, 250, 250), (240, 190, 40), (240, 190, 40)),
        ((20, 120, 60), (240, 230, 200), (20, 20, 24), (240, 190, 40)), ((20, 20, 24), (250, 250, 250), (220, 30, 40), (200, 200, 210)),
        ((110, 30, 140), (240, 190, 40), (250, 250, 250), (240, 190, 40)), ((250, 200, 20), (20, 20, 24), (20, 20, 24), (200, 200, 210)),
        ((120, 20, 40), (90, 170, 230), (250, 250, 250), (240, 190, 40)), ((240, 120, 20), (20, 20, 24), (250, 250, 250), (240, 190, 40))]


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith('crest_') and f.endswith('.png'):
            os.remove(os.path.join(OUT, f))
    seen = set()
    sp = specs(128, seen=seen)          # ids 0-127 are stable
    sp += specs(64, seed=29, charges=CHARGES2[15:] + ['star', 'crown', 'eagle', 'lion'], seen=seen)
    meta = []
    sheet = Image.new('RGBA', (16 * 36, ((len(sp) + 15) // 16) * 36), (40, 44, 56, 255))
    for i, s in enumerate(sp):
        lab = make_crest(s)
        fn = f'crest_{i:03d}.png'
        to_png(lab).save(os.path.join(OUT, fn))
        meta.append(dict(id=i, file=fn, **s))
        pal = dict(zip(BASES, PALS[i % len(PALS)]))
        sheet.alpha_composite(to_png(lab, pal), ((i % 16) * 36 + 2, (i // 16) * 36 + 2))
    slots = {f'{b}_{t}': dict(base=b, tone=t, rgb=list(SLOT_RGB[(b, t)])) for (b, t) in SLOT_RGB}
    with open(os.path.join(OUT, 'crests.json'), 'w') as f:
        json.dump(dict(size=N, count=len(meta), slots=slots, crests=meta,
                       tones='same ramp as assets/sprites (CONTRACT.md): hi/mid/shade/deep from the base colour; outline fixed',
                       bases=dict(primary='team main colour', secondary='team second colour', emblem='charge colour (often white or the 2nd colour)',
                                  metal='stars / rims (gold [240,190,40] or silver [200,200,210])'),
                       charges=CHARGES2, shapes=SHAPES, divisions=DIVISIONS), f, indent=1)
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(os.path.join(OUT, 'crests_preview.png'))
    print(len(meta), 'crests')


if __name__ == '__main__':
    main()
