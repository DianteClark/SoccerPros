"""Procedural hairstyles v3 (ray-cast 3D hair on the v3 head) + accessories.

Every style is a 3D description in head-local units (right, up, forward; head radii
body3.HEAD_R), rendered for all 8 facing directions, so it turns consistently.
Pieces:
  shell  - an ellipsoid around the skull, clipped by a hairline (front/side/back),
           textured with strand clumps / curls / rows / waves and a lit 'halo' highlight
  tufts  - chains of spheres: spikes, fringe locks, quiffs, ponytails, braids, dreads, buns...
Each style/direction gives two sprites (40x48, head centre at (20, 20)):
  back  - drawn BEFORE the body (hair hanging behind the neck/shoulders)
  front - drawn AFTER the body
Slots: hair C (4 tones: hi, mid, shade, deep), outline K. Accessories use X (headband slot)
and their own 4 tones.
"""
import math
import numpy as np
import r3
from r3 import tch, sphere, Prim, LIGHT3
from v2 import Cam, DIRS, Layer
import body3
from body3 import HEAD_R, TILT, S

W, H, CX, CY = 40, 48, 20, 20
_HEADFN = None


def configure(w, h, cx, cy, scale, tilt, head_fn):
    """switch the hair renderer to another canvas/scale (portraits). head_fn(cam) -> (mask HxW, depth HxW)"""
    global W, H, CX, CY, S, TILT, _HEADFN
    W, H, CX, CY, S, TILT, _HEADFN = w, h, cx, cy, scale, tilt, head_fn
    _head_mask.clear()


def _cam(d):
    return Cam(d) if isinstance(d, str) else d
HR = np.array(HEAD_R)            # (right, up, forward)


def _h(i, j=0, k=0):
    return (((i * 73856093) ^ (j * 19349663) ^ (k * 83492791)) % 10007) / 10007.0


# ---------------------------------------------------------------- style description
def S_(name, hl=(0.45, 0.05, -0.5), vol=1.08, tex='straight', **kw):
    d = dict(name=name, hl=hl, vol=vol, tex=tex)
    d.update(kw)
    return d


