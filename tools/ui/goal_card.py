"""'GOAL!' title card: chunky bevelled pixel letters, pop-in + shine. assets/ui/goal_card.png + goal_card.json
Letter faces use a team slot (4 tones) -> recolour with the team colour; extrusion/outline/shine are final colours."""
import os, json, math
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'ui')
SLOT = {'hi': (255, 80, 160), 'mid': (230, 40, 130), 'shade': (190, 20, 100), 'deep': (140, 10, 70)}
TRIM = {'hi': (80, 255, 160), 'mid': (40, 230, 130), 'shade': (20, 190, 100), 'deep': (10, 140, 70)}   # 2nd team colour (extrusion)
OUTL = (16, 12, 24)
SHINE = (255, 255, 255)

FONT = {   # 7 wide x 9 tall block letters
    'G': ["..#####", ".##...#", "##.....", "##.....", "##..###", "##...##", "##...##", ".##..##", "..####."],
    'O': ["..###..", ".##.##.", "##...##", "##...##", "##...##", "##...##", "##...##", ".##.##.", "..###.."],
    'A': ["...#...", "..###..", ".##.##.", "##...##", "##...##", "#######", "##...##", "##...##", "##...##"],
    'L': ["##.....", "##.....", "##.....", "##.....", "##.....", "##.....", "##.....", "##....#", "#######"],
    '!': ["##", "##", "##", "##", "##", "##", "..", "##", "##"],
}
WORD = 'GOAL!'
FW, FH = 220, 72


def mask(block):
    cols = []
    for ch in WORD:
        g = FONT[ch]
        cols.append(g)
    w = sum(len(g[0]) for g in cols) + (len(cols) - 1)
    m = np.zeros((9, w), bool)
    x = 0
    for g in cols:
        for y, row in enumerate(g):
            for i, c in enumerate(row):
                if c == '#':
                    m[y, x + i] = True
        x += len(g[0]) + 1
    return np.kron(m, np.ones((block, block), bool)), m


def render(block, shine_x=None, wobble=0):
    big, small = mask(block)
    h, w = big.shape
    ext = max(2, block // 2 + 1)               # extrusion depth (down-right)
    img = np.zeros((FH, FW, 4), np.uint8)
    ox = (FW - w - ext) // 2
    oy = (FH - h - ext) // 2 + wobble

    def put(x, y, c):
        if 0 <= x < FW and 0 <= y < FH:
            img[y, x, :3] = c; img[y, x, 3] = 255
    # extrusion (team 2nd colour, shade/deep)
    for k in range(ext, 0, -1):
        for y, x in zip(*np.nonzero(big)):
            put(ox + x + k, oy + y + k, TRIM['deep'] if k > ext // 2 else TRIM['shade'])
    # face with bevel: per block cell, top/left edges hi, bottom/right shade
    for y, x in zip(*np.nonzero(big)):
        cy, cx = y // block, x // block
        iy, ix = y % block, x % block
        tone = 'mid'
        up = cy == 0 or not small[cy - 1, cx]
        lf = cx == 0 or not small[cy, cx - 1]
        dn = cy == small.shape[0] - 1 or not small[cy + 1, cx]
        rt = cx == small.shape[1] - 1 or not small[cy, cx + 1]
        if (iy == 0 and up) or (ix == 0 and lf):
            tone = 'hi'
        elif (iy == block - 1 and dn) or (ix == block - 1 and rt):
            tone = 'shade'
        put(ox + x, oy + y, SLOT[tone])
    # shine: diagonal white band sweeping across the face
    if shine_x is not None:
        for y, x in zip(*np.nonzero(big)):
            d = (x + y * 0.6) - shine_x
            if 0 <= d < 5:
                put(ox + x, oy + y, SHINE)
            elif 5 <= d < 8:
                put(ox + x, oy + y, SLOT['hi'])
    # outline around everything
    filled = img[..., 3] > 0
    o = np.zeros_like(filled)
    o[1:] |= filled[:-1]; o[:-1] |= filled[1:]; o[:, 1:] |= filled[:, :-1]; o[:, :-1] |= filled[:, 1:]
    for y, x in zip(*np.nonzero(o & ~filled)):
        put(x, y, OUTL)
    # sparkles around on the shine frames
    return img


def sparkle(img, x, y, r):
    for k in range(-r, r + 1):
        for (xx, yy) in ((x + k, y), (x, y + k)):
            if 0 <= xx < FW and 0 <= yy < FH and img[yy, xx, 3] == 0:
                img[yy, xx] = (255, 255, 255, 255) if abs(k) < r else (255, 240, 160, 255)


def main():
    os.makedirs(OUT, exist_ok=True)
    frames = [render(2), render(4), render(6, wobble=-2), render(5, wobble=1), render(5),
              render(5, shine_x=10), render(5, shine_x=60), render(5, shine_x=110)]
    _, w = mask(5)[0].shape
    sparkle(frames[5], 18, 12, 3); sparkle(frames[6], FW - 30, 14, 4); sparkle(frames[7], 40, FH - 12, 3); sparkle(frames[7], FW - 18, 40, 2)
    durs = [50, 50, 60, 60, 120, 70, 70, 300]
    sheet = np.concatenate(frames, axis=1)
    Image.fromarray(sheet, 'RGBA').save(os.path.join(OUT, 'goal_card.png'))
    meta = dict(file='goal_card.png', frame_w=FW, frame_h=FH, frames=len(frames), durations=durs, loop_from=4,
                slots={'team': {t: list(c) for t, c in SLOT.items()}, 'team2': {t: list(c) for t, c in TRIM.items()}},
                note='Recolour: pixels with a team/team2 slot rgb -> tone(team main / team 2nd colour) using the sprite tone ramp. '
                     'Outline, shine and sparkles are final colours. Frames 0-4 pop in, 5-7 shine; hold the last frame or loop 4-7.')
    with open(os.path.join(OUT, 'goal_card.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    prev = Image.new('RGBA', (FW * 2 + 8, FH * 4 + 8), (30, 34, 46, 255))
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2'))
    from v2 import tone_rgb
    inv = {v: ('t', k) for k, v in SLOT.items()}; inv.update({v: ('u', k) for k, v in TRIM.items()})
    def rec(fr, a, b):
        fr = fr.copy()
        for y, x in zip(*np.nonzero(fr[..., 3])):
            key = tuple(int(v) for v in fr[y, x, :3])
            if key in inv:
                w, t = inv[key]
                fr[y, x, :3] = tone_rgb(a if w == 't' else b, t)
        return fr
    frames = [rec(f, (250, 200, 20) if i % 2 == 0 else (220, 30, 40), (30, 40, 120) if i % 2 == 0 else (250, 250, 250)) for i, f in enumerate(frames)]
    for i, fr in enumerate(frames):
        prev.alpha_composite(Image.fromarray(fr, 'RGBA'), ((i % 2) * (FW + 4) + 2, (i // 2) * (FH + 2) + 2))
    prev.resize((prev.width * 2, prev.height * 2), Image.NEAREST).save(os.path.join(OUT, 'goal_card_preview.png'))


if __name__ == '__main__':
    main()
