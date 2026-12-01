"""dev preview: python3 dev.py <move> [frame|all] [scale] -> /tmp/dev_<move>.png (8 dirs x frames)"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import export2 as X
from scene import render_move
from v2 import FXPAL, DIRS

def sheet(name, frames=None, sc=4, seed=3, dirs=DIRS, bg=(78, 160, 60)):
    reg = X.registry(); fn, w, h = X.resolve(reg, name)
    fw, fh = int(w * 2), int(h * 2)
    rng = random.Random(seed)
    lk = X.random_look(rng)
    lk.update(long_sleeve=False, jersey=(200, 30, 40), trim=(250, 250, 250), pattern='plain', shorts=(250, 250, 250), sock=(200, 30, 40), long_sock=True, boot=(20, 20, 24), hair=int(os.environ.get('HAIR', 36)), skin=(224, 172, 128))
    rows = []
    for d in dirs:
        fr = render_move(fn, d)
        ub = np.zeros_like(fr[0][0].occupied)
        for f, _ in fr:
            for a in f.actors: X.clean_actor(a['layer'])
            ub |= f.occupied | (f.fx.c != '.')
        ys, xs = np.nonzero(ub)
        x0 = (xs.min() + xs.max() + 1) // 2 - fw // 2; y0 = ys.max() + 4 - fh
        ks = frames if frames is not None else range(len(fr))
        row = []
        for k in ks:
            f = fr[k][0]
            t = Image.new('RGBA', (fw, fh), bg + (255,)); px = t.load()
            for a in f.actors:
                an = a['anchor']; ax, ay = an['x'] - x0, an['y'] - y0
                fh_, bh_ = X.hair_sprites(lk['hair'], an['dir'])
                X.paint_overlay(px, bh_, lk, ax, ay, an['rot'], fw, fh)
                L = a['layer']
                X.paint_actor(px, L.c[y0:y0+fh, x0:x0+fw], L.uv[y0:y0+fh, x0:x0+fw], L.isuv[y0:y0+fh, x0:x0+fw], lk, 0, 0, fw, fh)
                X.paint_overlay(px, fh_, lk, ax, ay, an['rot'], fw, fh)
            sub = f.fx.c[y0:y0+fh, x0:x0+fw]
            for y, x in zip(*np.nonzero(sub != '.')):
                ch = sub[y, x]
                if ch == 'k':
                    c = px[x, y]; px[x, y] = (c[0]*2//3, c[1]*2//3, c[2]*2//3, 255)
                else:
                    px[x, y] = FXPAL.get(ch, (255, 0, 255)) + (255,)
            row.append(t)
        rows.append(row)
    if len(rows[0]) == 1:
        rows = [[r[0] for r in rows]]
    W = max(len(r) for r in rows) * (fw + 2); H = len(rows) * (fh + 2)
    g = Image.new('RGBA', (W, H), (30, 60, 30, 255))
    for r, row in enumerate(rows):
        for c, t in enumerate(row):
            g.alpha_composite(t, (c * (fw + 2), r * (fh + 2)))
    return g.resize((W * sc, H * sc), Image.NEAREST)

if __name__ == '__main__':
    name = sys.argv[1]
    fr = None if len(sys.argv) < 3 or sys.argv[2] == 'all' else [int(v) for v in sys.argv[2].split(',')]
    sc = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    dirs = sys.argv[4].split(',') if len(sys.argv) > 4 else DIRS
    sheet(name, fr, sc, dirs=dirs).save(f'/tmp/dev_{name}.png')