# tuft kinds (all in head-local units/directions):
#   ('spikes', n, length, radius, spread)    spikes radiating from the crown
#   ('lock', (b, c, a), (db, dc, da), length, r0, r1, sag)   one curved lock / strand
#   ('ball', (b, c, a), radius)               bun / puff / quiff mass (on the shell)
#   ('tail', (b, c, a), length, r0, r1, sag, braid)   ponytail / braid hanging down
#   ('dreads', n, length, radius)             dreads all round, hanging
#   ('fringe', n, length, sweep)              fringe locks over the forehead
#   ('curls', n, radius, vol)                 bumpy curls on the shell surface
#   ('long', length, width)                   long hair curtain behind + framing locks
STYLES = [
    S_('bald', none=True),
    S_('buzz', (0.5, 0.08, -0.45), 1.02, 'buzz'),
    S_('crew', (0.48, 0.04, -0.5), 1.07, 'straight', tufts=[('fringe', 5, 0.7, 0.0)]),
    S_('short_side_part', (0.42, 0.0, -0.55), 1.09, 'straight', part=0.55, tufts=[('fringe', 4, 1.0, 0.8)]),
    S_('short_middle_part', (0.42, 0.0, -0.55), 1.09, 'straight', part=0.0, tufts=[('fringe', 4, 1.0, 0.0)]),
    S_('textured_crop', (0.3, 0.02, -0.5), 1.08, 'spiky', tufts=[('fringe', 6, 1.2, 0.2), ('spikes', 9, 0.9, 0.5, 0.7)]),
    S_('spiky', (0.42, 0.02, -0.5), 1.08, 'spiky', tufts=[('spikes', 14, 1.9, 0.62, 0.95)]),
    S_('quiff', (0.45, 0.06, -0.5), 1.07, 'slick', tufts=[('lock', (0.0, 0.72, 0.7), (0.0, 0.7, 0.7), 0.9, 1.05, 0.85, -0.25)]),
    S_('pompadour', (0.45, 0.06, -0.5), 1.08, 'slick', tufts=[('lock', (0.0, 0.62, 0.8), (0.0, 0.8, 0.6), 1.1, 1.35, 1.1, -0.3), ('ball', (0.0, 0.95, 0.1), 1.25)]),
    S_('slick_back', (0.48, 0.02, -0.6), 1.05, 'slick'),
    S_('undercut', (0.45, 0.48, -0.1), 1.12, 'slick', tufts=[('ball', (0.0, 0.78, 0.4), 1.05)]),
    S_('fade_top', (0.45, 0.5, 0.2), 1.14, 'curly', fade=True),
    S_('flat_top', (0.46, 0.3, -0.25), 1.04, 'buzz', flat=0.62, tufts=[('ball', (0.0, 0.85, 0.0), 1.5)], flat_tuft=True),
    S_('mohawk', (0.4, 0.4, -0.5), 1.0, 'spiky', mohawk=0.3, tufts=[('spikes', 7, 2.0, 0.66, 0.0)]),
    S_('faux_hawk', (0.44, 0.38, -0.3), 1.06, 'spiky', mohawk=0.48, tufts=[('spikes', 6, 1.3, 0.62, 0.15)]),
    S_('bowl', (0.12, -0.12, -0.35), 1.12, 'straight', fringe_c=0.3),
    S_('curtains', (0.2, -0.2, -0.55), 1.1, 'straight', part=0.0, tufts=[('lock', (0.25, 0.55, 0.85), (0.3, -0.9, 0.2), 1.5, 0.62, 0.4, 0.0),
                                                                         ('lock', (-0.25, 0.55, 0.85), (-0.3, -0.9, 0.2), 1.5, 0.62, 0.4, 0.0)]),
    S_('emo_fringe', (0.05, -0.25, -0.6), 1.12, 'straight', fringe_c=0.05, sweep=1, tufts=[('fringe', 5, 2.0, 1.2)]),
    S_('messy_medium', (0.22, -0.3, -0.75), 1.16, 'spiky', tufts=[('fringe', 6, 1.4, 0.3), ('spikes', 10, 1.0, 0.55, 0.9)]),
    S_('shaggy', (0.3, -0.45, -0.9), 1.15, 'spiky', tufts=[('fringe', 7, 1.1, 0.0), ('long', 2.4, 0.9)]),
    S_('curly_short', (0.4, -0.02, -0.5), 1.1, 'curly', tufts=[('curls', 22, 0.62, 1.08)]),
    S_('curly_top', (0.42, 0.38, -0.1), 1.12, 'curly', fade=True, tufts=[('curls', 18, 0.72, 1.16)]),
    S_('afro', (0.48, -0.25, -0.6), 1.38, 'curly', lift=0.1, tufts=[('curls', 30, 0.85, 1.4)]),
    S_('big_afro', (0.45, -0.35, -0.7), 1.58, 'curly', lift=0.16, tufts=[('curls', 40, 0.95, 1.62)]),
    S_('afro_puffs', (0.42, 0.1, -0.5), 1.04, 'rows', tufts=[('ball', (0.9, 0.62, -0.1), 1.45), ('ball', (-0.9, 0.62, -0.1), 1.45)], puffs=True),
    S_('cornrows', (0.45, 0.02, -0.55), 1.03, 'rows'),
    S_('cornrow_braids', (0.45, 0.02, -0.55), 1.03, 'rows', tufts=[('tail', (0.35, -0.3, -0.85), 4.5, 0.42, 0.3, 0.0, True),
                                                                   ('tail', (-0.35, -0.3, -0.85), 4.5, 0.42, 0.3, 0.0, True)]),
    S_('short_dreads', (0.4, -0.15, -0.6), 1.1, 'dreads', tufts=[('dreads', 16, 1.6, 0.42)]),
    S_('long_dreads', (0.38, -0.3, -0.9), 1.12, 'dreads', tufts=[('dreads', 20, 5.0, 0.42)]),
    S_('twists', (0.4, -0.1, -0.6), 1.1, 'dreads', tufts=[('spikes', 16, 1.2, 0.42, 0.95)]),
    S_('bun', (0.45, -0.05, -0.45), 1.04, 'slick', tufts=[('ball', (0.0, 0.85, -0.6), 1.15)], ball_out=1.08),
    S_('top_knot', (0.45, 0.42, 0.0), 1.04, 'slick', tufts=[('ball', (0.0, 1.05, -0.05), 0.95)]),
    S_('man_bun_undercut', (0.45, 0.45, -0.05), 1.06, 'slick', tufts=[('ball', (0.0, 0.75, -0.62), 1.1)]),
    S_('ponytail', (0.45, -0.05, -0.5), 1.05, 'slick', tufts=[('tail', (0.0, 0.0, -1.0), 5.0, 0.8, 0.45, 0.6, False)]),
    S_('high_ponytail', (0.45, -0.05, -0.45), 1.05, 'slick', tufts=[('tail', (0.0, 0.75, -0.7), 5.5, 0.85, 0.42, 0.9, False)]),
    S_('shoulder_length', (0.32, -0.35, -0.9), 1.12, 'straight', part=0.0, tufts=[('long', 3.6, 1.0)]),
    S_('long_straight', (0.32, -0.4, -1.0), 1.12, 'straight', part=0.0, tufts=[('long', 5.2, 1.0)]),
    S_('long_wavy', (0.28, -0.45, -1.0), 1.18, 'wavy', tufts=[('long', 6.0, 1.15)], wavy=True),
    S_('pigtail_braids', (0.45, -0.05, -0.5), 1.05, 'slick', part=0.0, tufts=[('tail', (0.85, -0.2, -0.5), 4.8, 0.55, 0.38, 0.0, True),
                                                                              ('tail', (-0.85, -0.2, -0.5), 4.8, 0.55, 0.38, 0.0, True)]),
    S_('spiky_anime', (0.2, -0.15, -0.6), 1.2, 'spiky', tufts=[('spikes', 16, 2.4, 0.72, 0.9), ('fringe', 5, 1.8, 0.0)]),
    S_('silver_swept', (0.22, -0.2, -0.65), 1.15, 'spiky', sweep=1, tufts=[('fringe', 5, 1.9, 1.3), ('spikes', 8, 1.2, 0.6, 0.85)]),
    # ---- v3 additions
    S_('french_crop', (0.3, 0.05, -0.5), 1.06, 'straight', fade=True, fringe_c=0.38, tufts=[('fringe', 7, 0.6, 0.0)]),
    S_('caesar', (0.38, 0.05, -0.5), 1.05, 'buzz', fringe_c=0.42),
    S_('waves', (0.48, 0.05, -0.5), 1.03, 'waves'),
    S_('high_top', (0.46, 0.42, 0.0), 1.04, 'curly', fade=True, tufts=[('ball', (0.0, 0.95, 0.05), 1.85)], flat=1.75, flat_tuft=True, ball_out=1.12),
    S_('frohawk', (0.42, 0.42, -0.4), 1.0, 'curly', mohawk=0.42, tufts=[('curls', 14, 0.9, 1.25)], curl_band=0.45),
    S_('mullet', (0.45, -0.05, -0.8), 1.08, 'spiky', fade=True, tufts=[('spikes', 7, 1.0, 0.55, 0.7), ('long', 3.2, 0.85)]),
    S_('bob', (0.25, -0.5, -0.8), 1.16, 'straight', fringe_c=0.3, tufts=[('long', 1.8, 1.05)]),
    S_('pixie', (0.3, 0.0, -0.45), 1.07, 'spiky', sweep=1, tufts=[('fringe', 4, 1.5, 1.1)]),
    S_('box_braids', (0.4, -0.25, -0.8), 1.07, 'rows', tufts=[('dreads', 18, 5.5, 0.36)]),
    S_('space_buns', (0.45, 0.0, -0.5), 1.04, 'slick', part=0.0, tufts=[('ball', (0.62, 0.85, -0.1), 1.0), ('ball', (-0.62, 0.85, -0.1), 1.0)]),
    S_('wolf_cut', (0.2, -0.3, -0.9), 1.17, 'spiky', tufts=[('fringe', 6, 1.5, 0.0), ('spikes', 10, 1.1, 0.55, 0.85), ('long', 2.8, 0.9)]),
    S_('half_up', (0.32, -0.38, -0.95), 1.12, 'straight', part=0.0, tufts=[('long', 5.0, 1.0), ('ball', (0.0, 0.55, -0.85), 0.8)]),
    S_('dread_ponytail', (0.42, -0.05, -0.5), 1.08, 'dreads', tufts=[('tail', (0.0, 0.45, -0.85), 5.0, 1.0, 0.6, 0.5, False)], tail_dreads=True),
    S_('anime_hero', (0.15, -0.2, -0.6), 1.22, 'spiky', tufts=[('spikes', 11, 2.6, 0.85, 0.8), ('fringe', 4, 1.9, 0.5)]),
    S_('side_swept_long', (0.25, -0.4, -1.0), 1.14, 'straight', sweep=1, part=0.6, tufts=[('fringe', 4, 2.2, 1.4), ('long', 5.5, 1.0)]),
]
assert len(STYLES) >= 50, len(STYLES)
STYLE_INDEX = {s['name']: i for i, s in enumerate(STYLES)}


