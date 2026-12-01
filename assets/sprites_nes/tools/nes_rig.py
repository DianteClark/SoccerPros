"""SoccerPros 'NES remaster' sprite rig.

A tiny signed-distance-field body (capsules, rounded boxes, ellipsoids) is posed in 3D,
ray-marched with an oblique 3/4 projection that matches the game pitch
(16 px/m across, 12 px/m deep -> ground compression 0.75, heights 1:1) and
quantised to flat SLOT colours (one exact RGB per slot/tone) with bold outlines.

Units: 1 world unit = 1 screen pixel at 1x. Local body frame: x forward, y right, z up.
World: X east (screen right), Y south (towards the viewer), Z up.
"""
import math
import numpy as np

# ---------------------------------------------------------------- slot table
# name -> exact RGB in the source sheets. *_s = shade tone.
SLOTS = {
    "outline":      (20, 16, 36),
    "skin":         (255, 200, 150),
    "skin_s":       (200, 120, 80),
    "hair":         (255, 230, 0),
    "hair_s":       (190, 140, 0),
    "jersey":       (255, 0, 0),
    "jersey_s":     (150, 0, 0),
    "jersey2":      (0, 120, 255),
    "jersey2_s":    (0, 60, 150),
    "sleeve":       (255, 0, 200),
    "sleeve_s":     (150, 0, 120),
    "forearm":      (255, 140, 220),
    "forearm_s":    (170, 80, 140),
    "shorts":       (255, 255, 255),
    "shorts_s":     (170, 170, 200),
    "socks":        (0, 255, 255),
    "socks_s":      (0, 150, 160),
    "boots":        (110, 70, 40),
    "boots_s":      (60, 36, 20),
    "headband":     (0, 255, 0),
    "headband_s":   (0, 150, 0),
}
SLOT_NAMES = list(SLOTS)
SLOT_ID = {n: i for i, n in enumerate(SLOT_NAMES)}
# base materials (light tone); shade = base + "_s"
MATS = ["skin", "hair", "jersey", "sleeve", "forearm", "shorts", "socks", "boots", "headband"]
MAT_ID = {m: i for i, m in enumerate(MATS)}
SHADOW_RGBA = (0, 0, 0, 72)

# groups (for internal outlines). hair/headband belong to the head group.
G_HEAD, G_TORSO, G_ARM_R, G_ARM_L, G_LEG_R, G_LEG_L = range(6)

# projection: rays travel along -VIEW. screen (sx, sy) <-> world (X, 0, -sy) + s*VIEW
VIEW = np.array([0.0, 1.0, 0.75])
VIEW /= np.linalg.norm(VIEW)
LIGHT = np.array([-0.6, 0.45, 0.8])
LIGHT /= np.linalg.norm(LIGHT)
SHADE_T = 0.22

DIRS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]
DIR_ANGLE = {d: i * 45.0 for i, d in enumerate(DIRS)}  # E=0, S=90 (Y is south)

# ---------------------------------------------------------------- body dims
HIP_W = 2.0
THIGH, SHIN = 5.2, 5.0
ANKLE_Z = 1.25
UPPER, FORE = 3.5, 3.2
SHOULDER = (0.0, 4.35, 6.0)  # in torso frame (y mirrored for left)
HEAD_C = (0.3, 0.0, 11.4)
HEAD_R = (4.4, 4.4, 3.9)
HEAD_CHEAT = 26.0  # deg, world-space tilt of the head towards the viewer (shows faces)


def v3(x, y, z):
    return np.array([x, y, z], dtype=float)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def rot_y(a):  # pitch: positive tips +z towards +x (forward lean)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(a):  # positive tips +z towards -y
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


