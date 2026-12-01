"""hair dev sheet: python3 hairdev.py [start] [count] [dirs] -> /tmp/hair.png"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import hair as HAIR, body3, export2 as X
from v2 import Cam, DIRS

def head_tile(style_i, d, lk, acc=None):
    t = Image.new('RGBA', (40, 48), (78, 160, 60, 255)); px = t.load()
    fr, bk = HAIR.render_hair(HAIR.STYLES[style_i], d) if style_i is not None else (None, None)
    pal = X.look_palette(lk)
    def paint(arr):
        for y, x in zip(*np.nonzero(arr != '.')):
            px[int(x), int(y)] = pal.get(arr[y, x], (255, 0, 255)) + (255,)
    if bk is not None: paint(bk.c)
    hc, _ = body3.head_sprite(Cam(d))
    a = np.full((48, 40), '.', dtype='<U1'); a[:40, :40] = hc
    # outline head
    m = a != '.'; o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    a[o & ~m] = 'K'
    paint(a)
    if fr is not None: paint(fr.c)
    if acc: paint(HAIR.ACCESSORIES[acc](d).c)
    return t

ACC = os.environ.get('ACC')
SC = int(os.environ.get('SC', 6))
if __name__ == '__main__':
    st = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    dirs = sys.argv[3].split(',') if len(sys.argv) > 3 else ['S', 'SE', 'E', 'NE', 'N']
    lk = dict(skin=(198, 140, 96), hair_col=tuple(int(v) for v in os.environ.get('HC','176,64,26').split(',')), jersey=(0,0,0), trim=(0,0,0), armband=None, long_sleeve=False, gloves=None,
              shorts=(0,0,0), sock=(0,0,0), long_sock=True, boot=(0,0,0), headband=(240, 40, 40))
    ids = list(range(st, min(len(HAIR.STYLES), st + n)))
    g = Image.new('RGBA', (len(dirs) * 26, len(ids) * 28), (30, 60, 30, 255))
    for r, i in enumerate(ids):
        for c, d in enumerate(dirs):
            g.alpha_composite(head_tile(i, d, lk, ACC).crop((7, 4, 33, 32)), (c * 26, r * 28))
    g.resize((g.width * SC, g.height * SC), Image.NEAREST).save('/tmp/hair.png')
    print([HAIR.STYLES[i]['name'] for i in ids])
