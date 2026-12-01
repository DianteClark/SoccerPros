"""v3 actor: skeleton (same maths as v2) -> 3D primitives -> ray-cast pixels -> shading/lines."""
import math
import numpy as np
import r3
from r3 import tch, sphere, chain, Prim, frame_from, LIGHT3, deep_of, TONE_OF

# skeleton (world units) - identical to v2 so all animations keep their timing/spacing
L_TORSO, L_NECK = 5.6, 3.1
L_UARM, L_FARM = 2.6, 2.5
L_THIGH, L_SHIN, L_FOOT = 2.9, 2.8, 2.2
SHOULDER_W, HIP_W = 3.4, 1.5
HEAD_R = (2.15, 2.5, 2.3)         # lateral, up, forward (world units) -> 8.6 x 10 px head
RIM = False
SELOUT = False      # v3.3: uniform dark outline (consistent silhouettes); True = old selective outline
SMOOTH_LIGHT = True
TILT = 0.38   # head/hair sprite tilt (body + scene tilt live in v2.py)
S = 2.0

# groups (for contact lines)
G_TORSO, G_HEAD, G_NECK = 1, 2, 3
G_UARM = {1: 10, -1: 11}
G_FARM = {1: 12, -1: 13}
G_THIGH = {1: 20, -1: 21}
G_SHIN = {1: 22, -1: 23}
G_BOOT = {1: 24, -1: 25}


def _sag(a, spread=0.0, side=1):
    r, s = math.radians(a), math.radians(spread)
    c = math.cos(s)
    return np.array([side * math.sin(s), math.cos(r) * c, math.sin(r) * c])


# ---------------------------------------------------------------- head (canonical sprite per dir/rot)
_head_cache = {}
HS = 40       # head sprite size; head centre at (20, 20)


def head_axes(cam):
    R = np.array([cam.r[0], 0.0, cam.r[1]])
    U = np.array([0.0, 1.0, 0.0])
    F = np.array([cam.f[0], 0.0, cam.f[1]])
    return R, U, F


def _feature_px(cam, local, tilt=TILT):
    """local = (right, up, forward) unit-ish direction on the head -> (x, y, facing)."""
    R, U, F = head_axes(cam)
    d = np.array(local, float)
    d = d / np.linalg.norm(d)
    p = R * d[0] * HEAD_R[0] + U * d[1] * HEAD_R[1] + F * d[2] * HEAD_R[2]
    n = R * d[0] / HEAD_R[0] + U * d[1] / HEAD_R[1] + F * d[2] / HEAD_R[2]
    n /= np.linalg.norm(n)
    v = np.array([0, tilt, 1.0]); v /= np.linalg.norm(v)
    x = 20 + p[0] * S
    y = 20 + (-p[1] + tilt * p[2]) * S
    return x, y, float(n @ v)


