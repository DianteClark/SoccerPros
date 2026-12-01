"""UI portrait busts (64x64) from the same 3D model at 3x the sprite scale.

Exports assets/portraits/:
  bust_<face>.png      head + shoulders in slot colours (8 face variants)
  bust_<face>_uv.png   jersey UVs (same encoding as the sprites)
  hair_XX_<name>.png   hair overlays, 2 rows (front, back) of one 64x64 cell; same ids as sprites
  beard_<name>.png     facial hair overlays (hair slot), drawn after the bust, before hair front
  acc_<name>.png       accessories (headband slot)
  portraits.json       layout + draw order
"""
import os, sys, json, math
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3, body3, hair as HAIR
from r3 import tch, Prim, sphere, LIGHT3, TONE_OF
from v2 import Layer, SLOTS, SLOT_BASE
import export2 as X

PS = 7.5            # px per world unit
PT = 0.18           # gentle camera tilt for portraits
PW, PH = 64, 64
HCX, HCY = 32, 27   # head centre in the portrait


class PCam:
    def __init__(self, ang=72):
        phi = math.radians(ang)
        self.f = np.array([math.cos(phi), math.sin(phi)])
        self.r = np.array([math.cos(phi + math.pi / 2), math.sin(phi + math.pi / 2)])
        self.tilt = PT
        self.d = 'S'


FACES = {   # jaw (lat, up, fwd) radii scale, chin drop, cheek, brow thickness, mouth
    'oval': dict(jaw=(1.0, 1.0, 1.0), chin=0.0, brow=1, mouth='neutral'),
    'square': dict(jaw=(1.18, 0.95, 1.0), chin=-0.1, brow=2, mouth='neutral'),
    'round': dict(jaw=(1.12, 0.9, 1.05), chin=0.12, brow=1, mouth='smile'),
    'slim': dict(jaw=(0.88, 1.08, 0.95), chin=-0.12, brow=1, mouth='neutral'),
    'oval_smile': dict(jaw=(1.0, 1.0, 1.0), chin=0.0, brow=1, mouth='smile'),
    'square_grin': dict(jaw=(1.18, 0.95, 1.0), chin=-0.1, brow=2, mouth='grin'),
    'round_focus': dict(jaw=(1.12, 0.9, 1.05), chin=0.12, brow=2, mouth='flat'),
    'slim_smile': dict(jaw=(0.88, 1.08, 0.95), chin=-0.12, brow=1, mouth='smile'),
}


def head_prims(cam, face, centre=(0, 0, 0)):
    R, U, F = body3.head_axes(cam)
    A = np.array([R, U, F])
    c0 = np.array(centre, float)
    j = face['jaw']
    return [Prim(c0, A, body3.HEAD_R, 'S', body3.G_HEAD),
            Prim(c0 + U * (-0.95 - face['chin']) + F * 0.55, A, (1.6 * j[0], 1.45 * j[1], 1.55 * j[2]), 'S', body3.G_HEAD)], A


def head_fn_for(cam, face):
    def fn(_cam):
        prims, A = head_prims(cam, face)
        t, idx, n, p = r3.cast(prims, PW, PH, HCX, HCY, PS, PT)
        return idx >= 0, np.where(idx >= 0, t, -np.inf)
    return fn


def paint_face(c, t, idx, n, pts, prims, A, hcen, face):
    """skin shading + big-scale features painted on the head surface (local unit coords)."""
    Hh, Ww = c.shape
    for y, x in zip(*np.nonzero(idx >= 0)):
        if prims[idx[y, x]].grp != body3.G_HEAD:
            continue
        lam = float(n[y, x] @ LIGHT3)
        tone = r3.tone_for(lam, 0.26)
        q = A @ (pts[y, x] - hcen) / np.array(body3.HEAD_R)       # (right, up, fwd) on the cranium scale
        b, cc, a = q
        ch = tch('S', tone)
        if a > 0.2:
            for sd in (-1, 1):
                eb, ec = b - 0.40 * sd, cc + 0.02
                # eye white (almond) + iris + pupil + glint
                if (eb / 0.17) ** 2 + (ec / 0.085) ** 2 < 1:
                    ch = 'W'
                    ib = eb - 0.02 * sd * 0
                    if (ib / 0.085) ** 2 + (ec / 0.085) ** 2 < 1:
                        ch = 'E'
                    if abs(ib + 0.03) < 0.03 and abs(ec - 0.03) < 0.03:
                        ch = 'W'
                # upper lid line
                elif abs(eb) < 0.19 and 0.07 < ec < 0.12:
                    ch = tch('S', 'deep')
                # brows
                bb = b - 0.42 * sd
                thick = 0.032 if face['brow'] == 1 else 0.05
                if abs(bb) < 0.16 and abs(cc - 0.25 - 0.05 * (1 - (bb / 0.16) ** 2) + bb * sd * 0.06) < thick:
                    ch = tch('B', 'mid' if lam > 0.3 else 'shade')
            # nose: side shade + nostrils + tip highlight
            if abs(b - 0.06) < 0.06 and -0.36 < cc < -0.06 and tone != 'shade':
                ch = tch('S', 'shade')
            if abs(cc + 0.38) < 0.035 and 0.03 < abs(b) < 0.1:
                ch = tch('S', 'deep')
            if abs(b + 0.03) < 0.035 and abs(cc + 0.3) < 0.04:
                ch = tch('S', 'hi')
            # mouth
            m = face['mouth']
            curve = {'smile': 0.18, 'grin': 0.22, 'neutral': 0.04, 'flat': 0.0}[m]
            mc = cc + 0.62 - curve * (b / 0.2) ** 2
            if abs(b) < 0.2 and abs(mc) < 0.03:
                ch = tch('S', 'deep')
            if m == 'grin' and abs(b) < 0.15 and -0.065 < mc < -0.02:
                ch = 'W'
            if abs(b) < 0.12 and -0.11 < mc < -0.06 and m != 'grin':
                ch = tch('S', 'hi')                       # lower lip highlight
        # ears
        if abs(a) < 0.25 and abs(abs(b) - 0.97) < 0.07 and -0.25 < cc < 0.12:
            ch = tch('S', 'shade')
        c[y, x] = ch