# ---------------------------------------------------------------- geometry helpers
def _norm(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) or 1)


def _surf(d, vol=1.0, lift=0.0):
    """point on the (inflated) skull along local direction d (right, up, fwd)."""
    d = _norm(d)
    return d * HR * vol + np.array([0, lift, 0])


def _tufts(style, rng_seed):
    """-> list of (local centre, radius, group, kind) spheres."""
    vol, lift = style['vol'], style.get('lift', 0.0) * HR[1]
    out = []
    g = 100
    for tf in style.get('tufts', []):
        k = tf[0]
        if k == 'spikes':
            _, n, length, rad, spread = tf
            for i in range(n):
                # golden-angle distribution over the crown cap
                fr = (i + 0.5) / n
                ang = i * 2.39996 + 0.3
                el = math.radians(90 - spread * 72 * math.sqrt(fr))
                d = np.array([math.cos(el) * math.sin(ang), math.sin(el), math.cos(el) * math.cos(ang)])
                if style.get('mohawk'):
                    d = np.array([0.0, math.sin(math.radians(30 + 120 * fr)), math.cos(math.radians(30 + 120 * fr))])
                root = _surf(d, vol * 0.97, lift)
                tip_dir = _norm(d + (np.array([0, 0.9, -0.1]) if d[2] > 0.4 else np.array([0, 0.35, -0.25])))
                L = length * (0.75 + 0.5 * _h(i, 3))
                m = max(3, int(L / 0.28))
                for j in range(m):
                    t = j / (m - 1)
                    out.append((root + tip_dir * L * t + np.array([0, -0.25, 0]) * t * t, rad * (1 - 0.85 * t) + 0.12, g, 'tuft'))
                g += 1
        elif k == 'lock':
            _, rootd, dirv, length, r0, r1, sag = tf
            root = _surf(rootd, vol, lift)
            dv = _norm(dirv)
            m = max(3, int(length / 0.25))
            for j in range(m):
                t = j / (m - 1)
                out.append((root + dv * length * t + np.array([0, -sag, 0]) * t * t, r0 + (r1 - r0) * t, g, 'tuft'))
            g += 1
        elif k == 'ball':
            _, d, rad = tf
            c = _surf(d, vol * style.get('ball_out', 0.92), lift)
            out.append((c, rad, g, 'mass'))
            g += 1
        elif k == 'tail':
            _, d, length, r0, r1, sag, braid = tf
            root = _surf(d, vol * 1.0, lift)
            outward = _norm(np.array([d[0], 0, d[2]]) if abs(d[0]) + abs(d[2]) > 0.01 else np.array([0, 0, -1.0]))
            m = max(4, int(length / 0.22))
            for j in range(m):
                t = j / (m - 1)
                p = root + outward * (sag * 1.4 * math.sin(t * math.pi * 0.6)) + np.array([0, -length * t, 0])
                r = r0 + (r1 - r0) * t
                if braid:
                    r *= 0.85 + 0.25 * abs(math.sin(t * length * 2.6))
                out.append((p, r, g, 'braid' if braid else ('dread' if style.get('tail_dreads') else 'tail')))
            out.append((root, r0 * 0.75, g, 'tie'))    # hair tie
            g += 1
        elif k == 'dreads':
            _, n, length, rad = tf
            for i in range(n):
                ang = (i / n) * 2 * math.pi + 0.2
                if math.cos(ang) > 0.55 and length > 2.5:
                    continue          # keep the face clear: long dreads part at the front
                el = math.radians(-5 + 25 * _h(i, 1))
                d = np.array([math.cos(el) * math.sin(ang), math.sin(el), math.cos(el) * math.cos(ang)])
                root = _surf(d, vol * 0.98, lift)
                L = length * (0.8 + 0.35 * _h(i, 2))
                out_d = _norm(np.array([d[0], 0, d[2]]))
                m = max(3, int(L / 0.25))
                for j in range(m):
                    t = j / (m - 1)
                    p = root + out_d * 0.6 * math.sin(min(1, t * 3) * 1.2) + np.array([0, -L * t, 0])
                    out.append((p, rad * (1 - 0.15 * t), g, 'dread'))
                g += 1
        elif k == 'fringe':
            _, n, length, sweep = tf
            for i in range(n):
                b = (i - (n - 1) / 2) / max(1, (n - 1) / 2) * 0.62
                root = _surf((b, 0.72, 0.62), vol, lift)
                dv = _norm(np.array([sweep * 0.35 + b * 0.2, -0.8, 0.35]))
                L = length * (0.8 + 0.4 * _h(i, 5))
                m = max(3, int(L / 0.22))
                for j in range(m):
                    t = j / (m - 1)
                    out.append((root + dv * L * t, 0.55 * (1 - 0.7 * t) + 0.18, g, 'tuft'))
                g += 1
        elif k == 'curls':
            _, n, rad, cvol = tf
            band = style.get('curl_band')
            for i in range(n):
                fr = (i + 0.5) / n
                ang = i * 2.39996
                el = math.asin(1 - 1.25 * fr)
                d = np.array([math.cos(el) * math.sin(ang), math.sin(el), math.cos(el) * math.cos(ang)])
                if band is not None and abs(d[0]) > band:
                    continue
                if d[2] > 0.45 and d[1] < 0.55:
                    continue
                out.append((_surf(d, cvol * 0.94, lift), rad * (0.85 + 0.3 * _h(i, 9)), 1, 'curl'))
        elif k == 'long':
            _, length, width = tf
            # curtain behind the head: a wide slab of spheres hanging from the back of the head
            wv = style.get('wavy')
            for i in range(7):
                b = (i - 3) / 3.0
                ang = math.pi + b * 1.15        # around the back
                d = np.array([math.sin(ang), -0.05, math.cos(ang)])
                root = _surf(d, vol * 0.98, lift)
                m = max(3, int(length / 0.3))
                for j in range(m):
                    t = j / (m - 1)
                    wob = 0.35 * math.sin(t * 7 + i) if wv else 0.0
                    p = root + np.array([math.sin(ang) * (0.1 + 0.2 * t) * width + wob, -length * t, math.cos(ang) * 0.2 * t])
                    out.append((p, 0.72 * width * (1 - 0.15 * t), g, 'long'))
            g += 1
            for sd in (-1, 1):     # framing locks in front of the ears
                root = _surf((0.92 * sd, 0.05, 0.25), vol, lift)
                fl = min(2.6, length * 0.5)
                m = max(3, int(fl / 0.3))
                for j in range(m):
                    t = j / (m - 1)
                    wob = 0.3 * math.sin(t * 7) if wv else 0.0
                    out.append((root + np.array([sd * (0.1 * t) + wob, -fl * t, -0.25 * t]), 0.55 * width * (1 - 0.3 * t), g, 'long'))
                g += 1
    return out