def head_sprite(cam):
    """-> (chars HSxHS, depth HSxHS) for an upright head looking along cam.f."""
    key = (round(cam.f[0], 4), round(cam.f[1], 4))
    if key in _head_cache:
        return _head_cache[key]
    R, U, F = head_axes(cam)
    A = np.array([R, U, F])
    prims = [Prim((0, 0, 0), A, HEAD_R, 'S', G_HEAD),
             Prim(tuple(U * -0.95 + F * 0.55), A, (1.6, 1.45, 1.55), 'S', G_HEAD)]          # jaw / chin
    t, idx, n, p = r3.cast(prims, HS, HS, 20, 20, S, TILT)
    c = np.full((HS, HS), '.', dtype='<U1')
    m = idx >= 0
    lam = n @ LIGHT3
    for y, x in zip(*np.nonzero(m)):
        c[y, x] = tch('S', r3.tone_for(lam[y, x], 0.12))
    # ---- face features (pixel stamps)
    def put(x, y, ch, only_skin=True):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 0 <= x < HS and 0 <= y < HS and (not only_skin or (m[y, x] and TONE_OF.get(c[y, x], ('?',))[0] == 'S')):
            c[y, x] = ch
    side_view = abs(cam.f[0]) > 0.7
    for sd in (-1, 1):
        ex, ey, fac = _feature_px(cam, (0.40 * sd, -0.02, 0.92))
        if fac > 0.12:
            # keep one skin pixel between the eye and the silhouette edge
            dx_ = 1 if ex > 20 else -1
            for _ in range(3):
                xi, yi = int(math.floor(ex)) + dx_ * 1, int(math.floor(ey))
                if 0 <= xi < HS and m[yi, xi] and m[yi + 1, xi]:
                    break
                ex -= dx_
            put(ex, ey, 'E'); put(ex, ey + 1, 'E')
            # eye white on the outer side when seen frontally
            ox_ = ex + (1 if (sd > 0) == (cam.r[0] > 0) else -1)
            if fac > 0.55 and not side_view:
                put(ox_, ey, 'W'); put(ox_, ey + 1, 'W')
            # brow
            bx0, by0, _ = _feature_px(cam, (0.42 * sd, 0.28, 0.86))
            put(bx0, by0 - 0.5, 'B')
            bx1, by1, _ = _feature_px(cam, (0.62 * sd, 0.30, 0.74))
            if abs(int(bx1) - int(bx0)) >= 1:
                put(bx1, by1 - 0.5, 'B')
            else:
                put(bx0 + (1 if bx1 >= bx0 else -1), by0 - 0.5, 'B')
    # nose (shade pixel) + mouth (deep)
    nx_, ny_, nf = _feature_px(cam, (0.0, -0.30, 1.0))
    if nf > 0.2:
        put(nx_ + (1 if cam.f[0] > 0.2 else 0), ny_, tch('S', 'shade'))
    mx, my, mf = _feature_px(cam, (0.0, -0.62, 0.80))
    if mf > 0.1:
        put(mx, my + 1, tch('S', 'deep'))
        if mf > 0.45 and not side_view:
            put(mx - 1, my + 1, tch('S', 'deep'))
        elif side_view:
            put(mx + (-1 if cam.f[0] > 0 else 1), my + 1, tch('S', 'shade'))
    # ears
    for sd in (-1, 1):
        ex, ey, fac = _feature_px(cam, (sd, -0.08, -0.05))
        if fac > 0.05:
            put(ex, ey, tch('S', 'shade')); put(ex, ey + 1, tch('S', 'shade'))
    res = (c, np.where(m, t, -np.inf))
    _head_cache[key] = res
    return res


# ---------------------------------------------------------------- IK
def ik_leg(hip, ank, pole=(0.0, 0.0, 1.0), L1=None, L2=None):
    """two-bone leg IK: knee bends toward 'pole'. Returns (knee, ankle) (ankle pulled in if out of reach)."""
    L1 = L1 or L_THIGH; L2 = L2 or L_SHIN
    d = ank - hip
    L = float(np.linalg.norm(d))
    Lmax = (L1 + L2) * 0.995
    if L > Lmax:
        d = d * (Lmax / L); L = Lmax; ank = hip + d
    L = max(L, abs(L1 - L2) + 0.05)
    u = d / L
    a = (L1 * L1 + L * L - L2 * L2) / (2 * L)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    p = np.asarray(pole, float)
    n = p - u * (p @ u)
    if np.linalg.norm(n) < 1e-6:
        n = np.array([0.0, 0.0, 1.0]) - u * u[2]
    n = n / np.linalg.norm(n)
    knee = hip + u * a + n * h
    return knee, ank


def ik_arm(sh, hand, pole=(0.0, -1.0, -0.4)):
    return ik_leg(sh, hand, pole, L_UARM, L_FARM)


