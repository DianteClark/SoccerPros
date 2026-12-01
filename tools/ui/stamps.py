"""Ability tier stamps B / A / S (fixed colours) in the title-card format: card_tier_<b|a|s>.png.
Called from goal_card.main() (adds json entries to goal_card.json 'cards')."""
import os, math
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'ui')
SW = SH = 56
OUTL = (16, 12, 24)
WHITE = (255, 255, 255)
TIERS = {
    'b': dict(face=[(196, 226, 255), (120, 168, 230), (70, 106, 184), (36, 52, 118)], rim=[(240, 244, 252), (176, 186, 206), (110, 118, 146), (60, 62, 86)],
              letter=[(255, 255, 255), (224, 236, 255)], rays=None),
    'a': dict(face=[(255, 170, 150), (222, 52, 60), (150, 22, 44), (84, 10, 34)], rim=[(255, 246, 190), (250, 204, 64), (206, 132, 26), (120, 64, 18)],
              letter=[(255, 252, 220), (255, 222, 110)], rays=[(255, 214, 90), (230, 120, 30)]),
    's': dict(face=[(255, 246, 180), (252, 198, 40), (214, 120, 20), (130, 56, 18)], rim=[(255, 255, 255), (255, 170, 250), (186, 70, 230), (90, 26, 140)],
              letter=[(255, 255, 255), (255, 240, 200)], rays=[(255, 120, 240), (120, 220, 255), (255, 236, 120)]),
}
GLYPH = {
    'B': ["######.", "##...##", "##...##", "##..##.", "######.", "##...##", "##...##", "##...##", "######."],
    'A': ["...#...", "..###..", ".##.##.", "##...##", "##...##", "#######", "##...##", "##...##", "##...##"],
    'S': [".#####.", "##...##", "##.....", ".###...", "..####.", ".....##", ".....##", "##...##", ".#####."],
}


def badge(x, y, cx, cy, r):
    """shield: flat top with notched corners, pointed bottom."""
    dx, dy = (x - cx) / r, (y - cy) / r
    if dy < -0.85 or abs(dx) > 0.86:
        return False
    if dy < -0.6 and abs(dx) > 0.86 - (dy + 0.85) * 1.2 + 0.25:
        return False
    if dy > 0.2:
        return abs(dx) < 0.86 * (1 - (dy - 0.2) / 0.85)
    return True


def frame(tier, scale, shine=None, flare=0.0):
    T = TIERS[tier]
    img = np.zeros((SH, SW, 4), np.uint8)

    def put(x, y, c, over=True):
        if 0 <= x < SW and 0 <= y < SH and (over or img[y, x, 3] == 0):
            img[y, x, :3] = c; img[y, x, 3] = 255
    cx, cy = SW / 2, SH / 2 - 1
    r = 21 * scale
    # rays behind (A, S)
    if T['rays'] and flare > 0:
        n = 12 if tier == 's' else 8
        for j in range(n):
            a = j / n * 2 * math.pi + flare * 0.6
            L = r * (1.25 + 0.15 * (j % 2)) * min(1.0, flare + 0.4)
            col = T['rays'][j % len(T['rays'])]
            for s_ in np.arange(r * 0.6, L, 0.5):
                w = 1.6 * (1 - (s_ - r * 0.6) / max(1, L - r * 0.6))
                for o in np.arange(-w, w + 0.01, 0.5):
                    x = cx + s_ * math.cos(a) - o * math.sin(a); y = cy + s_ * math.sin(a) + o * math.cos(a)
                    put(int(x), int(y), col)
    inner_r = r - 3.2 * scale
    for y in range(SH):
        for x in range(SW):
            if badge(x + 0.5, y + 0.5, cx, cy, r):
                if badge(x + 0.5, y + 0.5, cx, cy, inner_r):
                    lit = (x - cx) * -0.55 + (y - cy) * -0.8
                    c = T['face'][0] if lit > r * 0.55 else (T['face'][1] if lit > -r * 0.25 else T['face'][2])
                    if (y - cy) > r * 0.35 and (x + y) % 2 == 0 and lit < -r * 0.25:
                        c = T['face'][3]
                else:
                    lit = (x - cx) * -0.55 + (y - cy) * -0.8
                    c = T['rim'][0] if lit > r * 0.3 else (T['rim'][1] if lit > -r * 0.3 else T['rim'][2])
                put(x, y, c)
    # letter
    g = GLYPH[tier.upper()]
    bl = max(1, int(round(2.4 * scale)))
    gw, gh = len(g[0]) * bl, len(g) * bl
    ox, oy = int(cx - gw / 2), int(cy - gh / 2 - 1)
    for gy, row in enumerate(g):
        for gx, ch in enumerate(row):
            if ch != '#':
                continue
            for iy in range(bl):
                for ix in range(bl):
                    X, Y = ox + gx * bl + ix, oy + gy * bl + iy
                    # drop shadow
                    put(X + 1, Y + 1, T['face'][3], over=True)
    for gy, row in enumerate(g):
        for gx, ch in enumerate(row):
            if ch != '#':
                continue
            for iy in range(bl):
                for ix in range(bl):
                    X, Y = ox + gx * bl + ix, oy + gy * bl + iy
                    below = gy + 1 < len(g) and g[gy + 1][gx] == '#'
                    put(X, Y, T['letter'][1] if (iy == bl - 1 and not below) else T['letter'][0])
    # shine band
    if shine is not None:
        for y in range(SH):
            for x in range(SW):
                if img[y, x, 3] and badge(x + 0.5, y + 0.5, cx, cy, r):
                    d = (x + y * 0.7) - shine
                    if 0 <= d < 3:
                        img[y, x, :3] = WHITE
    # outline
    m = img[..., 3] > 0
    o = np.zeros_like(m)
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    for y, x in zip(*np.nonzero(o & ~m)):
        img[y, x, :3] = OUTL; img[y, x, 3] = 255
    # sparkles (S)
    if tier == 's' and shine is not None:
        for (sx, sy, rr) in ((8, 10, 2), (SW - 9, 14, 3), (SW - 12, SH - 10, 2)):
            for k in range(-rr, rr + 1):
                for (xx, yy) in ((sx + k, sy), (sx, sy + k)):
                    if 0 <= xx < SW and 0 <= yy < SH:
                        img[yy, xx, :3] = WHITE if abs(k) < rr else (255, 200, 250); img[yy, xx, 3] = 255
    return img


def make(tier):
    fr = [frame(tier, 0.45), frame(tier, 0.8), frame(tier, 1.15, flare=0.3), frame(tier, 0.95, flare=0.6), frame(tier, 1.0, flare=0.8),
          frame(tier, 1.0, shine=10, flare=1.0), frame(tier, 1.0, shine=36, flare=1.2), frame(tier, 1.0, shine=62, flare=1.4)]
    Image.fromarray(np.concatenate(fr, axis=1), 'RGBA').save(os.path.join(OUT, f'card_tier_{tier}.png'))
    return fr


def add(meta):
    for t in ('b', 'a', 's'):
        make(t)
        meta['cards'][f'tier_{t}'] = dict(word=t.upper(), file=f'card_tier_{t}.png', frame_w=SW, frame_h=SH, frames=8,
                                          durations=[50, 50, 60, 60, 120, 70, 70, 300], loop_from=4, fixed_colours=True,
                                          note='ability tier stamp; final colours (no team recolour). B = steel blue, A = crimson + gold rays, '
                                               'S = gold + prismatic rays + sparkles.')


if __name__ == '__main__':
    for t in TIERS:
        make(t)
