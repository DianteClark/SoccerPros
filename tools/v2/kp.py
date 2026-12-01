"""Key-pose DSL for v3.3 one-actor live moves.

A key is K(ms, **kw):
  t, h            torso lean (+ forward), head (relative; - = look up)
  hip             pelvis height (clamped so planted feet reach); air = extra lift (jumps)
  R, L            ankle targets in MOVE-WORLD units (x = right of the start facing, y = height above the
                  planted ankle height, z = forward). Planted feet (y < 0.3) are solved per direction so the
                  foot pixel stays exactly where it was (no sliding), even while the body turns or moves.
  rp, lp          foot pitch (deg, + = toe down / heel up, - = toe up)
  fa fe ba be     right/left arm angles (as base_anims: 180 = down, < 180 forward); asp = arm spread
  hR, hL          hand targets (body-local, IK) - overrides the angles of that arm
  bx, bz, tr      body position (move-world units) and turn (45-degree steps, + = clockwise on screen)
  n               in-betweens generated toward the NEXT key (eased); fx = effect tuples; ball = scene ball
Feet are 'R' = the right foot (side +1), 'L' = left (side -1).
"""
import math
import numpy as np
from v2 import Cam, DIRS, S as PXU, TILT
from moves16 import ground_vec, ANK, BALL

REACH = 5.6


class K(dict):
    def __init__(self, ms, **kw):
        super().__init__(kw)
        self.ms = ms


DEF = dict(px=0.0, t=4, h=0, hip=5.15, air=0.0, R=(0.9, 0, 0.2), L=(-0.9, 0, -0.2), rp=0.0, lp=0.0,
           fa=176, fe=166, ba=184, be=194, asp=14, bx=0.0, bz=0.0, tr=0)
NUM = ('px', 't', 'h', 'hip', 'air', 'rp', 'lp', 'fa', 'fe', 'ba', 'be', 'asp', 'bx', 'bz', 'ry', 'ly')
VEC = ('R', 'L', 'hR', 'hL')


def ease(t):
    return t * t * (3 - 2 * t)


def full(k, prev=None):
    """fill missing values from the previous key (so keys only list what changes)."""
    base = dict(DEF) if prev is None else dict(prev)
    for kk in ('fx', 'ball', 'n', 'hR', 'hL', 'held'):
        base.pop(kk, None)
    base.update(k)
    return base


def lerp(a, b, t):
    out = dict(a)
    for k in NUM:
        if k in a and k in b:
            out[k] = a[k] + (b[k] - a[k]) * t
    for k in VEC:
        if k in a and k in b:
            out[k] = tuple(np.array(a[k], float) + (np.array(b[k], float) - np.array(a[k], float)) * t)
        elif k in a and k not in b:
            out.pop(k, None) if t > 0.5 else None
    # swing feet arc up a little between two planted spots that are far apart
    for k in ('R', 'L'):
        pa, pb = np.array(a[k], float), np.array(b[k], float)
        dist = math.hypot(pb[0] - pa[0], pb[2] - pa[2])
        if dist > 0.8 and pa[1] < 0.3 and pb[1] < 0.3:
            q = list(out[k]); q[1] = max(q[1], math.sin(math.pi * t) * min(1.6, 0.35 + dist * 0.3)); out[k] = tuple(q)
    out['tr'] = a['tr'] if t < 0.5 else b['tr']
    return out


def expand(keys):
    """keys -> [(fullpose, ms, extras)] with eased in-betweens."""
    fulls = []
    prev = None
    for k in keys:
        f = full(k, prev)
        fulls.append((f, k.ms, k))
        prev = f
    out = []
    for i, (f, ms, k) in enumerate(fulls):
        n = k.get('n', 0)
        if n and i + 1 < len(fulls):
            nxt = fulls[i + 1][0]
            each = max(30, int(round(ms / (n + 1) / 10.0)) * 10)
            out.append((f, each, k))
            for j in range(1, n + 1):
                out.append((lerp(f, nxt, ease(j / (n + 1))), each, {'fx': k.get('tfx', ())}))
        else:
            out.append((f, ms, k))
    return out


def _screen_of_world(d, x, z):
    from scene import cam0, P, CX, CY
    X, Y, _ = P(cam0(d), x, 0, z)
    return np.array([X - CX, Y - CY - 0.5])


