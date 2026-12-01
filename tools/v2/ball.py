"""Stand-alone ball sheets for free play: assets/sprites/ball/ball_<size>.png (8 roll frames) + shadow.
Literal colours (not recoloured)."""
import os, json, math
import numpy as np
from PIL import Image
from v2 import FXPAL

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'sprites', 'ball')
WHITE, LIGHT, MID, DARK = (255, 255, 255), (232, 234, 242), (182, 186, 204), (122, 124, 150)
PANEL, PANEL_LIT = (34, 30, 46), (84, 76, 104)
OUTL = (22, 16, 30)


def ball(n, R, frames=8):
    phi = (1 + 5 ** 0.5) / 2
    V = []
    for a in (-1, 1):
        for b in (-phi, phi):
            V += [(0, a, b), (a, b, 0), (b, 0, a)]
    V = np.array(V, float); V /= np.linalg.norm(V, axis=1, keepdims=True)
    L = np.array([-0.5, 0.75, 0.6]); L /= np.linalg.norm(L)
    thr = {8: 0.962, 10: 0.95}.get(n, 0.93)
    out = []
    for k in range(frames):
        ang = k * (2 * math.pi / 5) / frames
        ca, sa = math.cos(ang), math.sin(ang)
        Rm = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]) @ np.array([[math.cos(0.5), 0, math.sin(0.5)], [0, 1, 0], [-math.sin(0.5), 0, math.cos(0.5)]])
        img = Image.new('RGBA', (n + 2, n + 2), (0, 0, 0, 0)); px = img.load()
        m = np.zeros((n + 2, n + 2), bool)
        for y in range(n):
            for x in range(n):
                dx, dy = x + 0.5 - n / 2, y + 0.5 - n / 2
                q = (dx * dx + dy * dy) / (R * R)
                if q >= 1:
                    continue
                nv = np.array([dx / R, -dy / R, math.sqrt(1 - q)])
                lam = nv @ L
                w = Rm @ nv
                if (V @ w).max() > thr:
                    c = PANEL_LIT if lam > 0.6 else PANEL
                else:
                    c = WHITE if lam > 0.82 else (LIGHT if lam > 0.45 else (MID if lam > 0.05 else DARK))
                px[x + 1, y + 1] = c + (255,); m[y + 1, x + 1] = True
        o = np.zeros_like(m)
        o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
        for y, x in zip(*np.nonzero(o & ~m)):
            px[int(x), int(y)] = OUTL + (255,)
        out.append(img)
    return out


def shadow(w, h):
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0)); px = img.load()
    for y in range(h):
        for x in range(w):
            if ((x + 0.5 - w / 2) / (w / 2)) ** 2 + ((y + 0.5 - h / 2) / (h / 2)) ** 2 < 1:
                px[x, y] = (0, 0, 0, 110)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = dict(sizes=[], note='8 roll frames per sheet (one full pentagon step -> loops seamlessly). '
                               'Draw the shadow on the ground under the ball; lift the ball by its height.')
    for n, R in ((8, 3.9), (10, 4.9), (13, 6.35)):
        fr = ball(n, R)
        w = fr[0].width
        sheet = Image.new('RGBA', (w * len(fr), w), (0, 0, 0, 0))
        for i, f in enumerate(fr):
            sheet.paste(f, (i * w, 0))
        sheet.save(os.path.join(OUT, f'ball_{n}.png'))
        sh = shadow(n + 2, max(3, (n + 2) // 2))
        sh.save(os.path.join(OUT, f'shadow_{n}.png'))
        meta['sizes'].append(dict(size=n, file=f'ball_{n}.png', frame=w, frames=len(fr), centre=[w / 2, w / 2], shadow=f'shadow_{n}.png'))
    with open(os.path.join(OUT, 'ball.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    big = Image.new('RGBA', (200, 60), (78, 160, 60, 255))
    x = 2
    for s in meta['sizes']:
        im = Image.open(os.path.join(OUT, s['file']))
        big.alpha_composite(im, (2, x)); x += s['frame'] + 4
    big.resize((800, 240), Image.NEAREST).save('/tmp/balls.png')


if __name__ == '__main__':
    main()
