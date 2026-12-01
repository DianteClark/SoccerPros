"""world-space locomotion check: python3 wdev.py <module> <move> [dirs] [scale]
Draws every frame of a distance-driven cycle at its world position (stride_m from the module),
one row per frame, plus a GIF that moves the sprite like the game does. Planted feet must line up
vertically across consecutive rows. -> /tmp/w_<move>.png, /tmp/w_<move>.gif"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
import export2 as X
from scene import render_move
from v2 import FXPAL, DIRS
import moves16 as M16


def tile(f, x0, y0, fw, fh, lk, bg=(78, 160, 60)):
    t = Image.new('RGBA', (fw, fh), (0, 0, 0, 0)); px = t.load()
    sub = f.fx.c[y0:y0 + fh, x0:x0 + fw]
    for y, x in zip(*np.nonzero(sub == 'k')):
        px[x, y] = (0, 0, 0, 90)
    for a in f.actors:
        an = a['anchor']; ax, ay = an['x'] - x0, an['y'] - y0
        fh_, bh_ = X.hair_sprites(lk['hair'], an['dir'])
        X.paint_overlay(px, bh_, lk, ax, ay, an['rot'], fw, fh)
        L = a['layer']
        X.paint_actor(px, L.c[y0:y0 + fh, x0:x0 + fw], L.uv[y0:y0 + fh, x0:x0 + fw], L.isuv[y0:y0 + fh, x0:x0 + fw], lk, 0, 0, fw, fh)
        X.paint_overlay(px, fh_, lk, ax, ay, an['rot'], fw, fh)
    for y, x in zip(*np.nonzero((sub != '.') & (sub != 'k'))):
        px[x, y] = FXPAL.get(sub[y, x], (255, 0, 255)) + (255,)
    return t


def look():
    lk = X.random_look(random.Random(3))
    lk.update(long_sleeve=False, jersey=(200, 30, 40), trim=(250, 250, 250), pattern='plain', shorts=(250, 250, 250),
              sock=(200, 30, 40), long_sock=True, boot=(20, 20, 24), hair=int(os.environ.get('HAIR', 2)), skin=(224, 172, 128), headband=None)
    return lk


def main(mod, name, dirs, sc):
    m = __import__(mod)
    fn, w, h, cat, extra = m.MOVES[name][:5]
    stride = extra.get('stride_m')
    fw, fh = 64, 64
    lk = look()
    rows = []
    gifs = []
    for d in dirs:
        frs = render_move(fn, d)
        n = len(frs)
        G = None
        if stride:
            ang = math.radians(DIRS.index(d) * 45)
            ppm = M16.px_per_m(d)
            step = stride * ppm / n
            back = getattr(m, name.upper(), None)
            sgn = -1 if (back is not None and getattr(back, 'backward', False)) else 1
            mv = [(math.cos(ang) * step * k * sgn, math.sin(ang) * step * k * sgn) for k in range(n * 2)]
        else:
            mv = [(0, 0)] * (n * 2)
        tiles = [tile(f, 200 - fw // 2, 260 - fh + 12, fw, fh, lk) for f, _ in frs]
        # stacked check image: each frame in its own row, shifted by travel (x only for E/W, y for N/S)
        span = int(abs(mv[n - 1][0]) + abs(mv[n - 1][1])) + fw + 8
        img = Image.new('RGBA', (span + 20, (fh // 2 + 2) * n + fh), (60, 130, 50, 255))
        dr = ImageDraw.Draw(img)
        for k, t in enumerate(tiles):
            ox = 10 + (mv[k][0] if mv[n - 1][0] >= 0 else span - fw + mv[k][0])
            oy = k * (fh // 2 + 2) + (mv[k][1] if mv[n - 1][1] >= 0 else -0)
            img.alpha_composite(t, (int(round(ox)), int(round(oy))))
        rows.append(img)
        # gif: 3 cycles moving across a striped pitch
        L = int(abs(mv[n - 1][0]) * 3.3) + fw + 40
        Ly = int(abs(mv[n - 1][1]) * 3.3) + fh + 40
        for k in range(n * 3):
            g = Image.new('RGBA', (max(L, 140), max(Ly, 120)), (70, 150, 55, 255))
            gd = ImageDraw.Draw(g)
            for x in range(0, g.size[0], 16):
                gd.line([(x, 0), (x, g.size[1])], fill=(64, 140, 50, 255))
            sx, sy = mv[k % n][0] + mv[n - 1][0] * (k // n) * (n / (n - 1)) if False else (k * (mv[1][0])), k * mv[1][1]
            ox = 20 + (sx if mv[1][0] >= 0 else g.size[0] - fw - 40 + sx)
            oy = 10 + (sy if mv[1][1] >= 0 else g.size[1] - fh - 30 + sy)
            g.alpha_composite(tiles[k % n], (int(round(ox)), int(round(oy))))
            gifs.append((d, g))
    W = sum(r.size[0] + 4 for r in rows); H = max(r.size[1] for r in rows)
    out = Image.new('RGBA', (W, H), (20, 40, 20, 255))
    x = 0
    for r in rows:
        out.alpha_composite(r, (x, 0)); x += r.size[0] + 4
    out.resize((W * sc, H * sc), Image.NEAREST).save(f'/tmp/w_{name}.png')
    # gif per first dir
    d0 = dirs[0]
    fr = [g.convert('RGB').resize((g.size[0] * 3, g.size[1] * 3), Image.NEAREST) for dd, g in gifs if dd == d0]
    dur = m.MOVES[name][0](d0)[0][1] if False else 60
    fr[0].save(f'/tmp/w_{name}.gif', save_all=True, append_images=fr[1:], duration=dur, loop=0)


if __name__ == '__main__':
    mod, name = sys.argv[1], sys.argv[2]
    dirs = sys.argv[3].split(',') if len(sys.argv) > 3 else ['E', 'SE', 'S']
    sc = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    main(mod, name, dirs, sc)
