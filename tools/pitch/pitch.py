"""Pitch generator: mowed grass, crisp lines, goals with nets (3/4 top-down view).

Scale: 16 px/m horizontally (x, along the pitch), 12 px/m vertically (y, across), heights
(z, up) 20 px/m - the same exaggerated vertical scale the player sprites use.
Outputs assets/pitch/: pitch.png (everything), pitch_base.png (no goals), goal_left.png,
goal_right.png (+ positions), pitch.json.
"""
import os, json, math, random
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'pitch')
PX, PY, PZ = 16, 12, 20
L, Wd = 105.0, 68.0
M = 70                         # margin px on every side
GW, GH = int(L * PX) + 2 * M, int(Wd * PY) + 2 * M

GRASS_A = np.array([86, 160, 58])
GRASS_B = np.array([74, 146, 50])
OUTER_A = np.array([66, 132, 46])
OUTER_B = np.array([60, 124, 42])
LINE = np.array([244, 246, 236])
LINE_SH = np.array([196, 214, 186])


def sx(x):
    return M + x * PX


def sy(y):
    return M + y * PY


def grass():
    rng = np.random.default_rng(7)
    img = np.zeros((GH, GW, 3), float)
    xs = (np.arange(GW) - M) / PX
    stripe = (np.floor(xs / 5.25).astype(int) % 2 == 0)
    inside_x = (xs >= -1.0) & (xs <= L + 1.0)
    ys = (np.arange(GH) - M) / PY
    inside_y = (ys >= -1.0) & (ys <= Wd + 1.0)
    for y in range(GH):
        for_row = np.where(stripe, 0, 1)
        a = np.where(inside_x & inside_y[y], 1, 0)
        colA = np.where(a[:, None] == 1, GRASS_A, OUTER_A)
        colB = np.where(a[:, None] == 1, GRASS_B, OUTER_B)
        img[y] = np.where(for_row[:, None] == 0, colA, colB)
    # subtle mowing sheen: a lighter band along the top of each stripe pair (sun from upper left)
    # grass blades: short vertical 1x2 ticks, lighter or darker, sparse and evenly spread
    n = GW * GH // 26
    bx = rng.integers(0, GW, n); by = rng.integers(0, GH - 1, n)
    kind = rng.random(n)
    for x, y, k in zip(bx, by, kind):
        d = 9 if k < 0.55 else -8
        img[y, x] += d
        if k < 0.3:
            img[y + 1, x] += d * 0.6
    # very soft large-scale variation (wear in the goalmouths and centre)
    yy, xx = np.mgrid[0:GH, 0:GW]
    for cx, cy, r in ((sx(0) + 40, sy(Wd / 2), 90), (sx(L) - 40, sy(Wd / 2), 90), (sx(L / 2), sy(Wd / 2), 70)):
        d = np.sqrt(((xx - cx) / r) ** 2 + ((yy - cy) / (r * 0.75)) ** 2)
        wear = np.clip(1 - d, 0, 1) ** 2 * 10
        img -= wear[..., None] * np.array([0.2, 0.9, 0.5])
    return img


def draw_lines(img):
    """2px crisp lines. Every shape is drawn from its true metric geometry."""
    mask = np.zeros(img.shape[:2], bool)
    yy, xx = np.mgrid[0:GH, 0:GW]
    X = (xx + 0.5 - M) / PX
    Y = (yy + 0.5 - M) / PY
    tx, ty = 1.0 / PX, 1.0 / PY            # 1px in metres

    def hline(y, x0, x1):
        mask[(np.abs(Y - y) < ty * 1.0) & (X >= x0 - tx) & (X <= x1 + tx)] = True

    def vline(x, y0, y1):
        mask[(np.abs(X - x) < tx * 1.0) & (Y >= y0 - ty) & (Y <= y1 + ty)] = True

    def rect(x0, y0, x1, y1):
        hline(y0, x0, x1); hline(y1, x0, x1); vline(x0, y0, y1); vline(x1, y0, y1)

    def arc(cx, cy, r, keep=None):
        # pixel-space ellipse ring 2px thick
        rx, ry = r * PX, r * PY
        px_, py_ = xx + 0.5 - sx(cx), yy + 0.5 - sy(cy)
        d = np.sqrt((px_ / rx) ** 2 + (py_ / ry) ** 2)
        g = np.sqrt((px_ / rx ** 2) ** 2 + (py_ / ry ** 2) ** 2) + 1e-9   # gradient length -> pixel distance
        dist = (d - 1) / g * d
        m = np.abs(dist) < 1.0
        if keep is not None:
            m &= keep(X, Y)
        mask[m] = True

    rect(0, 0, L, Wd)
    vline(L / 2, 0, Wd)
    arc(L / 2, Wd / 2, 9.15)
    for side in (0, 1):
        x0 = 0 if side == 0 else L
        s = 1 if side == 0 else -1
        bw, gw = 40.32, 18.32
        # penalty box + goal area
        rect(min(x0, x0 + s * 16.5), Wd / 2 - bw / 2, max(x0, x0 + s * 16.5), Wd / 2 + bw / 2)
        rect(min(x0, x0 + s * 5.5), Wd / 2 - gw / 2, max(x0, x0 + s * 5.5), Wd / 2 + gw / 2)
        # penalty arc (outside the box)
        px0 = x0 + s * 11
        arc(px0, Wd / 2, 9.15, keep=(lambda X, Y, s=s, x0=x0: (X - (x0 + s * 16.5)) * s > 0))
        # penalty spot (3x3) + corner arcs
        cx, cy = int(sx(px0)), int(sy(Wd / 2))
        mask[cy - 1:cy + 2, cx - 1:cx + 2] = True
        for cyy in (0, Wd):
            arc(x0, cyy, 1.0, keep=(lambda X, Y: (X >= 0) & (X <= L) & (Y >= 0) & (Y <= Wd)))
    # centre spot
    cx, cy = int(sx(L / 2)), int(sy(Wd / 2))
    mask[cy - 1:cy + 2, cx - 1:cx + 2] = True
    # lines: bright with a faint darker lower edge so they sit in the grass
    img[mask] = img[mask] * 0.12 + LINE * 0.88
    below = np.zeros_like(mask); below[1:] = mask[:-1]
    below &= ~mask
    img[below] = img[below] * 0.82 + LINE_SH * 0.18 * 0.0 + img[below] * 0.0
    return img, mask