def _hairline_thr(style, b, c, a):
    """True where the shell is covered by hair (local unit direction)."""
    hf, hs, hb = style['hl']
    az = math.atan2(b, a)
    x = abs(az)
    if x <= math.pi / 2:
        w = x / (math.pi / 2); thr = hf * (1 - w) + hs * w
    else:
        w = (x - math.pi / 2) / (math.pi / 2); thr = hs * (1 - w) + hb * w
    if style.get('fringe_c') is not None and a > 0.3:
        thr = min(thr, style['fringe_c'])
    if style.get('sweep') and a > 0.2 and b < 0:
        thr = min(thr, max(-0.1, thr - 0.25 * min(1, -b * 2)))
    if style.get('mohawk') is not None and abs(b) > style['mohawk'] and c < 0.97:
        return False
    if style.get('fade') and abs(b) > 0.55 and a < 0.75:
        return False
    if style.get('puffs'):
        thr = max(thr, -0.2)
    return c > thr


# ---------------------------------------------------------------- render
_head_mask = {}


def head_mask(d):
    if d not in _head_mask:
        if _HEADFN is not None:
            _head_mask[d] = _HEADFN(_cam(d))
            return _head_mask[d]
        hc, ht = body3.head_sprite(Cam(d))
        m = np.zeros((H, W), bool)
        m[:40, :40] = hc != '.'
        t = np.full((H, W), -np.inf)
        t[:40, :40] = ht
        _head_mask[d] = (m, t)
    return _head_mask[d]


