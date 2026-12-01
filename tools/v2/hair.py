"""Procedural hairstyles + headbands for v2 heads.

Every style is drawn for all 8 facing directions from the same 3D description, so it
stays consistent as a player turns. Each style/direction gives two sprites:
  back  - drawn BEFORE the body (ponytails / long hair behind the shoulders)
  front - drawn AFTER the body (the hair on the head)
Sprites are 40x48 with the head centre at (20, 20). Slots: C hair, c hair shade, K outline.
The game rotates them by the anchor's 90-degree 'rot' for lying/upside-down frames.
"""
import math
import numpy as np
from v2 import Cam, DIRS, HEAD_RX, HEAD_RY, LIGHT, outline, Layer

W, H, CX, CY = 40, 48, 20, 20


def _hairline(front, side, back):
    def t(az):
        a = abs(az)
        if a <= math.pi / 2:
            w = a / (math.pi / 2); return front * (1 - w) + side * w
        w = (a - math.pi / 2) / (math.pi / 2); return side * (1 - w) + back * w
    return t


# style = dict(name, front/side/back hairline elevations (radians: + = higher on the head),
#              vol (inflate), tex ('', 'spiky', 'curly', 'rows', 'dreads', 'stripe', 'buzz'),
#              mohawk (half-width in 'b' units), part ('side'/'middle'), fringe, blobs [(a,b,c,r)], long (px below head))
def S(name, front=0.35, side=-0.05, back=-0.55, vol=1.06, tex='', **kw):
    d = dict(name=name, front=front, side=side, back=back, vol=vol, tex=tex)
    d.update(kw)
    return d


STYLES = [
    S('bald', vol=0, none=True),
    S('buzz', 0.45, 0.05, -0.45, 1.0, 'buzz'),
    S('crew', 0.42, 0.0, -0.5, 1.05),
    S('short_side_part', 0.38, -0.05, -0.55, 1.08, part='side'),
    S('short_middle_part', 0.38, -0.05, -0.55, 1.08, part='middle'),
    S('textured_crop', 0.2, 0.0, -0.5, 1.08, 'spiky', fringe=True),
    S('spiky', 0.4, 0.0, -0.5, 1.14, 'spiky'),
    S('quiff', 0.42, 0.05, -0.5, 1.08, blobs=[(0.75, 0.0, 0.75, 0.42)]),
    S('pompadour', 0.42, 0.05, -0.5, 1.1, blobs=[(0.6, 0.0, 0.85, 0.55)]),
    S('slick_back', 0.45, 0.0, -0.6, 1.04, 'stripe'),
    S('undercut', 0.4, 0.45, -0.1, 1.1),
    S('fade_top', 0.42, 0.5, 0.15, 1.12, 'curly'),
    S('flat_top', 0.42, 0.25, -0.2, 1.0, blobs=[(0.0, 0.0, 0.95, 0.62)], flat=True),
    S('mohawk', 0.3, 0.3, -0.5, 1.0, mohawk=0.28, blobs=[(0.1, 0.0, 1.05, 0.32)]),
    S('faux_hawk', 0.4, 0.35, -0.3, 1.06, mohawk=0.45),
    S('bowl', 0.1, -0.15, -0.35, 1.1, fringe=True),
    S('curtains', 0.15, -0.2, -0.55, 1.1, part='middle', fringe=True),
    S('emo_fringe', 0.0, -0.25, -0.6, 1.12, fringe=True, sweep=1),
    S('messy_medium', 0.2, -0.3, -0.75, 1.16, 'spiky', fringe=True),
    S('shaggy', 0.15, -0.45, -0.9, 1.18, 'spiky', fringe=True, long=4),
    S('curly_short', 0.35, -0.05, -0.5, 1.14, 'curly'),
    S('curly_top', 0.38, 0.35, -0.1, 1.18, 'curly', blobs=[(0.2, 0.0, 0.8, 0.5)]),
    S('afro', 0.3, -0.25, -0.6, 1.38, 'curly'),
    S('big_afro', 0.25, -0.35, -0.7, 1.55, 'curly'),
    S('afro_puffs', 0.4, 0.1, -0.5, 1.04, 'curly', blobs=[(-0.1, 0.85, 0.7, 0.42), (-0.1, -0.85, 0.7, 0.42)]),
    S('cornrows', 0.42, 0.0, -0.55, 1.02, 'rows'),
    S('cornrow_braids', 0.42, 0.0, -0.55, 1.02, 'rows', blobs=[(-0.9, 0.3, -0.6, 0.22), (-0.9, -0.3, -0.6, 0.22)], long=6),
    S('short_dreads', 0.35, -0.15, -0.6, 1.16, 'dreads'),
    S('long_dreads', 0.35, -0.3, -0.9, 1.16, 'dreads', long=12),
    S('twists', 0.35, -0.1, -0.6, 1.12, 'dreads'),
    S('bun', 0.42, -0.05, -0.45, 1.03, 'stripe', blobs=[(-0.55, 0.0, 0.85, 0.36)]),
    S('top_knot', 0.42, 0.4, 0.0, 1.03, blobs=[(0.0, 0.0, 1.08, 0.3)]),
    S('man_bun_undercut', 0.42, 0.42, -0.05, 1.05, blobs=[(-0.6, 0.0, 0.8, 0.33)]),
    S('ponytail', 0.42, -0.05, -0.5, 1.04, 'stripe', blobs=[(-0.95, 0.0, 0.3, 0.3), (-1.1, 0.0, -0.15, 0.26), (-1.15, 0.0, -0.6, 0.22)]),
    S('high_ponytail', 0.42, -0.05, -0.45, 1.04, 'stripe', blobs=[(-0.75, 0.0, 0.85, 0.3), (-1.05, 0.0, 0.45, 0.25), (-1.15, 0.0, 0.0, 0.22)]),
    S('shoulder_length', 0.3, -0.35, -0.9, 1.12, part='middle', long=8),
    S('long_straight', 0.3, -0.4, -1.0, 1.12, part='middle', long=16),
    S('long_wavy', 0.25, -0.45, -1.0, 1.18, 'curly', long=14),
    S('pigtail_braids', 0.42, -0.05, -0.5, 1.04, 'stripe', blobs=[(-0.3, 0.95, -0.4, 0.24), (-0.3, -0.95, -0.4, 0.24)], long=6),
    S('spiky_anime', 0.15, -0.15, -0.6, 1.24, 'spiky', fringe=True),
    S('silver_swept', 0.2, -0.2, -0.65, 1.16, 'spiky', fringe=True, sweep=1),
]
assert len(STYLES) >= 40, len(STYLES)


