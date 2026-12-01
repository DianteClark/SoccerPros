"""8-direction version of the rig for the 16x24 base set.

Poses use the same angle convention as rig.py (sagittal plane: 0 up, 90 forward,
180 down, 270 back), plus optional sideways spread for arms/legs. The skeleton is
projected for a facing direction; heads are stamped from the pack's own pixel art.
"""
import math
import numpy as np
from rig import Layer, seg, outline, PAL

DIRS = ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE']
TILT = 0.38           # how much depth (toward camera) pushes things down-screen

L_TORSO, L_HEAD = 5.6, 3.3
L_UARM, L_FARM = 2.6, 2.4
L_THIGH, L_SHIN, L_FOOT = 2.9, 2.7, 2.2
SHOULDER_W, HIP_W = 3.4, 1.5

# heads copied from the pack (6x7, outline included); W/SW/NW are mirrors
_H = {
    'E':  [".KKKK.", "KKKKKK", "KKKKSK", "KKKSSK", "KKSSSK", "KKSSSK", "KSSSSK"],
    'SE': [".KKKK.", "KKKKKK", "KKKKKK", "KKSSSK", "KSSSSK", "KSSSSK", "KKSSSK"],
    'S':  [".KKKK.", "KKKKKK", "KKKKKK", "KSKKSK", "KSSSSK", "KSSSSK", "KSSSSK"],
    'N':  [".KKKK.", "KKKKKK", "KKKKKK", "KKKKKK", "KKKKKK", "KSKKSK", "KSSSSK"],
    'NE': [".KKKK.", "KKKKKK", "KKKKKK", "KKKKSK", "KKKKSK", "KSKKSK", "KKSSSK"],
}
for a, b in (('W', 'E'), ('SW', 'SE'), ('NW', 'NE')):
    _H[a] = [r[::-1] for r in _H[b]]
HEADS = {k: np.array([list(r) for r in v]) for k, v in _H.items()}
BALL5 = ['.KKK.', 'KWWKK', 'KWWWK', 'KKWWK', '.KKK.']
BALL_STYLE = 8        # 8 = the pack's 8x8 ball (chosen), 5 = small held ball
BALL8 = None


def _ball8():
    global BALL8
    if BALL8 is None:
        from PIL import Image
        im = Image.open('/home/claude/pack/NES Asset Pack Soccer Files/Ball_Icons.png').convert('RGBA')
        BALL8 = [''.join(('.' if im.getpixel((8 + x, 8 + y))[3] == 0 else
                          'W' if im.getpixel((8 + x, 8 + y))[:3] == (255, 255, 255) else 'K')
                         for x in range(8)) for y in range(8)]
    return BALL8


def _sag(a, spread=0.0, side=1):
    r, s = math.radians(a), math.radians(spread)
    c = math.cos(s)
    return np.array([side * math.sin(s), math.cos(r) * c, math.sin(r) * c])  # x(lat), y(up), z(fwd)


class Cam:
    def __init__(self, d):
        a = DIRS.index(d) * 45
        a = a + 22 * math.cos(math.radians(a))      # pack-style cheat: side views turn toward camera
        phi = math.radians(a)
        self.f = np.array([math.cos(phi), math.sin(phi)])           # forward in (X, D)
        self.r = np.array([math.cos(phi + math.pi / 2), math.sin(phi + math.pi / 2)])
        self.d = d

    def proj(self, p, ox, oy):
        x, y, z = p
        X = z * self.f[0] + x * self.r[0]
        D = z * self.f[1] + x * self.r[1]
        return (ox + X, oy - y + D * self.tilt), D