def shell_geom(style, R, U, F):
    vol = style['vol']
    lift = style.get('lift', 0.0) * HR[1]
    e = vol - 1.0
    side = 0.5 if vol < 1.25 else 0.9          # v3.3: short/medium hair hugs the skull at the sides
    rr = HR * np.array([1 + e * side, 1 + e, 1 + e * 0.75])
    c0 = U * (lift + e * HR[1] * 0.25) - F * (e * HR[2] * 0.3)
    return rr, c0


def _shell_cast(style, cam):
    """near/far hits of the hair shell. -> list of (t, local_dir, normal_cam) per pixel or None."""
    R, U, F = body3.head_axes(cam)
    A = np.array([R, U, F])
    vol = style['vol']
    lift = style.get('lift', 0.0) * HR[1]
    rr, c0 = shell_geom(style, R, U, F)
    v = np.array([0, TILT, 1.0])
    xs = (np.arange(W) + 0.5 - CX) / S
    ys = (np.arange(H) + 0.5 - CY) / S
    X, Y = np.meshgrid(xs, ys)
    o = np.stack([X - c0[0], -Y - c0[1], -c0[2] * np.ones_like(X)], -1)
    ol = (o @ A.T) / rr
    vl = (A @ v) / rr
    a = vl @ vl; b = 2 * (ol @ vl); cc = (ol * ol).sum(-1) - 1
    disc = b * b - 4 * a * cc
    hit = disc >= 0
    sq = np.sqrt(np.maximum(disc, 0))
    res = []
    for sgn in (1, -1):
        t = np.where(hit, (-b + sgn * sq) / (2 * a), -np.inf)
        q = ol + np.where(np.isfinite(t), t, 0)[..., None] * vl        # unit-sphere local coords (right, up, fwd)
        n = (q / rr) @ A
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        res.append((t, q, n))
    return res, A