# ---------------------------------------------------------------- body primitives
def build(P, cam, ox, oy):
    """Skeleton + primitives in camera coords. Returns (prims, joints dict)."""
    f0, f1 = cam.f
    r0, r1 = cam.r

    def C(p):           # world (x, h, z) -> camera (a, h, D)
        x, h, z = p
        return np.array([z * f0 + x * r0, h, z * f1 + x * r1])

    def ank_y(a1, a2):
        return _sag(a1, P['lspread'])[1] * L_THIGH + _sag(a2, P['lspread'] * 0.5)[1] * L_SHIN

    def hand_y(a1, a2):
        return (_sag(P['torso'])[1] * (L_TORSO - 1.5) + _sag(a1, P['aspread'])[1] * L_UARM
                + _sag(a2, P['aspread'] * 0.5)[1] * L_FARM)
    head_low = _sag(P['torso'])[1] * L_TORSO + _sag(P['torso'] + P['head'])[1] * L_NECK - 3.0
    low = min(ank_y(P['fl'], P['fk']), ank_y(P['bl'], P['bk']), hand_y(P['fa'], P['fe']) + 0.2,
              hand_y(P['ba'], P['be']) + 0.2, head_low, -1.0)
    hip_h = P['hip'] if 'hip' in P else (P['ground'] if 'ground' in P else -low + 0.8)
    pelvis = np.array([P.get('px', 0.0), hip_h + P.get('air', 0.0) + P['lift'], P.get('dz', 0.0)])
    tv = _sag(P['torso'])
    fwd = _sag(P['torso'] + 90)
    lat = np.array([1.0, 0, 0])
    neck = pelvis + tv * L_TORSO
    shoulder_c = pelvis + tv * (L_TORSO - 1.4)
    hdir = _sag(P['torso'] + P['head'])
    head_c = neck + hdir * L_NECK

    prims = []
    Tc = np.array([C(lat) - C(np.zeros(3)), C(fwd) - C(np.zeros(3)), C(tv) - C(np.zeros(3))])   # torso axes (camera)

    def E(centre, radii, mat, grp, kind=None, axes=Tc, tb=0.0):
        prims.append(Prim(C(centre), axes, radii, mat, grp, kind, tb))

    # ---- torso: chest, belly, hips (shorts), shoulders, collar, neck
    E(pelvis + tv * 3.85 + fwd * 0.05, (2.55, 1.5, 1.95), 'J', G_TORSO, 'torso')
    E(pelvis + tv * 2.4, (1.85, 1.28, 1.5), 'J', G_TORSO, 'torso')
    E(pelvis + tv * 1.05, (2.0, 1.46, 0.45), 'J', G_TORSO, 'torso')      # hem (flat, wide)
    E(pelvis + tv * 0.4 + fwd * 0.04, (1.98, 1.4, 1.05), 'H', G_TORSO)    # shorts seat
    E(neck - tv * 0.15 + fwd * 0.15, (1.12, 0.92, 0.42), 'T', G_TORSO)    # collar
    for side in (1, -1):
        sh = shoulder_c + lat * (SHOULDER_W - 0.95) * side + tv * 0.35
        prims.append(sphere(C(sh), 1.12, 'U', G_TORSO))
    prims.extend(chain(C(neck - tv * 0.4), C(neck + hdir * 1.3), 0.78, 0.72, 'S', G_NECK))

    hands = {}
    elbows = {}
    feet = {}
    # ---- arms
    for side, (ka, ke) in ((1, ('fa', 'fe')), (-1, ('ba', 'be'))):
        base = shoulder_c + lat * SHOULDER_W * side
        if 'ika' in P and side in P['ika']:
            elbow, hand = ik_leg(base, np.asarray(P['ika'][side], float), P.get('apole', {}).get(side, (side * 0.6, -0.6, -0.5)), L_UARM, L_FARM)
            v1 = (elbow - base) / L_UARM
            v2 = (hand - elbow) / L_FARM
        else:
            v1 = _sag(P[ka], P['aspread'], side)
            elbow = base + v1 * L_UARM
            v2 = _sag(P[ke], P['aspread'] * 0.5, side)
            hand = elbow + v2 * L_FARM
        hands[side] = hand
        elbows[side] = elbow
        b, e, hnd = C(base), C(elbow), C(hand)
        prims.extend(chain(b, e, 0.78, 0.66, 'L', G_UARM[side]))
        prims.extend(chain(b, e, 1.02, 0.95, 'U', G_UARM[side], t0=0.0, t1=0.42))
        prims.extend(chain(b, e, 1.06, 1.04, 'A', G_UARM[side], n=2, t0=0.44, t1=0.56))   # armband (sleeve colour if none)
        prims.extend(chain(e, hnd, 0.66, 0.52, 'L', G_FARM[side], t1=0.8))
        prims.append(sphere(C(hand - v2 * 0.05), 0.68, 'N', G_FARM[side]))
    # ---- legs
    for side, (ka, kk, kf) in ((1, ('fl', 'fk', 'ffoot')), (-1, ('bl', 'bk', 'bfoot'))):
        base = pelvis + lat * HIP_W * side
        if 'ik' in P and side in P['ik']:
            knee, ank = ik_leg(base, np.asarray(P['ik'][side], float), P.get('pole', {}).get(side, (0.0, 0.0, 1.0)))
            v1 = (knee - base) / L_THIGH
            v2 = (ank - knee) / L_SHIN
        else:
            v1 = _sag(P[ka], P['lspread'], side)
            knee = base + v1 * L_THIGH
            v2 = _sag(P[kk], P['lspread'] * 0.5, side)
            ank = knee + v2 * L_SHIN
        if 'ik' in P and side in P['ik'] and kf not in P:
            footang = 90.0
        else:
            footang = P.get(kf, P[kk] - 90)
        fv = _sag(footang)
        if 'fyaw' in P and side in P['fyaw']:       # toe-out / turned foot (radians about the up axis)
            yw = P['fyaw'][side]
            fv = np.array([fv[2] * math.sin(yw), fv[1], fv[2] * math.cos(yw)])
        feet[side] = ank + fv * 1.1
        b, k, a = C(base), C(knee), C(ank)
        prims.extend(chain(b, k, 0.98, 0.78, 'S', G_THIGH[side]))
        prims.extend(chain(C(base + v1 * 0.15), k, 1.1, 1.08, 'H', G_THIGH[side], t0=0.0, t1=0.48))   # shorts leg
        prims.extend(chain(k, a, 0.76, 0.82, 'Q', G_SHIN[side], t1=0.38))
        prims.extend(chain(k, a, 0.84, 0.52, 'O', G_SHIN[side], t0=0.38, t1=1.0))
        prims.extend(chain(k, a, 0.9, 0.86, 'O', G_SHIN[side], n=2, t0=0.38, t1=0.46, tb=0.25))    # sock top fold
        # boot
        up = np.cross(fv, lat)
        Fa = np.array([C(lat) - C(np.zeros(3)), C(up) - C(np.zeros(3)), C(fv) - C(np.zeros(3))])
        E(ank + fv * 0.75 - v2 * 0.25, (0.76, 0.64, 1.5), 'F', G_BOOT[side], 'boot', axes=Fa)
        E(ank - v2 * 0.1 - fv * 0.15, (0.7, 0.7, 0.75), 'F', G_BOOT[side], 'boot', axes=Fa)
    J = dict(feet=feet, elbows=elbows, pelvis=pelvis, tv=tv, fwd=fwd, neck=neck, head_c=head_c, hands=hands, shoulder_c=shoulder_c, C=C)
    return prims, J