# ---------------------------------------------------------------- SDF prims
def sd_capsule(P, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    ba = b - a
    L2 = float(ba @ ba) or 1e-9
    pa = P - a
    t = np.clip(pa @ ba / L2, 0.0, 1.0)
    r = ra + (rb - ra) * t
    return np.linalg.norm(pa - t[:, None] * ba, axis=1) - r, t


def sd_ellipsoid(Pl, r):
    r = np.asarray(r)
    k0 = np.linalg.norm(Pl / r, axis=1)
    k1 = np.linalg.norm(Pl / (r * r), axis=1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def sd_rbox(Pl, half, rad):
    q = np.abs(Pl) - (np.asarray(half) - rad)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - rad


class Part:
    __slots__ = ("sdf", "group", "mat", "pat", "name")

    def __init__(self, name, sdf, group, mat, pat=None):
        self.name, self.sdf, self.group, self.mat, self.pat = name, sdf, group, mat, pat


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


# ---------------------------------------------------------------- hair
def hair_sdf(shape):
    """returns f(Pl) in head-local coords (x fwd, y right, z up), or None"""
    rx, ry, rz = HEAD_R

    def cut(Pl, front=2.1, back=-2.4):
        # hairline: high over the face, dropping quickly towards the back of the head
        hx, hz = Pl[:, 0], Pl[:, 2]
        k = (front - back) / 2.6
        thr = np.maximum(back, front + np.minimum(0, hx + 0.3) * k)
        return (thr - hz) * 0.6

    if shape == "bald":
        return None
    if shape == "short":
        return lambda Pl: np.maximum(sd_ellipsoid(Pl - [0, 0, 0.25], (rx + 0.6, ry + 0.7, rz + 0.9)), cut(Pl, 2.3, -2.2))
    if shape == "long":
        def f(Pl):
            top = np.maximum(sd_ellipsoid(Pl - [0, 0, 0.25], (rx + 0.6, ry + 0.8, rz + 0.9)), cut(Pl, 2.0, -2.0))
            back = sd_rbox(Pl - [-1.8, 0, -3.0], (2.7, 4.85, 4.3), 2.0)
            back = np.maximum(back, Pl[:, 0] + 0.2 - np.maximum(0, Pl[:, 2] + 1.0) * 0.5)
            return np.minimum(top, back)
        return f
    if shape == "afro":
        return lambda Pl: np.maximum(sd_ellipsoid(Pl - [-0.6, 0, 1.5], (rx + 1.9, ry + 2.1, rz + 2.4)), cut(Pl, 1.7, -2.4))
    if shape == "spiky":
        spikes = []
        for (dx, dy, dz) in [(0.6, 0, 1), (0, 0, 1), (-0.8, 0, 1), (-1, 0, 0.35), (0.2, 0.9, 0.8), (0.2, -0.9, 0.8),
                             (-0.6, 0.8, 0.6), (-0.6, -0.8, 0.6), (1, 0, 0.45)]:
            d = np.array([dx, dy, dz], float)
            d /= np.linalg.norm(d)
            a = d * np.array([rx * 0.8, ry * 0.8, rz * 0.8]) + [0, 0, 0.5]
            b = a + d * 2.6
            spikes.append((a, b))

        def f(Pl):
            base = np.maximum(sd_ellipsoid(Pl - [0, 0, 0.25], (rx + 0.6, ry + 0.6, rz + 0.8)), cut(Pl, 2.0, -2.0))
            for a, b in spikes:
                base = np.minimum(base, sd_capsule(Pl, a, b, 1.5, 0.35)[0])
            return np.maximum(base, cut(Pl, 1.8, -2.0))
        return f
    if shape == "mohawk":
        def f(Pl):
            crest = sd_rbox(Pl - [-0.6, 0, 3.4], (4.6, 1.15, 2.6), 0.9)
            crest = np.maximum(crest, sd_ellipsoid(Pl - [-0.3, 0, 0.4], (rx + 1.6, ry + 1.6, rz + 2.6)))
            return np.maximum(crest, cut(Pl, 1.6, -2.6))
        return f
    raise ValueError(shape)


HEADBAND = {  # shape -> (radius, z centre)
    "bald": (4.35, 2.0), "short": (4.75, 2.1), "long": (4.8, 2.1), "spiky": (4.65, 2.1),
    "mohawk": (4.4, 2.0), "afro": (6.45, 1.6),
}

HAIR_SHAPES = ["short", "long", "afro", "spiky", "mohawk", "bald"]


def band_sdf(shape):
    R, zc = HEADBAND[shape]

    def f(Pl):
        z = Pl[:, 2] - zc + 0.08 * Pl[:, 0]  # slight tilt: lower at the front
        rr = np.sqrt(Pl[:, 0] ** 2 + Pl[:, 1] ** 2 * 1.0)
        return np.maximum(np.abs(rr - R) - 0.3, np.abs(z) - 0.62) - 0.12
    return f


# ---------------------------------------------------------------- patterns
PATTERNS = ["stripes", "hoops", "halves", "sash"]


def torso_patterns(Pl):
    """Pl in torso-local coords; returns (N,4) bool for PATTERNS"""
    x, y, z = Pl[:, 0], Pl[:, 1], Pl[:, 2]
    ang = np.arctan2(y, x)  # 0 = chest centre
    stripes = (np.floor(ang / (2 * math.pi) * 10 + 0.5).astype(int) % 2) == 1
    hoops = (np.floor((z - 1.2) / 2.0).astype(int) % 2) == 1
    halves = y > 0.0
    sash = np.abs((z - 3.9) + 0.9 * y) < 1.35
    return np.stack([stripes, hoops, halves, sash], axis=1)


# ---------------------------------------------------------------- build parts from a pose
def build(pose, facing_deg, hair="bald", band=False, ghosts=()):
    """pose: dict (see anims.py). returns (parts, info)"""
    Rf = rot_z(math.radians(facing_deg))
    pel = v3(*pose["pelvis"])
    Rhip = rot_z(math.radians(pose.get("hip_yaw", 0)))
    Rt = rot_z(math.radians(pose.get("twist", 0))) @ rot_y(math.radians(pose.get("lean", 0))) @ rot_x(math.radians(pose.get("roll", 0)))
    Rh = Rt @ rot_y(math.radians(pose.get("head_pitch", 0) - 4 - pose.get("lean", 0) * 0.55)) @ rot_z(math.radians(pose.get("head_yaw", 0)))

    def W(p):  # local -> world
        return Rf @ p

    parts = []
    # torso & pelvis
    Rtw = Rf @ Rt
    Rtw_T = Rtw.T
    pelw = W(pel)

    def torso_local(P):
        return (P - pelw) @ Rtw  # world -> torso local (since Rtw orthonormal: local = Rtw^T (P-p))

    def torso_sdf(P):
        Pl = torso_local(P) - [0, 0, 3.9]
        # taper: narrower at the waist
        s = 0.86 + 0.05 * np.clip(Pl[:, 2] + 3.0, 0, 6)
        Q = Pl.copy()
        Q[:, 1] = Q[:, 1] / s
        return sd_rbox(Q, (3.05, 3.9, 3.1), 1.75) * np.minimum(s, 1.0)

    parts.append(Part("torso", torso_sdf, G_TORSO, lambda P: np.full(len(P), MAT_ID["jersey"]),
                      lambda P: torso_patterns(torso_local(P))))
    Rpw = Rf @ Rhip
    shorts_c = pelw + Rpw @ v3(0, 0, -0.5)

    def shorts_sdf(P):
        Pl = (P - shorts_c) @ Rpw
        return sd_rbox(Pl, (2.6, 3.45, 1.8), 1.4)
    parts.append(Part("shorts", shorts_sdf, G_TORSO, lambda P: np.full(len(P), MAT_ID["shorts"])))

    # neck + head
    neck_a = pelw + Rtw @ v3(0, 0, 6.2)
    neck_b = pelw + Rtw @ v3(0.2, 0, 8.0)
    parts.append(Part("neck", lambda P: sd_capsule(P, neck_a, neck_b, 1.35)[0], G_HEAD,
                      lambda P: np.full(len(P), MAT_ID["skin"])))
    head_c = pelw + Rtw @ v3(*HEAD_C) + W(v3(*pose.get("head_off", (0, 0, 0))))
    Rhw = rot_x(math.radians(HEAD_CHEAT)) @ Rf @ Rh  # cheat: tip heads towards the camera

    def head_local(P):
        return (P - head_c) @ Rhw
    parts.append(Part("head", lambda P: sd_ellipsoid(head_local(P), HEAD_R), G_HEAD,
                      lambda P: np.full(len(P), MAT_ID["skin"])))
    hf = hair_sdf(hair)
    if hf is not None:
        parts.append(Part("hair", lambda P: hf(head_local(P)), G_HEAD, lambda P: np.full(len(P), MAT_ID["hair"])))
    if band:
        bf = band_sdf(hair)
        parts.append(Part("band", lambda P: bf(head_local(P)), G_HEAD, lambda P: np.full(len(P), MAT_ID["headband"])))

    # legs
    feet = {}
    def leg(side, sgn, grp, poseL, tag=""):
        hip = pel + Rhip @ v3(0, sgn * HIP_W, -0.4)
        ank = v3(*poseL["foot"])
        pole = Rhip @ v3(*poseL.get("knee", (1, 0.12 * sgn, 0.25)))
        knee, ank = two_bone(hip, ank, THIGH, SHIN, pole)
        hipw, kneew, ankw = W(hip), W(knee), W(ank)
        # foot: heel -> toe, pitch angle
        fyaw = math.radians(poseL.get("foot_yaw", 0) + pose.get("hip_yaw", 0))
        fp = math.radians(poseL.get("foot_pitch", 0))  # + = toe down
        fdir = v3(math.cos(fyaw) * math.cos(fp), math.sin(fyaw) * math.cos(fp), -math.sin(fp))
        heel = ank + v3(0, 0, -0.35) - fdir * 0.7
        toe = ank + v3(0, 0, -0.35) + fdir * 2.6
        heelw, toew = W(heel), W(toe)
        sh_end = hipw + (kneew - hipw) * 0.5
        parts.append(Part(side + "shorts" + tag, lambda P: sd_capsule(P, hipw, sh_end, 2.2, 2.05)[0], grp,
                          lambda P: np.full(len(P), MAT_ID["shorts"])))
        parts.append(Part(side + "thigh" + tag, lambda P: sd_capsule(P, hipw, kneew, 1.85, 1.6)[0], grp,
                          lambda P: np.full(len(P), MAT_ID["skin"])))

        def shin_mat(P):
            t = sd_capsule(P, kneew, ankw, 1.4)[1]
            return np.where(t > 0.32, MAT_ID["socks"], MAT_ID["skin"])
        parts.append(Part(side + "shin" + tag, lambda P: sd_capsule(P, kneew, ankw, 1.6, 1.35)[0], grp, shin_mat))
        parts.append(Part(side + "boot" + tag, lambda P: sd_capsule(P, heelw, toew, 1.2, 1.15)[0], grp,
                          lambda P: np.full(len(P), MAT_ID["boots"])))
        feet[side] = (W(ank), heelw, toew)

    leg("R", 1, G_LEG_R, pose["R"])
    leg("L", -1, G_LEG_L, pose["L"])
    for gi, gp in enumerate(ghosts):  # smear: extra limbs (same groups)
        if "R" in gp:
            leg("R", 1, G_LEG_R, gp["R"], tag="g%d" % gi)

    # arms
    hands = {}
    def arm(side, sgn, grp, a):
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
        shw, elw, wrw = (pelw + Rtw @ q for q in (sh, el, wr))
        handw = pelw + Rtw @ (wr + fd * 0.5)
        parts.append(Part(side + "upper", lambda P: sd_capsule(P, shw, elw, 1.6, 1.45)[0], grp,
                          lambda P: np.full(len(P), MAT_ID["sleeve"])))
        parts.append(Part(side + "fore", lambda P: sd_capsule(P, elw, wrw, 1.4, 1.3)[0], grp,
                          lambda P: np.full(len(P), MAT_ID["forearm"])))
        parts.append(Part(side + "hand", lambda P: np.linalg.norm(P - handw, axis=1) - 1.45, grp,
                          lambda P: np.full(len(P), MAT_ID["skin"])))
        hands[side] = handw

    arm("R", 1, G_ARM_R, pose["armR"])
    arm("L", -1, G_ARM_L, pose["armL"])

    info = {"head_c": head_c, "Rhw": Rhw, "pel": pelw, "feet": feet, "hands": hands}
    return parts, info


# ---------------------------------------------------------------- render
def union(parts, P):
    d = parts[0].sdf(P)
    for p in parts[1:]:
        d = np.minimum(d, p.sdf(P))
    return d


def render(parts, info, W, H, gx, gy, ss=3):
    """returns dict of per-pixel arrays after supersample resolve:
    slot (int, -1 empty), group, depth."""
    # candidate rays: whole canvas at ss x ss
    xs = (np.arange(W * ss) + 0.5) / ss - gx
    ys = (np.arange(H * ss) + 0.5) / ss - gy
    SX, SY = np.meshgrid(xs, ys)
    SX, SY = SX.ravel(), SY.ravel()
    # crude bbox cull
    keep = (np.abs(SX) < 22) & (SY > -40) & (SY < 12)
    idx = np.nonzero(keep)[0]
    O = np.stack([SX[idx], np.zeros(len(idx)), -SY[idx]], axis=1)
    s = np.full(len(idx), 40.0)
    alive = np.ones(len(idx), bool)
    hit = np.zeros(len(idx), bool)
    for _ in range(70):
        a = np.nonzero(alive)[0]
        if len(a) == 0:
            break
        P = O[a] + s[a, None] * VIEW
        d = union(parts, P)
        h = d < 0.01
        hit[a[h]] = True
        alive[a[h]] = False
        s[a] -= np.maximum(d, 0.02) * 0.95
        gone = s[a] < -40
        alive[a[gone]] = False
    hi = np.nonzero(hit)[0]
    P = O[hi] + s[hi, None] * VIEW
    D = np.stack([p.sdf(P) for p in parts], axis=1)
    pid = D.argmin(axis=1)
    e = 0.12
    n = np.stack([union(parts, P + [e, 0, 0]) - union(parts, P - [e, 0, 0]),
                  union(parts, P + [0, e, 0]) - union(parts, P - [0, e, 0]),
                  union(parts, P + [0, 0, e]) - union(parts, P - [0, 0, e])], axis=1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    lit = n @ LIGHT
    mat = np.zeros(len(hi), int)
    pat = np.zeros((len(hi), len(PATTERNS)), bool)
    grp = np.zeros(len(hi), int)
    for k, p in enumerate(parts):
        m = pid == k
        if not m.any():
            continue
        mat[m] = p.mat(P[m])
        grp[m] = p.group
        if p.pat is not None:
            pat[m] = p.pat(P[m])
    thr = np.full(len(hi), SHADE_T)
    for k, p in enumerate(parts):
        if p.name in ("head", "neck"):
            thr[pid == k] = -0.35
    shade = lit < thr
    # slot id
    slot_light = np.array([SLOT_ID[m] for m in MATS])
    slot_shade = np.array([SLOT_ID[m + "_s"] for m in MATS])
    slot = np.where(shade, slot_shade[mat], slot_light[mat])

    # scatter to subsample grid
    N = W * ss * H * ss
    S_slot = np.full(N, -1)
    S_grp = np.full(N, -1)
    S_dep = np.full(N, -1e9)
    S_pat = np.zeros((N, len(PATTERNS)), bool)
    S_jer = np.zeros(N, bool)
    gi = idx[hi]
    S_slot[gi] = slot
    S_grp[gi] = grp
    S_dep[gi] = s[hi]
    S_pat[gi] = pat
    S_jer[gi] = mat == MAT_ID["jersey"]
    return resolve(S_slot, S_grp, S_dep, S_pat, S_jer, W, H, ss)


def resolve(S_slot, S_grp, S_dep, S_pat, S_jer, W, H, ss):
    def blocks(a):
        sh = a.shape[1:] if a.ndim > 1 else ()
        a = a.reshape((H, ss, W, ss) + sh)
        a = np.moveaxis(a, 2, 1)
        return a.reshape((H, W, ss * ss) + sh)
    sl, gr, dp, pt, jr = blocks(S_slot), blocks(S_grp), blocks(S_dep), blocks(S_pat), blocks(S_jer)
    cov = (sl >= 0).sum(axis=2)
    nS = len(SLOT_NAMES)
    out_slot = np.full((H, W), -1)
    out_grp = np.full((H, W), -1)
    out_dep = np.full((H, W), -1e9)
    out_pat = np.zeros((H, W, len(PATTERNS)), bool)
    thr = (ss * ss) * 0.42
    for y in range(H):
        for x in range(W):
            if cov[y, x] < thr:
                continue
            v = sl[y, x]
            m = v >= 0
            # majority by material group (light+shade together), then tone by majority
            vv = v[m]
            g = gr[y, x][m]
            d = dp[y, x][m]
            # choose front-most group if it covers >= 40% of hits, else majority group
            groups, counts = np.unique(g, return_counts=True)
            front_g = g[d.argmax()]
            cf = counts[groups == front_g][0]
            G = front_g if cf >= 0.4 * len(g) else groups[counts.argmax()]
            mg = g == G
            vals, cnts = np.unique(vv[mg], return_counts=True)
            out_slot[y, x] = vals[cnts.argmax()]
            out_grp[y, x] = G
            out_dep[y, x] = np.median(d[mg])
            j = jr[y, x][m][mg]
            if j.sum() > 0:
                out_pat[y, x] = pt[y, x][m][mg][j].mean(axis=0) >= 0.5
    return {"slot": out_slot, "grp": out_grp, "dep": out_dep, "pat": out_pat}


def project(pw, gx, gy):
    """world point -> screen pixel coords on the canvas"""
    t = pw[1] / VIEW[1]
    q = pw - t * VIEW
    return q[0] + gx, -q[2] + gy


def outline(res, info=None, gx=0, gy=0, depth_t=1.0):
    slot = res["slot"].copy()
    grp, dep = res["grp"], res["dep"]
    H, W = slot.shape
    OUT = SLOT_ID["outline"]
    filled = slot >= 0
    new = slot.copy()
    # internal outlines between groups when the neighbour is clearly in front
    for y in range(H):
        for x in range(W):
            if not filled[y, x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                X, Y = x + dx, y + dy
                if 0 <= X < W and 0 <= Y < H and filled[Y, X] and grp[Y, X] != grp[y, x]:
                    if dep[Y, X] > dep[y, x] + depth_t:
                        new[y, x] = OUT
                        break
    # eyes
    if info is not None:
        hc, Rhw = info["head_c"], info["Rhw"]
        for sgn in (-1, 1):
            loc = np.array([HEAD_R[0] * 0.93, sgn * 1.7, -0.3])
            # push to the ellipsoid surface
            loc = loc / np.linalg.norm(loc / np.array(HEAD_R))
            pw = hc + Rhw @ loc
            nrm = Rhw @ (loc / np.array(HEAD_R) ** 2)
            nrm /= np.linalg.norm(nrm)
            if nrm @ VIEW < 0.12:
                continue
            sx, sy = project(pw, gx, gy)
            cx, _ = project(hc, gx, gy)
            X, Y = int(math.floor(sx)), int(math.floor(sy))
            step = -1 if sx > cx else 1
            for _ in range(2):
                ok = 0 <= X < W and 0 <= Y < H and new[Y, X] in (SLOT_ID["skin"], SLOT_ID["skin_s"]) \
                    and grp[Y, X] == G_HEAD and new[Y, X + step] in (SLOT_ID["skin"], SLOT_ID["skin_s"])
                if ok:
                    new[Y, X] = OUT
                    break
                X += step
    # exterior outline (4-neighbour)
    f = new >= 0
    ext = np.zeros_like(f)
    ext[1:, :] |= f[:-1, :]
    ext[:-1, :] |= f[1:, :]
    ext[:, 1:] |= f[:, :-1]
    ext[:, :-1] |= f[:, 1:]
    ext &= ~f
    new[ext] = OUT
    return new


def cleanup(slot):
    """remove lonely single colour pixels (not outline): a colour pixel whose 4 neighbours are all
    outline becomes the colour of the majority of its 8-neighbourhood colours, or outline."""
    OUT = SLOT_ID["outline"]
    H, W = slot.shape
    s = slot.copy()
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            v = s[y, x]
            if v < 0 or v == OUT:
                continue
            n4 = [s[y + dy, x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if all(n == OUT or n < 0 for n in n4):
                # keep skin dots (hands) and boots
                if SLOT_NAMES[v].split("_")[0] in ("skin", "boots", "hair", "headband"):
                    continue
                s[y, x] = OUT
    # lone pixels of a cloth colour (no same-family 4-neighbour) take the neighbouring colour
    fam = [n.split("_")[0] for n in SLOT_NAMES]
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            v = s[y, x]
            if v < 0 or v == OUT:
                continue
            n4 = [s[y + dy, x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if any(n >= 0 and fam[n] == fam[v] for n in n4):
                continue
            cand = [n for n in n4 if n >= 0 and n != OUT]
            if fam[v] in ("shorts", "jersey", "sleeve") and cand:
                s[y, x] = max(set(cand), key=cand.count)
            elif fam[v] == "skin":
                socks = [n for n in cand if fam[n] == "socks"]
                if socks:
                    s[y, x] = socks[0]
    # outline pixels that are surrounded on 3+ sides (4-nbr) by the same colour slot -> fill (pinholes)
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if s[y, x] != OUT:
                continue
            n4 = [s[y + dy, x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            cols = [n for n in n4 if n >= 0 and n != OUT]
            if len(cols) == 4 and len(set(SLOT_NAMES[c].split("_")[0] for c in cols)) == 1 \
                    and SLOT_NAMES[cols[0]].split("_")[0] != "skin":
                s[y, x] = cols[0]
    return s
