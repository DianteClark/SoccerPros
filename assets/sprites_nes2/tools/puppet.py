"""NES2 pixel puppet.

Poses are 3D (see anims2.py); joints are projected with the game's oblique 3/4 projection
(ground x 1, ground y 0.75, height 1) and every body part is rasterised as a crisp pixel primitive
(thick lines, polygons, circles) in flat slot colours, painted back-to-front with its own 1 px outline.
No supersampling, no faces: chunky NES look.
"""
import math

import numpy as np

# ------------------------------------------------------------------ slots (same table as sprites_nes)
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
}
NAMES = list(SLOTS)
ID = {n: i for i, n in enumerate(NAMES)}
OUT = ID["outline"]
SHADOW_RGBA = (0, 0, 0, 72)
DIRS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]
DIR_ANGLE = {d: i * 45.0 for i, d in enumerate(DIRS)}
PATTERNS = ["stripes", "hoops", "halves", "sash"]
HAIRS = ["short", "long", "afro", "spiky"]  # + bald (no overlay)

SCALE = 0.74
VIEW = np.array([0.0, 0.8, 0.6])  # towards the camera (oblique: Y*0.75 == Z)

# body dims (world units, x SCALE = px)
HIP_W = 2.0
K = 1.12  # pose distances (anims2) are scaled by K
THIGH, SHIN = 4.4 * K, 4.2 * K
UPPER, FORE = 3.3, 3.0
SHOULDER = (0.0, 4.1, 7.5)
HEAD_Z = 14.4
HEAD_R_PX = 4.3

# pixel widths
W_THIGH, W_SHIN, W_BOOT = 3.0, 2.8, 2.3
W_UPPER, W_FORE, W_HAND = 2.5, 2.3, 2.6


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


# ------------------------------------------------------------------ skeleton
def skeleton(pose, facing_deg):
    Rf = rot_z(math.radians(facing_deg))
    pel = v3(*pose["pelvis"]) * K
    Rhip = rot_z(math.radians(pose.get("hip_yaw", 0)))
    Rt = rot_z(math.radians(pose.get("twist", 0))) @ rot_y(math.radians(pose.get("lean", 0))) @ \
        rot_x(math.radians(-pose.get("roll", 0)))
    sq = pose.get("squash", 0.0)
    Mt = Rf @ Rt @ np.diag([1 + sq * 0.6, 1 + sq * 0.6, 1 - sq])
    W = lambda p: Rf @ p  # noqa: E731
    pelw = W(pel)
    T = lambda q: pelw + Mt @ v3(*q)  # torso local -> world  # noqa: E731
    sk = {"facing": math.radians(facing_deg), "pel": pelw, "Mt": Mt}
    sk["torso"] = [T((x, y, z)) for x in (-2.3, 2.3) for y in (-3.3, 3.3) for z in (0.8, 8.0)] + [T((x, y, 8.6)) for x in (-1.5, 1.5) for y in (-2.6, 2.6)]
    sk["torso_front"] = [T((x, y, z)) for x in (-2.0, 2.0) for y in (-2.6, 2.6) for z in (-0.2, 6.2)]
    Rp = Rf @ Rhip
    sk["hips_box"] = [pelw + Rp @ v3(x, y, z) for x in (-2.1, 2.1) for y in (-3.1, 3.1) for z in (-1.6, 0.9)]
    sk["neck"] = (T((0, 0, 8.0)), T((0.2, 0, 10.0)))
    sk["head"] = T((0.3, 0, HEAD_Z)) + W(v3(*pose.get("head_off", (0, 0, 0))))

    def leg(L, sgn):
        hip = pel + Rhip @ v3(0, sgn * HIP_W, -0.3)
        ank = v3(*L["foot"]) * K
        pole = Rhip @ v3(*L.get("knee", (1, 0.12 * sgn, 0.25)))
        knee, ank = two_bone(hip, ank, THIGH, SHIN, pole)
        fyaw = math.radians(L.get("foot_yaw", 0) + pose.get("hip_yaw", 0))
        fp = math.radians(L.get("foot_pitch", 0))
        fdir = v3(math.cos(fyaw) * math.cos(fp), math.sin(fyaw) * math.cos(fp), -math.sin(fp))
        heel = ank + v3(0, 0, -0.4) - fdir * 0.6
        toe = ank + v3(0, 0, -0.5) + fdir * 2.0
        return {"hip": W(hip), "knee": W(knee), "ank": W(ank), "heel": W(heel), "toe": W(toe)}

    sk["legR"] = leg(pose["R"], 1)
    sk["legL"] = leg(pose["L"], -1)
    sk["ghosts"] = [leg(g["R"], 1) for g in pose.get("_ghosts", ())]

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
        return {"sh": T(sh), "el": T(el), "wr": T(wr), "hand": T(wr + fd * 0.6)}

    sk["armR"] = arm(pose["armR"], 1)
    sk["armL"] = arm(pose["armL"], -1)
    return sk


