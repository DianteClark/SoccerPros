"""Stadium art: animated crowd stand tiles (team-recolourable), ad boards, dugout, corner flag.

Recolour rule (assets/stadium/stadium.json): pixels whose RGB is in `slots` take
tone(base colour); every other pixel is final colour. Bases: home (home team main),
home2 (home team 2nd colour), away, away2, seat (stand seats), board (ad board base), board2.
"""
import os, json, math, random
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'stadium')
TONES = ('hi', 'mid', 'shade', 'deep')
BASES = ('home', 'home2', 'away', 'away2', 'seat', 'board', 'board2', 'track')
SLOT = {}
for i, b in enumerate(BASES):
    for j, t in enumerate(TONES):
        SLOT[(b, t)] = (255 - j * 40, 10 + i * 30, 200 + j * 10 if i % 2 else 60 + j * 10)
assert len(set(SLOT.values())) == len(SLOT)

SKINS = [(255, 214, 170), (224, 172, 128), (198, 140, 96), (141, 85, 50), (86, 48, 28)]
HAIRS = [(20, 16, 18), (58, 36, 22), (140, 96, 56), (214, 176, 98), (200, 200, 200), (176, 64, 26)]
NEUTRAL = [(230, 230, 226), (40, 42, 52), (90, 96, 110), (150, 120, 80), (70, 90, 140)]
CONCRETE = [(132, 134, 146), (108, 110, 124), (84, 86, 100), (60, 60, 74)]
OUTL = (24, 20, 34)


def shade(c, k):
    return tuple(int(v * k) for v in c)


# ---------------------------------------------------------------- crowd
TW = 128              # tile width (tileable)
ROWS = 6
ROW_H = 10            # tier step (px)
SEAT_W = 8