def to_body(f, d, side):
    """world ankle target -> body-local IK target for this direction."""
    wx, wy, wz = f['R' if side > 0 else 'L']
    tr = int(round(f['tr']))
    dd = DIRS[(DIRS.index(d) + tr) % 8]
    rel = _screen_of_world(d, wx, wz) - _screen_of_world(d, f['bx'], f['bz'])
    g = ground_vec(dd, rel)
    return np.array([g[0], ANK + wy, g[2]])


def make_pose(f, d):
    ik = {1: to_body(f, d, 1), -1: to_body(f, d, -1)}
    pitch = {1: f['rp'], -1: f['lp']}
    for side in (1, -1):
        a = math.radians(max(0.0, pitch[side]))
        if pitch[side] > 0 and (f['R' if side > 0 else 'L'][1] < 0.3):
            ik[side] = ik[side] + np.array([0.0, BALL * math.sin(a), -BALL * (1 - math.cos(a))])
    hip = f['hip']
    for side in (1, -1):
        p = ik[side]
        if f['R' if side > 0 else 'L'][1] < 0.3:
            dx = p[0] - 1.5 * side
            hip = min(hip, p[1] + math.sqrt(max(0.2, REACH ** 2 - dx * dx - p[2] ** 2)))
    pose = dict(torso=f['t'], head=f['h'], fa=f['fa'], fe=f['fe'], ba=f['ba'], be=f['be'], aspread=f['asp'],
                fl=180, fk=180, bl=180, bk=180, lspread=4, hip=hip, px=f['px'], air=f['air'], ik=ik,
                ffoot=90 + f['rp'], bfoot=90 + f['lp'], pole={1: (0.3, 0, 1), -1: (-0.3, 0, 1)})
    if 'ry' in f or 'ly' in f:
        pose['fyaw'] = {1: math.radians(f.get('ry', 0)), -1: math.radians(f.get('ly', 0))}
    ika = {}
    lift = hip + f['air'] - 5.1           # hand targets are authored for a standing hip (5.1): follow the body
    if f.get('hR') is not None:
        ika[1] = np.array(f['hR'], float) + np.array([0.0, lift, 0.0])
    if f.get('hL') is not None:
        ika[-1] = np.array(f['hL'], float) + np.array([0.0, lift, 0.0])
    if ika:
        pose['ika'] = ika
    if f.get('held'):
        pose['ball'] = f['held']
    return pose


def move(keys, role=None):
    def fn(d):
        out = []
        for f, ms, k in expand(keys):
            body = (make_pose(f, d), int(round(f['tr'])), f['bx'], f['bz']) + ((role,) if role else ())
            parts = dict(body=[body], nosmear=True)
            if k.get('fx'):
                parts['fx'] = list(k['fx'])
            if k.get('ball') is not None:
                parts['ball'] = k['ball']
            out.append((parts, ms))
        return out
    return fn


def mirror_keys(keys):
    """left/right mirror of a key list: x -> -x, R <-> L feet, right <-> left arm, turns negated."""
    out = []
    swap = {'R': 'L', 'L': 'R', 'rp': 'lp', 'lp': 'rp', 'ry': 'ly', 'ly': 'ry', 'hR': 'hL', 'hL': 'hR',
            'fa': 'ba', 'ba': 'fa', 'fe': 'be', 'be': 'fe'}
    for k in keys:
        nk = {}
        for key, v in k.items():
            nkey = swap.get(key, key)
            if key in ('R', 'L', 'hR', 'hL'):
                v = (-v[0], v[1], v[2])
            elif key in ('px', 'bx'):
                v = -v
            elif key in ('ry', 'ly'):
                v = -v
            elif key == 'tr':
                v = -v
            elif key in ('fx', 'tfx'):
                v = tuple((f[0], -f[1]) + tuple(f[2:]) if f[0] in ('burst3', 'dust', 'lines') else f for f in v)
                v = tuple(f if f[0] != 'lines' else (f[0], f[1], f[2], f[3], -f[4], f[5]) for f in v)
            nk[nkey] = v
        # keep defaults symmetric: if only one side was given, the other side keeps its own default
        out.append(K(k.ms, **nk))
    return out
