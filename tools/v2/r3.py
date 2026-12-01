"""SoccerPros v3 body renderer: ray-cast 3D primitives -> crisp pixel art.

Every body part is a set of ellipsoids (tapered limbs = chains of spheres) placed on the
same skeleton as v2 (so every animation keeps working). For each pixel we cast the
camera ray (same oblique 3/4 projection as v2), keep the nearest hit, and get:
  material slot, 3D normal, depth, bone group, jersey UV.
Then: 3-tone shading + highlight (screen-fixed light), contact lines where a nearer part
overlaps a farther one (deep tone of the farther part), and a selective outline (deep
tone on the lit top/left edge, dark outline on the rest of the silhouette).

Slot chars: every recolourable slot has 4 tones: hi, mid (UPPER), shade (lower), deep.
See TONE / tch() and v2.SLOTS.
"""
import math
import numpy as np

# camera-space light: (a = screen right, h = up, D = toward camera)
LIGHT3 = np.array([-0.5, 0.72, 0.72])
LIGHT3 = LIGHT3 / np.linalg.norm(LIGHT3)

TONES = ('hi', 'mid', 'shade', 'deep')
BASES = 'SJTUALNHQOFGCXB'            # recolourable bases (B = brow, G = boot trim)
_TCH = {}
for i, b in enumerate(BASES):
    _TCH[(b, 'mid')] = b
    _TCH[(b, 'shade')] = b.lower()
    _TCH[(b, 'hi')] = chr(0xE000 + i * 4)
    _TCH[(b, 'deep')] = chr(0xE001 + i * 4)
TONE_OF = {v: k for k, v in _TCH.items()}      # char -> (base, tone)


def tch(base, tone):
    return _TCH[(base, tone)]


def deep_of(ch):
    bt = TONE_OF.get(ch)
    if bt is None:
        return 'K'
    return _TCH[(bt[0], 'deep')]


def shade_of(ch):
    bt = TONE_OF.get(ch)
    if bt is None:
        return ch
    return _TCH[(bt[0], 'shade')]


# ---------------------------------------------------------------- primitives
class Prim:
    __slots__ = ('c', 'A', 'r', 'mat', 'grp', 'kind', 'tone_bias')

    def __init__(self, c, A, r, mat, grp, kind=None, tone_bias=0.0):
        self.c = np.asarray(c, float)
        self.A = np.asarray(A, float)       # rows = local axes (unit vectors, camera space)
        self.r = np.asarray(r, float)
        self.mat, self.grp, self.kind, self.tone_bias = mat, grp, kind, tone_bias


def frame_from(along, side_hint):
    """orthonormal rows (lateral, forward, along) with 'along' exact."""
    a = np.asarray(along, float)
    a = a / (np.linalg.norm(a) or 1)
    s = np.asarray(side_hint, float)
    s = s - a * (s @ a)
    if np.linalg.norm(s) < 1e-4:
        s = np.array([1.0, 0, 0]) - a * a[0]
        if np.linalg.norm(s) < 1e-4:
            s = np.array([0, 0, 1.0]) - a * a[2]
    s = s / np.linalg.norm(s)
    f = np.cross(a, s)
    return np.array([s, f, a])


def sphere(c, r, mat, grp, kind=None, tb=0.0):
    return Prim(c, np.eye(3), (r, r, r), mat, grp, kind, tb)


SMOOTH_CHAINS = False     # portraits: one bone-aligned ellipsoid per segment instead of sphere chains


