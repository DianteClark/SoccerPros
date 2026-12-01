"""Showcase images for assets/ART_SHOWCASE.md -> assets/showcase/*.png"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import export2 as X, hair as HAIR
from dev import sheet
import hairdev

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'showcase')
os.makedirs(OUT, exist_ok=True)

# hair catalogue: every style, 4 directions, varied colours
cols = [(20, 16, 18), (58, 36, 22), (140, 96, 56), (214, 176, 98), (176, 64, 26), (200, 200, 200), (60, 90, 200), (220, 80, 160)]
skins = [(255, 214, 170), (224, 172, 128), (171, 112, 72), (112, 64, 38)]
dirs = ['S', 'SE', 'E', 'N']
n = len(HAIR.STYLES)
per_row = 4
g = Image.new('RGBA', (per_row * (len(dirs) * 26 + 6), ((n + per_row - 1) // per_row) * 30), (30, 34, 46, 255))
for i in range(n):
    lk = dict(skin=skins[i % 4], hair_col=cols[i % len(cols)], jersey=(0, 0, 0), trim=(0, 0, 0), armband=None, long_sleeve=False,
              gloves=None, shorts=(0, 0, 0), sock=(0, 0, 0), long_sock=True, boot=(0, 0, 0), headband=None)
    for c, d in enumerate(dirs):
        t = hairdev.head_tile(i, d, lk).crop((7, 4, 33, 32))
        ox = (i % per_row) * (len(dirs) * 26 + 6) + c * 26 + 3
        oy = (i // per_row) * 30 + 1
        bg = Image.new('RGBA', t.size, (30, 34, 46, 255))
        px = t.load()
        for y in range(t.height):
            for x in range(t.width):
                if px[x, y][:3] == (78, 160, 60):
                    px[x, y] = (30, 34, 46, 255)
        g.alpha_composite(t, (ox, oy))
g.resize((g.width * 3, g.height * 3), Image.NEAREST).save(os.path.join(OUT, 'hair_catalogue.png'))

# move strips
for mv, d, hairi in (('bicycle_kick', 'SE', 22), ('samba_spin', 'S', 6), ('keeper_dive_right_high', 'SE', 2), ('ref_card_yellow', 'S', 0), ('run', 'SE', 36)):
    os.environ['HAIR'] = str(hairi)
    sheet(mv, None, 3, dirs=[d]).save(os.path.join(OUT, f'move_{mv}.png'))
print('showcase done')