def _noise(i, j):
    return ((i * 73856093) ^ (j * 19349663)) % 1000 / 1000.0


def render_hair(style, d):
    """-> (front Layer, back Layer) for one style and facing direction."""
    front, back = Layer(W, H), Layer(W, H)
    if style.get('none'):
        return front, back
    cam = Cam(d)
    f3 = np.array([cam.f[0], 0.0, cam.f[1]])
    r3 = np.array([cam.r[0], 0.0, cam.r[1]])
    line = _hairline(style['front'], style['side'], style['back'])
    vol = style['vol']
    rx, ry = HEAD_RX * vol, HEAD_RY * vol
    oy = -(vol - 1.0) * HEAD_RY * 0.55        # volume grows upward more than downward
    for y in range(H):
        for x in range(W):
            dx, dy = (x + 0.5 - CX) / rx, (y + 0.5 - CY - oy) / ry
            q = dx * dx + dy * dy
            if q >= 1.0:
                continue
            n = np.array([dx, -dy, math.sqrt(max(0.0, 1 - q))])
            a, b, c = n @ f3, n @ r3, n[1]
            az = math.atan2(b, a)
            el = math.asin(max(-1, min(1, c)))
            thr = line(az)
            if style.get('fringe') and a > 0.3:
                thr = min(thr, 0.05 + (0.12 if style.get('sweep') and b < 0 else 0))
            if style.get('mohawk') and abs(b) > style['mohawk'] and el < 0.95:
                thr = max(thr, 1.6)          # sides shaved
            # inside the actual head but below the hairline -> skin shows (leave empty)
            inside_head = ((x + 0.5 - CX) / HEAD_RX) ** 2 + ((y + 0.5 - CY) / HEAD_RY) ** 2 < 1.0
            if el < thr:
                if inside_head or q < 0.0:
                    continue
                if el < thr - 0.25:
                    continue
            if style.get('flat') and (y + 0.5 - CY) < -HEAD_RY * 1.05:
                continue
            ch = 'C'
            lit = n[0] * -LIGHT[0] * -1 + n[1] * -LIGHT[1]
            if n[0] * LIGHT[0] + (-n[1]) * LIGHT[1] > 0.25:
                ch = 'c'
            tex = style['tex']
            if tex == 'buzz' and (x + y) % 2 == 0:
                ch = 'c'
            elif tex == 'curly' and _noise(x // 2, y // 2) < 0.28:
                ch = 'c'
            elif tex == 'spiky' and _noise(x, y // 2) < 0.18:
                ch = 'c'
            elif tex == 'rows' and int((az + 3.2) * 4.2) % 2 == 0:
                ch = 'c'
            elif tex == 'dreads' and int((az + 3.2) * 5.0) % 2 == 0:
                ch = 'c'
            elif tex == 'stripe' and int((az + 3.2) * 7.0) % 3 == 0:
                ch = 'c'
            if style.get('part') == 'side' and abs(az - 0.55) < 0.07 and el > 0.3:
                ch = 'c'
            if style.get('part') == 'middle' and abs(az) < 0.06 and el > 0.3:
                ch = 'c'
            front.c[y, x] = ch
    # spiky silhouette bumps along the top edge
    if style['tex'] == 'spiky':
        top = front.c.copy()
        for x in range(W):
            col = np.nonzero(top[:, x] != '.')[0]
            if len(col) and _noise(x, 7) < 0.55:
                y0 = col[0]
                for k in range(1, 3 if _noise(x, 3) < 0.5 else 2):
                    if y0 - k >= 0:
                        front.c[y0 - k, x] = 'C'
    # blobs: buns, ponytails, puffs, quiffs (head-local a=forward b=right c=up, units of head radius)
    for (ba, bb, bc, br) in style.get('blobs', []):
        X = CX + (ba * cam.f[0] + bb * cam.r[0]) * HEAD_RX * 1.05
        Y = CY - bc * HEAD_RY + (ba * cam.f[1] + bb * cam.r[1]) * HEAD_RY * 0.45
        D = ba * cam.f[1] + bb * cam.r[1]
        tgt = back if (D < -0.25 and bc < 0.6) else front
        R = br * HEAD_RX * 1.25
        for y in range(int(Y - R - 1), int(Y + R + 2)):
            for x in range(int(X - R - 1), int(X + R + 2)):
                if 0 <= x < W and 0 <= y < H and (x + 0.5 - X) ** 2 + (y + 0.5 - Y) ** 2 < R * R:
                    sh = (x + 0.5 - X) * -LIGHT[0] * -1 + (y + 0.5 - Y) * -LIGHT[1] * -1
                    tgt.c[y, x] = 'c' if ((x + 0.5 - X) * LIGHT[0] + (y + 0.5 - Y) * LIGHT[1]) < -R * 0.3 else 'C'
    # long hair falling behind the shoulders (back layer) + framing strands at the sides
    L = style.get('long', 0)
    if L:
        facing_away = cam.f[1] < -0.3
        L = int(L * 0.7)
        for y in range(CY, min(H, CY + int(HEAD_RY) + L)):
            spread = HEAD_RX * 0.92 * (1.0 + 0.1 * (y - CY) / max(1, L))
            for x in range(int(CX - spread), int(CX + spread) + 1):
                if not (0 <= x < W):
                    continue
                inside_head = ((x + 0.5 - CX) / HEAD_RX) ** 2 + ((y + 0.5 - CY) / HEAD_RY) ** 2 < 1.0
                if inside_head:
                    continue
                ch = 'c' if (x + y) % 3 == 0 or style['tex'] == 'dreads' and x % 2 == 0 else 'C'
                (front if facing_away else back).c[y, x] = ch
        if not facing_away:     # strands framing the face
            for y in range(CY - 2, min(H, CY + int(HEAD_RY) + L // 2)):
                for side in (-1, 1):
                    for k in range(2):
                        x = int(CX + side * (HEAD_RX - 0.5 + k))
                        if 0 <= x < W and front.c[y, x] == '.' and abs(cam.f[0]) < 0.8:
                            front.c[y, x] = 'C'
    outline(front)
    outline(back)
    return front, back


def render_headband(d):
    """A sports headband around the forehead (slot X)."""
    lay = Layer(W, H)
    cam = Cam(d)
    f3 = np.array([cam.f[0], 0.0, cam.f[1]]); r3 = np.array([cam.r[0], 0.0, cam.r[1]])
    rx, ry = HEAD_RX * 1.08, HEAD_RY * 1.08
    for y in range(H):
        for x in range(W):
            dx, dy = (x + 0.5 - CX) / rx, (y + 0.5 - CY) / ry
            q = dx * dx + dy * dy
            if q >= 1.0:
                continue
            n = np.array([dx, -dy, math.sqrt(max(0.0, 1 - q))])
            a, c = n @ f3, n[1]
            band = 0.32 + 0.12 * a                       # sits higher at the front
            if abs(c - band) < 0.12:
                lay.c[y, x] = 'x' if (n[0] * LIGHT[0] - n[1] * LIGHT[1]) > 0.2 else 'X'
    outline(lay)
    return lay