def render_bust(face_name, look_pose=None):
    r3.SMOOTH_CHAINS = True
    face = FACES[face_name]
    cam = PCam()
    P = dict(torso=2, head=0, fa=178, fe=176, ba=182, be=184, fl=178, fk=182, bl=182, bk=178, aspread=10, lspread=4, lift=0.0)
    prims, J = body3.build(P, cam, 0, 0)
    hc = J['C'](J['head_c'])
    ox = HCX - hc[0] * PS
    oy = HCY - (-hc[1] + PT * hc[2]) * PS
    hp, A = head_prims(cam, face, hc)
    prims = [p for p in prims if p.grp not in (body3.G_HEAD,)] + hp
    # portrait torso: drop the sprite's deltoid balls / armband rings, add one smooth shoulder yoke
    prims = [p for p in prims if not (p.mat == 'A' or (p.mat == 'U' and p.grp == body3.G_TORSO))]
    C = J['C']; o = C(np.zeros(3))
    Tc = np.array([C(np.array([1.0, 0, 0])) - o, C(J['fwd']) - o, C(J['tv']) - o])
    prims.append(Prim(C(J['shoulder_c'] + J['tv'] * 0.15), Tc, (3.55, 1.4, 1.05), 'J', body3.G_TORSO, 'torso'))
    for p in prims:
        if p.mat == 'U':
            p.r = p.r * 0.9
    t, idx, n, pts = r3.cast(prims, PW, PH, ox, oy, PS, PT)
    c, uv, isuv, grp, back = body3.shade_pixels(prims, idx, n, pts, J, cam)
    paint_face(c, t, idx, n, pts, prims, A, hc, face)
    for y, x in zip(*np.nonzero(idx >= 0)):
        if prims[idx[y, x]].grp == body3.G_HEAD:
            grp[y, x] = body3.G_HEAD; isuv[y, x] = False
    body3.finish(c, t, grp)
    lay = Layer(PW, PH)
    lay.c, lay.uv, lay.isuv, lay.uvback = c, uv, isuv & (c != '.'), back
    return lay, cam, face


BEARDS = {
    'stubble': dict(kind='stubble'),
    'moustache': dict(kind='moustache'),
    'goatee': dict(kind='goatee'),
    'full_beard': dict(kind='full'),
    'chin_strap': dict(kind='strap'),
}


def render_beard(name, cam, face):
    """facial hair as a hair-slot overlay painted on the jaw surface."""
    kind = BEARDS[name]['kind']
    prims, A = head_prims(cam, face, (0, 0, 0))
    vol = 1.05 if kind == 'full' else 1.0
    for p in prims:
        p.r = p.r * vol
    t, idx, n, pts = r3.cast(prims, PW, PH, HCX, HCY, PS, PT)
    lay = Layer(PW, PH)
    for y, x in zip(*np.nonzero(idx >= 0)):
        q = A @ pts[y, x] / np.array(body3.HEAD_R)
        b, cc, a = q
        lam = float(n[y, x] @ LIGHT3)
        tone = r3.tone_for(lam, 0.0)
        on = False
        mouth = abs(b) < 0.2 and abs(cc + 0.62) < 0.035
        if kind in ('moustache', 'goatee', 'full') and a > 0.3 and abs(b) < 0.28 and -0.54 + 0.25 * b * b < cc < -0.47 + 0.25 * b * b:
            on = True
        if kind in ('goatee',) and a > 0.3 and abs(b) < 0.2 and cc < -0.7:
            on = True
        if kind == 'full' and a > -0.3 and ((cc < -0.5) or (abs(b) > 0.5 and cc < -0.15)):
            on = not mouth
        if kind == 'strap' and cc < -0.25 and (abs(b) > 0.55 or cc < -0.9) and a > -0.3:
            on = True
        if kind == 'stubble' and a > -0.3 and not mouth and ((cc < -0.5) or (abs(b) > 0.5 and cc < -0.2)):
            on = (x + 2 * y) % 3 == 0
            tone = 'shade'
        if on:
            if kind != 'stubble' and (x * 7 + y * 3) % 5 == 0 and tone == 'mid':
                tone = 'shade'
            lay.c[y, x] = tch('C', tone)
    if kind != 'stubble':
        HAIR._outline(lay, idx >= 0, 'C')
    return lay