def shade_pixels(prims, idx, n, pts, J, cam):
    """-> chars + uv + isuv for every hit pixel."""
    H, W = idx.shape
    c = np.full((H, W), '.', dtype='<U1')
    uv = np.zeros((H, W, 2), np.uint8)
    isuv = np.zeros((H, W), bool)
    grp = np.zeros((H, W), int)
    back = np.zeros((H, W), bool)
    m = idx >= 0
    lam = n @ LIGHT3
    if SMOOTH_LIGHT and m.any():
        # smooth the lighting inside each (material, bone group) region (cropped to the actor bbox)
        ys_, xs_ = np.nonzero(m)
        y0, y1 = max(0, ys_.min() - 1), min(H, ys_.max() + 2)
        x0, x1 = max(0, xs_.min() - 1), min(W, xs_.max() + 2)
        sub_idx = idx[y0:y1, x0:x1]
        mats = np.array([ord(p.mat) * 1000 + p.grp for p in prims] + [-1])
        key = mats[sub_idx]                  # idx -1 -> last entry (-1)
        L0 = lam[y0:y1, x0:x1]
        sm = L0.copy()
        for kv in np.unique(key):
            if kv < 0:
                continue
            mk = (key == kv).astype(float)
            Lm = L0 * mk
            pad_L = np.pad(Lm, 1); pad_m = np.pad(mk, 1)
            hh, ww = mk.shape
            num = Lm * 2.0; den = mk * 2.0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx or dy:
                        num += pad_L[1 + dy:1 + dy + hh, 1 + dx:1 + dx + ww]
                        den += pad_m[1 + dy:1 + dy + hh, 1 + dx:1 + dx + ww]
            sel = mk > 0
            sm[sel] = num[sel] / den[sel]
        lam = lam.copy()
        lam[y0:y1, x0:x1] = sm
    C = J['C']
    pel = C(J['pelvis'])
    o = C(np.zeros(3))
    lat = C(np.array([1.0, 0, 0])) - o
    tv = C(J['tv']) - o
    fw = C(J['fwd']) - o
    for y, x in zip(*np.nonzero(m)):
        pr = prims[idx[y, x]]
        tone = r3.tone_for(lam[y, x], pr.tone_bias)
        ch = tch(pr.mat, tone)
        grp[y, x] = pr.grp
        if pr.kind == 'torso':
            rel = pts[y, x] - pel
            u = 0.5 + 0.5 * np.clip((rel @ lat) / 2.4, -1, 1)
            v = np.clip(((rel @ tv) - 0.6) / 5.0, 0, 1)
            uv[y, x] = (int(u * 255), int(v * 255))
            isuv[y, x] = True
            if (rel @ fw) < 0:
                uv[y, x, 0] = 255 - uv[y, x, 0]    # seen from behind: keep u = viewer-left -> right
                back[y, x] = True
            grp[y, x] = G_TORSO
        elif pr.kind == 'boot':
            # boot trim stripe along the side + darker sole
            q = (pts[y, x] - pr.c) @ pr.A.T / pr.r
            if q[1] < -0.55:
                ch = tch('F', 'deep') if tone != 'hi' else tch('F', 'shade')
            elif abs(q[1] + 0.05) < 0.2 and abs(q[0]) > 0.45 and -0.6 < q[2] < 0.55:
                ch = tch('G', 'mid' if tone != 'shade' else 'shade')
        c[y, x] = ch
    return c, uv, isuv, grp, back


