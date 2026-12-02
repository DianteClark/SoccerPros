"""NES3 pixel rig - the 'fool-proof' NES style.

Rules that make every angle safe (see README):
  * joints are projected (ground x 1, ground y 0.75, height 1 px) and SNAPPED to whole pixels;
  * limbs are drawn with FIXED BRUSHES (legs 3x3, arms 2x2) along Bresenham lines -> constant width at any angle;
  * heads are pre-baked TEMPLATES (9 px, per facing + hair shape), pasted at a whole pixel -> no wobble;
  * each body group is painted back-to-front with its own 1 px outline; 'hero' limbs (the kicking /
    sliding / touching leg) are always painted over the body;
  * one-shot actions facing N/S are rotated 35 deg (ANTI-FORESHORTENING) so swings never point at the camera;
  * flat two-tone fills: base + one shade column on the right (light from the upper left); faceless heads.
Units: 1 unit = 1 px at 1x. Local body frame: x forward, y right, z up. World: X east, Y south, Z up.
"""
import math

import numpy as np

SLOTS = {
    "outline": (20, 16, 36),
    "skin": (255, 200, 150), "skin_s": (200, 120, 80),
    "hair": (255, 230, 0), "hair_s": (190, 140, 0),
    "jersey": (255, 0, 0), "jersey_s": (150, 0, 0),
    "jersey2": (0, 120, 255), "jersey2_s": (0, 60, 150),
    "sleeve": (255, 0, 200), "sleeve_s": (150, 0, 120),
    "forearm": (255, 140, 220), "forearm_s": (170, 80, 140),
    "shorts": (255, 255, 255), "shorts_s": (170, 170, 200),
    "socks": (0, 255, 255), "socks_s": (0, 150, 160),
    "boots": (110, 70, 40), "boots_s": (60, 36, 20),
    "headband": (0, 255, 0), "headband_s": (0, 150, 0),
    "gloves": (255, 96, 0), "gloves_s": (170, 50, 0),
    "card": (255, 0, 128), "card_s": (160, 0, 80),
    "flag": (128, 0, 255), "flag_s": (80, 0, 160),
}
NAMES = list(SLOTS)
ID = {n: i for i, n in enumerate(NAMES)}
OUT = ID["outline"]
FAM = {i: n.split("_")[0] for i, n in enumerate(NAMES)}
SHADE_OF = {ID[n]: ID[n + "_s"] for n in NAMES if n != "outline" and not n.endswith("_s")}
DIRS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]
DIR_ANGLE = {d: i * 45.0 for i, d in enumerate(DIRS)}
PATTERNS = ["stripes", "hoops", "halves", "sash"]
HAIRS = ["short", "long", "afro", "spiky"]
VIEW = np.array([0.0, 0.8, 0.6])

# ---------------------------------------------------------------- body (px)
ANKLE_Z = 1.0
HIP_W = 1.9
THIGH, SHIN = 4.1, 3.9
UPPER, FORE = 3.0, 2.8
TORSO_Z0, TORSO_Z1 = 0.6, 6.4      # above the pelvis joint
SHOULDER = (0.0, 4.0, 5.9)
HEAD_Z = 10.4                      # head centre above the pelvis joint
HEAD_R = 4.0
CHEAT_YAW = 35.0

BR_LEG = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]        # 3x3
BR_ARM = [(dx, dy) for dx in (0, 1) for dy in (0, 1)]                # 2x2
BR_BOOT = [(dx, dy) for dx in (-1, 0, 1) for dy in (0, 1)]           # 3x2