def _texture(style, q, lam, x, y):
    """-> tone ('hi','mid','shade','deep') for a shell pixel. q = unit-sphere local (right, up, fwd)."""
    b, c, a = q
    az = math.atan2(b, a)
    el = math.asin(max(-1, min(1, c)))
    tex = style['tex']
    k_ = max(1, int(round(S / 2)))
    x, y = x // k_, y // k_
    base = r3.tone_for(lam, 0.1)
    down = {'hi': 'mid', 'mid': 'shade', 'shade': 'shade', 'deep': 'deep'}
    if tex == 'buzz':
        if (x + y) % 2 == 0 and base != 'hi':
            return down[base]
        return 'mid' if base == 'hi' else base
    if tex == 'rows':
        k = (az + math.pi) / (2 * math.pi) * 14
        f = k - math.floor(k)
        if f < 0.22:
            return 'deep' if base == 'shade' else 'shade'
        return 'hi' if (base == 'hi' and 0.4 < f < 0.8) else ('mid' if base == 'hi' else base)
    if tex == 'waves':
        r = (math.pi / 2 - el) * 7 + 0.0 * az
        f = r - math.floor(r)
        if f < 0.3:
            return down[base]
        return base
    if tex == 'curly' or tex == 'dreads':
        # sparse curl marks on a 4x4 grid (offset rows), only in the mid tone; keeps big shapes clean
        row = (y // 4) % 2
        if (x + row * 2) % 4 == 0 and y % 4 == 0 and base == 'mid':
            return 'shade'
        if (x + row * 2) % 4 == 1 and y % 4 == 3 and base == 'mid' and lam > 0.35:
            return 'hi'
        return base
    # strand clumps (straight / slick / spiky / wavy): highlight streaks + few clump notches
    n = {'slick': 9, 'spiky': 6, 'straight': 7, 'wavy': 6}.get(tex, 7)
    part = style.get('part')
    if part is not None:
        if abs(az - part) < 0.12 and el > 0.3 and a > -0.2:
            return 'shade' if base != 'shade' else 'deep'
    wob = 0.35 * math.sin(el * 4) if tex in ('wavy', 'spiky') else 0.0
    k = (az + math.pi) / (2 * math.pi) * n + wob
    f = k - math.floor(k)
    if base == 'hi':
        return 'hi' if (0.25 < f < 0.8 and el < 1.15) else 'mid'
    if base == 'mid':
        if lam > 0.45 and 0.3 < f < 0.7 and 0.55 < el < 1.0:
            return 'hi'
        if f < 0.12 and el < 0.45:
            return 'shade'
    return base


def render_hair(style, d):
    """-> (front Layer, back Layer) for one style and facing direction."""
    front, back = Layer(W, H), Layer(W, H)
    if style.get('none'):
        return front, back
    cam = _cam(d)
    R, U, F = body3.head_axes(cam)
    A = np.array([R, U, F])
    hmask, ht = head_mask(d)
    (t1, q1, n1), (t2, q2, n2) = _shell_cast(style, cam)[0]
    # v3.3: the skull hit under each pixel - where the skull itself is below the hairline (face, ears) the
    # inflated shell must not cover it (keeps eyes/brows readable in side and 3/4 views)
    (ts, qs, _), _ = _shell_cast(dict(vol=1.0, hl=style['hl']), cam)[0]
    tb = np.full((H, W), -np.inf)
    ch = np.full((H, W), '.', dtype='<U1')
    grp = np.zeros((H, W), int)
    dep = np.zeros((H, W))           # camera D of the hit relative to head centre
    hgt = np.zeros((H, W))
    flat = style.get('flat')
    lift = style.get('lift', 0.0) * HR[1]
    for y in range(H):
        for x in range(W):
            for k_, (t, q, n) in enumerate(((t1, q1, n1), (t2, q2, n2))):
                if not np.isfinite(t[y, x]):
                    continue
                if k_ == 1 and np.isfinite(ht[y, x]):
                    continue
                qq = q[y, x]
                if k_ == 0 and hmask[y, x] and np.isfinite(ts[y, x]) and not style.get('fringe_c') and not style.get('sweep'):
                    qs_ = qs[y, x]
                    if not _hairline_thr(style, qs_[0], qs_[1], qs_[2]) and qs_[2] > -0.2:
                        break
                if flat and qq[1] * HR[1] * style['vol'] + lift > flat * HR[1] and not style.get('flat_tuft'):
                    continue
                if not _hairline_thr(style, qq[0], qq[1], qq[2]):
                    continue
                lam = float(n[y, x] @ LIGHT3)
                tone = _texture(style, qq, lam, x, y)
                tb[y, x] = t[y, x]; ch[y, x] = tch('C', tone); grp[y, x] = 1
                p = qq * HR * style['vol']
                dep[y, x] = (A.T @ p)[2] if True else 0
                hgt[y, x] = p[1]
                break
    # tufts
    sph = _tufts(style, 0)
    if sph:
        prims = []
        for (cl, r, g, kind) in sph:
            pc = R * cl[0] + U * cl[1] + F * cl[2]
            pr = sphere(pc, r, 'C', g, kind)
            prims.append(pr)
        t, idx, n, pts = r3.cast(prims, W, H, CX, CY, S, TILT)
        flat_lim = flat * HR[1] if flat else None
        # per-pixel light, hanging hair as vertical strands, then smoothed inside each tuft group
        nn_all = n.copy()
        kinds = np.array([p.kind for p in prims] + [''], dtype=object)[idx]
        hang = np.isin(kinds, ['long', 'tail', 'dread', 'braid'])
        nn_all[hang, 1] = 0.25
        nn_all /= np.linalg.norm(nn_all, axis=-1, keepdims=True) + 1e-9
        lam_t = nn_all @ LIGHT3
        gkey = np.where(idx >= 0, np.array([p.grp for p in prims] + [-1])[idx], -1)
        lam_t = r3.smooth_by_key(lam_t, gkey)
        for y, x in zip(*np.nonzero(idx >= 0)):
            if t[y, x] <= tb[y, x] or t[y, x] <= ht[y, x] + 0.05:
                continue
            pr = prims[idx[y, x]]
            if flat_lim is not None and style.get('flat_tuft') and pts[y, x][1] > flat_lim:
                continue
            lam = float(lam_t[y, x])
            tone = r3.tone_for(lam, 0.0)
            if pr.kind in ('braid', 'dread'):
                # segment ridges along the length
                if int((pts[y, x][1] + 50) * 2.6) % 2 == 0:
                    tone = {'hi': 'mid', 'mid': 'shade', 'shade': 'deep'}[tone]
            elif pr.kind == 'curl':
                rel = (pts[y, x] - pr.c)
                if (rel[0] * 0.8 - rel[1]) > 0.35 * pr.r[0] and tone == 'mid':
                    tone = 'hi'
            elif pr.kind in ('long', 'tail'):
                k = int(pts[y, x][0] * 2.0 + 40)
                if k % 4 == 0 and tone == 'mid':
                    tone = {'hi': 'mid', 'mid': 'shade', 'shade': 'shade'}[tone]
            elif pr.kind == 'tie':
                tone = 'deep'
            tb[y, x] = t[y, x]; ch[y, x] = tch('C', tone); grp[y, x] = pr.grp
            dep[y, x] = pts[y, x][2]; hgt[y, x] = pts[y, x][1]
    despeckle(ch)
    # split front/back: far-side hair hanging below the head goes behind the body
    m = ch != '.'
    is_back = m & (dep < -0.9) & (hgt < -0.6) & ~hmask
    front.c[m & ~is_back] = ch[m & ~is_back]
    back.c[is_back] = ch[is_back]
    # contact lines between tufts / shell
    for lay in (front, back):
        c = lay.c
        filled = c != '.'
        line = np.zeros_like(filled)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tn = np.full((H, W), -np.inf); gn = np.zeros((H, W), int)
            ys = slice(max(0, dy), H + min(0, dy)); yd = slice(max(0, -dy), H + min(0, -dy))
            xs = slice(max(0, dx), W + min(0, dx)); xd = slice(max(0, -dx), W + min(0, -dx))
            tn[yd, xd] = tb[ys, xs]; gn[yd, xd] = grp[ys, xs]
            fn = np.zeros_like(filled); fn[yd, xd] = filled[ys, xs]
            line |= filled & fn & (gn != grp) & (tn > tb + 0.7)
        for y, x in zip(*np.nonzero(line)):
            c[y, x] = tch('C', 'deep') if TONE_OF_C(c[y, x]) in ('shade', 'deep') else tch('C', 'shade')
        _outline(lay, hmask if lay is front else None)
    return front, back


def TONE_OF_C(chr_):
    return r3.TONE_OF.get(chr_, ('C', 'mid'))[1]


def _outline(lay, hmask=None, base='C'):
    c = lay.c
    filled = c != '.'
    o = np.zeros_like(filled)
    o[1:, :] |= filled[:-1, :]; o[:-1, :] |= filled[1:, :]; o[:, 1:] |= filled[:, :-1]; o[:, :-1] |= filled[:, 1:]
    o &= ~filled
    for y, x in zip(*np.nonzero(o)):
        if hmask is not None and hmask[y, x]:
            # hairline over the face/skull: hair-deep line instead of black (cleaner, sel-out)
            c[y, x] = tch(base, 'deep')
        else:
            c[y, x] = 'K'
    return lay


# ---------------------------------------------------------------- accessories
def _band(d, c_mid, width, vol, slot='X', tilt_front=0.12, knot=False):
    lay = Layer(W, H)
    cam = _cam(d)
    R, U, F = body3.head_axes(cam)
    A = np.array([R, U, F])
    hmask, ht = head_mask(d)
    st = dict(vol=vol, lift=0.0)
    (t1, q1, n1), (t2, q2, n2) = _shell_cast(dict(vol=vol, hl=(0, 0, 0)), cam)[0]
    for y in range(H):
        for x in range(W):
            for (t, q, n) in ((t1, q1, n1), (t2, q2, n2)):
                if not np.isfinite(t[y, x]):
                    continue
                b, c, a = q[y, x]
                band = c_mid + tilt_front * a
                if abs(c - band) < width and t[y, x] > ht[y, x] + 0.05:
                    lam = float(n[y, x] @ LIGHT3)
                    tone = r3.tone_for(lam, 0.05)
                    if abs(c - band) > width * 0.6 and tone == 'hi':
                        tone = 'mid'
                    lay.c[y, x] = tch(slot, tone)
                    break
    if knot:   # small knot/tails at the back
        prims = []
        for k, (dy, r) in enumerate(((0.0, 0.5), (-0.6, 0.38), (-1.1, 0.3))):
            p = _surf((0.15, c_mid - 0.12, -1.0), vol) + np.array([0.25 * k, dy, -0.2 * k])
            prims.append(sphere(R * p[0] + U * p[1] + F * p[2], r, slot, 1))
        t, idx, n, pts = r3.cast(prims, W, H, CX, CY, S, TILT)
        for y, x in zip(*np.nonzero(idx >= 0)):
            if t[y, x] > ht[y, x] + 0.05 and lay.c[y, x] == '.':
                lay.c[y, x] = tch(slot, r3.tone_for(float(n[y, x] @ LIGHT3)))
    _outline(lay, hmask, slot)          # edges over the head: deep tone instead of black
    return lay


def render_headband(d):
    """Sports headband around the forehead (slot X)."""
    return _band(d, 0.42, 0.095, 1.1)


def render_hairband(d):
    """Thin alice band over the top of the head (slot X)."""
    lay = Layer(W, H)
    cam = _cam(d)
    hmask, ht = head_mask(d)
    (t1, q1, n1), (t2, q2, n2) = _shell_cast(dict(vol=1.16, hl=(0, 0, 0)), cam)[0]
    for y in range(H):
        for x in range(W):
            for (t, q, n) in ((t1, q1, n1), (t2, q2, n2)):
                if not np.isfinite(t[y, x]):
                    continue
                b, c, a = q[y, x]
                if abs(a - 0.28) < 0.12 and c > -0.15 and t[y, x] > ht[y, x] + 0.05:
                    lay.c[y, x] = tch('X', r3.tone_for(float(n[y, x] @ LIGHT3), 0.1))
                    break
    return _outline(lay, hmask, 'X')


def render_cap(d):
    """Keeper / sun cap: crown + peak (slot X)."""
    lay = Layer(W, H)
    cam = _cam(d)
    R, U, F = body3.head_axes(cam)
    A = np.array([R, U, F])
    prims = [Prim(U * 0.45, A, HR * np.array([1.12, 0.95, 1.12]), 'X', 1),
             Prim(U * 0.25 + F * 2.4, A, (1.7, 0.22, 1.2), 'X', 2, 'peak')]
    t, idx, n, pts = r3.cast(prims, W, H, CX, CY, S, TILT)
    for y, x in zip(*np.nonzero(idx >= 0)):
        p = pts[y, x]
        local = A @ p
        if local[1] < 0.35 and idx[y, x] == 0:
            continue                       # crown stops at the brow
        if idx[y, x] == 1 and local[2] < 1.6:
            continue
        tone = r3.tone_for(float(n[y, x] @ LIGHT3), 0.0)
        if idx[y, x] == 0 and abs(local[1] - 0.55) < 0.18 and tone != 'shade':
            tone = 'shade'                 # band seam
        lay.c[y, x] = tch('X', tone)
    _outline(lay, None, 'X')
    return lay


def render_beanie(d):
    """Winter beanie with a turn-up and bobble (slot X)."""
    lay = Layer(W, H)
    cam = _cam(d)
    R, U, F = body3.head_axes(cam)
    A = np.array([R, U, F])
    prims = [Prim(U * 0.35, A, HR * np.array([1.14, 1.05, 1.14]), 'X', 1),
             sphere(U * (HR[1] * 1.05 + 0.75), 0.8, 'X', 2, 'bobble')]
    t, idx, n, pts = r3.cast(prims, W, H, CX, CY, S, TILT)
    for y, x in zip(*np.nonzero(idx >= 0)):
        local = A @ pts[y, x]
        if idx[y, x] == 0 and local[1] < 0.55:
            continue
        tone = r3.tone_for(float(n[y, x] @ LIGHT3), 0.0)
        if idx[y, x] == 0:
            if local[1] < 1.15:
                tone = 'shade' if tone == 'shade' else 'mid'      # turn-up
                if abs(local[1] - 1.15) < 0.2:
                    tone = 'deep'
            elif int(math.atan2(local[0], local[2]) * 4) % 2 == 0 and tone == 'mid':
                tone = 'shade'                                  # rib knit
        lay.c[y, x] = tch('X', tone)
    _outline(lay, None, 'X')
    return lay


ACCESSORIES = {'headband': render_headband, 'hairband': render_hairband, 'cap': render_cap, 'beanie': render_beanie}


def despeckle(c, passes=2):
    """replace single pixels whose 4 neighbours all share one other fill char"""
    H_, W_ = c.shape
    for _ in range(passes):
        out = c.copy()
        for y in range(1, H_ - 1):
            for x in range(1, W_ - 1):
                v = c[y, x]
                if v == '.' or v == 'K':
                    continue
                nb = [c[y - 1, x], c[y + 1, x], c[y, x - 1], c[y, x + 1]]
                if nb[0] != v and all(n == nb[0] for n in nb) and nb[0] not in '.K':
                    out[y, x] = nb[0]
        c[:] = out
    return c