def finish(c, t, grp, back_mask=None):
    """contact lines + selective outline. Modifies c in place, returns it."""
    H, W = c.shape
    smooth_silhouette(c, t, grp)
    despeckle_tones(c)
    filled = c != '.'
    # contact lines: farther pixel next to a much nearer pixel of another group -> deep tone
    line = np.zeros((H, W), bool)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        tn = np.full((H, W), -np.inf); gn = np.zeros((H, W), int)
        ys = slice(max(0, dy), H + min(0, dy)); yd = slice(max(0, -dy), H + min(0, -dy))
        xs = slice(max(0, dx), W + min(0, dx)); xd = slice(max(0, -dx), W + min(0, -dx))
        tn[yd, xd] = t[ys, xs]; gn[yd, xd] = grp[ys, xs]
        line |= filled & (gn != grp) & (gn > 0) & (tn > t + 0.85)
    for y, x in zip(*np.nonzero(line)):
        c[y, x] = deep_of(c[y, x])
    # rim light: shaded pixels on the right-hand silhouette edge catch a little back light
    if RIM:
        empty = c == '.'
        rgt = np.zeros((H, W), bool); rgt[:, :-1] = empty[:, 1:]
        cand = filled & rgt & ~line
        for y, x in zip(*np.nonzero(cand)):
            bt = TONE_OF.get(c[y, x])
            if bt and bt[1] == 'shade' and bt[0] not in ('B',):
                c[y, x] = tch(bt[0], 'mid')
    # outline (outside the silhouette)
    out = np.zeros((H, W), bool)
    out[1:, :] |= filled[:-1, :]; out[:-1, :] |= filled[1:, :]; out[:, 1:] |= filled[:, :-1]; out[:, :-1] |= filled[:, 1:]
    out &= ~filled
    # selective: edge pixels whose inner neighbour lies below/right (= lit top-left edge) take the deep tone
    for y, x in zip(*np.nonzero(out)):
        ch = 'K'
        inner = []
        if y + 1 < H and filled[y + 1, x]:
            inner.append(c[y + 1, x])
        if x + 1 < W and filled[y, x + 1]:
            inner.append(c[y, x + 1])
        below_only = not ((y > 0 and filled[y - 1, x]) or (x > 0 and filled[y, x - 1]))
        if inner and below_only and SELOUT:
            bt = TONE_OF.get(inner[0])
            if bt and bt[1] in ('hi', 'mid'):
                ch = deep_of(inner[0])
        c[y, x] = ch
    return c