def to_png(lay):
    img = Image.new('RGBA', (lay.c.shape[1], lay.c.shape[0]), (0, 0, 0, 0))
    px = img.load()
    for y, x in zip(*np.nonzero(lay.c != '.')):
        px[int(x), int(y)] = SLOTS[lay.c[y, x]][1] + (255,)
    return img


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    out = os.path.join(root, 'assets', 'portraits')
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith('.png'):
            os.remove(os.path.join(out, f))
    meta = dict(cell=64, head_centre=[HCX, HCY], scale=PS, faces=[], hair=[], beards=[], accessories=[],
                order='hair back -> bust -> beard -> hair front -> accessory',
                note='slot colours exactly as assets/sprites/slots.json (4 tones per base); bust UV sheet like actor UVs')
    face0 = None
    for fn in FACES:
        lay, cam, face = render_bust(fn)
        to_png(lay).save(os.path.join(out, f'bust_{fn}.png'))
        uvimg = Image.new('RGBA', (PW, PH), (0, 0, 0, 0)); up = uvimg.load()
        for y, x in zip(*np.nonzero(lay.isuv)):
            up[int(x), int(y)] = (int(lay.uv[y, x, 0]), int(lay.uv[y, x, 1]), 160 if lay.uvback[y, x] else 255, 255)
        uvimg.save(os.path.join(out, f'bust_{fn}_uv.png'))
        meta['faces'].append(dict(name=fn, file=f'bust_{fn}.png', uv=f'bust_{fn}_uv.png'))
        if face0 is None:
            face0 = (cam, face)
    cam, face = face0
    HAIR.configure(PW, PH, HCX, HCY, PS, PT, head_fn_for(cam, face))
    for i, st in enumerate(HAIR.STYLES):
        fr, bk = HAIR.render_hair(st, cam)
        img = Image.new('RGBA', (PW, PH * 2), (0, 0, 0, 0))
        img.paste(to_png(fr), (0, 0)); img.paste(to_png(bk), (0, PH))
        fn = f'hair_{i:02d}_{st["name"]}.png'
        img.save(os.path.join(out, fn))
        meta['hair'].append(dict(id=i, name=st['name'], file=fn))
    for nm, f in HAIR.ACCESSORIES.items():
        to_png(f(cam)).save(os.path.join(out, f'acc_{nm}.png'))
        meta['accessories'].append(dict(name=nm, file=f'acc_{nm}.png'))
    for nm in BEARDS:
        to_png(render_beard(nm, cam, face)).save(os.path.join(out, f'beard_{nm}.png'))
        meta['beards'].append(dict(name=nm, file=f'beard_{nm}.png'))
    with open(os.path.join(out, 'portraits.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    preview(out, meta)


def preview(out, meta):
    import random
    rng = random.Random(5)
    tiles = []
    for k in range(24):
        lk = X.random_look(rng)
        lk['long_sleeve'] = False
        pal = X.look_palette(lk)
        face = meta['faces'][k % len(meta['faces'])]
        hs = meta['hair'][lk['hair']]
        bimg = Image.open(os.path.join(out, face['file'])); uv = Image.open(os.path.join(out, face['uv']))
        himg = Image.open(os.path.join(out, hs['file']))
        beard = meta['beards'][k % len(meta['beards'])] if k % 3 == 0 else None
        t = Image.new('RGBA', (PW, PH), (52, 60, 84, 255))

        def paint(img, oy=0, uvi=None):
            px = img.load(); tp = t.load()
            rgb2ch = {v[1]: k_ for k_, v in SLOTS.items()}
            for y in range(PH):
                for x in range(PW):
                    p = px[x, y + oy]
                    if p[3] == 0:
                        continue
                    ch = rgb2ch.get(p[:3])
                    col = pal.get(ch, (255, 0, 255))
                    if uvi is not None:
                        q = uvi.getpixel((x, y))
                        if q[3] and SLOT_BASE.get(ch, ('',))[0] == 'jersey' and X.pattern_is_trim(lk['pattern'], q[0] / 255, q[1] / 255):
                            col = pal[ch.translate(X._J2T)]
                    tp[x, y] = col + (255,)
        paint(himg, PH)
        paint(bimg, 0, uv)
        if beard:
            paint(Image.open(os.path.join(out, beard['file'])))
        paint(himg, 0)
        tiles.append(t)
    g = Image.new('RGBA', (8 * (PW + 4), 3 * (PH + 4)), (24, 26, 36, 255))
    for i, t in enumerate(tiles):
        g.alpha_composite(t, ((i % 8) * (PW + 4) + 2, (i // 8) * (PH + 4) + 2))
    g.resize((g.width * 2, g.height * 2), Image.NEAREST).save(os.path.join(out, 'preview.png'))


if __name__ == '__main__':
    main()
