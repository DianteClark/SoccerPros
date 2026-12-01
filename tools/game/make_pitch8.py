# Build 8v8 pitch bases (72 x 46 m) from the art team's full-size bases: strip the painted lines,
# keep the mowing pattern centred, keep the surround/margins and goal-mouth shadows from the edges.
import json, sys
from PIL import Image, ImageFilter
SRC = '/home/claude/soccerpros/assets/pitch/'
meta = json.load(open(SRC + 'pitch.json'))
M, PX, PY = 70, 16, 12
LEN, WID = 72, 46
W2, H2 = LEN * PX + 2 * M, WID * PY + 2 * M
W1, H1 = meta['width'], meta['height']
OX, OY = (W1 - W2) // 2, (H1 - H2) // 2

def clean(im, snow=False):
    im = im.convert('RGB'); px = im.load(); w, h = im.size
    mask = Image.new('L', (w, h)); mp = mask.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if (r - g > 60 and r > 150) if snow else (r > 150 and b > 140): mp[x, y] = 255
    mask = mask.filter(ImageFilter.MaxFilter(5)); mp = mask.load()
    out = im.copy(); op = out.load()
    for y in range(h):
        for x in range(w):
            if not mp[x, y]: continue
            for dx, dy in ((0, -4), (0, 4), (-4, 0), (4, 0), (0, -8), (0, 8), (-8, 0), (8, 0), (-12, 0), (12, 0), (0, -12), (0, 12), (0, -18), (0, 18), (-18, 0), (18, 0), (-12, -12), (12, 12), (0, -26), (0, 26), (-26, 0), (26, 0)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and not mp[xx, yy]: op[x, y] = px[xx, yy]; break
    return out

def compose(im):
    out = Image.new('RGB', (W2, H2))
    out.paste(im.crop((OX, OY, OX + W2, OY + H2)), (0, 0))                       # centred field interior
    E = M                                                                         # margin strips from the real edges
    out.paste(im.crop((OX, 0, OX + W2, E)), (0, 0)); out.paste(im.crop((OX, H1 - E, OX + W2, H1)), (0, H2 - E))
    out.paste(im.crop((0, OY, E, OY + H2)), (0, 0)); out.paste(im.crop((W1 - E, OY, W1, OY + H2)), (W2 - E, 0))
    for (sx, sy, dx, dy) in ((0, 0, 0, 0), (W1 - E, 0, W2 - E, 0), (0, H1 - E, 0, H2 - E), (W1 - E, H1 - E, W2 - E, H2 - E)):
        out.paste(im.crop((sx, sy, sx + E, sy + E)), (dx, dy))
    return out

files = {'base': meta['base'], **meta['base_variants']}
new = {}
for k, f in files.items():
    o = compose(clean(Image.open(SRC + f), snow=(k == 'snow')))
    name = f.replace('pitch_base', 'pitch8_base'); o.save(SRC + name, optimize=True); new[k] = name; print(k, name, o.size)
m8 = {k: v for k, v in meta.items() if k not in ('image', 'goals', 'base_variants', 'base', 'note')}
m8.update({'base': new['base'], 'base_variants': {k: v for k, v in new.items() if k != 'base'}, 'width': W2, 'height': H2,
  'pitch_m': [LEN, WID], 'field_px': [LEN * PX, WID * PY], 'lines': 'drawn at runtime (8v8 markings)', 'line_colour': {'default': [225, 235, 214], 'snow': [215, 74, 75]},
  'note': '8v8 bases generated from the full-size bases by tools/game/make_pitch8.py (lines removed, field recentred).'})
g = {}
for side, G in meta['goals'].items():
    G = dict(G); G['y'] -= OY; G['post_y_px'] = [p - OY for p in G['post_y_px']]
    if side == 'right': G['x'] -= (W1 - W2); G['line_x_px'] -= (W1 - W2)
    g[side] = G
m8['goals'] = g
json.dump(m8, open(SRC + 'pitch8.json', 'w'), indent=1)