def v3(x, y, z):
    return np.array([x, y, z], float)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def two_bone(hip, target, l1, l2, pole):
    d = target - hip
    dist = np.linalg.norm(d)
    dist_c = min(max(dist, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    dn = d / (dist or 1e-9)
    target = hip + dn * dist_c
    a = (l1 * l1 + dist_c * dist_c - l2 * l2) / (2 * l1 * dist_c)
    a = math.acos(max(-1, min(1, a)))
    p = pole - dn * (pole @ dn)
    pn = np.linalg.norm(p)
    p = p / pn if pn > 1e-6 else v3(0, 0, 1)
    knee = hip + l1 * (dn * math.cos(a) + p * math.sin(a))
    return knee, target


def body_facing(move_deg, cheat):
    """Anti-foreshortening: one-shot actions never face straight up/down the screen."""
    if not cheat:
        return move_deg
    best = move_deg
    a = math.radians(move_deg)
    if cheat == "side":
        # sideways actions (keeper dives): never let the dive axis point up/down the screen
        if abs(math.sin(a)) < 0.5:  # facing within 30 deg of E or W -> dive axis is N/S
            return max([move_deg - 50.0, move_deg + 50.0], key=lambda f: math.sin(math.radians(f)))
        return move_deg
    if abs(math.cos(a)) < 0.5:  # within 30 deg of N or S
        cands = [move_deg - CHEAT_YAW, move_deg + CHEAT_YAW]
        # pick the side that brings the RIGHT (kicking) side towards the camera (+Y)
        best = max(cands, key=lambda f: math.cos(math.radians(f)))
    return best


# ---------------------------------------------------------------- skeleton
def skeleton(pose, facing_deg):
    Rf = rot_z(math.radians(facing_deg))
    pel = v3(*pose["pelvis"])
    Rt = rot_z(math.radians(pose.get("twist", 0))) @ rot_y(math.radians(pose.get("lean", 0))) @ \
        rot_x(math.radians(-pose.get("roll", 0)))
    sq = pose.get("squash", 0.0)
    Mt = Rf @ Rt @ np.diag([1 + sq * 0.6, 1 + sq * 0.6, 1 - sq])
    pelw = Rf @ pel
    T = lambda q: pelw + Mt @ v3(*q)  # noqa: E731
    sk = {"facing": math.radians(facing_deg), "pel": pelw, "Mt": Mt}
    sk["torso"] = [T((x, y, z)) for x in (-2.2, 2.2) for y in (-3.2, 3.2) for z in (TORSO_Z0, TORSO_Z1)] + \
        [T((x, y, TORSO_Z1 + 0.6)) for x in (-1.4, 1.4) for y in (-2.4, 2.4)]
    sk["hips"] = [pelw + Rf @ v3(x, y, z) for x in (-2.0, 2.0) for y in (-3.0, 3.0) for z in (-1.4, 0.9)]
    sk["head"] = T((0.3, 0, HEAD_Z))

    def leg(L, sgn):
        hip = pel + v3(0, sgn * HIP_W, -0.3)
        ank = v3(*L["foot"])
        pole = v3(*L.get("knee", (1, 0.12 * sgn, 0.25)))
        knee, ank = two_bone(hip, ank, THIGH, SHIN, pole)
        fyaw = math.radians(L.get("foot_yaw", 0))
        fp = math.radians(L.get("foot_pitch", 0))  # + = toe down
        fdir = v3(math.cos(fyaw) * math.cos(fp), math.sin(fyaw) * math.cos(fp), -math.sin(fp))
        heel = ank + v3(0, 0, -0.5) - fdir * 0.4
        toe = ank + v3(0, 0, -0.5) + fdir * 2.0
        return {k: Rf @ v for k, v in (("hip", hip), ("knee", knee), ("ank", ank), ("heel", heel), ("toe", toe))}

    sk["legR"] = leg(pose["R"], 1)
    sk["legL"] = leg(pose["L"], -1)
    sk["ghosts"] = [leg(g, 1) for g in pose.get("ghosts", ())]

    def arm(a, sgn):
        swing, abd, elb = (math.radians(v) for v in a)
        sh = v3(SHOULDER[0], sgn * SHOULDER[1], SHOULDER[2])
        d = v3(math.sin(swing) * math.cos(abd), sgn * math.sin(abd), -math.cos(swing) * math.cos(abd))
        el = sh + d * UPPER
        fwd = v3(1, 0, 0)
        p = fwd - d * (fwd @ d)
        if np.linalg.norm(p) < 1e-3:
            p = v3(0, 0, 1)
        p /= np.linalg.norm(p)
        fd = d * math.cos(elb) + p * math.sin(elb)
        wr = el + fd * FORE
        return {"sh": T(sh), "el": T(el), "wr": T(wr)}

    sk["armR"] = arm(pose["armR"], 1)
    sk["armL"] = arm(pose["armL"], -1)
    return sk


def proj(p, gx, gy):
    """world -> whole canvas pixel (x, y)"""
    return (int(math.floor(gx + p[0] + 0.5)), int(math.floor(gy + p[1] * 0.75 - p[2] + 0.5)))


def projf(p, gx, gy):
    return (gx + p[0], gy + p[1] * 0.75 - p[2])


def depth(p):
    return float(p @ VIEW)


# ---------------------------------------------------------------- raster
def line_pts(a, b):
    (x0, y0), (x1, y1) = a, b
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return pts
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


class Canvas:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.slot = np.full((H, W), -1, int)

    def blank(self):
        return np.zeros((self.H, self.W), bool)

    def stroke(self, a, b, brush, m=None):
        m = self.blank() if m is None else m
        for (x, y) in line_pts(a, b):
            for dx, dy in brush:
                X, Y = x + dx, y + dy
                if 0 <= X < self.W and 0 <= Y < self.H:
                    m[Y, X] = True
        return m

    def hull(self, pts):
        hull = convex_hull(pts)
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        px, py = xx + 0.5, yy + 0.5
        m = np.ones((self.H, self.W), bool)
        n = len(hull)
        for i in range(n):
            a, b = hull[i], hull[(i + 1) % n]
            m &= (b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0]) >= -0.3
        return m

    def paint(self, fill, mask):
        ring = dilate(mask) & ~mask
        self.slot[ring] = OUT
        self.slot[mask] = fill[mask]


def dilate(m):
    d = m.copy()
    d[1:, :] |= m[:-1, :]
    d[:-1, :] |= m[1:, :]
    d[:, 1:] |= m[:, :-1]
    d[:, :-1] |= m[:, 1:]
    return d


def convex_hull(pts):
    pts = sorted(set(map(tuple, pts)))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    h = lo[:-1] + up[:-1]
    area = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h)))
    return h if area > 0 else h[::-1]