def render(pose, d, w=16, h=24, shirt='B', foot_y=22):
    P = dict(torso=0, head=0, fa=175, fe=170, ba=185, be=190,
             fl=178, fk=182, bl=182, bk=178, aspread=14, lspread=4, lift=0.0, ox=None)
    P.update(pose)
    cam = Cam(d)
    if 'ground' in P:   # lying/sitting: steeper ground projection so bodies along depth aren't squashed
        cam.tilt = TILT + 0.12 * abs(math.sin(math.radians(P['torso'])))
    else:
        cam.tilt = TILT
    ox = (w / 2) if P['ox'] is None else P['ox']
    # standing hip height so feet touch foot_y
    # auto-ground: lowest ankle sits on the floor unless 'air' lifts the body
    def ank_y(a1, a2):
        return (_sag(a1, P['lspread'])[1] * L_THIGH + _sag(a2, P['lspread'] * 0.5)[1] * L_SHIN)
    def hand_y(a1, a2):
        return (_sag(P['torso'])[1] * (L_TORSO - 1.5) + _sag(a1, P['aspread'])[1] * L_UARM
                + _sag(a2, P['aspread'] * 0.5)[1] * L_FARM)
    head_low = (_sag(P['torso'])[1] * L_TORSO + _sag(P['torso'] + P['head'])[1] * L_HEAD - 3.0)
    low = min(ank_y(P['fl'], P['fk']) - 0.0, ank_y(P['bl'], P['bk']) - 0.0,
              hand_y(P['fa'], P['fe']) + 0.2, hand_y(P['ba'], P['be']) + 0.2, head_low, -1.0)
    hip_h = -low + 0.8
    if 'ground' in P:          # explicit pelvis height (sitting / lying poses)
        hip_h = P['ground']
    oy = foot_y + 0.5 + P.get('dy', 0.0)
    pelvis = np.array([0.0, hip_h + P.get('air', 0.0) + P['lift'], P.get('dz', 0.0)])
    tv = _sag(P['torso'])
    neck = pelvis + tv * L_TORSO
    shoulder_c = pelvis + tv * (L_TORSO - 1.5)
    head_c = neck + _sag(P['torso'] + P['head']) * L_HEAD

    parts = []   # (depth, layer)

    def P2(p):
        return cam.proj(p, ox, oy)

    def limb(base, a1, a2, l1, l2, side, spread, sleeve, foot=None):
        lay = Layer(w, h)
        v1 = _sag(a1, spread, side)
        k = base + v1 * l1
        v2 = _sag(a2, spread * 0.5, side)
        e = k + v2 * l2
        (b2, db), (k2, dk), (e2, de) = P2(base), P2(k), P2(e)
        if foot is not None:   # boot first, so a foot pointing at the camera can't hide the shin
            fv = _sag(foot)
            t2, _ = P2(e + fv * L_FOOT)
            h2, _ = P2(e - fv * 0.5)
            seg(lay, h2, t2, 2.2, 'K')
            ft2 = t2
        seg(lay, b2, k2, 2, 'S')
        seg(lay, k2, e2, 2, 'S')
        if sleeve:
            s2, _ = P2(base + v1 * 1.2)
            seg(lay, b2, s2, 2.6, shirt)
        else:   # shorts
            s2, _ = P2(base + v1 * 1.8)
            seg(lay, b2, s2, 2.8, shirt)
        if foot is not None:   # heel/sole row: the boot always shows under the shin
            sole = (e2[0], e2[1] + 0.9)
            seg(lay, (sole[0] - 0.9, sole[1]), (sole[0] + 0.9, sole[1]), 1.0, 'K')
        outline(lay)
        return (db + dk + de) / 3, lay

    lat = np.array([1.0, 0, 0])
    # side +1 = character's right
    for side, (a, e) in ((1, ('fa', 'fe')), (-1, ('ba', 'be'))):
        base = shoulder_c + lat * SHOULDER_W * side
        parts.append(limb(base, P[a], P[e], L_UARM, L_FARM, side, P['aspread'], True))
    for side, (a, k, ft) in ((1, ('fl', 'fk', 'ffoot')), (-1, ('bl', 'bk', 'bfoot'))):
        base = pelvis + lat * HIP_W * side
        foot = P.get(ft, P[k] - 90)
        parts.append(limb(base, P[a], P[k], L_THIGH, L_SHIN, side, P['lspread'], False, foot))

    # torso: width depends on how square-on it is
    tor = Layer(w, h)
    tw = 6 * cam.r[0] ** 2 + 5 * cam.f[0] ** 2
    (p0, dp), (n2, dn) = P2(pelvis + tv * 0.5), P2(neck)
    seg(tor, p0, n2, tw, shirt)
    belt_a, _ = P2(pelvis + tv * 0.2)
    belt_b, _ = P2(pelvis + tv * 1.1)
    seg(tor, belt_a, belt_b, tw, 'K')
    sh_a, _ = P2(pelvis - tv * 1.3)
    seg(tor, sh_a, belt_a, tw, shirt)
    outline(tor)
    parts.append(((dp + dn) / 2, tor))

    # head stamp (rotated 90 when lying down)
    hd = Layer(w, h)
    stamp = HEADS[d]
    ang = (P['torso'] + P['head']) % 360
    if P['torso'] <= -60 and 'N' in d:
        # flat on the back with the head toward the camera: show the face upside-down
        stamp = np.rot90(HEADS['S'], 2)
    elif P['torso'] <= -60 and d in ('S',):
        stamp = HEADS['S']
    elif 135 <= ang <= 225:
        stamp = np.rot90(stamp, 2)
    elif 45 < ang < 135:
        stamp = np.rot90(stamp, -1) if cam.f[0] >= 0 else np.rot90(stamp, 1)
    elif 225 < ang < 315:
        stamp = np.rot90(stamp, 1) if cam.f[0] >= 0 else np.rot90(stamp, -1)
    (hx, hy), dh = P2(head_c)
    sh, sw = stamp.shape
    y0, x0 = int(round(hy - sh / 2)), int(round(hx - sw / 2))
    for j in range(sh):
        for i in range(sw):
            if stamp[j, i] != '.':
                hd.put(x0 + i, y0 + j, stamp[j, i])
    # facing camera: head is in front of the torso; facing away: behind
    parts.append(((dp + dn) / 2 + 0.05, hd))

    # optional small ball: 'hands' (between both hands), 'chest', or (x, height, z) local coords
    if P.get('ball') is not None:
        def hand(a1, a2, side):
            base = shoulder_c + lat * SHOULDER_W * side
            return base + _sag(a1, P['aspread'], side) * L_UARM + _sag(a2, P['aspread'] * 0.5, side) * L_FARM
        b = P['ball']
        if b == 'hands':
            bp = (hand(P['fa'], P['fe'], 1) + hand(P['ba'], P['be'], -1)) / 2
        elif b == 'fhand':
            bp = hand(P['fa'], P['fe'], 1)
        elif b == 'chest':
            bp = shoulder_c - tv * 1.5 + _sag(P['torso'] + 90) * 2.2
        else:
            bp = np.array([b[0], b[1], b[2]], dtype=float)   # (lateral, height above ground, forward)
        bl = Layer(w, h)
        if isinstance(b, str):
            (bx, by), dbl = P2(bp)
            dbl += 0.4  # just in front of the hands; still hidden by the body when facing away
        else:
            (bx, by), dbl = P2(bp)
        spr = BALL5 if BALL_STYLE == 5 else _ball8()
        r = len(spr) / 2
        if BALL_STYLE == 8 and not isinstance(b, str):
            (bx, by), _ = P2(bp + np.array([0, 1.5, 0]))   # bigger ball sits higher off the grass
        for j, row in enumerate(spr):
            for i, ch in enumerate(row):
                if ch != '.':
                    bl.put(int(round(bx - r)) + i, int(round(by - r)) + j, ch)
        parts.append((dbl, bl))

    parts.sort(key=lambda t: t[0])
    out = Layer(w, h)
    for _, lay in parts:
        m = lay.c != '.'
        out.c[m] = lay.c[m]
    return out
