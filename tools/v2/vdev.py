"""tight preview: python3 vdev.py <move> [dirs] [scale] -> /tmp/v_<move>.png (rows wrap at ~1500 px)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import export2 as X
from scene import render_move
from wdev import tile, look
from v2 import DIRS

def view(name, dirs, sc):
    reg = X.registry(); fn, w, h = X.resolve(reg, name)
    lk = look()
    rows = []
    for d in dirs:
        frs = render_move(fn, d)
        ub = np.zeros_like(frs[0][0].occupied)
        for f, _ in frs:
            for a in f.actors: X.clean_actor(a['layer'])
            ub |= f.occupied | (f.fx.c != '.')
        ys, xs = np.nonzero(ub)
        x0, x1, y0, y1 = xs.min() - 2, xs.max() + 3, ys.min() - 2, ys.max() + 3
        fw, fh = x1 - x0, y1 - y0
        ts = []
        for f, _ in frs:
            t = Image.new('RGBA', (fw, fh), (78, 160, 60, 255))
            t.alpha_composite(tile(f, x0, y0, fw, fh, lk))
            # origin marker
            px = t.load(); ox, oy = 200 - x0, 260 - y0
            if 0 <= ox < fw and 0 <= oy < fh: px[ox, oy] = (255, 0, 255, 255)
            ts.append(t)
        rows.append(ts)
    fw = max(t.size[0] for r in rows for t in r); fh = max(t.size[1] for r in rows for t in r)
    per = max(1, 1500 // ((fw + 2) * sc))
    lines = []
    for r in rows:
        for i in range(0, len(r), per): lines.append(r[i:i + per])
    W = per * (fw + 2); H = len(lines) * (fh + 2)
    g = Image.new('RGBA', (W, H), (25, 50, 25, 255))
    for j, ln in enumerate(lines):
        for i, t in enumerate(ln): g.alpha_composite(t, (i * (fw + 2), j * (fh + 2)))
    g.resize((W * sc, H * sc), Image.NEAREST).save(f'/tmp/v_{name}.png')
    print(name, len(rows[0]), 'frames', g.size[0]*sc, g.size[1]*sc)

if __name__ == '__main__':
    view(sys.argv[1], sys.argv[2].split(',') if len(sys.argv) > 2 else ['E', 'S'], int(sys.argv[3]) if len(sys.argv) > 3 else 5)