def chain(p0, p1, r0, r1, mat, grp, n=None, kind=None, tb=0.0, t0=0.0, t1=1.0):
    """tapered capsule as a chain of spheres (from fraction t0 to t1 of p0->p1)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    if SMOOTH_CHAINS:
        a, b = p0 + (p1 - p0) * t0, p0 + (p1 - p0) * t1
        L = np.linalg.norm(b - a)
        r = (r0 + r1) / 2
        A = frame_from(b - a if L > 1e-6 else np.array([0, 1.0, 0]), np.array([1.0, 0, 0]))
        return [Prim((a + b) / 2, A, (r, r, L / 2 + r * 0.55), mat, grp, kind, tb),
                sphere(a, r0 * 0.97, mat, grp, kind, tb), sphere(b, r1 * 0.97, mat, grp, kind, tb)]
    L = np.linalg.norm(p1 - p0)
    if n is None:
        n = max(2, int(math.ceil(L * (t1 - t0) / (0.45 * min(r0, r1) + 1e-6))) + 1)
    out = []
    for k in range(n):
        t = t0 + (t1 - t0) * k / (n - 1)
        out.append(sphere(p0 + (p1 - p0) * t, r0 + (r1 - r0) * (t - t0) / max(1e-6, t1 - t0), mat, grp, kind, tb))
    return out


# ---------------------------------------------------------------- ray casting
def cast(prims, W, H, ox, oy, S, tilt, bbox=None):
    """Returns buffers over the full W x H canvas: t (depth, -inf empty), idx (prim index), n (normal), p (hit)."""
    tbuf = np.full((H, W), -np.inf)
    ibuf = np.full((H, W), -1, int)
    nbuf = np.zeros((H, W, 3))
    pbuf = np.zeros((H, W, 3))
    v = np.array([0.0, tilt, 1.0])
    _e = np.seterr(all='ignore')
    for k, pr in enumerate(prims):
        rmax = pr.r.max()
        cx = ox + pr.c[0] * S
        cy = oy + (-pr.c[1] + tilt * pr.c[2]) * S
        ext = rmax * S * (1 + tilt) + 1
        x0, x1 = max(0, int(cx - rmax * S - 1)), min(W, int(cx + rmax * S + 2))
        y0, y1 = max(0, int(cy - ext)), min(H, int(cy + ext + 1))
        if x0 >= x1 or y0 >= y1:
            continue
        xs = (np.arange(x0, x1) + 0.5 - ox) / S
        ys = (np.arange(y0, y1) + 0.5 - oy) / S
        X, Y = np.meshgrid(xs, ys)
        # ray origin at t=0: (a=X, h=-Y, D=0)
        o = np.stack([X - pr.c[0], -Y - pr.c[1], np.zeros_like(X) - pr.c[2]], -1)
        ol = (o @ pr.A.T) / pr.r
        vl = (pr.A @ v) / pr.r
        a = vl @ vl
        b = 2 * (ol @ vl)
        cc = (ol * ol).sum(-1) - 1
        disc = b * b - 4 * a * cc
        hit = disc >= 0
        if not hit.any():
            continue
        t = np.where(hit, (-b + np.sqrt(np.maximum(disc, 0))) / (2 * a), -np.inf)
        sub = tbuf[y0:y1, x0:x1]
        better = t > sub
        if not better.any():
            continue
        q = ol + t[..., None] * vl
        nl = q / pr.r
        nw = nl @ pr.A
        nw /= np.linalg.norm(nw, axis=-1, keepdims=True) + 1e-9
        pw = o + pr.c + t[..., None] * v
        sub[better] = t[better]
        ibuf[y0:y1, x0:x1][better] = k
        nbuf[y0:y1, x0:x1][better] = nw[better]
        pbuf[y0:y1, x0:x1][better] = pw[better]
    np.seterr(**_e)
    return tbuf, ibuf, nbuf, pbuf


def tone_for(lam, bias=0.0):
    lam = lam + bias
    if lam > 0.80:
        return 'hi'
    if lam > 0.18:
        return 'mid'
    return 'shade'


def smooth_by_key(lam, key):
    """3x3 average of lam inside regions of equal key (key < 0 = empty). Returns a new array."""
    m = key >= 0
    if not m.any():
        return lam
    ys, xs = np.nonzero(m)
    H, W = lam.shape
    y0, y1 = max(0, ys.min() - 1), min(H, ys.max() + 2)
    x0, x1 = max(0, xs.min() - 1), min(W, xs.max() + 2)
    K = key[y0:y1, x0:x1]; L0 = lam[y0:y1, x0:x1]
    sm = L0.copy()
    hh, ww = K.shape
    for kv in np.unique(K):
        if kv < 0:
            continue
        mk = (K == kv).astype(float)
        Lm = np.where(mk > 0, L0, 0.0)
        pL, pm = np.pad(Lm, 1), np.pad(mk, 1)
        num, den = Lm * 2.0, mk * 2.0
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx or dy:
                    num += pL[1 + dy:1 + dy + hh, 1 + dx:1 + dx + ww]
                    den += pm[1 + dy:1 + dy + hh, 1 + dx:1 + dx + ww]
        sel = mk > 0
        sm[sel] = num[sel] / den[sel]
    out = lam.copy()
    out[y0:y1, x0:x1] = sm
    return out