# ---------------------------------------------------------------- goals
POST = np.array([250, 250, 250]); POST_SH = np.array([186, 190, 206]); POST_DK = np.array([40, 36, 56])
NET = np.array([236, 240, 244])


def goal_layer(side):
    """RGBA overlay for one goal, plus the top-left position in the pitch image."""
    gw, gh, depth = 7.32, 2.44, 2.0
    s = -1 if side == 'left' else 1
    x_line = 0 if side == 'left' else L
    yc = Wd / 2
    # projection of (x, y, z)
    def P(x, y, z):
        return sx(x), sy(y) - z * PZ
    xs_all = [P(x_line + s * d, yc + w * gw / 2, z) for d in (0, depth) for w in (-1, 1) for z in (0, gh)]
    x0 = int(min(p[0] for p in xs_all)) - 4; x1 = int(max(p[0] for p in xs_all)) + 5
    y0 = int(min(p[1] for p in xs_all)) - 4; y1 = int(max(p[1] for p in xs_all)) + 5
    W, H = x1 - x0, y1 - y0
    rgba = np.zeros((H, W, 4), float)

    def put(x, y, col, a=255):
        xi, yi = int(math.floor(x)) - x0, int(math.floor(y)) - y0
        if 0 <= xi < W and 0 <= yi < H:
            if a >= 255 or rgba[yi, xi, 3] == 0:
                rgba[yi, xi, :3] = col; rgba[yi, xi, 3] = a

    def line3(p0, p1, col, a=255, step=0.25):
        (ax, ay), (bx, by) = P(*p0), P(*p1)
        n = int(max(abs(bx - ax), abs(by - ay)) / step) + 1
        for k in range(n + 1):
            t = k / n
            put(ax + (bx - ax) * t, ay + (by - ay) * t, col, a)

    # net: back plane, roof and side panels as a diamond-free square mesh (lines every 0.33 m)
    back_top = 1.6
    na = 150
    step = 0.5
    yA, yB = yc - gw / 2, yc + gw / 2
    xb = x_line + s * depth
    # back plane (x = xb, z from 0 to back_top)
    for y in np.arange(yA, yB + 1e-6, step):
        line3((xb, y, 0), (xb, y, back_top), NET * 0.86, 120)
    for z in np.arange(0, back_top + 1e-6, step):
        line3((xb, yA, z), (xb, yB, z), NET * 0.86, 120)
    # roof (from crossbar to back top)
    for y in np.arange(yA, yB + 1e-6, step):
        line3((x_line, y, gh), (xb, y, back_top), NET, 110)
    for t in np.arange(0, 1.0001, step / depth):
        line3((x_line + s * depth * t, yA, gh + (back_top - gh) * t), (x_line + s * depth * t, yB, gh + (back_top - gh) * t), NET, na)
    # side nets
    for yS in (yA, yB):
        for t in np.arange(0, 1.0001, step / depth):
            xx = x_line + s * depth * t
            line3((xx, yS, 0), (xx, yS, gh + (back_top - gh) * t), NET, na)
        for z in np.arange(0, gh + 1e-6, step):
            zt = min(z, back_top)
            line3((x_line, yS, z), (xb, yS, min(z, back_top)), NET, na)
    # back frame (thin dark tubes)
    for p0, p1 in (((xb, yA, 0), (xb, yA, back_top)), ((xb, yB, 0), (xb, yB, back_top)), ((xb, yA, back_top), (xb, yB, back_top)),
                   ((xb, yA, 0), (xb, yB, 0)), ((x_line, yA, 0), (xb, yA, 0)), ((x_line, yB, 0), (xb, yB, 0))):
        line3(p0, p1, np.array([170, 176, 190]), 255)
    # posts + crossbar: 3px wide white tubes with shade + dark outline
    def tube(p0, p1, vertical=None):
        (ax, ay), (bx, by) = P(*p0), P(*p1)
        vert = abs(by - ay) >= abs(bx - ax)
        n = int(max(abs(bx - ax), abs(by - ay)) * 2) + 1
        cols = ((-2, POST_DK), (2, POST_DK), (-1, POST), (0, POST), (1, POST_SH))
        for pass_ in (0, 1):
            for k in range(n + 1):
                t = k / n
                x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                for off, col in (cols[:2] if pass_ == 0 else cols[2:]):
                    if vert:
                        put(x + off, y, col)
                    else:
                        put(x, y + off, col)
        # end caps
        for (x, y) in ((ax, ay), (bx, by)):
            for off in (-1, 0, 1):
                if vert:
                    put(x + off, y + (1 if y >= max(ay, by) else -1), POST_DK)
    tube((x_line, yA, 0), (x_line, yA, gh + 0.05))
    tube((x_line, yB, 0), (x_line, yB, gh + 0.05))
    tube((x_line, yA - 0.05, gh), (x_line, yB + 0.05, gh))
    # crossbar highlight: top end and a lighter cap on the near post foot
    tx, ty = P(x_line, yA, gh)
    put(tx, ty - 2, POST_DK)
    # ground shadow strip inside the goal (drawn on the base, returned separately)
    return rgba.astype(np.uint8), (x0, y0)