# ---------------------------------------------------------------- full actor
def render(P, cam, hd_cam, rot, W, H, ox, oy, Layer):
    prims, J = build(P, cam, ox, oy)
    t, idx, n, pts = r3.cast(prims, W, H, ox, oy, S, cam.tilt)
    c, uv, isuv, grp, back = shade_pixels(prims, idx, n, pts, J, cam)
    # head stamp (integer centre so hair overlays line up exactly)
    hc = J['C'](J['head_c'])
    hx = int(round(ox + hc[0] * S)); hy = int(round(oy + (-hc[1] + cam.tilt * hc[2]) * S))
    hcs, hts = head_sprite(hd_cam)
    if rot:
        hcs, hts = np.rot90(hcs, -rot), np.rot90(hts, -rot)
    ys, xs = np.nonzero(hcs != '.')
    for y, x in zip(ys, xs):
        X, Y = hx - 20 + x, hy - 20 + y
        if 0 <= X < W and 0 <= Y < H:
            d = hts[y, x] + hc[2] + (50.0 if P.get('torso', 0) <= -60 else 0.0)   # lying on the back: keep the face visible
            if d > t[Y, X]:
                t[Y, X] = d; c[Y, X] = hcs[y, x]; grp[Y, X] = G_HEAD; isuv[Y, X] = False
    finish(c, t, grp)
    lay = Layer(W, H)
    lay.c = c; lay.uv = uv; lay.isuv = isuv & (c != '.')
    lay.depth = t
    lay.uvback = back

    def scr(p):
        q = J['C'](p)
        return (ox + q[0] * S, oy + (-q[1] + cam.tilt * q[2]) * S)
    J['feet_px'] = {k: scr(v) for k, v in J['feet'].items()}
    return lay, (hx, hy), J


def _n4(a, fillv):
    up = np.full_like(a, fillv); up[1:] = a[:-1]
    dn = np.full_like(a, fillv); dn[:-1] = a[1:]
    lf = np.full_like(a, fillv); lf[:, 1:] = a[:, :-1]
    rt = np.full_like(a, fillv); rt[:, :-1] = a[:, 1:]
    return up, dn, lf, rt


def smooth_silhouette(c, t, grp, passes=2):
    """remove 1px spurs and fill 1px notches so outlines run in clean steps"""
    for _ in range(passes):
        f = c != '.'
        up, dn, lf, rt = _n4(f, False)
        cnt = up.astype(int) + dn + lf + rt
        spur = f & (cnt <= 1)
        c[spur] = '.'; t[spur] = -np.inf
        f = c != '.'
        up, dn, lf, rt = _n4(f, False)
        cnt = up.astype(int) + dn + lf + rt
        notch = ~f & (cnt >= 3)
        cu, cd, cl, cr = _n4(c, '.')
        tu, td, tl, tr = _n4(t, -np.inf)
        gu, gd, gl, gr = _n4(grp, 0)
        for y, x in zip(*np.nonzero(notch)):
            # copy the nearest (by depth) neighbour
            best = max(((tu[y, x], cu[y, x], gu[y, x]), (td[y, x], cd[y, x], gd[y, x]),
                        (tl[y, x], cl[y, x], gl[y, x]), (tr[y, x], cr[y, x], gr[y, x])), key=lambda v: v[0])
            if best[1] != '.':
                c[y, x] = best[1]; t[y, x] = best[0]; grp[y, x] = best[2]


def despeckle_tones(c, passes=1):
    """single pixels whose 4 neighbours share one other (same-base) char take that char;
    then pixels where 3 of 4 neighbours agree on another tone of the same base (1px tone spurs)"""
    for _ in range(passes):
        cu, cd, cl, cr = _n4(c, '.')
        for y, x in zip(*np.nonzero(c != '.')):
            me = c[y, x]
            bt = TONE_OF.get(me)
            if not bt:
                continue
            nb = [cu[y, x], cd[y, x], cl[y, x], cr[y, x]]
            for cand in set(nb):
                if cand != me and nb.count(cand) >= 3:
                    b2 = TONE_OF.get(cand)
                    if b2 and b2[0] == bt[0] and bt[1] != 'deep':
                        c[y, x] = cand
                    break
        cu, cd, cl, cr = _n4(c, '.')
        same = (cu == cd) & (cd == cl) & (cl == cr) & (cu != '.') & (c != cu) & (c != '.')
        for y, x in zip(*np.nonzero(same)):
            a, b = TONE_OF.get(c[y, x]), TONE_OF.get(cu[y, x])
            if a and b and a[0] == b[0]:
                c[y, x] = cu[y, x]
