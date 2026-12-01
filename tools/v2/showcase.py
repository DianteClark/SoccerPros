"""Lookbook GIF: basic movement on a squad of randomly dressed players."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import numpy as np
import export2 as X
from scene import render_move
from v2 import FXPAL
import hair as HAIR

def frames_for(name, d):
    reg = X.registry(); fn, w, h = X.resolve(reg, name)
    fw, fh = int(w * 2), int(h * 2)
    fr = render_move(fn, d)
    for f, _ in fr:
        for a in f.actors: X.clean_actor(a['layer'])
    ub = np.zeros_like(fr[0][0].occupied)
    for f, _ in fr: ub |= f.occupied
    ys, xs = np.nonzero(ub)
    x0 = (xs.min() + xs.max() + 1) // 2 - fw // 2; y0 = ys.max() + 4 - fh
    return fr, x0, y0, fw, fh

def tile(fr, x0, y0, fw, fh, lk):
    t = Image.new('RGBA', (fw, fh), (78, 160, 60, 255)); px = t.load()
    for a in fr.actors:
        an = a['anchor']; ax, ay = an['x'] - x0, an['y'] - y0
        f_, b_ = X.hair_sprites(lk['hair'], an['dir'])
        X.paint_overlay(px, b_, lk, ax, ay, an['rot'], fw, fh)
        L = a['layer']
        X.paint_actor(px, L.c[y0:y0+fh, x0:x0+fw], L.uv[y0:y0+fh, x0:x0+fw], L.isuv[y0:y0+fh, x0:x0+fw], lk, 0, 0, fw, fh)
        X.paint_overlay(px, f_, lk, ax, ay, an['rot'], fw, fh)
        if lk['headband']:
            X.paint_overlay(px, HAIR.render_headband(an['dir']).c, lk, ax, ay, an['rot'], fw, fh)
    sub = fr.fx.c[y0:y0+fh, x0:x0+fw]
    for y, x in zip(*np.nonzero(sub != '.')):
        px[x, y] = FXPAL.get(sub[y, x], (255, 0, 255)) + (255,)
    return t

rng = random.Random(7)
looks = [X.random_look(rng) for _ in range(8)]
cols = [('idle', 'S'), ('idle', 'SE'), ('run', 'S'), ('run', 'SE'), ('run', 'E'), ('run', 'NE'), ('run', 'N'), ('kick', 'SE')]
data = {c: frames_for(*c) for c in cols}
N = 8
out = []
for k in range(N):
    fw, fh = data[cols[0]][3], data[cols[0]][4]
    g = Image.new('RGBA', (len(cols) * (fw + 2), len(looks) * (fh + 2)), (34, 100, 40, 255))
    for r, lk in enumerate(looks):
        for c, key in enumerate(cols):
            fr, x0, y0, w, h = data[key]
            f = fr[min(k % len(fr) if key[0] != 'kick' else k, len(fr) - 1)][0]
            g.alpha_composite(tile(f, x0, y0, w, h, lk), (c * (fw + 2), r * (fh + 2)))
    out.append(g.convert('RGB').resize((g.width * 3, g.height * 3), Image.NEAREST))
pal = out[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
q = [o.quantize(palette=pal, dither=Image.Dither.NONE) for o in out]
dst = os.path.join(X.OUT, 'lookbook_basic_movement.gif')
q[0].save(dst, save_all=True, append_images=q[1:], duration=110, loop=0, disposal=1)
out[2].save('/home/claude/_look.png'); print(dst, out[0].size)