def goal_shadow(img, side):
    """soft shadow of the goal frame + a faint grid shadow of the net on the grass (light from the upper left)"""
    gw, depth = 7.32, 2.0
    s = -1 if side == 'left' else 1
    x_line = 0 if side == 'left' else L
    yA, yB = Wd / 2 - gw / 2, Wd / 2 + gw / 2
    xa, xb = sorted((sx(x_line), sx(x_line + s * depth)))
    ya, yb = sy(yA), sy(yB)
    off = 10                                   # shadow is cast down-right
    sub = img[int(ya) + off:int(yb) + off + 1, int(xa) + 3:int(xb) + 4]
    sub *= 0.88
    yy, xx = np.mgrid[0:sub.shape[0], 0:sub.shape[1]]
    grid = ((yy % 6) == 0) | ((xx % 8) == 0)
    sub[grid] *= 0.9
    # crossbar shadow: a 2px dark band, offset down-right
    xl = int(sx(x_line))
    img[int(ya) + off:int(yb) + off, xl + 3:xl + 5] *= 0.75
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    img = grass()
    img, _ = draw_lines(img)
    for side in ('left', 'right'):
        img = goal_shadow(img, side)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB')
    base.save(os.path.join(OUT, 'pitch_base.png'))
    full = base.convert('RGBA')
    goals = {}
    for side in ('left', 'right'):
        g, (x0, y0) = goal_layer(side)
        gi = Image.fromarray(g, 'RGBA')
        gi.save(os.path.join(OUT, f'goal_{side}.png'))
        full.alpha_composite(gi, (x0, y0))
        goals[side] = dict(file=f'goal_{side}.png', x=x0, y=y0, w=gi.width, h=gi.height,
                           post_y_px=[sy(Wd / 2 - 3.66), sy(Wd / 2 + 3.66)], line_x_px=sx(0 if side == 'left' else L))
    full.convert('RGB').save(os.path.join(OUT, 'pitch.png'))
    meta = dict(image='pitch.png', base='pitch_base.png', width=GW, height=GH,
                margin=M, px_per_m_x=PX, px_per_m_y=PY, px_per_m_height=PZ,
                pitch_m=[L, Wd], field_px=[int(L * PX), int(Wd * PY)],
                to_px='screen_x = margin + x_m * px_per_m_x ; screen_y = margin + y_m * px_per_m_y - height_m * px_per_m_height',
                goals=goals, goal_m=dict(width=7.32, height=2.44, depth=2.0),
                note='pitch.png has the goals baked in. For correct layering draw pitch_base.png, then sort goal_left/right '
                     'overlays with the players (a goal overlay sits at its line_x; players behind the goal line are drawn first).')
    with open(os.path.join(OUT, 'pitch.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    # preview crop
    full.crop((0, sy(Wd / 2) - 160, 520, sy(Wd / 2) + 160)).resize((1040, 640), Image.NEAREST).save('/tmp/pitch_crop.png')
    print('pitch', GW, GH)


if __name__ == '__main__':
    main()