def right_column(mask, fill, src, dst):
    """shade the right-most pixel of every row of `mask` that has width >= 3 (flat two-tone)."""
    ys = np.nonzero(mask.any(axis=1))[0]
    for y in ys:
        xs = np.nonzero(mask[y])[0]
        if len(xs) >= 3:
            x = xs.max()
            if fill[y, x] == src:
                fill[y, x] = dst


# ---------------------------------------------------------------- parts
def draw_leg(cv, leg, gx, gy):
    hip, knee, ank, heel, toe = (proj(leg[k], gx, gy) for k in ("hip", "knee", "ank", "heel", "toe"))
    m_th = cv.stroke(hip, knee, BR_LEG)
    m_sh = cv.stroke(knee, ank, BR_LEG)
    m_bt = cv.stroke(heel, toe, BR_BOOT)
    mask = m_th | m_sh | m_bt
    fill = np.full(mask.shape, ID["skin"])
    # shorts on the upper half of the thigh, socks on the lower 60% of the shin
    th_pts = line_pts(hip, knee)
    for (x, y) in th_pts[:max(1, (len(th_pts) + 1) // 2)]:
        for dx, dy in BR_LEG:
            if 0 <= y + dy < cv.H and 0 <= x + dx < cv.W:
                fill[y + dy, x + dx] = ID["shorts"]
    sh_pts = line_pts(knee, ank)
    m_sock = cv.blank()
    for (x, y) in sh_pts[int(len(sh_pts) * 0.4):]:
        for dx, dy in BR_LEG:
            if 0 <= y + dy < cv.H and 0 <= x + dx < cv.W:
                m_sock[y + dy, x + dx] = True
    fill[m_sock & ~(fill == ID["shorts"])] = ID["socks"]
    fill[m_bt] = ID["boots"]
    for fam in ("skin", "shorts", "socks", "boots"):
        right_column(mask & (np.vectorize(lambda v: FAM[v] == fam)(fill)), fill, ID[fam], ID[fam + "_s"])
    cv.paint(fill, mask)


def draw_arm(cv, arm, gx, gy, gloves=False):
    sh, el, wr = (proj(arm[k], gx, gy) for k in ("sh", "el", "wr"))
    m_up = cv.stroke(sh, el, BR_ARM)
    m_fo = cv.stroke(el, wr, BR_ARM)
    m_hd = cv.stroke(wr, wr, BR_LEG if gloves else BR_ARM)  # keeper gloves: chunky 3x3 mitts
    mask = m_up | m_fo | m_hd
    fill = np.full(mask.shape, ID["forearm"])
    fill[m_up] = ID["sleeve"]
    if gloves:
        fill[m_hd] = ID["gloves"]
        right_column(m_hd, fill, ID["gloves"], ID["gloves_s"])
    else:
        fill[m_hd & ~m_up] = ID["skin"]
    cv.paint(fill, mask)


def draw_torso(cv, sk, gx, gy, pattern):
    m_j = cv.hull([projf(p, gx, gy) for p in sk["torso"]])
    m_s = cv.hull([projf(p, gx, gy) for p in sk["hips"]]) & ~m_j
    fill = np.full(m_j.shape, ID["shorts"])
    fill[m_j] = ID["jersey"]
    pat = np.zeros(m_j.shape, bool)
    ys, xs = np.nonzero(m_j)
    if len(ys):
        y0, y1 = ys.min(), ys.max()
        for y in range(y0, y1 + 1):
            row = xs[ys == y]
            if not len(row):
                continue
            a, b = row.min(), row.max()
            for x in row:
                u = (x - a) / max(1, b - a)
                v = (y - y0) / max(1, y1 - y0)
                if pattern == "stripes":
                    pat[y, x] = (x - a) % 4 >= 2
                elif pattern == "hoops":
                    pat[y, x] = (y - y0) % 4 >= 2
                elif pattern == "halves":
                    pat[y, x] = u >= 0.5
                elif pattern == "sash":
                    pat[y, x] = abs(u - v) < 0.25
    # collar rows stay plain (the head / long hair overlap them)
    if len(ys):
        pat[: y0 + 2, :] = False
    # no lone pattern pixels: a pattern pixel needs a pattern 4-neighbour and vice versa
    for _ in range(2):
        nb = np.zeros_like(pat, int)
        nb[1:, :] += pat[:-1, :]
        nb[:-1, :] += pat[1:, :]
        nb[:, 1:] += pat[:, :-1]
        nb[:, :-1] += pat[:, 1:]
        jn = np.zeros_like(pat, int)
        q = m_j & ~pat
        jn[1:, :] += q[:-1, :]
        jn[:-1, :] += q[1:, :]
        jn[:, 1:] += q[:, :-1]
        jn[:, :-1] += q[:, 1:]
        pat = (pat & (nb > 0)) | (q & (jn == 0) & (nb > 0))
    right_column(m_j, fill, ID["jersey"], ID["jersey_s"])
    if len(ys):
        bot = m_j & ~np.roll(m_j, -1, axis=0)
        fill[bot & (fill == ID["jersey"])] = ID["jersey_s"]
    right_column(m_s, fill, ID["shorts"], ID["shorts_s"])
    if pattern:
        fill[(fill == ID["jersey"]) & pat] = ID["jersey2"]
        fill[(fill == ID["jersey_s"]) & pat] = ID["jersey2_s"]
    # no lone jersey / jersey2 pixel inside the shirt
    jf = {ID["jersey"]: 0, ID["jersey_s"]: 0, ID["jersey2"]: 1, ID["jersey2_s"]: 1}
    flip = {ID["jersey"]: ID["jersey2"], ID["jersey_s"]: ID["jersey2_s"],
            ID["jersey2"]: ID["jersey"], ID["jersey2_s"]: ID["jersey_s"]}
    if pattern:
        for y, x in zip(*np.nonzero(m_j)):
            v = fill[y, x]
            same = 0
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                Y, X = y + dy, x + dx
                if 0 <= Y < cv.H and 0 <= X < cv.W and m_j[Y, X] and jf.get(fill[Y, X], -1) == jf[v]:
                    same += 1
            if same == 0:
                fill[y, x] = flip[v]
    cv.paint(fill, m_s)
    cv.paint(fill, m_j)


# ---------------------------------------------------------------- head templates
_HEAD_CACHE = {}


def head_template(facing_deg, hair, band):
    """returns (front_slots, back_slots) as dict {(dx,dy): slot} relative to the head centre pixel."""
    key = (round(facing_deg / 22.5) % 16, hair, band)
    if key in _HEAD_CACHE:
        return _HEAD_CACHE[key]
    a = math.radians(key[0] * 22.5)
    f = np.array([math.cos(a), math.sin(a), 0.0])
    up_s = np.array([0.0, -0.6, 0.8])
    ex = np.array([1.0, 0, 0])
    N = 25
    yy, xx = np.mgrid[-12:13, -12:13]
    px, py = xx + 0.5 - 0.5, yy + 0.5 - 0.5  # centre of the template = centre of pixel (0,0)
    px = xx.astype(float)
    py = yy.astype(float)

    def sphere(cx, cy, r):
        u = (px - cx) / r
        v = (py - cy) / r
        inside = u * u + v * v <= 1.0
        w = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
        n = u[..., None] * ex + (-v)[..., None] * up_s + w[..., None] * VIEW
        return inside, n @ f, n[..., 2]

    r = HEAD_R + 0.45
    head, hx, hz = sphere(0, 0, r)
    thr = np.where(hx > -0.1, 0.42, np.maximum(-0.7, 0.42 + (hx + 0.1) * 1.9))
    face = head & (hz <= thr)
    hair_m = np.zeros_like(head)
    back_m = np.zeros_like(head)
    sil = head.copy()
    if hair != "bald":
        top, _, _ = sphere(0, -0.5, r + 0.6)
        hair_m |= (top | head) & ~face
        if hair == "afro":
            big, _, _ = sphere(-0.9 * math.cos(a), -1.4, r * 1.38)
            hair_m |= big & ~face
        elif hair == "spiky":
            sweep = -math.cos(a) * 0.5
            for ang, ln in ((-90, 3.0), (-128, 2.6), (-52, 2.6), (-160, 1.8), (-20, 1.8)):
                t = math.radians(ang)
                d = np.array([math.cos(t) + sweep, math.sin(t)])
                d /= np.linalg.norm(d)
                for k in np.linspace(r - 1.5, r + ln, 12):
                    cx, cy = d * k
                    w = 1.25 if k < r + ln * 0.45 else 0.6
                    hair_m |= ((px - cx) ** 2 + (py - cy) ** 2 <= w * w) & ~face
        elif hair == "long":
            cur = (py > -1) & (py <= r + 3.0) & (np.abs(px) <= r + 0.5)
            fx, fy = math.cos(a), math.sin(a)
            behind = (px * fx / r < 0.1) if abs(fx) > 0.4 else np.ones_like(cur)
            if fy > 0.3:
                back_m |= cur & behind & (np.abs(px) / r > 0.5) & ~head
            else:
                hair_m |= cur & behind & ~face
        sil |= hair_m
    fill = np.full(sil.shape, ID["skin"])
    fill[hair_m] = ID["hair"]
    if hair != "bald":
        hs = hair_m & ((px * 0.75 + py * 0.66) > r * 0.55)
        fill[hs] = ID["hair_s"]
    if band:
        bc_y, br = (-0.5, r + 0.6) if hair != "afro" else (-1.4, r * 1.38)
        bcx = 0 if hair != "afro" else -0.9 * math.cos(a)
        _, _, bz = sphere(bcx, bc_y, br + 0.6)
        hb = sil & (bz > 0.32) & (bz < 0.66) & (py < 0)
        fill[hb] = ID["headband"]
        fill[hb & (px > r * 0.35)] = ID["headband_s"]
    front = {(int(x), int(y)): int(fill[y + 12, x + 12]) for y, x in zip(*np.nonzero(sil)) for x, y in [(x - 12, y - 12)]}
    back = {(int(x - 12), int(y - 12)): ID["hair_s"] for y, x in zip(*np.nonzero(back_m))}
    _HEAD_CACHE[key] = (front, back)
    return front, back


def stamp(cv, tmpl, cx, cy):
    m = cv.blank()
    fill = np.full(m.shape, -1)
    for (dx, dy), s in tmpl.items():
        X, Y = cx + dx, cy + dy
        if 0 <= X < cv.W and 0 <= Y < cv.H:
            m[Y, X] = True
            fill[Y, X] = s
    return m, fill


# ---------------------------------------------------------------- frame
def draw(pose, facing_deg, W, H, gx, gy, hair="bald", band=False, pattern=None):
    sk = skeleton(pose, facing_deg)
    cv = Canvas(W, H)
    front_t, back_t = head_template(math.degrees(sk["facing"]) + pose.get("head_yaw", 0), hair, band)  # head_yaw: look round (scan)
    if pose.get("head_flip"):  # upside-down body (flips, handsprings): paste the head template inverted
        front_t = {(dx, -dy): v for (dx, dy), v in front_t.items()}
        back_t = {(dx, -dy): v for (dx, dy), v in back_t.items()}
    hc = proj(sk["head"], gx, gy)
    tdep = depth(sk["pel"] + sk["Mt"] @ v3(0, 0, 3))
    hero = set(pose.get("front", ()))
    items = []
    for name in ("legR", "legL"):
        lg = sk[name]
        d = depth((lg["knee"] + lg["ank"]) / 2)
        items.append((50 + d if name in hero else d - 0.2, "leg", lg))
    for g in sk["ghosts"]:
        items.append((49, "leg", g))
    for name in ("armR", "armL"):
        ar = sk[name]
        d = depth((ar["el"] + ar["wr"]) / 2)
        items.append((60 + d if name in hero else d, "arm", ar))
    items.append((tdep, "torso", None))
    if back_t:
        items.append((tdep - 30, "hairback", None))
    items.append((100, "head", None))
    items.sort(key=lambda t: t[0])
    for _, kind, obj in items:
        if kind == "leg":
            draw_leg(cv, obj, gx, gy)
        elif kind == "arm":
            draw_arm(cv, obj, gx, gy, pose.get("gloves", False))
        elif kind == "torso":
            draw_torso(cv, sk, gx, gy, pattern)
        elif kind == "hairback":
            m, fl = stamp(cv, back_t, *hc)
            cv.paint(fl, m)
        elif kind == "head":
            m, fl = stamp(cv, front_t, *hc)
            cv.paint(fl, m)
    if pose.get("prop"):
        draw_prop(cv, sk, gx, gy, pose["prop"])
    return cleanup(cv.slot), sk


def draw_prop(cv, sk, gx, gy, prop):
    """referee card / assistant's flag held in a hand (slots card / flag, flag_s), painted last"""
    wx, wy = proj(sk["arm" + prop.get("hand", "R")]["wr"], gx, gy)
    m = cv.blank()
    fill = np.full(m.shape, -1)

    def put(x, y, slot):
        if 0 <= x < cv.W and 0 <= y < cv.H:
            m[y, x] = True
            fill[y, x] = slot
    if prop["kind"] == "card":
        for y in range(wy - 5, wy - 1):
            for x in range(wx - 1, wx + 2):
                put(x, y, ID["card"] if x < wx + 1 else ID["card_s"])
        cv.paint(fill, m)
        return
    # flag: stick (drawn as the shade colour) + 4x3 checked cloth
    up = prop.get("up", True)
    sgn = -1 if up else 1
    length = 7 if up else 5
    tip = wy + sgn * length
    for t in range(1, length + 1):
        put(wx, wy + sgn * t, ID["flag_s"])
    cy0 = tip if up else tip - 2
    side = 1 if prop.get("side", 1) > 0 else -4
    for yy in range(3):
        for xx in range(4):
            put(wx + side + xx, cy0 + yy, ID["flag"] if (xx + yy) % 2 == 0 else ID["flag_s"])
    cv.paint(fill, m)


def cleanup(s):
    """2 passes: fill outline pinholes inside one colour; drop outline spurs; merge lone colour pixels."""
    s = s.copy()
    H, W = s.shape
    for _ in range(2):
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                v = s[y, x]
                if v < 0:
                    continue
                n4 = [s[y + dy, x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                if v == OUT:
                    cols = [n for n in n4 if n >= 0 and n != OUT]
                    if len(cols) == 4 and len(set(FAM[c] for c in cols)) == 1:
                        s[y, x] = max(set(cols), key=cols.count)
                    elif sum(1 for n in n4 if n < 0) >= 3 and not any(n >= 0 and n != OUT for n in n4):
                        s[y, x] = -1
                    continue
                if all(n == OUT for n in n4) and FAM[v] not in ("hair", "headband", "gloves", "card", "flag"):
                    s[y, x] = OUT  # 1-px colour speck boxed in by outline -> solid outline (no muddy dots)
                    continue
                if any(n >= 0 and FAM[n] == FAM[v] for n in n4):
                    continue
                cols = [n for n in n4 if n >= 0 and n != OUT]
                if FAM[v] in ("skin", "boots", "hair", "headband", "gloves", "card", "flag"):
                    continue
                s[y, x] = max(set(cols), key=cols.count) if cols else OUT
    # closure: every colour pixel touching transparency gets an outline pixel there
    col = (s >= 0) & (s != OUT)
    ring = dilate(col) & (s < 0)
    s[ring] = OUT
    return s