def crowd_frames(side='home', nframes=4, mood='idle', seed=3):
    """one tileable strip of stands. side picks the team bases; mood idle|cheer."""
    rng = random.Random(seed + (0 if side == 'home' else 99))
    base_a, base_b = (side, side + '2')
    H = ROWS * ROW_H + 8
    people = []
    for r in range(ROWS):
        for k in range(TW // SEAT_W):
            if rng.random() < 0.08:
                continue                                  # empty seat
            jitter = rng.randint(-1, 1)
            u = rng.random()
            shirt = ('slot', base_a) if u < 0.55 else (('slot', base_b) if u < 0.8 else ('rgb', rng.choice(NEUTRAL)))
            people.append(dict(r=r, x=k * SEAT_W + 2 + jitter + (r % 2) * 4, skin=rng.choice(SKINS), hair=rng.choice(HAIRS),
                               shirt=shirt, phase=rng.randrange(nframes), scarf=rng.random() < 0.15, bald=rng.random() < 0.12,
                               excited=rng.random()))
    frames = []
    for f in range(nframes):
        img = np.zeros((H, TW, 4), np.uint8)
        lab = {}                                         # (x, y) -> ('slot', base, tone) | ('rgb', rgb)

        def put(x, y, v):
            lab[(x % TW, y)] = v
        # tiers: back rows higher on screen; each tier = seat back + concrete step
        for r in range(ROWS):
            y0 = H - 4 - (r + 1) * ROW_H + 2
            for x in range(TW):
                for yy in range(max(0, y0 - 2), y0 + 6):
                    put(x, yy, ('rgb', (70, 72, 88) if yy < y0 + 4 else (88, 90, 106)))     # riser wall behind the seats
                for yy in range(y0 + 6, y0 + ROW_H):
                    put(x, yy, ('rgb', CONCRETE[1 if yy == y0 + 6 else 2]))
                put(x, y0 + ROW_H, ('rgb', CONCRETE[3]))
                # seats (recolourable): 6px wide, 3px tall backs
                if (x - (r % 2) * 4) % SEAT_W < 6:
                    put(x, y0 + 4, ('slot', 'seat', 'hi' if (x - (r % 2) * 4) % SEAT_W == 0 else 'mid'))
                    put(x, y0 + 5, ('slot', 'seat', 'shade'))
        for p in sorted(people, key=lambda p: -p['r']):
            r = p['r']
            y0 = H - 4 - (r + 1) * ROW_H + 2
            ph = (f + p['phase']) % nframes
            cheer = mood == 'cheer' and (p['excited'] > 0.25)
            bob = -1 if (cheer and ph % 2 == 0) or (mood == 'idle' and ph == 0 and p['excited'] > 0.7) else 0
            if mood == 'cheer':
                bob -= 1 if ph in (0, 1) and p['excited'] > 0.5 else 0
            x0 = p['x']
            hy = y0 - 2 + bob
            # torso 4x4
            sh = p['shirt']
            for dy in range(4):
                for dx in range(4):
                    tone = 'hi' if (dx == 0 and dy < 2) else ('shade' if dx == 3 or dy == 3 else 'mid')
                    if sh[0] == 'slot':
                        put(x0 + dx, hy + 3 + dy, ('slot', sh[1], tone))
                    else:
                        put(x0 + dx, hy + 3 + dy, ('rgb', shade(sh[1], {'hi': 1.12, 'mid': 1.0, 'shade': 0.75}[tone] if tone != 'hi' else 1.0)))
            if p['scarf']:
                for dx in range(4):
                    put(x0 + dx, hy + 3, ('slot', p['shirt'][1] if sh[0] == 'slot' else base_a, 'hi' if dx % 2 else 'deep'))
            # head 3x3 + hair
            for dy in range(3):
                for dx in range(3):
                    c = p['skin'] if not (dx == 2 or dy == 2) else shade(p['skin'], 0.8)
                    put(x0 + dx + (1 if dx >= 0 else 0) - 0, hy + dy, ('rgb', c))
            if not p['bald']:
                for dx in range(3):
                    put(x0 + 1 + dx, hy - 1 if dx else hy, ('rgb', p['hair']))
                put(x0 + 1, hy - 1, ('rgb', p['hair']))
            # arms: up when cheering (alternating), else resting
            if cheer and ph in (0, 2) or (cheer and p['excited'] > 0.75):
                up = 3 if ph % 2 == 0 else 2
                for k in range(up):
                    put(x0 - 1, hy + 2 - k, ('rgb', p['skin']))
                    put(x0 + 4, hy + 2 - k, ('rgb', p['skin']))
                if p['scarf'] and ph % 2 == 0:              # scarf twirl
                    for k in range(5):
                        put(x0 - 1 + k, hy - 2, ('slot', base_a if k % 2 else base_b, 'mid'))
            elif mood == 'cheer':
                put(x0 - 1, hy + 4, ('rgb', p['skin'])); put(x0 + 4, hy + 4, ('rgb', p['skin']))
        # roof shadow on the top tier + outline under the front wall
        for (x, y), v in lab.items():
            if 0 <= y < H:
                if v[0] == 'slot':
                    img[y, x, :3] = SLOT[(v[1], v[2])]
                else:
                    img[y, x, :3] = v[1]
                img[y, x, 3] = 255
        # front wall
        for x in range(TW):
            for y in range(H - 4, H):
                img[y, x, :3] = CONCRETE[0] if y == H - 4 else (CONCRETE[2] if y < H - 1 else OUTL)
                img[y, x, 3] = 255
        frames.append(img)
    return frames


# ---------------------------------------------------------------- ad boards
FONT = {  # 3x5 pixel font for fake sponsor words
    'A': '010101111101101', 'B': '110101110101110', 'C': '011100100100011', 'D': '110101101101110', 'E': '111100110100111',
    'F': '111100110100100', 'G': '011100101101011', 'H': '101101111101101', 'I': '111010010010111', 'K': '101101110101101',
    'L': '100100100100111', 'M': '101111111101101', 'N': '110101101101101', 'O': '010101101101010', 'P': '110101110100100',
    'R': '110101110101101', 'S': '011100010001110', 'T': '111010010010010', 'U': '101101101101111', 'V': '101101101101010',
    'X': '101101010101101', 'Y': '101101010010010', 'Z': '111001010100111', ' ': '000000000000000',
}
WORDS = ['GOLAZO', 'PIXEL COLA', 'KICKS', 'NET BANK', 'TURBO', 'STRIKER', 'VOLT', 'SUPERSUB', 'OFFSIDE AIR', 'NUTMEG', 'TOP BINS', 'CLEAN SHEET']


def ad_board(word, style, w=96, h=14):
    """3/4-view advertising board segment: top lip, face with word, shadowed base."""
    img = np.zeros((h + 3, w, 4), np.uint8)

    def put(x, y, rgb):
        if 0 <= x < w and 0 <= y < h + 3:
            img[y, x, :3] = rgb; img[y, x, 3] = 255
    for x in range(w):
        put(x, 0, OUTL)
        put(x, 1, SLOT[('board', 'hi')])
        for y in range(2, h):
            band = style == 'stripe' and (y - 2) < 3
            put(x, y, SLOT[('board2' if band else 'board', 'mid' if y < h - 2 else 'shade')])
        put(x, h, SLOT[('board', 'deep')])
        put(x, h + 1, OUTL)
        put(x, h + 2, (40, 80, 30))       # contact shadow on the grass (final colour)
    # segment joints
    for y in range(1, h):
        put(0, y, SLOT[('board', 'deep')])
        put(w - 1, y, SLOT[('board', 'shade')])
    # word centred, 2x scale text if it fits
    sc = 2 if len(word) * 8 <= w - 6 else 1
    tw = len(word) * 4 * sc - sc
    x0 = (w - tw) // 2
    y0 = 2 + (h - 2 - 5 * sc) // 2 + (1 if style == 'stripe' else 0)
    glyph_px = set()
    for i, ch in enumerate(word):
        g = FONT.get(ch, FONT[' '])
        for j in range(15):
            if g[j] == '1':
                gx, gy = j % 3, j // 3
                for aa in range(sc):
                    for bb in range(sc):
                        glyph_px.add((x0 + i * 4 * sc + gx * sc + aa, y0 + gy * sc + bb, gy))
    pos = {(x, y) for x, y, _ in glyph_px}
    for x, y, gy in glyph_px:                     # 1px drop shadow down-right where free
        if (x + 1, y + 1) not in pos:
            put(x + 1, y + 1, SLOT[('board', 'deep')])
    for x, y, gy in glyph_px:
        put(x, y, SLOT[('board2', 'hi' if gy == 0 else 'mid')])
    return img


# ---------------------------------------------------------------- dugout + bench
def dugout(w=104, h=56):
    """3/4-view dugout: perspex curved roof, back wall in team colour, row of seats."""
    img = np.zeros((h, w, 4), np.uint8)

    def put(x, y, rgb, a=255):
        if 0 <= x < w and 0 <= y < h:
            img[y, x, :3] = rgb; img[y, x, 3] = a
    # floor
    for y in range(40, 52):
        for x in range(4, w - 4):
            put(x, y, CONCRETE[1] if y < 50 else CONCRETE[2])
    # back wall (home colour)
    for y in range(14, 40):
        for x in range(6, w - 6):
            put(x, y, SLOT[('home', 'shade' if y > 30 else 'mid')])
    # seats: 8 bucket seats
    for k in range(8):
        sx = 10 + k * 11
        for y in range(30, 42):
            for x in range(sx, sx + 8):
                tone = 'hi' if (x == sx or y == 30) else ('deep' if y >= 40 else ('shade' if x == sx + 7 or y > 36 else 'mid'))
                put(x, y, SLOT[('seat', tone)])
        for x in range(sx, sx + 8):
            put(x, 42, OUTL)
    # roof: curved perspex (semi-transparent highlight lines) with dark frame
    for x in range(2, w - 2):
        u = (x - w / 2) / (w / 2 - 2)
        yr = int(8 + 6 * u * u)
        put(x, yr - 1, OUTL)
        for y in range(yr, 14):
            put(x, y, (170, 210, 230), 150)
        if x % 9 == 0:
            for y in range(yr, 40):
                put(x, y, (190, 196, 210) if y < 14 else CONCRETE[0])
        put(x, yr, (240, 250, 255))
    # side frames
    for y in range(8, 52):
        put(2, y, OUTL); put(w - 3, y, OUTL); put(3, y, CONCRETE[0]); put(w - 4, y, CONCRETE[2])
    for x in range(2, w - 2):
        put(x, 52, OUTL)
    return img


def corner_flag(nframes=4):
    out = []
    for f in range(nframes):
        img = np.zeros((26, 14, 4), np.uint8)

        def put(x, y, rgb):
            if 0 <= x < 14 and 0 <= y < 26:
                img[y, x, :3] = rgb; img[y, x, 3] = 255
        for y in range(2, 24):
            put(3, y, (240, 240, 236) if (y // 3) % 2 else (40, 40, 48))
            put(4, y, OUTL)
        for y in range(23, 26):
            put(2 + (y - 23), 25, (40, 80, 30))
        for j in range(6):
            for i in range(8):
                wave = int(round(math.sin(i * 0.8 + f * 1.6) * 1.0))
                tone = 'hi' if j == 0 else ('shade' if j == 5 or (i + f) % 4 == 0 else 'mid')
                put(5 + i, 2 + j + wave, SLOT[('home', tone)])
        out.append(img)
    return out


# ---------------------------------------------------------------- floodlights
STEEL = [(214, 218, 230), (162, 168, 186), (112, 116, 136), (66, 68, 86)]
LAMP_OFF = [(196, 204, 214), (140, 150, 166)]
LAMP_ON = [(255, 255, 255), (255, 248, 204), (255, 226, 140)]


def floodlight(on=False, h=150, w=44):
    """lattice pylon with a tilted lamp bank, 3/4 view. foot at (w//2, h-1)."""
    img = np.zeros((h, w, 4), np.uint8)

    def put(x, y, c, a=255):
        if 0 <= x < w and 0 <= y < h:
            img[y, x, :3] = c; img[y, x, 3] = a
    cx = w // 2
    top = 34
    # tapered lattice legs
    for y in range(top, h - 2):
        t = (y - top) / (h - 2 - top)
        half = 2 + int(5 * t)
        put(cx - half, y, STEEL[1]); put(cx - half - 1, y, OUTL)
        put(cx + half, y, STEEL[2]); put(cx + half + 1, y, OUTL)
        # cross bracing every 8 px
        k = (y - top) % 10
        if k < 2 * half:
            put(cx - half + k, y, STEEL[2]) if k <= 2 * half else None
            put(cx + half - k, y, STEEL[3])
        if (y - top) % 10 == 0:
            for x in range(cx - half, cx + half + 1):
                put(x, y, STEEL[1])
    # foot plate
    for x in range(cx - 9, cx + 10):
        put(x, h - 2, STEEL[2]); put(x, h - 1, OUTL)
    # lamp bank: 5x4 grid of lamps in a tilted frame
    fx0, fy0 = cx - 18, 4
    for j in range(0, 30):
        for i in range(0, 37):
            yy = fy0 + j - i // 6       # tilt
            edge = j in (0, 29) or i in (0, 36)
            put(fx0 + i, yy, OUTL if edge else STEEL[3])
    for r in range(4):
        for c in range(5):
            lx, ly = fx0 + 2 + c * 7, fy0 + 2 + r * 7 - (2 + c * 7) // 6
            for j in range(6):
                for i in range(6):
                    if on:
                        d = math.hypot(i - 2.2, j - 2.2)
                        col = LAMP_ON[0] if d < 1.6 else (LAMP_ON[1] if d < 2.6 else LAMP_ON[2])
                    else:
                        col = LAMP_OFF[0] if (i + j) < 5 else LAMP_OFF[1]
                    put(lx + i, ly + j - i // 6, col)
    # walkway + mast top
    for x in range(cx - 6, cx + 7):
        put(x, top - 2, STEEL[0]); put(x, top - 1, STEEL[2]); put(x, top, OUTL)
    for y in range(fy0 + 26, top - 2):
        put(cx - 1, y, STEEL[1]); put(cx, y, STEEL[2]); put(cx + 1, y, OUTL)
    return img


def glow(r=48):
    """soft light halo for night (draw with 'lighter'/additive blending); stepped alpha for a pixel look."""
    n = 2 * r
    img = np.zeros((n, n, 4), np.uint8)
    for y in range(n):
        for x in range(n):
            d = math.hypot(x + 0.5 - r, y + 0.5 - r) / r
            if d < 1:
                a = [150, 105, 70, 42, 22, 10][min(5, int(d * 6))]
                img[y, x] = (255, 240, 190, a)
    return img


# ---------------------------------------------------------------- running track / perimeter
TRACK_LINE = (240, 236, 228)
KERB = [(208, 210, 214), (150, 152, 160), (96, 98, 110)]


def _track_col(v, lane_w=7):
    """v = distance (px) from the inner kerb outward"""
    if v < 3:
        return ('rgb', KERB[0] if v == 0 else (KERB[1] if v == 1 else KERB[2]))
    k = (v - 3) % lane_w
    if k == 0:
        return ('rgb', TRACK_LINE)
    return ('slot', 'track', 'mid' if k < lane_w - 1 else 'shade')


def track_strip(length=64, lanes=4, horizontal=True, seed=1):
    lane_w = 7
    depth = 3 + lanes * lane_w + 4
    rng = random.Random(seed)
    if horizontal:
        img = np.zeros((depth, length, 4), np.uint8)
    else:
        img = np.zeros((length, depth, 4), np.uint8)
    for a in range(length):
        for v in range(depth):
            if v >= depth - 4:
                kind = ('rgb', (54, 112, 44)) if v < depth - 1 else ('rgb', (44, 92, 38))   # outer grass verge
            else:
                kind = _track_col(v, lane_w)
            if kind[0] == 'slot':
                c = SLOT[(kind[1], kind[2])]
                if rng.random() < 0.06:
                    c = SLOT[('track', 'shade')]          # rubber grain
            else:
                c = kind[1]
            if horizontal:
                img[v, a, :3] = c; img[v, a, 3] = 255
            else:
                img[a, v, :3] = c; img[a, v, 3] = 255
    return img


def track_corner(R0=0, lanes=4):
    """quarter ring for a corner (inner kerb radius R0, centred at the top-left -> track runs to the bottom-right).
    Flip horizontally/vertically for the other corners."""
    lane_w = 7
    depth = 3 + lanes * lane_w + 4
    n = R0 + depth
    img = np.zeros((n, n, 4), np.uint8)
    rng = random.Random(4)
    for y in range(n):
        for x in range(n):
            v = int(math.hypot(x + 0.5, y + 0.5) - R0)
            if 0 <= v < depth:
                if v >= depth - 4:
                    c = (54, 112, 44) if v < depth - 1 else (44, 92, 38)
                else:
                    kind = _track_col(v, lane_w)
                    c = SLOT[(kind[1], kind[2])] if kind[0] == 'slot' else kind[1]
                    if kind[0] == 'slot' and rng.random() < 0.06:
                        c = SLOT[('track', 'shade')]
                img[y, x, :3] = c; img[y, x, 3] = 255
    return img


def recolour(img, pal):
    out = img.copy()
    inv = {v: k for k, v in SLOT.items()}
    for y, x in zip(*np.nonzero(img[..., 3])):
        key = tuple(int(v) for v in img[y, x, :3])
        if key in inv:
            b, t = inv[key]
            out[y, x, :3] = tone_rgb(pal[b], t)
    return out


def tone_rgb(c, tone):
    r, g, b = c
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    if tone == 'mid':
        return (r, g, b)
    if tone == 'hi':
        k = 0.30 if lum > 60 else 0.22
        return (min(255, int(r + (255 - r) * k + 6)), min(255, int(g + (255 - g) * k + 4)), min(255, int(b + (255 - b) * k)))
    if tone == 'shade':
        return (int(r * 0.70), int(g * 0.70), int(b * 0.76 + 14))
    return (int(r * 0.42 + 4), int(g * 0.38 + 2), int(b * 0.46 + 18))


def sheet(frames):
    h, w = frames[0].shape[:2]
    out = np.zeros((h, w * len(frames), 4), np.uint8)
    for i, f in enumerate(frames):
        out[:, i * w:(i + 1) * w] = f
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = dict(slots={f'{b}_{t}': dict(base=b, tone=t, rgb=list(SLOT[(b, t)])) for (b, t) in SLOT},
                note='pixels with a slot rgb: tone(base colour) (same ramp as sprites); all other pixels are final colours',
                files={})
    for side in ('home', 'away'):
        for mood, n in (('idle', 4), ('cheer', 4)):
            fr = crowd_frames(side, n, mood)
            fn = f'crowd_{side}_{mood}.png'
            Image.fromarray(sheet(fr), 'RGBA').save(os.path.join(OUT, fn))
            meta['files'][fn] = dict(kind='crowd', frames=n, frame_w=TW, frame_h=fr[0].shape[0], tileable_x=True, ms=180 if mood == 'idle' else 120,
                                     bases=[side, side + '2', 'seat'])
            nf = nightify(fr, seed=7 if mood == 'idle' else 11)
            fn2 = f'crowd_{side}_{mood}_night.png'
            Image.fromarray(sheet(nf), 'RGBA').save(os.path.join(OUT, fn2))
            meta['files'][fn2] = dict(kind='crowd_night', frames=n, frame_w=TW, frame_h=fr[0].shape[0], tileable_x=True,
                                      ms=180 if mood == 'idle' else 120, bases=[side, side + '2', 'seat'],
                                      note='night version: slot pixels use darker tones, phone lights + camera flashes are final colours; '
                                           'draw it without your night overlay (it is already dark)')
    boards = []
    for i, wd in enumerate(WORDS):
        boards.append(ad_board(wd, 'stripe' if i % 3 == 0 else 'plain'))
    bsheet = np.concatenate(boards, axis=0)
    Image.fromarray(bsheet, 'RGBA').save(os.path.join(OUT, 'ad_boards.png'))
    # night: LED boards - darker panels, lettering stays bright with a 1px glow
    inv = {v: k for k, v in SLOT.items()}
    nb = bsheet.copy()
    Hb, Wb = nb.shape[:2]
    letters = np.zeros((Hb, Wb), bool)
    for y, x in zip(*np.nonzero(nb[..., 3])):
        key = tuple(int(v) for v in nb[y, x, :3])
        if key in inv:
            b, t = inv[key]
            if b == 'board':
                nb[y, x, :3] = SLOT[('board', 'deep' if t != 'hi' else 'shade')]
            elif b == 'board2':
                nb[y, x, :3] = SLOT[('board2', 'hi')]; letters[y, x] = True
        else:
            r, g, b_ = nb[y, x, :3]
            nb[y, x, :3] = (int(r * 0.4), int(g * 0.42), int(b_ * 0.55 + 10))
    glw = np.zeros_like(letters)
    glw[1:] |= letters[:-1]; glw[:-1] |= letters[1:]; glw[:, 1:] |= letters[:, :-1]; glw[:, :-1] |= letters[:, 1:]
    for y, x in zip(*np.nonzero(glw & ~letters)):
        key = tuple(int(v) for v in nb[y, x, :3])
        if key in inv and inv[key][0] == 'board':
            nb[y, x, :3] = SLOT[('board2', 'deep')]
    Image.fromarray(nb, 'RGBA').save(os.path.join(OUT, 'ad_boards_night.png'))
    meta['files']['ad_boards_night.png'] = dict(kind='ad_boards_night', count=len(boards), board_w=96, board_h=boards[0].shape[0],
                                                note='LED night version of ad_boards.png (same layout/slots)')
    meta['files']['ad_boards.png'] = dict(kind='ad_boards', count=len(boards), board_w=96, board_h=boards[0].shape[0], words=WORDS,
                                          bases=['board', 'board2'], note='one board per row; tile them side by side along the touchline')
    Image.fromarray(dugout(), 'RGBA').save(os.path.join(OUT, 'dugout.png'))
    meta['files']['dugout.png'] = dict(kind='dugout', bases=['home', 'seat'])
    cf = corner_flag()
    Image.fromarray(sheet(cf), 'RGBA').save(os.path.join(OUT, 'corner_flag.png'))
    meta['files']['corner_flag.png'] = dict(kind='corner_flag', frames=len(cf), frame_w=14, frame_h=26, ms=140, base='home', pole_foot=[3, 24])
    fl = sheet([floodlight(False), floodlight(True)])
    Image.fromarray(fl, 'RGBA').save(os.path.join(OUT, 'floodlight.png'))
    meta['files']['floodlight.png'] = dict(kind='floodlight', frames=2, frame_names=['day', 'night'], frame_w=44, frame_h=150, foot=[22, 149],
                                           lamp_centre=[22, 17], note='mirror horizontally for towers on the right; place at the 4 corners outside the stands')
    Image.fromarray(glow(48), 'RGBA').save(os.path.join(OUT, 'light_glow.png'))
    meta['files']['light_glow.png'] = dict(kind='glow', size=96, note='draw with globalCompositeOperation="lighter" (or screen) at lamp_centre and over the pitch for light pools; scale up with nearest for big pools')
    Image.fromarray(track_strip(64, 4, True), 'RGBA').save(os.path.join(OUT, 'track_h.png'))
    Image.fromarray(track_strip(64, 4, False), 'RGBA').save(os.path.join(OUT, 'track_v.png'))
    Image.fromarray(track_corner(0, 4), 'RGBA').save(os.path.join(OUT, 'track_corner.png'))
    meta['files']['track_h.png'] = dict(kind='track', tile='x', size=[64, 35], inner_edge='top (kerb at y=0); flip vertically for the far side', base='track')
    meta['files']['track_v.png'] = dict(kind='track', tile='y', size=[35, 64], inner_edge='left (kerb at x=0); flip horizontally for the left end', base='track')
    meta['files']['track_corner.png'] = dict(kind='track_corner', size=[35, 35], note='quarter ring around the top-left pixel; flip for other corners', base='track')
    meta['defaults'] = dict(track=[186, 78, 58], seat=[60, 70, 160], board=[20, 24, 40], board2=[250, 200, 20])
    with open(os.path.join(OUT, 'stadium.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    # preview
    pal = dict(home=(200, 30, 40), home2=(250, 250, 250), away=(30, 90, 200), away2=(250, 200, 20), seat=(60, 70, 160),
               board=(20, 24, 40), board2=(250, 200, 20))
    can = Image.new('RGBA', (TW * 3, 300), (78, 150, 56, 255))
    cr = recolour(crowd_frames('home', 4, 'cheer')[0], pal)
    for k in range(3):
        can.alpha_composite(Image.fromarray(cr, 'RGBA'), (k * TW, 0))
    crn = recolour(nightify(crowd_frames('home', 4, 'cheer'), 11)[1], pal)
    can.alpha_composite(Image.fromarray(crn, 'RGBA'), (2 * TW, 0))
    y = cr.shape[0] + 6
    for k in range(4):
        pal2 = dict(pal, board=[(20, 24, 40), (240, 240, 236), (200, 30, 40), (20, 110, 60)][k], board2=[(250, 200, 20), (20, 24, 40), (250, 250, 250), (250, 250, 250)][k])
        can.alpha_composite(Image.fromarray(recolour(boards[k], pal2), 'RGBA'), (k * 96, y))
    can.alpha_composite(Image.fromarray(recolour(dugout(), pal), 'RGBA'), (10, y + 30))
    for k, f in enumerate(cf):
        can.alpha_composite(Image.fromarray(recolour(f, pal), 'RGBA'), (140 + k * 20, y + 40))
    pal['track'] = (186, 78, 58)
    for k in range(4):
        can.alpha_composite(Image.fromarray(recolour(track_strip(64, 4, True), pal), 'RGBA'), (k * 64, y + 100))
    can.alpha_composite(Image.fromarray(recolour(track_corner(0, 4), pal), 'RGBA'), (260, y + 100))
    night = Image.new('RGBA', (110, 170), (20, 26, 48, 255))
    night.alpha_composite(Image.fromarray(floodlight(True), 'RGBA'), (8, 10))
    g = Image.fromarray(glow(30), 'RGBA')
    night.alpha_composite(g, (0, -10))
    night.alpha_composite(Image.fromarray(floodlight(False), 'RGBA'), (60, 10))
    can = can.resize((can.width, can.height + 120))
    can2 = Image.new('RGBA', (can.width, can.height + 60), (78, 150, 56, 255)); can2.alpha_composite(can, (0, 0))
    can2.alpha_composite(night, (300, y + 30))
    can = can2
    can.resize((can.width * 3, can.height * 3), Image.NEAREST).save(os.path.join(OUT, 'preview.png'))
    print('stadium done')



def nightify(frames, seed=5):
    """darken a crowd strip for night matches + phone lights and camera flashes (final colours)."""
    inv = {v: k for k, v in SLOT.items()}
    down = {'hi': 'shade', 'mid': 'shade', 'shade': 'deep', 'deep': 'deep'}
    out = []
    rng = random.Random(seed)
    H, W = frames[0].shape[:2]
    spots = [(rng.randrange(W), rng.randrange(4, H - 8)) for _ in range(W * H // 260)]
    for f, img in enumerate(frames):
        im = img.copy()
        for y, x in zip(*np.nonzero(im[..., 3])):
            key = tuple(int(v) for v in im[y, x, :3])
            if key in inv:
                b, t = inv[key]
                im[y, x, :3] = SLOT[(b, down[t])]
            else:
                r, g, b_ = im[y, x, :3]
                im[y, x, :3] = (int(r * 0.38), int(g * 0.4), int(b_ * 0.55 + 10))
        fr = random.Random(seed * 31 + f)
        for (x, y) in spots:                       # phone screens: steady-ish, some blink
            if fr.random() < 0.75:
                im[y, x, :3] = (236, 246, 255) if fr.random() < 0.6 else (255, 236, 170)
                if y + 1 < H:
                    im[y + 1, x, :3] = (120, 140, 170)
        for _ in range(3):                         # camera flashes
            x, y = fr.randrange(2, W - 2), fr.randrange(3, H - 8)
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                im[y + dy, (x + dx) % W, :3] = (255, 255, 255)
            for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                if 0 <= y + dy < H:
                    im[y + dy, (x + dx) % W, :3] = (200, 220, 255)
        out.append(im)
    return out


if __name__ == '__main__':
    main()
