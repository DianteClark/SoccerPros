"""v3.3 lookbook: walk / jog / run / backpedal moving across a pitch strip at the game's px/m with
distance-driven frames (planted feet). -> assets/sprites/lookbook_v33_locomotion.gif"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import moves16 as M
from scene import render_move
from wdev import tile, look
from export2 import OUT

W, H = 360, 4 * 52 + 8
SPEED = {'walk': 1.4, 'jog': 3.6, 'run': 7.0, 'backpedal': 2.2}
lk = look()
rows = []
for name in ('walk', 'jog', 'run', 'backpedal'):
    fn, w, h, cat, ex = M.MOVES[name]
    frs = [tile(f, 200 - 32, 260 - 52, 64, 64, lk) for f, _ in render_move(fn, 'E' if name != 'backpedal' else 'W')]
    rows.append((name, frs, ex['stride_m']))
imgs = []
T, dt = 3.0, 1 / 30
for k in range(int(T / dt)):
    t = k * dt
    g = Image.new('RGB', (W, H), (60, 140, 52))
    d = ImageDraw.Draw(g)
    for x in range(0, W, 32):
        d.rectangle([x, 0, x + 15, H], fill=(66, 148, 56))
    for r, (name, frs, stride) in enumerate(rows):
        dist = SPEED[name] * t
        x = 20 + (dist * 16) % (W - 40)
        f = frs[int(dist / stride * len(frs)) % len(frs)]
        g.paste(f, (int(round(x)) - 32, r * 52 - 6), f)
        d.text((W - 118, r * 52 + 4), f'{name} {SPEED[name]} m/s', fill=(230, 240, 230))
    imgs.append(g.resize((W * 2, H * 2), Image.NEAREST))
pal = imgs[0].quantize(colors=128)
q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in imgs]
q[0].save(os.path.join(OUT, 'lookbook_v33_locomotion.gif'), save_all=True, append_images=q[1:], duration=33, loop=0, disposal=1)
print('ok')
