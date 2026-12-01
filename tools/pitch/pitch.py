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


LEAN = 0.42          # px of outward lean per px of height (overhead-camera perspective cue, exaggerated)
NET_SLOT = {'hi': (255, 96, 200), 'mid': (224, 64, 176), 'shade': (184, 40, 150), 'deep': (140, 20, 120)}   # team-net slot colours


def goal_layer(side, team=False):
    """RGBA overlay for one goal (+ top-left position). The frame leans outward with height like an
    overhead camera sees it, so posts, crossbar and the net box separate clearly in this projection."""
    gw, gh, depth, back_top = 7.32, 2.44, 2.0, 1.55
    s = -1 if side == 'left' else 1          # outward direction in x
    x_line = 0 if side == 'left' else L
    yc = Wd / 2
    yA, yB = yc - gw / 2, yc + gw / 2
    xb = x_line + s * depth

    def P(x, y, z):
        return sx(x) + s * z * PZ * LEAN, sy(y) - z * PZ
    pts = [P(x, y, z) for x in (x_line, xb) for y in (yA, yB) for z in (0, gh)]
    x0 = int(min(p[0] for p in pts)) - 5; x1 = int(max(p[0] for p in pts)) + 6
    y0 = int(min(p[1] for p in pts)) - 5; y1 = int(max(p[1] for p in pts)) + 6
    W, H = x1 - x0, y1 - y0
    rgba = np.zeros((H, W, 4), float)

    def netc(tone):
        if team:
            return np.array(NET_SLOT[tone], float)
        return {'hi': np.array([250, 252, 255.]), 'mid': np.array([226, 232, 240.]), 'shade': np.array([186, 194, 210.]),
                'deep': np.array([140, 148, 170.])}[tone]

    def put(x, y, col, a=255, over=True):
        xi, yi = int(math.floor(x)) - x0, int(math.floor(y)) - y0
        if 0 <= xi < W and 0 <= yi < H and (over or rgba[yi, xi, 3] < a):
            rgba[yi, xi, :3] = col; rgba[yi, xi, 3] = a

    def line3(p0, p1, col, a=255, over=True):
        (ax, ay), (bx, by) = P(*p0), P(*p1)
        n = int(max(abs(bx - ax), abs(by - ay)) * 2) + 1
        for k in range(n + 1):
            t = k / n
            put(ax + (bx - ax) * t, ay + (by - ay) * t, col, a, over)

    def quad(c00, c10, c11, c01, col, a, grid, gcol, ga):
        """fill a 3D quad (bilinear) with a translucent tint and a mesh of n x m lines"""
        nu, nv = grid
        for i in range(0, 161):
            for j in range(0, 161):
                u, v = i / 160, j / 160
                p = [(1 - u) * (1 - v) * c00[k] + u * (1 - v) * c10[k] + u * v * c11[k] + (1 - u) * v * c01[k] for k in range(3)]
                X, Y = P(*p)
                onu = abs(u * nu - round(u * nu)) < 0.5 * nu / 160 * 1.2
                onv = abs(v * nv - round(v * nv)) < 0.5 * nv / 160 * 1.2
                if onu or onv:
                    put(X, Y, gcol, ga, over=False)
                else:
                    put(X, Y, col, a, over=False)

    # ---- net panels, back to front: back, far side, roof, near side
    nyy = int(gw / 0.5)
    quad((xb, yA, 0), (xb, yB, 0), (xb, yB, back_top), (xb, yA, back_top), netc('deep'), 40, (nyy, 4), netc('shade'), 150)
    quad((x_line, yA, 0), (xb, yA, 0), (xb, yA, back_top), (x_line, yA, gh), netc('shade'), 50, (4, 5), netc('mid'), 170)
    quad((x_line, yA, gh), (x_line, yB, gh), (xb, yB, back_top), (xb, yA, back_top), netc('mid'), 70, (nyy, 4), netc('hi'), 190)
    quad((x_line, yB, 0), (xb, yB, 0), (xb, yB, back_top), (x_line, yB, gh), netc('shade'), 46, (4, 5), netc('mid'), 175)
    # back frame (thin grey tubes)
    FR = np.array([150, 156, 172.])
    for p0, p1 in (((xb, yA, 0), (xb, yA, back_top)), ((xb, yB, 0), (xb, yB, back_top)), ((xb, yA, back_top), (xb, yB, back_top)),
                   ((xb, yA, 0), (xb, yB, 0)), ((x_line, yA, 0), (xb, yA, 0)), ((x_line, yB, 0), (xb, yB, 0)),
                   ((x_line, yA, gh), (xb, yA, back_top)), ((x_line, yB, gh), (xb, yB, back_top))):
        line3(p0, p1, FR, 255)

    # ---- posts + crossbar: 3px white tubes, outlined
    def tube(p0, p1):
        (ax, ay), (bx, by) = P(*p0), P(*p1)
        steep = abs(by - ay) >= abs(bx - ax)
        n = int(max(abs(bx - ax), abs(by - ay)) * 2) + 1
        for offs in (((-2, POST_DK), (2, POST_DK)), ((-1, POST), (0, POST), (1, POST_SH))):
            for k in range(n + 1):
                t = k / n
                x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                for off, col in offs:
                    put(x + off, y, col) if steep else put(x, y + off, col)
        for (x, y) in ((ax, ay), (bx, by)):          # round caps
            for off in (-1, 0, 1):
                put(x + off, y - 1, POST_DK, 255, over=False) if steep else put(x - 1, y + off, POST_DK, 255, over=False)
    tube((x_line, yA, 0), (x_line, yA, gh))         # far post
    tube((x_line, yA, gh), (x_line, yB, gh))        # crossbar
    tube((x_line, yB, 0), (x_line, yB, gh))         # near post (drawn last = in front)
    # caps/highlights: crossbar top glint, post feet
    for yy in (yA, yB):
        fx, fy = P(x_line, yy, 0)
        for dx in (-1, 0, 1):
            put(fx + dx, fy + 1, POST_DK)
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
        gt, _ = goal_layer(side, team=True)
        Image.fromarray(gt, 'RGBA').save(os.path.join(OUT, f'goal_{side}_team.png'))
        goals[side] = dict(file=f'goal_{side}.png', team_file=f'goal_{side}_team.png', x=x0, y=y0, w=gi.width, h=gi.height,
                           post_y_px=[sy(Wd / 2 - 3.66), sy(Wd / 2 + 3.66)], line_x_px=sx(0 if side == 'left' else L))
    full.convert('RGB').save(os.path.join(OUT, 'pitch.png'))
    meta = dict(image='pitch.png', base='pitch_base.png', width=GW, height=GH,
                margin=M, px_per_m_x=PX, px_per_m_y=PY, px_per_m_height=PZ,
                pitch_m=[L, Wd], field_px=[int(L * PX), int(Wd * PY)],
                to_px='screen_x = margin + x_m * px_per_m_x ; screen_y = margin + y_m * px_per_m_y - height_m * px_per_m_height',
                goals=goals, goal_m=dict(width=7.32, height=2.44, depth=2.0), goal_lean=LEAN,
                net_slot={k: list(v) for k, v in NET_SLOT.items()},
                net_note='goal_<side>_team.png: same position/size; net pixels use net_slot colours (hi/mid/shade/deep, keep their alpha) -> '
                         'recolour with the tone ramp of a team colour. Frame pixels are final colours.',
                note='pitch.png has the goals baked in. For correct layering draw pitch_base.png, then sort goal_left/right '
                     'overlays with the players (a goal overlay sits at its line_x; players behind the goal line are drawn first).')
    with open(os.path.join(OUT, 'pitch.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    # preview crop
    full.crop((0, sy(Wd / 2) - 160, 520, sy(Wd / 2) + 160)).resize((1040, 640), Image.NEAREST).save('/tmp/pitch_crop.png')
    print('pitch', GW, GH)


if __name__ == '__main__':
    main()