def proj(p, gx, gy):
    """world -> canvas px (float)"""
    return np.array([gx + p[0] * SCALE, gy + (p[1] * 0.75 - p[2]) * SCALE])


def depth(p):
    return float(p @ VIEW)


# ------------------------------------------------------------------ raster helpers
class Canvas:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.slot = np.full((H, W), -1, int)
        yy, xx = np.mgrid[0:H, 0:W]
        self.px = xx + 0.5
        self.py = yy + 0.5

    def seg_mask(self, a, b, w):
        ab = b - a
        L2 = float(ab @ ab) or 1e-9
        t = np.clip(((self.px - a[0]) * ab[0] + (self.py - a[1]) * ab[1]) / L2, 0, 1)
        dx = self.px - (a[0] + t * ab[0])
        dy = self.py - (a[1] + t * ab[1])
        return dx * dx + dy * dy <= (w / 2.0) ** 2, t

    def circle(self, c, r):
        return (self.px - c[0]) ** 2 + (self.py - c[1]) ** 2 <= r * r

    def hull_mask(self, pts):
        pts = np.asarray(pts)
        hull = convex_hull(pts)
        m = np.ones((self.H, self.W), bool)
        n = len(hull)
        for i in range(n):
            a, b = hull[i], hull[(i + 1) % n]
            cross = (b[0] - a[0]) * (self.py - a[1]) - (b[1] - a[1]) * (self.px - a[0])
            m &= cross >= -0.35
        return m

    def paint(self, fill, mask):
        """fill: int slot array (same shape) applied where mask; outline ring around mask."""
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
    pts = sorted(map(tuple, pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    # make it clockwise in screen coords (y down) for the inside test used above
    area = sum(hull[i][0] * hull[(i + 1) % len(hull)][1] - hull[(i + 1) % len(hull)][0] * hull[i][1]
               for i in range(len(hull)))
    return hull if area > 0 else hull[::-1]


def shade_side(cv, a, b, w):
    """mask of the shade column of a thick segment (side facing right/down = away from light)."""
    d = b - a
    n = np.linalg.norm(d)
    if n < 1e-6:
        nrm = np.array([0.7, 0.7])
    else:
        nrm = np.array([-d[1], d[0]]) / n
        if nrm @ np.array([1.0, 0.45]) < 0:
            nrm = -nrm
    off = (cv.px - a[0]) * nrm[0] + (cv.py - a[1]) * nrm[1]
    return off > w / 2.0 - 1.05


# ------------------------------------------------------------------ parts
def draw_leg(cv, leg, gx, gy, mats):
    hip, knee, ank, heel, toe = (proj(leg[k], gx, gy) for k in ("hip", "knee", "ank", "heel", "toe"))
    m_th, t_th = cv.seg_mask(hip, knee, W_THIGH)
    m_sh, t_sh = cv.seg_mask(knee, ank, W_SHIN)
    m_bt, _ = cv.seg_mask(heel, toe, W_BOOT)
    mask = m_th | m_sh | m_bt
    fill = np.full(mask.shape, ID["skin"])
    fill[m_sh & (t_sh > 0.3)] = ID["socks"]
    fill[m_th & (t_th < 0.42)] = ID["shorts"]
    # shade columns
    sh = (m_th & shade_side(cv, hip, knee, W_THIGH)) | (m_sh & ~m_th & shade_side(cv, knee, ank, W_SHIN))
    fill = np.where(sh, shade_of(fill), fill)
    fill[m_bt] = ID["boots"]
    fill[m_bt & shade_side(cv, heel, toe, W_BOOT)] = ID["boots_s"]
    cv.paint(fill, mask)


def draw_arm(cv, arm, gx, gy, sleeve_long_hint=False):
    sh, el, wr, hd = (proj(arm[k], gx, gy) for k in ("sh", "el", "wr", "hand"))
    m_up, _ = cv.seg_mask(sh, el, W_UPPER)
    m_fo, _ = cv.seg_mask(el, wr, W_FORE)
    m_hd = cv.circle(hd, W_HAND / 2 + 0.05)
    mask = m_up | m_fo | m_hd
    fill = np.full(mask.shape, ID["forearm"])
    fill[m_up] = ID["sleeve"]
    fill[m_hd & ~m_up] = ID["skin"]
    s = (m_up & shade_side(cv, sh, el, W_UPPER)) | (m_fo & ~m_up & ~m_hd & shade_side(cv, el, wr, W_FORE))
    fill = np.where(s, shade_of(fill), fill)
    cv.paint(fill, mask)


SHADE_OF = {ID[n]: ID[n + "_s"] for n in NAMES if n != "outline" and not n.endswith("_s")}


def shade_of(fill):
    out = fill.copy()
    for a, b in SHADE_OF.items():
        out[fill == a] = b
    return out


def torso_masks(cv, sk, gx, gy):
    pts = [proj(p, gx, gy) for p in sk["torso"]]
    m = cv.hull_mask(pts)
    hp = [proj(p, gx, gy) for p in sk["hips_box"]]
    mh = cv.hull_mask(hp)
    return m, mh


def draw_torso(cv, sk, gx, gy, pattern):
    m_j, m_s = torso_masks(cv, sk, gx, gy)
    mask = m_j | m_s
    fill = np.full(mask.shape, ID["shorts"])
    fill[m_j] = ID["jersey"]
    pat = np.zeros(mask.shape, bool)
    # u (across) / v (down) inside the jersey, per row
    ys, xs = np.nonzero(m_j)
    if len(ys):
        y0, y1 = ys.min(), ys.max()
        for y in range(y0, y1 + 1):
            row = xs[ys == y]
            if not len(row):
                continue
            a, b = row.min(), row.max()
            span = max(1, b - a)
            for x in row:
                u = (x - a) / span
                v = (y - y0) / max(1, y1 - y0)
                if u > 0.68 or y == y1:
                    fill[y, x] = ID["jersey_s"]
                if pattern == "stripes":
                    pat[y, x] = (x - a) % 4 >= 2
                elif pattern == "hoops":
                    pat[y, x] = (y - y0) % 4 >= 2
                elif pattern == "halves":
                    pat[y, x] = u >= 0.5
                elif pattern == "sash":
                    pat[y, x] = abs(u - v) < 0.22
    # shorts shading
    ys2, xs2 = np.nonzero(m_s & ~m_j)
    if len(ys2):
        for y in np.unique(ys2):
            row = xs2[ys2 == y]
            a, b = row.min(), row.max()
            for x in row:
                if (x - a) / max(1, b - a) > 0.68:
                    fill[y, x] = ID["shorts_s"]
    if pattern:
        jj = (fill == ID["jersey"]) & pat
        js = (fill == ID["jersey_s"]) & pat
        fill[jj] = ID["jersey2"]
        fill[js] = ID["jersey2_s"]
    # draw shorts first (so the shirt hem overlaps), then shirt
    cv.paint(fill, m_s)
    cv.paint(fill, m_j)


# ------------------------------------------------------------------ head + hair
def head_layers(cv, sk, gx, gy, hair, band):
    """returns (back_mask, fill_back, head_mask, fill_head)"""
    c = proj(sk["head"], gx, gy)
    r = HEAD_R_PX
    a = sk["facing"]
    f = np.array([math.cos(a), math.sin(a), 0.0])
    right = np.array([-math.sin(a), math.cos(a), 0.0])
    up_s = np.array([0.0, -0.6, 0.8])  # screen-up direction in world, perpendicular to VIEW
    ex = np.array([1.0, 0, 0])

    def sphere(cc, rr):
        u = (cv.px - cc[0]) / rr
        v = (cv.py - cc[1]) / rr
        inside = u * u + v * v <= 1.0
        w = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
        n = u[..., None] * ex + (-v)[..., None] * up_s + w[..., None] * VIEW
        return inside, n @ f, n[..., 2], n @ right

    head_in, hx, hz, hy = sphere(c, r)
    # hairline: high over the face, low at the back
    thr = np.where(hx > -0.1, 0.45, np.maximum(-0.7, 0.45 + (hx + 0.1) * 1.9))
    face = head_in & (hz <= thr)
    sil = head_in.copy()
    hair_m = np.zeros_like(sil)
    back_m = np.zeros_like(sil)
    if hair != "bald":
        top = cv.circle(c + [0, -0.4], r + 0.55)
        top_in, _, tz, _ = sphere(c + [0, -0.4], r + 0.55)
        top &= ~face
        hair_m |= top | (head_in & ~face)
        if hair == "afro":
            ac = c + np.array([-0.9 * math.cos(a), -1.3])
            big = cv.circle(ac, r * 1.38)
            hair_m |= big & ~face
        if hair == "spiky":
            # chunky spikes fanned over the crown, swept back
            sweep = -math.cos(a) * 0.55
            for ang, ln in ((-90, 3.2), (-125, 3.0), (-55, 3.0), (-155, 2.4), (-25, 2.4)):
                t = math.radians(ang) + sweep * 0.5
                base = c + np.array([math.cos(t), math.sin(t)]) * (r - 1.0)
                tip = c + np.array([math.cos(t) + sweep, math.sin(t)]) * (r + ln)
                m1, tt = cv.seg_mask(base, tip, 2.6)
                m1 &= tt < 0.75
                m2, _ = cv.seg_mask(base, tip, 1.2)
                hair_m |= (m1 | m2) & ~face
        if hair == "long":
            # curtain hanging behind the head down to the shoulders
            cur = (cv.py > c[1] - 1) & (cv.py < c[1] + r + 3.2) & (np.abs(cv.px - c[0]) < r + 0.6)
            fx = math.cos(a)
            fy = math.sin(a)
            dx = (cv.px - c[0]) / r
            behind = (dx * fx < 0.15) if abs(fx) > 0.4 else np.ones_like(cur)
            if fy > 0.3:  # facing the camera: only strands framing the face, drawn behind the body
                behind = behind & (np.abs(dx) > 0.55)
                back_m |= cur & behind & ~head_in
            else:
                hair_m |= cur & behind & ~face
        sil |= hair_m
    fill = np.full(sil.shape, ID["skin"])
    fill[hair_m] = ID["hair"]
    # hair shade: lower-right part of the mass
    if hair != "bald":
        hs = hair_m & (((cv.px - c[0]) * 0.75 + (cv.py - c[1]) * 0.66) > r * 0.55)
        fill[hs] = ID["hair_s"]
    if band:
        bc = c if hair != "afro" else c + np.array([-0.9 * math.cos(a), -1.3])
        br = r + 0.55 if hair != "afro" else r * 1.38
        _, _, bz, _ = sphere(bc, br + 0.6)
        hb = sil & (bz > 0.3) & (bz < 0.62) & (cv.py < c[1])
        # extend to the silhouette edge (the sphere helper is only valid inside its circle)
        fill[hb] = ID["headband"]
        fill[hb & ((cv.px - c[0]) > r * 0.35)] = ID["headband_s"]
    bfill = np.full(sil.shape, ID["hair_s"])
    return back_m, bfill, sil, fill


def draw_head(cv, sk, gx, gy, layers):
    _, _, sil, fill = layers
    # neck
    n0, n1 = (proj(p, gx, gy) for p in sk["neck"])
    m_n, _ = cv.seg_mask(n0, n1, 2.6)
    cv.paint(np.full(m_n.shape, ID["skin_s"]), m_n & ~sil)
    cv.paint(fill, sil)


# ------------------------------------------------------------------ frame
def draw(pose, d, W, H, gx, gy, hair="bald", band=False, pattern=None):
    sk = skeleton(pose, DIR_ANGLE[d])
    cv = Canvas(W, H)
    layers = head_layers(cv, sk, gx, gy, hair, band)
    tdep = depth(sk["pel"] + sk["Mt"] @ v3(0, 0, 3))
    items = []
    for name in ("legR", "legL"):
        lg = sk[name]
        items.append((depth((lg["knee"] + lg["ank"]) / 2) - 0.2, "leg", lg))
    for g in sk["ghosts"]:
        items.append((depth((g["knee"] + g["ank"]) / 2) - 0.25, "leg", g))
    for name in ("armR", "armL"):
        ar = sk[name]
        dd = depth((ar["el"] + ar["hand"]) / 2)
        items.append((dd, "arm", ar))
    items.append((tdep, "torso", None))
    if layers[0].any():
        items.append((tdep - 5, "hairback", None))
    items.append((tdep + 0.5 + max(0, depth(sk["head"]) - tdep) * 0.0 + 100, "head", None))
    items.sort(key=lambda t: t[0])
    for _, kind, obj in items:
        if kind == "leg":
            draw_leg(cv, obj, gx, gy, None)
        elif kind == "arm":
            draw_arm(cv, obj, gx, gy)
        elif kind == "torso":
            draw_torso(cv, sk, gx, gy, pattern)
        elif kind == "hairback":
            cv.paint(layers[1], layers[0])
        elif kind == "head":
            draw_head(cv, sk, gx, gy, layers)
    return cleanup(cv.slot), sk


def cleanup(s):
    s = s.copy()
    H, W = s.shape
    fam = {i: n.split("_")[0] for i, n in enumerate(NAMES)}
    for _ in range(2):
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                v = s[y, x]
                if v < 0:
                    continue
                n4 = [s[y + dy, x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                if v == OUT:
                    # outline pixel boxed in by one colour family -> fill it
                    cols = [n for n in n4 if n >= 0 and n != OUT]
                    if len(cols) == 4 and len(set(fam[c] for c in cols)) == 1:
                        s[y, x] = max(set(cols), key=cols.count)
                    # outline pixel sticking out into empty space on 3 sides -> remove
                    elif sum(1 for n in n4 if n < 0) >= 3:
                        s[y, x] = -1
                    continue
                same = [n for n in n4 if n >= 0 and fam.get(n) == fam[v]]
                if same:
                    continue
                cols = [n for n in n4 if n >= 0 and n != OUT]
                if fam[v] in ("skin", "boots", "hair", "headband"):
                    continue
                s[y, x] = max(set(cols), key=cols.count) if cols else OUT
    return s
